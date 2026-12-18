"""Interactive chat:  XAI_API_KEY=... python -m agent

Try: "What is 17 * 24 + 3?" or "What time is it in UTC?"
"""
import os
import sys

from .client import GrokClient
from .loop import SYSTEM_PROMPT, run_agent


def main() -> int:
    if not os.environ.get("XAI_API_KEY"):
        print("Set XAI_API_KEY first (see .env.example).", file=sys.stderr)
        return 1
    client = GrokClient()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    print(f"Grok agent ({client.model}). Ctrl-C or 'quit' to exit.")
    while True:
        try:
            prompt = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if prompt.lower() in {"quit", "exit"}:
            return 0
        if prompt:
            print("agent>", run_agent(client, prompt, messages=messages))


if __name__ == "__main__":
    sys.exit(main())
