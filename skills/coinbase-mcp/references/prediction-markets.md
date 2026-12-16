# Coinbase MCP: prediction markets

Follow [Coinbase MCP setup and safety](../SKILL.md). Use this workflow only if your Coinbase for Agents connection exposes the market tools below. Access on one connection does not imply access on another, CLI support, or trading eligibility. Wallet MCP prediction markets are a separate product.

## MCP execution

1. Use `coinbase_markets_events_list` with `issuer=kalshi` to find Kalshi events. Use the user's search terms in `search` or a known `series` code. Follow `nextPageToken` with `pageToken` and stop on repeated tokens.
2. Pass the returned event identifier as `event` to `coinbase_markets_event_get`. Read the event's terms. Call `coinbase_markets_products_list` with the returned event key in `event` and `issuer=kalshi`. Follow `nextPageToken` with `pageToken` without repeating a token. Select the exact outcome contract and use its returned `symbol` unchanged with `coinbase_markets_product_get` and, if exposed, `coinbase_markets_product_ticker_get`.
3. Report the exact outcome, settlement terms and price timestamp where available. Distinguish a last trade from a bid or ask; do not treat stale or missing prices as current, or quote a price as a guaranteed probability or fill. Do not recommend or place trades as part of research.

If a tool or permission is missing, report the limitation. Do not substitute a different issuer, use legacy crypto tools, or switch products to get around a denial.

## Preview and place an eligible order

Follow [Trading](trading.md) for spend controls and authorization, but use the prediction-market tools and fields below instead of the legacy order-write tools. Check that the account and contract are eligible, the intended account is authorized, and the connection exposes both `coinbase_trading_order_preview` and `coinbase_trading_order_create`. Stop if a required tool or permission is missing.

1. Resolve the exact `symbol`, `outcome` (`yes` or `no`), and `side` (`buy` or `sell`). For a Kalshi market buy, use `orderType=market` and `orderQuoteQty` as a decimal string in the quote currency. For a market sell, check the available position for the same outcome and use `orderQty` as a decimal string in contracts. Pass exactly one quantity field. Do not infer support for other order types or change the requested execution terms to get around a rejection.
2. Preview the exact order with `coinbase_trading_order_preview`. Stop on an error or invalid preview; show estimated cost or proceeds, fees, and execution risk before getting approval for the exact order. A preview does not place an order or guarantee a fill.
3. Generate and retain a unique `clientOrderId` for the approved intent. Submit once with `coinbase_trading_order_create` and the approved parameters. If the result is uncertain or reports a duplicate ID, inspect order history and fills on the same connection. Do not resubmit or mint a new ID to resolve an unknown outcome.

## Verify orders and fills

An accepted order is not a fill. Use `coinbase_orders_get` with the historical `order_id`: if the create response supplies an `ord_`-prefixed ID, remove that prefix for this legacy lookup. Use `coinbase_orders_list` for history and `coinbase_orders_fills` with `order_ids` for executions. Omit `product_type`; these reads have no prediction-market filter. Check `size_in_quote` before interpreting fill sizes as contracts. Report confirmed state and fills, or say what remains unknown.
