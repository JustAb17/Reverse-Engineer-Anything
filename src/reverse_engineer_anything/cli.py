"""Command-line entry point: `rea analyse <path-or-url>`."""

from __future__ import annotations

import argparse
import json
import sys

from .ai import explain, get_api_key, get_model, list_models
from .analyzer import analyze_file, analyze_url, summarize


def _do_analyse(args) -> int:
    target = args.target
    result = analyze_url(target) if target.startswith(("http://", "https://")) else analyze_file(target)
    output = json.dumps(result, indent=2) if args.json else summarize(result)

    if args.explain:
        ai = explain(result, model=args.model)
        if ai.get("ok"):
            output += f"\n\n## AI explanation (AgentRouter, {ai.get('model')})\n\n{ai['text']}\n"
        else:
            output += f"\n\n## AI explanation\n\nCould not explain with AgentRouter: {ai.get('error')}\n"

    print(output)
    if args.save:
        with open(args.save, "w", encoding="utf-8") as fh:
            fh.write(output if args.json else output)
            fh.write("\n")
        print(f"Saved to {args.save}", file=sys.stderr)
    return 0


def _do_check_ai(args) -> int:
    key = get_api_key()
    if not key:
        print("No AgentRouter key found.", file=sys.stderr)
        print("Set AGENTROUTER_API_KEY in your environment, from AgentRouter console -> Tokens.", file=sys.stderr)
        return 1
    result = list_models(key)
    if not result["ok"]:
        print(f"AgentRouter check failed: {result['error']}", file=sys.stderr)
        return 1
    models = result["models"]
    print(f"AgentRouter is reachable. {len(models)} model(s) listed for this key.")
    print(f"Default model: {args.model or get_model()}")
    for name in models[:20]:
        print(f"- {name}")
    if len(models) > 20:
        print(f"... and {len(models) - 20} more")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rea", description="Reverse Engineer Anything")
    sub = parser.add_subparsers(dest="command", required=True)

    analyse = sub.add_parser("analyse", help="Analyse a file, folder, or URL")
    analyse.add_argument("target", help="Path to a file/folder, or a https:// URL")
    analyse.add_argument("--json", action="store_true",
                         help="Print the raw result as JSON instead of Markdown")
    analyse.add_argument("--save", metavar="FILE",
                         help="Also write the Markdown report to FILE")
    analyse.add_argument("--explain", action="store_true",
                         help="Also ask AgentRouter to explain the result in plain language")
    analyse.add_argument("--model", metavar="MODEL", default=None,
                         help="AgentRouter model to use (default: $AGENTROUTER_MODEL or deepseek-v4.1-flash)")

    check = sub.add_parser("check-ai", help="Check your AgentRouter key and list models")
    check.add_argument("--model", metavar="MODEL", default=None,
                       help="Show this model as the default")

    args = parser.parse_args(argv)

    if args.command == "analyse":
        return _do_analyse(args)
    if args.command == "check-ai":
        return _do_check_ai(args)

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
