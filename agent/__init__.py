"""grok-agent-starter: a tool-using agent on the xAI Grok API."""
from .client import GrokClient, parse_sse_lines
from .loop import run_agent
from .tools import TOOL_SCHEMAS, calculator, current_time, dispatch, fetch_url

__all__ = [
    "GrokClient", "run_agent", "parse_sse_lines",
    "TOOL_SCHEMAS", "calculator", "current_time", "dispatch",
    "fetch_url",
]
__version__ = "0.2.0"
