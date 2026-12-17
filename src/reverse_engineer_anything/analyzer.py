"""Core analyser — v0.1.

Maps what was given, identifies its type, and produces a plain-language
breakdown. It works from files and pages you are authorised to read; it
does not bypass protections or extract protected code.
"""

from __future__ import annotations

import ast
import hashlib
import os
from pathlib import Path

# Folders that are generated output or third-party dependencies, not the
# thing itself. Skipped when mapping a directory.
SKIP_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    ".next", "dist", "build", "out", "target", ".cache",
}

# Extension -> language name, for the breakdown.
LANGUAGES = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript (React)", ".jsx": "JavaScript (React)",
    ".json": "JSON", ".md": "Markdown", ".html": "HTML",
    ".css": "CSS", ".sh": "Shell", ".toml": "TOML",
    ".yaml": "YAML", ".yml": "YAML", ".txt": "Text",
    ".mp3": "Audio (MP3)", ".wav": "Audio (WAV)",
    ".mp4": "Video (MP4)", ".png": "Image (PNG)",
    ".jpg": "Image (JPEG)", ".jpeg": "Image (JPEG)",
    ".webp": "Image (WebP)", ".svg": "Image (SVG)",
    ".pdf": "PDF", ".zip": "Archive (ZIP)",
}

# First bytes -> file type, for files whose extension is missing or lies.
MAGIC = [
    (b"\x89PNG", "Image (PNG)"),
    (b"\xff\xd8\xff", "Image (JPEG)"),
    (b"RIFF", "Media (RIFF/WAV/AVI)"),
    (b"\x00\x00\x00\x18ftyp", "Video (MP4)"),
    (b"\x00\x00\x00\x20ftyp", "Video (MP4)"),
    (b"%PDF", "PDF"),
    (b"PK\x03\x04", "Archive (ZIP)"),
    (b"\x1f\x8b", "Archive (gzip)"),
    (b"\x7fELF", "Executable (ELF)"),
    (b"MZ", "Executable (Windows)"),
    (b"ID3", "Audio (MP3)"),
]

# Markers that say what kind of project a folder is, most defining first.
PROJECT_MARKERS = {
    "package.json": "Node project (package.json)",
    "pyproject.toml": "Python project (pyproject.toml)",
    "Cargo.toml": "Rust project (Cargo.toml)",
    "go.mod": "Go project (go.mod)",
    "requirements.txt": "Python project (requirements.txt)",
    "README.md": "Has a README",
    "LICENSE": "Has a licence",
    ".gitignore": "Has a .gitignore",
}


