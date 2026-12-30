# grok-agent-starter

[![CI](https://github.com/jbailey5511/grok-agent-starter/actions/workflows/ci.yml/badge.svg)](https://github.com/jbailey5511/grok-agent-starter/actions/workflows/ci.yml)

A small starter for building an agent on the [xAI Grok API](https://docs.x.ai).
The API is OpenAI-compatible (`https://api.x.ai/v1`), so the client is
just urllib and JSON. No dependencies, Python 3.10+.

What's in here:

- A chat loop with history. Run `python -m agent` and talk to it.
- Tool calling, with three example tools: a `calculator` that parses the
  expression with `ast` instead of using `eval()`, `current_time`, and
  `fetch_url`, which grabs a page and strips the HTML down to text. That
  last one is http/https only, refuses local and private addresses (including redirects to them),
  and caps how much it returns, because a huge page will eat your
  context fast.
- A `max_steps` guard on the agent loop. If the model keeps calling tools
  and never answers, it stops instead of burning tokens forever.
- Streaming support, meaning `stream=True` payloads and a parser for the
  SSE deltas.
- Tests that run offline. The HTTP transport is injectable, so the suite
  mocks it and needs no API key.

## Quickstart

```bash
git clone https://github.com/jbailey5511/grok-agent-starter
cd grok-agent-starter

export XAI_API_KEY=...
export GROK_MODEL=grok-4.7    # optional, this is the default

python -m agent
# you> What is 17 * 24 + 3?
# agent> 411
# you> What time is it in UTC?
# you> Summarize https://example.com
```

`.env.example` lists the variables it reads.

## Using it as a library

```python
from agent import GrokClient, run_agent

client = GrokClient()  # reads XAI_API_KEY and GROK_MODEL from the environment
print(run_agent(client, "What is 17 * 24?"))
```

## Adding a tool

1. Write a function in `agent/tools.py`. Plain Python, returns a string.
2. Describe it in `TOOL_SCHEMAS` so the model knows the arguments.
3. Register it in `TOOLS`.

That's it. The loop dispatches by name and feeds the result back until
the model replies with plain text.

## Layout

```
agent/
  client.py   GrokClient: chat completions and SSE parsing
  loop.py     run_agent: the model and tools loop, with max_steps
  tools.py    example tools, their schemas, and dispatch
  __main__.py the interactive chat CLI
tests/        mocked unittest suite
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
