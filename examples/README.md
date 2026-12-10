# Coinbase for Agents Starter Packs

Minimal, runnable starter packs for connecting **any AI model** (GPT, Claude, Gemini, Llama, DeepSeek) to Coinbase for Agents in ~3 lines of code.

## When to use starter packs vs plugins

- **Chat-app plugins** ([root README](../README.md)): Use the generated plugins if you interact with Coinbase inside Claude Code, ChatGPT, Codex, Cursor, or Hermes.
- **Starter packs (`examples/`)**: Use these when building custom bots, services, or multi-model pipelines in TypeScript or Python. Both reuse Coinbase's existing MCP server with zero custom backend services.

| Language | Frameworks | Directory |
| --- | --- | --- |
| TypeScript | OpenAI Agents SDK, Vercel AI SDK | [examples/typescript](typescript/README.md) |
| Python | OpenAI Agents SDK, Anthropic Agent SDK, LangGraph | [examples/python](python/README.md) |

## Connection modes & prerequisites

1. **Local stdio (`coinbase mcp`, default for custom bots)**:
   - Requires Node.js 22+ and `@coinbase/coinbase-cli` (`npm install -g @coinbase/coinbase-cli`).
   - Configure a scoped CDP API key outside any repository with `coinbase env <environment> --key-file <path-to-key.json>` (see the [Coinbase agent guide](https://docs.cdp.coinbase.com/coinbase-for-agents/skill.md)).
   - The helpers automatically set `COINBASE_NO_HISTORY=1` so prior CLI request history cannot silently populate order fields.
2. **Hosted Coinbase MCP (Streamable HTTP + OAuth)**:
   - Set `COINBASE_MCP_URL=https://agents.coinbase.com/mcp` and `COINBASE_MCP_ACCESS_TOKEN` from your approved OAuth flow (see the [Coinbase MCP setup guide](https://docs.cdp.coinbase.com/ai-agents/coinbase-for-agents/coinbase-mcp) and [coinbase.com/agents](https://www.coinbase.com/agents)).
   - Never hardcode tokens in source or config files, and never impersonate another client's endpoint (`/mcp/claude`, `/mcp/chatgpt`).

## Safety checklist

Every starter script defaults to **read-only + preview** and enforces these safeguards from the [Coinbase MCP trading workflow](../skills/coinbase-mcp/references/trading.md):

- **Explicit operator approval**: Never execute trades, transfers, conversions, or paid research without an explicit confirmation gate.
- **Preview before execute**: Check `coinbase_agent_controls_get` (where exposed) and run `coinbase_orders_preview` first. A preview is not authorization or a guaranteed execution price, and a spend-limit or pause refusal must never be bypassed by splitting orders.
- **Unique `client_order_id` (UUID v4)**: Generate and retain one UUID v4 per logical order before calling `coinbase_orders_create`. After a timeout or uncertain outcome, inspect order state (`coinbase_orders_get`) on the same interface—never generate a fresh ID blindly.
- **Credential hygiene**: Store model keys and OAuth tokens in environment variables or an OS keyring, never in committed files. Revoke OAuth grants at [Coinbase connected apps](https://accounts.coinbase.com/security/connections) or API keys in the CDP portal.
