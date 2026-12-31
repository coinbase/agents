# Changelog

## 0.0.5 — Unreleased

- Remove the Printr plugin (`skills/wallet-mcp/plugins/printr.md`) and its entry in `skills/wallet-mcp/references/plugins.md`: Printr shut down on August 31, 2026 and its API hosts no longer resolve.
- Include the Coinbase MCP prediction markets guide in the ChatGPT package.
- Bump the ChatGPT, portable, Claude, and Codex distributions to 0.0.5.

## 0.0.4 — Unreleased

- Sync the `wallet-mcp` skill from the Wallet MCP source at `f3f54fa6b06d` (version 0.4.35 to 0.4.38).
- Sync the `wallet-mcp` skill from the Wallet MCP source at `7fcada9dcce6` (version 0.4.33 to 0.4.35).
- Remove the US-only publication restriction from the ChatGPT plugin manifest.
- Bump the ChatGPT, portable, Claude, and Codex distributions to 0.0.4.

## 0.0.3 — Unreleased

- Sync the `wallet-mcp` skill from the Wallet MCP source at `0c60e6b0c689` (version 0.4.32 to 0.4.33).
- Sync the `wallet-mcp` skill from the Wallet MCP source at `78ccea9667fc` (version 0.4.31 to 0.4.32).
- Sync the `wallet-mcp` skill from the Wallet MCP source at `3924e624dd35` (version 0.4.29 to 0.4.31).
- Sync the `wallet-mcp` skill from the Wallet MCP source at `1544e4790024` (version 0.4.27 to 0.4.29).
- Document how to refresh stale tool metadata in the Coinbase MCP skill.
- Sync the `wallet-mcp` skill from the Wallet MCP source at `5cff5b3da037` (version 0.4.24 to 0.4.27).
- Document international single-leg options discovery, quotes, valuation, and eligible orders in the Coinbase MCP skill. Omit the workflow from Claude and ChatGPT packages.
- Document prediction market research, eligible orders, and order history for Coinbase MCP connections that expose the relevant tools.

- Add the Aave v3 plugin (`skills/wallet-mcp/plugins/aave.md`, v0.1.0) for 100% onchain supply, borrow, repay, withdraw, and health checks across Base, Ethereum, Arbitrum, Optimism, and Polygon via `chain_rpc_request` and `send_calls`.
- Update the Morpho plugin (`skills/wallet-mcp/plugins/morpho.md`, v0.4.0) to match the current `https://mcp.morpho.org/` read/simulate tool schemas (`chain_ids`, `loan_tokens`, `collateral_tokens`, `morpho_get_vault_positions`, `morpho_get_market_positions`) and document direct ERC-4626 and Morpho Blue onchain calldata for `send_calls` now that `morpho_prepare_*` tools are no longer served over HTTP.
- Sync the `wallet-mcp` skill from the Wallet MCP source at `d069b9ec40ff` (version 0.4.23 to 0.4.24).
- Sync the `wallet-mcp` skill from the Wallet MCP source at `b012f7b9b184` (version 0.4.22 to 0.4.23).
- Sync the `wallet-mcp` skill from the Wallet MCP source at `771c71b68e7c` (version 0.4.15 to 0.4.22).
- Bump the ChatGPT plugin to 0.0.3 and keep the portable, Claude, and Codex distributions on the same version.
- Align both Claude packages' Coinbase MCP skills with the read-only `/mcp/claude` tool list. Other MCP endpoints and the separate CLI skill are unchanged.

## 0.0.2 — Unreleased

