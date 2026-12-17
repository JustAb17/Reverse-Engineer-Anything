# Contributing

Thanks for helping build Reverse Engineer Anything.

## Ground rules

- Only analyse software you own or have permission to study.
- Do not add code that bypasses licences, DRM, logins, or other protections.
- Tie every finding to evidence: a file, a line, or a public page.

## How to contribute

1. Fork the repo and create a branch.
2. Make a small, focused change.
3. Run the analyser on the examples folder to check nothing breaks:
   ```bash
   pip install -e .
   rea analyse ./examples
   ```
4. Open a pull request describing what changed and why.
