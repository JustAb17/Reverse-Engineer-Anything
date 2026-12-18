"""AI explanation via AgentRouter — v0.2.

AgentRouter is a community-run relay, not Anthropic or OpenAI. It gives
one API key for many models, through an OpenAI-compatible endpoint:

    POST https://agentrouter.org/v1/chat/completions

The key is never stored in this repo. Read it only from the environment:

    AGENTROUTER_API_KEY=sk-...   (from AgentRouter console -> Tokens)
    AGENTROUTER_MODEL=deepseek-v4.1-flash   (optional, see your console)

Two AgentRouter quirks, found in its public guides:

- It gates on the client User-Agent. Plain requests are rejected with
  "401 unauthorized client detected". The guides use, verbatim:
  "claude-cli/2.0.0 (external, cli)". We send that header.
- Claude / GPT capacity is released in daily batches. If a pool is
  empty you get a 402 — wait for the next batch or pick another model.

Stdlib only, so no new dependencies.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE_URL = os.environ.get("AGENTROUTER_BASE_URL", "https://agentrouter.org/v1")
# Known client User-Agent, required by AgentRouter. See module docstring.
USER_AGENT = "claude-cli/2.0.0 (external, cli)"
DEFAULT_MODEL = "deepseek-v4.1-flash"


def get_api_key() -> str | None:
    """Return the AgentRouter key from the environment, or None."""
    key = os.environ.get("AGENTROUTER_API_KEY", "").strip()
    return key or None


def get_model() -> str:
    return os.environ.get("AGENTROUTER_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def _request(path: str, api_key: str, payload: dict | None = None, timeout: int = 60) -> dict:
    url = f"{BASE_URL.rstrip('/')}{path}"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": USER_AGENT,
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"ok": True, "status": resp.status, "body": json.loads(resp.read().decode("utf-8"))}
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8", errors="replace"))
        except Exception:
            body = {}
        return {"ok": False, "status": exc.code, "body": body, "error": _explain_http_error(exc.code, body)}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {"ok": False, "status": None, "body": {}, "error": f"Could not reach AgentRouter: {exc}"}


def _explain_http_error(status: int, body: dict) -> str:
    detail = ""
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            detail = err.get("message", "") or ""
        elif isinstance(err, str):
            detail = err
    if status == 401:
        return (
            "Unauthorised (401). Check your AGENTROUTER_API_KEY, and note "
            "AgentRouter only accepts known client User-Agents. "
            f"{detail}".strip()
        )
    if status == 402:
        return (
            "Out of credits or the model pool is empty (402). Check your "
            "balance and daily check-in on AgentRouter, wait for the next "
            "batch, or try another model. "
            f"{detail}".strip()
        )
    if status == 404:
        return f"Model or endpoint not found (404). Check the model name in your AgentRouter console. {detail}".strip()
    if status == 429:
        return f"Rate limited (429). Wait a little and try again. {detail}".strip()
    return f"AgentRouter returned HTTP {status}. {detail}".strip()


def list_models(api_key: str) -> dict:
    """List model ids available to this key. No chat cost."""
    result = _request("/models", api_key, payload=None, timeout=30)
    if not result["ok"]:
        return {"ok": False, "error": result["error"], "models": []}
    data = result["body"].get("data", []) if isinstance(result["body"], dict) else []
    models = [item.get("id") for item in data if isinstance(item, dict) and item.get("id")]
    return {"ok": True, "models": sorted(models)}


def explain(result: dict, api_key: str | None = None, model: str | None = None) -> dict:
    """Ask AgentRouter to explain an analysis result in plain language.

    Returns {"ok": True, "text": ..., "model": ...} or
    {"ok": False, "error": ...}. Never raises for an API failure.
    """
    key = api_key or get_api_key()
    if not key:
        return {
            "ok": False,
            "error": (
                "No AgentRouter key found. Set AGENTROUTER_API_KEY in your "
                "environment (from AgentRouter console -> Tokens), then try again."
            ),
        }
    chosen = (model or get_model()).strip()
    from .analyzer import summarize

    summary = summarize(result)
    # Keep the prompt bounded so a huge folder does not eat the credits.
    if len(summary) > 6000:
        summary = summary[:6000] + "\n\n[summary truncated]"

    payload = {
        "model": chosen,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a reverse-engineering assistant. Explain what "
                    "this software is and how it works, in plain language. "
                    "Tie every claim to the evidence given. Do not guess "
                    "about code you cannot see. End with a short rebuild plan."
                ),
            },
            {"role": "user", "content": f"Explain this analysis:\n\n{summary}"},
        ],
        "temperature": 0.2,
        "max_tokens": 800,
    }
    response = _request("/chat/completions", key, payload=payload, timeout=60)
    if not response["ok"]:
        return {"ok": False, "error": response["error"], "model": chosen}
    try:
        text = response["body"]["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError):
        return {"ok": False, "error": "AgentRouter returned an unexpected response.", "model": chosen}
    if not text:
        return {"ok": False, "error": "AgentRouter returned an empty explanation.", "model": chosen}
    return {"ok": True, "text": text, "model": chosen}
