# Coinbase for Claude

Start with the `coinbase` skill, then load `coinbase-mcp` to connect through Claude’s native OAuth flow and see the supported read-only workflows.

The plugin connects to `https://agents.coinbase.com/mcp/claude` for market data, authorized balances and holdings, and order history. The connection cannot preview or place orders, move funds, or modify the account.

The Claude Code archive also includes the separate `coinbase-cli` skill. It uses its own credentials and is not a fallback for actions blocked by the MCP connection.

Source: https://github.com/coinbase/agents
