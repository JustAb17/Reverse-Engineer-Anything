# Reverse Engineer Anything

Reverse Engineer Anything — drop in any file, app, or website and get a clear breakdown of how it works, what it's built from, and how to rebuild it.

Upload anything. Understand how it works. Rebuild it.

## What this is

A starter toolkit for analysing software you are authorised to inspect — your own code, open-source projects, files you own, or apps and sites you have permission to study.

It does not crack, bypass, or steal anything. It explains structure, behaviour, and dependencies, so you can learn from it and rebuild it cleanly.

## Quick start

```bash
pip install -e .
rea --help
rea analyse ./examples
```

Analyse a local file or folder:

```bash
rea analyse path/to/file-or-folder
```

Analyse a website (public pages only):

```bash
rea analyse https://example.com
```

## How it works

1. **Collect** — read the file, folder, or page you point it at.
2. **Identify** — detect the type, language, framework, and key files.
3. **Map** — list the parts, how they connect, and what each one does.
4. **Explain** — produce a plain-language breakdown with evidence for each claim.
5. **Rebuild plan** — suggest a clean-room rebuild, step by step.

See `src/reverse_engineer_anything/analyzer.py` for the current analyser.

## Project layout

```text
.
├── README.md
├── LICENSE
├── pyproject.toml
├── src/
│   └── reverse_engineer_anything/
│       ├── __init__.py
│       ├── analyzer.py
│       └── cli.py
└── examples/
    └── README.md
```

## Roadmap

- [ ] File-type and language detection
- [ ] Dependency and import mapping
- [ ] Website structure analysis
- [ ] Binary / APK overview (metadata only, no decompilation of protected code)
- [ ] Export a rebuild checklist as Markdown
- [ ] Web UI for drag-and-drop analysis

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

MIT — see [LICENSE](LICENSE).
