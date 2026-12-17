"""Core analyser — starter version.

This module maps what was given, identifies its type, and produces a
plain-language breakdown. It does not bypass protections or extract
protected code; it works from files and pages you are authorised to read.
"""

from __future__ import annotations

import os
from pathlib import Path


def analyze_file(path: str | Path) -> dict:
    """Return a basic breakdown of a local file or folder."""
    target = Path(path)
    if not target.exists():
        return {"target": str(target), "exists": False, "error": "Path does not exist."}

    if target.is_dir():
        files = sorted(str(p.relative_to(target)) for p in target.rglob("*") if p.is_file())
        return {
            "target": str(target),
            "type": "directory",
            "file_count": len(files),
            "files": files[:100],
            "summary": f"Folder with {len(files)} file(s).",
        }

    size = target.stat().st_size
    return {
        "target": str(target),
        "type": "file",
        "suffix": target.suffix,
        "size_bytes": size,
        "summary": f"{target.name} ({size} bytes, type {target.suffix or 'unknown'}).",
    }


def analyze_url(url: str) -> dict:
    """Return a placeholder breakdown for a public URL.

    Full website analysis (fetching, parsing, mapping) is on the roadmap.
    """
    return {
        "target": url,
        "type": "url",
        "summary": f"Website at {url}. Fetch and structure mapping coming next.",
    }


def summarize(result: dict) -> str:
    """Render an analysis result as short Markdown."""
    lines = [f"# Analysis: {result.get('target', 'unknown')}", ""]
    lines.append(result.get("summary", "No summary available."))
    lines.append("")
    if result.get("files"):
        lines.append("## Files")
        for name in result["files"]:
            lines.append(f"- {name}")
    return "\n".join(lines)
