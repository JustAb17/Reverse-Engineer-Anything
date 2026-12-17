"""Command-line entry point: `rea analyse <path-or-url>`."""

from __future__ import annotations

import argparse
import json
import sys

from .analyzer import analyze_file, analyze_url, summarize


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rea", description="Reverse Engineer Anything")
    sub = parser.add_subparsers(dest="command", required=True)

    analyse = sub.add_parser("analyse", help="Analyse a file, folder, or URL")
    analyse.add_argument("target", help="Path to a file/folder, or a https:// URL")
    analyse.add_argument("--json", action="store_true",
                         help="Print the raw result as JSON instead of Markdown")
    analyse.add_argument("--save", metavar="FILE",
                         help="Also write the Markdown report to FILE")

    args = parser.parse_args(argv)

    if args.command == "analyse":
        target = args.target
        result = analyze_url(target) if target.startswith(("http://", "https://")) else analyze_file(target)
        output = json.dumps(result, indent=2) if args.json else summarize(result)
        print(output)
        if args.save:
            with open(args.save, "w", encoding="utf-8") as fh:
                fh.write(output if args.json else summarize(result))
                fh.write("\n")
            print(f"Saved to {args.save}", file=sys.stderr)
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
