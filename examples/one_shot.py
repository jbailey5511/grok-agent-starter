"""One-shot agent call. Requires XAI_API_KEY in the environment.

Run from the repo root:  python examples/one_shot.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent import GrokClient, run_agent  # noqa: E402

if __name__ == "__main__":
    client = GrokClient()
    print(run_agent(client, "What is 17 * 24, and what time is it in UTC?"))
