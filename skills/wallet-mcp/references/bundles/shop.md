# Bundle: Shop

Read this file only when the user picks "Shop" or asks for a matching goal (gift card, eSIM or mobile top-up, prepaid card, book a table, shop online). Follow "Goal-oriented bundles" in `SKILL.md` for shared wallet-mode, connection, probing and safety rules.

**Bundle rule:** **Purchases can't be undone**, and many need personal data (email, phone, billing or delivery details). Before paying, show the exact provider, item, amount, fees, any region or account requirements and what personal data will be shared. Wait for an explicit yes.

## Shop online

1. **Clarify the purchase (free).** Confirm what the user wants to buy, the store or merchant, their region and their budget.
2. **Pick the payment path and pay.** Present both paths in the plan, then run only the one that matches the store:
   - **Option A — Pay directly with x402 (USDC on Base):** best when the store or service accepts x402 directly (no prepaid card fees). Search `search_x402_services` for a direct x402 listing, probe the live price, confirm the item and total, and pay directly in USDC on Base.
   - **Option B — Load a Laso prepaid card, then pay at the store (non-x402 stores, US-only):** use when the online store doesn't accept x402/USDC directly. Search `search_x402_services` (`query: "laso prepaid card"`). Known endpoints: `https://laso.finance/get-card` (about $5.00) to issue a card, and `https://laso.finance/fund-card-balance` (about $5.00) to load funds. Tell the user up front that Laso prepaid cards work **in the United States only**, and probe exact fees and minimums before quoting. After an explicit yes, issue or load the prepaid card, then place the store transaction using the card (confirm whether the user will check out themselves or how checkout will run — don't promise unattended checkout on arbitrary third-party stores).

## Buy a gift card, eSIM or mobile top-up

1. **Confirm details (free).** Ask for the brand or carrier, region, amount and delivery email (if needed).
2. **Pick the provider.**
   - **Bitrefill** (native plugin): follow "Plugins" in `SKILL.md` to read `references/plugins.md` and `plugins/bitrefill.md`, give the plugin's notice and follow its instructions. Its x402 endpoints are also in the Bazaar (`https://api.bitrefill.com/x402/gift-cards/search`, `invoice/create`, `invoice/pay`; check `search_x402_services` for what's listed now). Don't assume `search_apps`/`app_request` reaches Bitrefill; check what the session lists.
   - **Laso gift cards** (US-only alternative): `https://laso.finance/order-gift-card` (about $5.24).
3. **Confirm and pay.** Probe live cost and fees, confirm item, amount, fees and delivery data, then pay after an explicit yes.

## Book a table: AgentRes (Resy)

1. **Confirm details and Resy sign-in (free).** Ask for the city, restaurant (or cuisine), party size, date and time. Confirm up front that the user has their **own signed-in Resy account** (booking needs a Resy auth token and the slot's config token; without one, stop and don't pay).
2. **Search and discover.** Search `search_x402_services` (`query: "agentres resy"`). Known endpoints, about $0.01 each:
   - `https://agentres.dev/api/discover/restaurants` (curated list, mostly New York and San Francisco).
   - `https://agentres.dev/api/wait-times` (wait times).
3. **Confirm and book.** Confirm the exact restaurant, party size, date, time and Resy sign-in, probe the price, and call `https://agentres.dev/api/book` (about $0.01) only after an explicit yes.
