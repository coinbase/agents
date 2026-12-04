# TypeScript Starter Pack

Connect any model to Coinbase for Agents in ~3 lines using `coinbase-mcp.ts` over local stdio (`coinbase mcp`) or hosted Streamable HTTP (`https://agents.coinbase.com/mcp`).

## Files

- `coinbase-mcp.ts` — Thin MCP helper (`resolveCoinbaseMcpConfig`, `createCoinbaseMcpClient`, `getCoinbaseAgentTools`, `isWriteTool`, `confirmLiveOrder`).
- `openai-agents.ts` — [OpenAI Agents SDK](https://openai.github.io/openai-agents-js/) starter (balance/price read + preview + gated execution).
- `vercel-ai.ts` — [Vercel AI SDK](https://ai-sdk.dev/) starter with read-only tool filtering before explicit operator approval.

## Quick start

```sh
cd examples/typescript
npm install
export OPENAI_API_KEY="your-key"
```

Run either starter (defaults to local `coinbase mcp` stdio and asks before executing any live order):

```sh
npm run openai-agents
npm run vercel-ai
```

## Configuration & swapping models

- `OPENAI_MODEL` (default `gpt-4.1`): Change model ID; in `vercel-ai.ts`, swap `@ai-sdk/openai` for `@ai-sdk/anthropic`, `@ai-sdk/google`, or `createOpenAI({ baseURL })` for Llama/DeepSeek.
- `ORDER_PRODUCT_ID` (default `BTC-USD`), `ORDER_QUOTE_SIZE` (default `10`): Product and quote amount for the previewed spot market buy.
- `COINBASE_MCP_URL` & `COINBASE_MCP_ACCESS_TOKEN`: Optional Streamable HTTP override (e.g. `https://agents.coinbase.com/mcp` with an OAuth bearer token).

See [examples/README.md](../README.md) for prerequisite CLI/OAuth setup and the safety checklist.
