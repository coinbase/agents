# Coinbase MCP: international single-leg options

Follow [Coinbase MCP setup and safety](../SKILL.md). Use this workflow only on a supported connection that exposes `GLOBAL_OPTIONS`. Trading requires an eligible non-US account enrolled in Global Derivatives and consent for the intended portfolio. Seeing contracts or tools does not prove eligibility. The Claude and official ChatGPT plugin endpoints do not support this workflow.

## MCP execution

### Browse a chain

1. Ask which underlying the user wants if it is missing. Call `coinbase_products_list` with `product_type=GLOBAL_OPTIONS` and `symbol`. Filter with `expiry_start` and `expiry_end` (inclusive RFC 3339 timestamps), `option_type` (`CALL` or `PUT`), and `strike_min` and `strike_max` (inclusive positive decimal strings) as requested. Follow the returned `cursor` even when filtering by `symbol`.
2. For quotes, call `coinbase_products_best_bid_ask` with `product_type=GLOBAL_OPTIONS` and an array of 1–20 selected `product_ids` from discovery. Pass the IDs unchanged. For contract terms and available Greeks, implied volatility, and underlying price, use `coinbase_products_get` with the exact `product_id`, `product_type=GLOBAL_OPTIONS`, and `include_valuation=true`.
3. Report expiry, strike, call or put, and quote units. Distinguish bid and ask from valuation, and treat missing data as unknown. Report implied volatility as a percentage. Chain research does not authorize a trade; do not recommend one.

If the server explicitly reports missing market-data permission, relay that. Otherwise, if options access is denied, say international options are not available on this connection. Do not infer why, substitute another product, or switch connections to bypass the denial.

### Trade an option

Follow [Trading](trading.md) before planning a write. Select an authorized Global Derivatives (`INTX`) portfolio using `coinbase_portfolios_list`. Use `coinbase_portfolios_get` to check collateral and `option_positions` where returned; do not assume an omitted position is zero. Check the selected contract's increments and limits.

- For `coinbase_orders_create`, use `product_type=GLOBAL_OPTIONS`, the discovered `product_id`, the intended `portfolio_id`, and a decimal `base_size` in contracts, not `quote_size`. Use market or limit only; `post_only` requires a GTC limit order. Stop-limit, isolated margin, attached exits, and multi-leg orders are unsupported. Do not open short calls. To close a long call, use `reduce_only=true` on an approved sell or follow the explicit close-position workflow in [Trading](trading.md).
- Order previews are not supported. Explain the missing preview and stop if one is required. Otherwise get explicit approval for the portfolio, exact contract, side, size, price or order type, time in force, and risk before submitting once.
- Do not send `client_order_id`. Check order state and fills with the same connection and explicit `product_type=GLOBAL_OPTIONS`. After an uncertain submission, reconcile using authorized reads; never automatically retry.
