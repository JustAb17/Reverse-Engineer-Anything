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

## AI explanation (AgentRouter, v0.2)

The local analyser maps the files. With `--explain`, REA also asks
AgentRouter to explain the result in plain language and suggest a rebuild plan.

```bash
export AGENTROUTER_API_KEY="sk-paste-your-key-here"
rea analyse ./examples --explain
rea check-ai
```

Get a key at AgentRouter console → Tokens (agentrouter.org). The key is
read only from the environment — never put it in code, and never commit
`.env`. Copy `.env.example` to `.env` if you want it on disk.

How it works under the hood: `src/reverse_engineer_anything/ai.py`
calls the OpenAI-compatible endpoint `https://agentrouter.org/v1/chat/completions`,
with the model from `$AGENTROUTER_MODEL` (default `deepseek-v4.1-flash`).
AgentRouter only accepts known client User-Agents, so REA sends
`claude-cli/2.0.0 (external, cli)`, as its public guides do.

Know the limits: AgentRouter is a community-run relay, not Anthropic or
OpenAI. Claude / GPT capacity comes in daily batches — if a pool is empty
you get a 402, and you wait or pick another model. Credits are earned
($25 daily check-in), there is no top-up. If `--explain` fails, REA still
prints the local analysis and says why the AI step failed.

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
├── .env.example
├── pyproject.toml
├── src/
│   └── reverse_engineer_anything/
│       ├── __init__.py
│       ├── ai.py
│       ├── analyzer.py
│       └── cli.py
└── examples/
    ├── README.md
    └── first-analysis.md
```

## Roadmap

- [x] File-type and language detection
- [x] Website structure analysis
- [x] AI explanation via AgentRouter (`rea analyse --explain`)
- [ ] Dependency and import mapping
- [ ] Binary / APK overview (metadata only, no decompilation of protected code)
- [ ] Export a rebuild checklist as Markdown
- [ ] Web UI for drag-and-drop analysis

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

MIT — see [LICENSE](LICENSE).
