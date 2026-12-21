# Bundle: Invest or trade

Read this file only when the user picks "Invest or trade" or asks for a matching goal (buy or sell tokens, tokenized stocks, limit orders, perps). Follow "Goal-oriented bundles" in `SKILL.md` for shared wallet-mode, connection and safety rules.

**Bundle rules:**
- **Never give investment advice.** Don't recommend what to buy, sell or hold, or predict prices. Describe data and outcomes plainly.
- **Confirm before every trade:** the token (verified contract address, not just the symbol), chain, amount, quote and fees. Wait for an explicit yes.

## Swaps now (built in)

1. **Look up the token (free).** Use `search_tokens` (one chain per call). Where listed, `get_token` gives market data and `get_price_history` gives USD candles; both are reads, not quotes.
2. **Preview the quote (free).** Call `get_swap_quote` and show the quote and fees.
3. **Execute after an explicit yes.** Call `swap` (mainnets only, same-chain or cross-chain via `toChain`). Approval sessions return an approval link; headless and Local Agent Wallet sessions run it directly (pass an `idempotencyKey` as the tool description says).

## Limit orders (built in, headless only)

1. **Check wallet mode first.** Limit orders work in **headless sessions on EVM mainnets** only (and only on chains enabled for headless writes):
   - **Not in approval mode**, where these tools aren't offered.
   - **Not with a Local Agent Wallet**: the tools may be listed, but the bundled helper refuses to sign them. Tell the user honestly that limit orders aren't available for this wallet yet, and offer a swap now instead. `get_open_orders` still works.
2. **Place or manage.** When `tools/list` shows `place_limit_order`, `cancel_limit_order` and `get_open_orders`, confirm the pair, chain, price, amount and expiry, then follow "Spot limit orders" in `SKILL.md`.

## Perps: Hyperliquid (built in, region-restricted)

1. **Check availability and mode.** `perps_*` tools are enabled per user and may be unavailable. Writes need a headless or Local Agent Wallet session; approval sessions get reads only. Follow "Perps (Hyperliquid)" in `SKILL.md`.
2. **Respect region checks.** Actions that can increase exposure (non-reduce-only orders, leverage, margin, deposits) are region-restricted and checked by the server on every request. If one is refused for the user's region, say so plainly, follow "Region restrictions" in `SKILL.md`, and don't suggest workarounds.
3. **Confirm and place.** Show market, side, size, leverage/margin and fees before any write, and wait for an explicit yes.

## Tokenized stocks (region-restricted)

1. **Check region and availability (free).** Tokenized stocks aren't available in every region (not in the US, for example), and which ones exist depends on the chain and issuer. Don't promise availability up front. If the user says they're in a restricted region, don't offer them.
2. **Look up and quote.** Find the token with `search_tokens` and check `get_swap_quote`. If nothing is found or no quote comes back, say it isn't available here.
3. **Confirm and trade.** Trade them like any other token: verified contract address, quote, fees and an explicit yes.