- Sync the `wallet-mcp` skill from the Wallet MCP source at `e7c9c0e2e8a8` (version 0.4.14 to 0.4.15).
- Sync the `wallet-mcp` skill from the Wallet MCP source at `0234ec6af992` (version 0.4.11 to 0.4.14).
- Sync the `wallet-mcp` skill from the Wallet MCP source at `20b8e034c3a5` (version 0.4.10 to 0.4.11).
- Add the install source to the `wallet-mcp` install reference (`skills/wallet-mcp/references/install.md`). Every server URL and command now carries the default `?src=github`, and the reference explains how to use the source a page named instead: replace it in the URL-encoded claude.ai connector link, and use the manual `mcp.json` for Cursor rather than editing the deep link's base64. Shell commands quote the URL, because zsh treats an unquoted `?` as a glob.
- List the Basenames plugin in `skills/wallet-mcp/references/plugins.md` and in the plugin spec's Existing Plugin Conformance table, and point the spec's contribution scope at `references/plugins.md`, where the plugin registry now lives.
- Sync the `wallet-mcp` skill from the Wallet MCP source at `7c236978ea8e`.
- Point the `coinbase` router skill (`skills/coinbase/SKILL.md`) to the `wallet-mcp` skill for self-custodial onchain wallets and Local Agent Wallet workflows.
- Update `skills/wallet-mcp/references/tone.md` to default to short, plain-language replies across all harnesses (including Claude Code and Cursor) unless the user asks for technical details, matching the `wallet-mcp` skill's output rules.
- Sync the `wallet-mcp` skill from the Wallet MCP source at `02a351788103` (version 0.4.9 to 0.4.10).
- Update the Basenames plugin to 0.2.0. Headless sessions register only labels of `a`–`z`, `0`–`9` and `-`, as the server's spend policy requires. Local Agent Wallet sessions can register and renew once the skill's Mode rule names them for the plugin, submitting through the skill's helper script with no approval screen. Both modes may pay the network fee themselves, so the plugin tells the agent to keep a little ETH above the price.
- Sync the `wallet-mcp` skill from the Wallet MCP source at `69bd992e6ae2` (version 0.4.8 to 0.4.9).
- Add the Basenames plugin to the `wallet-mcp` skill (`skills/wallet-mcp/plugins/basenames.md`). It checks availability and price with `chain_rpc_request` reads, then registers (optionally setting the primary name) or renews `name.base.eth` with `send_calls`: in approval sessions, and in headless sessions once the skill's Mode rule names the plugin. Add the `names`, `identity` and `domains` tags to the plugin spec's vocabulary. The plugin registry row and conformance entry are left to maintainers.
- Sync the `wallet-mcp` skill from the Wallet MCP source (version 0.3.4 to 0.4.8).
- Add the latest changes to the `wallet-mcp` skill from its most recent changes (version 0.1.0 to 0.3.4). Move the plugin table from `SKILL.md` to `skills/wallet-mcp/references/plugins.md`, which maintainers own.
- Restrict the ChatGPT plugin publication country allowlist (`extensions.com.openai.publication.countries`) to `["US"]` and validate it in the distribution builder.
- Add a Coinbase PNG listing icon, privacy policy, support, documentation, and terms of service URLs to the Claude manifest.
- Make `src/plugins/claude/` a directory-ready Claude plugin with `.claude-plugin/plugin.json` and synced copies of `coinbase` and `coinbase-mcp` (without moving canonical `skills/`), backed by `make sync-claude-plugin` and CI drift check `make check-claude-plugin`.
- Connect the Claude Code plugin to `/mcp/claude`. Portable, Codex, and ChatGPT keep their existing endpoints.
- Document international dated futures in the Coinbase MCP skill, including product discovery, portfolio selection, and preview and retry limits.
- Add a plain-language intro to the README (trading, payments, and long-term Coinbase app parity) and list the protections Coinbase enforces on its servers (spend limits, scoped access, revocation) in its safety section.
- Explain in the `coinbase-mcp` portfolios reference how to fund a perpetuals (`INTX`) portfolio with `coinbase_transfer`: find the `INTX` portfolio, convert USD to USDC when needed, transfer once, verify, and never split or retry a refused transfer. List `INTX` as a `portfolio_type` value.
- Add guidance for `coinbase_agent_controls_get` in `coinbase-mcp`: read the user's spend limits and pause status before previewing an order or paying for research, treat an `unknown` pause as possibly paused, and never work around a spend-limit or paused refusal. The guidance applies only where the server exposes the tool.
- Ship only the shared router and `coinbase-mcp` in the ChatGPT distribution. Omit `coinbase-mcp/references/x402.md`, because `/mcp/chatgpt` does not expose x402 tools, and give ChatGPT its own package README.
- Let a distribution omit selected skill files and drop source lines marked `<!-- omit: <distribution> -->`. Other distributions still copy skills unchanged, and links to unselected skills or omitted files fail the build.
- Remove x402 from the ChatGPT listing copy and keywords, and replace its starter prompt with three prompts for portfolio review, rebalancing, and scaling in with limit orders.
- Describe paid research in the `coinbase-mcp` skill description without naming x402.
- Bump every distribution to 0.0.2.

## 0.0.1 — Unreleased

- Add the `wallet-mcp` skill (moved from `base/skills`, with `Base MCP` renamed to `Wallet MCP` and the install command pointed at `coinbase/agents`) as source only at `skills/wallet-mcp/`. It is not added to the shared router, `COINBASE_SKILL_PRODUCTS`, or any generated distribution, and no MCP configuration changes.

- Keep `skills/coinbase/` as a product-neutral router and consolidate each product into one skill at `skills/coinbase-cli/` or `skills/coinbase-mcp/`. Move capability workflows and product-specific execution guidance into each skill's linked `references/` directory. Make the README product-focused. Copy the three skills and their references unchanged into matching package paths; reject links to unselected skills and preserve plugin names and invocation commands. Replace older combined-product, unqualified capability, and product-prefixed capability skill installs rather than keeping stale copies.

- Route the ChatGPT distribution to `/mcp/chatgpt`; keep portable, Claude, and Codex on `/mcp` and validate each distribution's endpoint.
- Add a separate ChatGPT directory distribution with submission listing URLs, a shorter subtitle, and 64×64 SVG dimensions; preserve the existing portable, Claude, and Codex packages.
- Direct Cursor users to install the portable Agent Plugin instead of adding MCP to `~/.cursor/mcp.json`.
- Treat this repository as canonical source instead of an installable plugin root.
- Generate portable, Claude, and Codex distributions from one skill library.
- Isolate OpenAI assets under the portable `com.openai` extension directory.
- Publish versioned archives, checksums, unpacked packages, and release metadata through GitHub Pages.