def _human_size(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def _is_skipped(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


def _detect_type(path: Path) -> str:
    """Identify a file by its bytes first, then its extension."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(16)
    except OSError:
        head = b""
    for magic, label in MAGIC:
        if head.startswith(magic):
            return label
    if path.suffix.lower() in LANGUAGES:
        return LANGUAGES[path.suffix.lower()]
    try:
        head.decode("utf-8")
        return "Text"
    except UnicodeDecodeError:
        return "Binary (unknown)"


def _analyse_python(path: Path) -> dict:
    """Pull structure out of a Python source file with the stdlib parser."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, OSError):
        return {}
    classes, functions, imports = [], [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            classes.append(node.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(node.name)
        elif isinstance(node, ast.Import):
            imports.extend(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module.split(".")[0])
    return {
        "classes": classes,
        "functions": functions,
        "imports": sorted(set(imports)),
    }


def _count_lines(path: Path) -> int | None:
    try:
        with open(path, encoding="utf-8", errors="strict") as fh:
            return sum(1 for _ in fh)
    except (OSError, UnicodeDecodeError):
        return None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                digest.update(chunk)
    except OSError:
        return ""
    return digest.hexdigest()[:16]


def analyze_file(path: str | Path) -> dict:
    """Return a breakdown of a local file or folder."""
    target = Path(path)
    if not target.exists():
        return {"target": str(target), "exists": False,
                "error": "Path does not exist."}

    if target.is_dir():
        return _analyse_dir(target)
    return _analyse_single_file(target)


def _analyse_single_file(target: Path) -> dict:
    size = target.stat().st_size
    kind = _detect_type(target)
    result: dict = {
        "target": str(target),
        "type": "file",
        "kind": kind,
        "size_bytes": size,
        "size": _human_size(size),
        "sha256_prefix": _sha256(target),
        "summary": f"{target.name} — {kind}, {_human_size(size)}.",
    }
    lines = _count_lines(target)
    if lines is not None:
        result["lines"] = lines
        result["summary"] += f" {lines} lines."
    if target.suffix.lower() == ".py":
        result["python"] = _analyse_python(target)
        py = result["python"]
        if py:
            result["summary"] += (
                f" {len(py.get('classes', []))} class(es), "
                f"{len(py.get('functions', []))} function(s)."
            )
    return result


def _analyse_dir(target: Path) -> dict:
    files = [p for p in target.rglob("*")
             if p.is_file() and not _is_skipped(p.relative_to(target))]
    by_ext: dict[str, int] = {}
    by_lang: dict[str, dict] = {}
    total = 0
    for p in files:
        size = p.stat().st_size
        total += size
        ext = p.suffix.lower() or "(none)"
        by_ext[ext] = by_ext.get(ext, 0) + 1
        lang = LANGUAGES.get(ext, "Other")
        entry = by_lang.setdefault(lang, {"files": 0, "bytes": 0})
        entry["files"] += 1
        entry["bytes"] += size

    largest = sorted(files, key=lambda p: p.stat().st_size, reverse=True)[:10]
    markers = [label for name, label in PROJECT_MARKERS.items()
               if (target / name).exists()]
    top_level = sorted(p.name + ("/" if p.is_dir() else "")
                       for p in target.iterdir())

    langs = sorted(
        ({"language": lang, "files": v["files"],
          "size": _human_size(v["bytes"])}
         for lang, v in by_lang.items()),
        key=lambda d: d["files"], reverse=True)

    kind = markers[0] if markers else "Folder"
    return {
        "target": str(target),
        "type": "directory",
        "kind": kind,
        "file_count": len(files),
        "total_size": _human_size(total),
        "languages": langs,
        "markers": markers,
        "top_level": top_level,
        "largest_files": [
            {"path": str(p.relative_to(target)),
             "size": _human_size(p.stat().st_size)} for p in largest
        ],
        "summary": (
            f"{target.name or str(target)} — {kind}, {len(files)} files, "
            f"{_human_size(total)} in total. "
            f"Mainly {langs[0]['language']} ({langs[0]['files']} files)."
            if langs else
            f"{target.name or str(target)} — {kind}, {len(files)} files, "
            f"{_human_size(total)} in total."
        ),
    }


def analyze_url(url: str) -> dict:
    """Fetch a public page and map its structure.

    Title, headings and link counts only — no login, no protected content.
    """
    import urllib.request
    import urllib.error
    from html.parser import HTMLParser

    class _Page(HTMLParser):
        def __init__(self):
            super().__init__()
            self.title = ""
            self._in_title = False
            self.headings: list[str] = []
            self.links = 0
            self.scripts = 0

        def handle_starttag(self, tag, attrs):
            if tag == "title":
                self._in_title = True
            elif tag in ("h1", "h2"):
                self._current = tag
            elif tag == "a":
                self.links += 1
            elif tag == "script":
                self.scripts += 1

        def handle_endtag(self, tag):
            if tag == "title":
                self._in_title = False

        def handle_data(self, data):
            if self._in_title:
                self.title += data.strip()
            elif getattr(self, "_current", None):
                text = data.strip()
                if text:
                    self.headings.append(text)
                self._current = None

    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "rea/0.1 (+reverse-engineer-anything)"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read(1_000_000).decode("utf-8", errors="replace")
            status = resp.status
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {"target": url, "type": "url", "error": f"Could not fetch: {exc}",
                "summary": f"Could not fetch {url}."}

    page = _Page()
    page.feed(html)
    return {
        "target": url,
        "type": "url",
        "kind": "web page",
        "status": status,
        "title": page.title or "(no title)",
        "headings": page.headings[:10],
        "link_count": page.links,
        "script_count": page.scripts,
        "summary": (
            f"{url} — page titled \"{page.title or '(no title)'}\", "
            f"{page.links} links, {page.scripts} scripts."
        ),
    }


def summarize(result: dict) -> str:
    """Render an analysis result as short Markdown."""
    lines = [f"# Analysis: {result.get('target', 'unknown')}", ""]
    lines.append(result.get("summary", "No summary available."))
    lines.append("")

    if result.get("error"):
        lines.append(f"Error: {result['error']}")
        return "\n".join(lines)

    if result.get("type") == "file":
        lines.append(f"- Type: {result.get('kind')}")
        lines.append(f"- Size: {result.get('size')}")
        if result.get("lines") is not None:
            lines.append(f"- Lines: {result['lines']}")
        lines.append(f"- SHA-256: {result.get('sha256_prefix')}")
        py = result.get("python") or {}
        if py.get("classes"):
            lines.append(f"- Classes: {', '.join(py['classes'])}")
        if py.get("functions"):
            lines.append(f"- Functions: {', '.join(py['functions'])}")
        if py.get("imports"):
            lines.append(f"- Imports: {', '.join(py['imports'])}")

    if result.get("type") == "directory":
        if result.get("markers"):
            lines.append("## What it is")
            for marker in result["markers"]:
                lines.append(f"- {marker}")
            lines.append("")
        lines.append("## Languages")
        for lang in result.get("languages", []):
            lines.append(f"- {lang['language']}: {lang['files']} files, {lang['size']}")
        lines.append("")
        lines.append("## Largest files")
        for item in result.get("largest_files", []):
            lines.append(f"- {item['path']} ({item['size']})")
        lines.append("")
        lines.append("## Top level")
        for name in result.get("top_level", []):
            lines.append(f"- {name}")

    if result.get("type") == "url":
        lines.append(f"- Title: {result.get('title')}")
        lines.append(f"- Links: {result.get('link_count')}")
        lines.append(f"- Scripts: {result.get('script_count')}")
        if result.get("headings"):
            lines.append("")
            lines.append("## Headings")
            for heading in result["headings"]:
                lines.append(f"- {heading}")

    return "\n".join(lines)
