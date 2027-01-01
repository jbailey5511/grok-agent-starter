"""Example tools the agent can call, plus their JSON schemas.

Add your own: write a function, describe it in TOOL_SCHEMAS, register it in
TOOLS. The agent loop dispatches by name.
"""
from __future__ import annotations

import ast
import ipaddress
import operator
import re
import socket
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval_node(node):
    if (isinstance(node, ast.Constant)
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval_node(node.left), _eval_node(node.right)
        # Without a cap, 9**9**9 would try to build an integer with
        # hundreds of millions of digits and hang the agent.
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("exponent too large")
        # The exponent cap alone is not enough: nesting powers keeps
        # every exponent under it while the base grows, so
        # ((9**1000)**31)**1000 would build a ~100M-bit integer
        # before the size check below ever runs. Estimate the result
        # size first and refuse before computing it.
        if (isinstance(node.op, ast.Pow)
                and isinstance(left, int) and isinstance(right, int)
                and right > 0 and abs(left) > 1
                and right * left.bit_length() > 100_000):
            raise ValueError("result too large")
        result = _OPS[type(node.op)](left, right)
        if isinstance(result, int) and result.bit_length() > 100_000:
            raise ValueError("result too large")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("unsupported expression")


def calculator(expression: str) -> str:
    """Safely evaluate an arithmetic expression (no eval(), AST whitelist)."""
    try:
        tree = ast.parse(expression, mode="eval")
        return str(_eval_node(tree.body))
    except Exception as exc:
        return f"error: {exc}"


def current_time(timezone_name: str = "UTC") -> str:
    """Current time as ISO 8601 in the named zone, e.g. America/New_York.

    An unknown zone name returns an error string the model can react to,
    instead of silently answering with UTC.
    """
    if timezone_name.upper() == "UTC":
        zone = timezone.utc
    else:
        try:
            zone = ZoneInfo(timezone_name)
        except (ZoneInfoNotFoundError, ValueError):
            return f"error: unknown timezone {timezone_name!r}"
    return datetime.now(zone).isoformat(timespec="seconds")


def _blocked_url(url: str) -> str | None:
    """Why this URL must not be fetched, or None if it looks public.

    Shared by the first request and every redirect, because a public
    page that redirects to a private address is the same hole as
    asking for the private address directly.
    """
    if not re.match(r"https?://", url):
        return "error: only http:// and https:// URLs are allowed"
    host = (urllib.parse.urlparse(url).hostname or "").lower().rstrip(".")
    if host == "localhost" or host.endswith(".local"):
        return "error: refusing to fetch a local address"
    address = None
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        # Resolvers also accept inet_aton spellings of an IPv4 address,
        # like 2130706433, 0x7f000001, 0177.0.0.1, and 127.1. All of
        # those are 127.0.0.1, so decode before deciding.
        if re.fullmatch(r"[0-9a-fx.]+", host):
            try:
                address = ipaddress.IPv4Address(socket.inet_aton(host))
            except OSError:
                address = None
    if address is not None and not address.is_global:
        # A model-supplied URL should not reach loopback, private, or
        # link-local addresses such as cloud metadata endpoints.
        return "error: refusing to fetch a non-public address"
    return None


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follow redirects only to addresses fetch_url would accept."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if _blocked_url(newurl):
            return None
        return super().redirect_request(req, fp, code, msg, headers,
                                        newurl)


def fetch_url(url: str, max_chars: int = 8000, timeout: float = 10.0,
              opener=None) -> str:
    """Fetch a web page and return its text, size-capped.

    http/https only (no file:// or other schemes), reads at most
    ~4x max_chars bytes, strips HTML tags, and truncates. Local and
    private addresses are refused, including when a public page
    redirects to one. A tool result should never blow up the model's
    context. `opener` is injectable for tests:
    opener(request, timeout=...) -> response with .read(n).
    """
    if max_chars <= 0:
        return "error: max_chars must be positive"
    blocked = _blocked_url(url)
    if blocked:
        return blocked
    request = urllib.request.Request(
        url, headers={"User-Agent": "grok-agent-starter/0.2"})
    if opener is None:
        opener = urllib.request.build_opener(_SafeRedirectHandler()).open
    try:
        with opener(request, timeout=timeout) as response:
            raw = response.read(max_chars * 4)
    except Exception as exc:
        return f"error: fetch failed: {exc}"
    text = raw.decode("utf-8", errors="replace")
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_chars:
        text = text[:max_chars] + "\u2026 [truncated]"
    return text or "(empty page)"

TOOLS = {
    "calculator": calculator,
    "current_time": current_time,
    "fetch_url": fetch_url,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Evaluate an arithmetic expression, e.g. '17 * 24 + 3'.",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string"}},
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_url",
            "description": "Fetch a web page (http/https) and return its text, truncated.",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string"}},
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "current_time",
            "description": "Get the current date and time, optionally in a named timezone.",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone_name": {
                        "type": "string",
                        "description": "IANA timezone name, e.g. America/New_York. Defaults to UTC.",
                    }
                },
            },
        },
    },
]


def dispatch(name: str, arguments: dict) -> str:
    fn = TOOLS.get(name)
    if fn is None:
        return f"error: unknown tool {name!r}"
    try:
        return str(fn(**arguments))
    except Exception as exc:
        return f"error: {exc}"
