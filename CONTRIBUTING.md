# Contributing

Thanks for looking. This is a starter, not a framework — keep it readable
enough that someone new to tool calling can follow the whole loop in one
sitting.

## Good first contributions

- New example tools in `agent/tools.py` (with schema + mocked tests) —
  e.g. a note saver, a unit converter.
- Conversation save/load to JSON so a chat survives restarts.
- Streaming in the interactive CLI (`agent/__main__.py`) using the existing
  SSE parser.

## Ground rules

- **Zero dependencies.** Standard library only — a PR that adds a package
  needs a very good reason.
- **Tests with every change.** The suite is fully offline/mocked; keep it
  that way. Run it before pushing:

  ```bash
  python -m unittest discover -s tests -v
  ```

- **No real API keys** in code, tests, or examples — env var names only.
- Small, focused PRs with a clear description beat big rewrites.
