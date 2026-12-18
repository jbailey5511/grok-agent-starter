# grok-agent-starter

[![CI](https://github.com/jbailey5511/grok-agent-starter/actions/workflows/ci.yml/badge.svg)](https://github.com/jbailey5511/grok-agent-starter/actions/workflows/ci.yml)
A clean, zero-dependency Python starter for building a tool-using agent on
the [xAI Grok API](https://docs.x.ai) (OpenAI-compatible,
`https://api.x.ai/v1`).

What you get:

- **Chat loop** with conversation history (`python -m agent`)
- **Tool calling** with three example tools — a safe AST-based `calculator`
  (no `eval()`), `current_time`, and `fetch_url` (http/https only,
  size-capped, HTML stripped so a page can't blow up the context) —
  plus a pattern for adding your own
- **Agent loop** with a `max_steps` guard so a confused model can't spin
  forever burning tokens
- **Streaming support** (`stream=True` payloads + an SSE delta parser)
- **Mocked tests** — the HTTP transport is injectable, so the whole suite
  runs offline with no API key

## Quickstart

```bash
git clone https://github.com/jbailey5511/grok-agent-starter
cd grok-agent-starter

export XAI_API_KEY=...        # your key from console.x.ai — never commit it
export GROK_MODEL=grok-4.7    # optional; this is the default

python -m agent
# you> What is 17 * 24 + 3?
# agent> 411
# you> What time is it in UTC?
# you> Summarize https://example.com
```

See `.env.example` for the variables. Python 3.10+, no packages to install.

## Library use

```python
from agent import GrokClient, run_agent

client = GrokClient()  # reads XAI_API_KEY / GROK_MODEL from the environment
print(run_agent(client, "What is 17 * 24?"))
```

## Add your own tool

1. Write a function in `agent/tools.py` (plain Python, returns a string).
2. Describe it in `TOOL_SCHEMAS` (JSON Schema for its arguments).
3. Register it in `TOOLS`.

The loop dispatches by name and feeds results back to the model until it
answers in plain text.

## Structure

```
agent/
  client.py   GrokClient — chat completions + SSE parsing
  loop.py     run_agent — model ⇄ tools loop with max_steps guard
  tools.py    example tools, schemas, dispatch
  __main__.py interactive chat CLI
tests/        fully mocked unittest suite
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
