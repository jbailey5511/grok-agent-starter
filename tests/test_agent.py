import json
import unittest

from agent import GrokClient, calculator, dispatch, parse_sse_lines, run_agent


class TestTools(unittest.TestCase):
    def test_calculator(self):
        self.assertEqual(calculator("17 * 24 + 3"), "411")
        self.assertEqual(calculator("(2 + 3) ** 2"), "25")
        self.assertEqual(calculator("-5 + 5"), "0")

    def test_calculator_rejects_code(self):
        self.assertTrue(calculator("__import__('os').system('echo hi')").startswith("error"))
        self.assertTrue(calculator("open('/etc/passwd')").startswith("error"))

    def test_dispatch_unknown_tool(self):
        self.assertIn("unknown tool", dispatch("nope", {}))

    def test_dispatch_current_time(self):
        self.assertIn("T", dispatch("current_time", {}))


class FakeTransport:
    """First call: ask for the calculator. Second: answer with its result."""

    def __init__(self):
        self.calls = []

    def __call__(self, url, headers, payload):
        self.calls.append((url, headers, payload))
        if len(self.calls) == 1:
            return {"choices": [{"message": {
                "role": "assistant", "content": None,
                "tool_calls": [{
                    "id": "call_1", "type": "function",
                    "function": {"name": "calculator",
                                 "arguments": json.dumps({"expression": "17 * 24"})},
                }],
            }}]}
        tool_result = payload["messages"][-1]["content"]
        return {"choices": [{"message": {
            "role": "assistant", "content": f"The answer is {tool_result}.",
        }}]}


class TestAgentLoop(unittest.TestCase):
    def test_tool_call_round_trip(self):
        transport = FakeTransport()
        client = GrokClient(api_key="test-key", model="grok-test",
                            transport=transport)
        answer = run_agent(client, "What is 17 * 24?")
        self.assertEqual(answer, "The answer is 408.")
        url, headers, _ = transport.calls[0]
        self.assertEqual(url, "https://api.x.ai/v1/chat/completions")
        self.assertEqual(headers["Authorization"], "Bearer test-key")

    def test_plain_answer_no_tools(self):
        def transport(url, headers, payload):
            return {"choices": [{"message": {"role": "assistant",
                                             "content": "Hello!"}}]}
        client = GrokClient(api_key="k", transport=transport)
        self.assertEqual(run_agent(client, "hi"), "Hello!")

    def test_max_steps_guard(self):
        def transport(url, headers, payload):
            return {"choices": [{"message": {
                "role": "assistant", "content": None,
                "tool_calls": [{"id": "c", "type": "function",
                                "function": {"name": "current_time",
                                             "arguments": "{}"}}],
            }}]}
        client = GrokClient(api_key="k", transport=transport)
        self.assertIn("max_steps", run_agent(client, "loop", max_steps=2))

    def test_parse_sse_lines(self):
        lines = [
            'data: {"choices":[{"delta":{"content":"Hel"}}]}',
            'data: {"choices":[{"delta":{"content":"lo"}}]}',
            "data: [DONE]",
            'data: {"choices":[{"delta":{"content":"ignored"}}]}',
        ]
        self.assertEqual("".join(parse_sse_lines(lines)), "Hello")


if __name__ == "__main__":
    unittest.main()
