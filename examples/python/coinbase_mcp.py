"""Minimal Coinbase MCP connection and order-safety helpers for Python agents."""

from __future__ import annotations

import os
import re
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncIterator
from urllib.parse import urlparse

DEFAULT_HOSTED_MCP_URL = "https://agents.coinbase.com/mcp"
_WRITE_TOOL_RE = re.compile(
    r"(?:^|_)(create|edit|cancel|close|transfer|delete|convert|pay|send|swap|sign)(?:_|$)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class CoinbaseMcpParams:
    """Transport parameters for local `coinbase mcp` stdio or hosted Streamable HTTP."""

    mode: str
    command: str = "coinbase"
    args: tuple[str, ...] = ("mcp",)
    env: dict[str, str] = field(default_factory=dict)
    url: str | None = None
    headers: dict[str, str] = field(default_factory=dict)

    def to_claude_mcp_server(self) -> dict[str, Any]:
        if self.mode == "http":
            return {"type": "http", "url": self.url, "headers": dict(self.headers)}
        return {"command": self.command, "args": list(self.args), "env": dict(self.env)}

    def to_langchain_mcp_server(self) -> dict[str, Any]:
        if self.mode == "http":
            return {"transport": "streamable_http", "url": self.url, "headers": dict(self.headers)}
        return {"transport": "stdio", "command": self.command, "args": list(self.args), "env": dict(self.env)}


def _validate_http_url(raw_url: str) -> str:
    parsed = urlparse(raw_url)
    is_local = parsed.hostname in {"localhost", "127.0.0.1"}
    if not parsed.netloc or (parsed.scheme != "https" and not (parsed.scheme == "http" and is_local)):
        raise ValueError(f"Refusing insecure or invalid MCP URL (use https://): {raw_url}")
    return raw_url


def coinbase_mcp_server_params(
    *,
    mode: str | None = None,
    command: str = "coinbase",
    args: tuple[str, ...] | list[str] | None = None,
    env: dict[str, str] | None = None,
    url: str | None = None,
    access_token: str | None = None,
) -> CoinbaseMcpParams:
    """Build stdio or Streamable HTTP MCP params from env vars, never hardcoded secrets."""
    resolved_url = url or os.environ.get("COINBASE_MCP_URL")
    resolved_mode = mode or ("http" if resolved_url else "stdio")
    if resolved_mode == "http":
        token = access_token or os.environ.get("COINBASE_MCP_ACCESS_TOKEN")
        return CoinbaseMcpParams(
            mode="http",
            url=_validate_http_url(resolved_url or DEFAULT_HOSTED_MCP_URL),
            headers={"Authorization": f"Bearer {token}"} if token else {},
        )
    if resolved_mode != "stdio":
        raise ValueError(f"Unsupported MCP mode: {resolved_mode}")
    return CoinbaseMcpParams(
        mode="stdio",
        command=command,
        args=tuple(args) if args is not None else ("mcp",),
        env={**os.environ, **(env or {}), "COINBASE_NO_HISTORY": "1"},
    )


@asynccontextmanager
async def coinbase_agent_tools(
    params: CoinbaseMcpParams | None = None,
) -> AsyncIterator[tuple[Any, list[dict[str, Any]]]]:
    """Open a Coinbase MCP session and yield (session, tools) across all tool pages."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.client.streamable_http import streamablehttp_client

    cfg = params or coinbase_mcp_server_params()
    transport = (
        streamablehttp_client(cfg.url, headers=cfg.headers)
        if cfg.mode == "http"
        else stdio_client(StdioServerParameters(command=cfg.command, args=list(cfg.args), env=cfg.env))
    )
    async with transport as streams, ClientSession(streams[0], streams[1]) as session:
        await session.initialize()
        tools, cursor = [], None
        while True:
            page = await session.list_tools(cursor=cursor)
            tools.extend(
                {
                    "name": t.name,
                    "description": t.description or "",
                    "input_schema": t.inputSchema,
                    "call": lambda a, _n=t.name: session.call_tool(_n, arguments=a),
                }
                for t in page.tools
            )
            if not (cursor := getattr(page, "nextCursor", None)):
                break
        yield session, tools


def new_client_order_id() -> str:
    return str(uuid.uuid4())


def is_write_tool(tool_name: str) -> bool:
    return bool(_WRITE_TOOL_RE.search(tool_name)) and "preview" not in tool_name.lower()


def confirm_live_order(summary: str) -> bool:
    print(f"\n--- Order Preview ---\n{summary}\n")
    return input("Type 'yes' to submit this exact live order (anything else cancels): ").strip().lower() == "yes"
