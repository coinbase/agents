# Coinbase MCP: prediction markets

Follow [Coinbase MCP setup and safety](../SKILL.md). Use this workflow only if your Coinbase for Agents connection exposes the market tools below. Access on one connection does not imply access on another, CLI support, or trading eligibility. This guide covers read-only research, not orders. Wallet MCP prediction markets are a separate product.

## MCP execution

1. Use `coinbase_markets_events_list` with `issuer=kalshi` to find Kalshi events. Use the user's search terms in `search` or a known `series` code. Follow `nextPageToken` with `pageToken` and stop on repeated tokens.
2. Pass the returned event identifier as `event` to `coinbase_markets_event_get`. Read the event's terms. Call `coinbase_markets_products_list` with the returned event key in `event` and `issuer=kalshi`. Follow `nextPageToken` with `pageToken` without repeating a token. Select the exact outcome contract and use its returned `symbol` unchanged with `coinbase_markets_product_get` and, if exposed, `coinbase_markets_product_ticker_get`.
3. Report the exact outcome, settlement terms and price timestamp where available. Distinguish a last trade from a bid or ask; do not treat stale or missing prices as current, or quote a price as a guaranteed probability or fill. Do not recommend or place trades as part of research.

If a tool or permission is missing, report the limitation. Do not substitute a different issuer, use legacy crypto tools, or switch products to get around a denial.
