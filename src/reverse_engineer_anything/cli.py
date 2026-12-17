"""Command-line entry point: `rea analyse <path-or-url>`."""

from __future__ import annotations

import argparse
import sys

from .analyzer import analyze_file, analyze_url, summarize


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rea", description="Reverse Engineer Anything")
    sub = parser.add_subparsers(dest="command", required=True)

    analyse = sub.add_parser("analyse", help="Analyse a file, folder, or URL")
    analyse.add_argument("target", help="Path to a file/folder, or a https:// URL")

    args = parser.parse_args(argv)

    if args.command == "analyse":
        target = args.target
        result = analyze_url(target) if target.startswith(("http://", "https://")) else analyze_file(target)
        print(summarize(result))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
