# Contributing

This is a starter, not a framework. Someone new to tool calling should be
able to read the whole loop in one sitting, so keep it that simple.

Things that would help:

- New example tools in `agent/tools.py`, with a schema and mocked tests.
  A note saver or a unit converter would fit fine.
- Saving and loading a conversation to JSON, so a chat survives a restart.
- Streaming in the interactive CLI. The SSE parser is already there, the
  CLI just doesn't use it yet.

## Ground rules

No dependencies. Standard library only. If a PR adds a package it needs a
really good reason.

Tests with every change, and keep them offline. The suite mocks the
network, so there's no excuse for a test that needs a key:

```bash
python -m unittest discover -s tests -v
```

No real API keys anywhere in code, tests, or examples. Env var names only.

Small PRs, please. One thing at a time, with a description that says what
changed and why.
