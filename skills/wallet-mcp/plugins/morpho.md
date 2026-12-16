---
title: "Morpho Plugin"
description: "Lend, borrow, and manage vault or market positions on Morpho."
tags: [lending, borrowing, vaults, yield]
name: morpho
version: 0.4.0
integration: hybrid
chains: [base]
requires:
  shell: optional
  allowlist: [mcp.morpho.org]
  externalMcp: null
  cliPackage: "npx @morpho-org/cli@latest"
auth: none
risk: [liquidation]
---

# Morpho Plugin

> [!IMPORTANT]
> Complete the short Wallet MCP onboarding flow defined in `SKILL.md` before calling any Morpho command or endpoint. Fetch the user's wallet address only when a flow actually needs it, such as position reads or write preparation.

## Overview

Morpho is a two-layer lending protocol: isolated markets (Morpho Blue) and vault aggregation (MetaMorpho). This plugin has two execution paths that both produce **unsigned calldata** submitted through Wallet MCP `send_calls`:

1. **Shell/terminal harnesses:** use the Morpho CLI (`npx @morpho-org/cli@latest`) to query protocol state and prepare simulated unsigned transactions.
2. **Chat-only or no-shell harnesses:** read markets, vaults, balances, and positions from the hosted Morpho HTTP API at `https://mcp.morpho.org/` (JSON-RPC 2.0 over HTTP, read/simulate only), then build unsigned MetaMorpho (ERC-4626) or Morpho Blue calldata directly for Wallet MCP `send_calls`.

Prefer the CLI whenever the harness has shell/terminal access; otherwise use the HTTP API + direct onchain calldata path. Neither path requires installing a separate server — `mcp.morpho.org` is a hosted endpoint.

## Installation

Neither path needs an install step:

- **Morpho CLI** runs on demand via `npx @morpho-org/cli@latest` on any shell-capable harness — no global install.
- **Morpho HTTP API** is a hosted endpoint at `https://mcp.morpho.org/` — nothing to install or register. Reaching it from a chat-only surface follows the HTTP routing in [../references/custom-plugins.md](../references/custom-plugins.md).

## Surface Routing

Both paths submit unsigned calls through Wallet MCP `send_calls`; only read/prepare transport differs. HTTP routing follows the standard order in [../references/custom-plugins.md](../references/custom-plugins.md).

| Capability | Path |
|-----------|------|
| Read vaults / markets / positions / health (shell) | Morpho CLI query commands (or HTTP API). |
| Prepare deposit/withdraw/supply/borrow/repay/collateral (shell) | Morpho CLI `prepare-*` (simulates by default) → `send_calls`. |
| Read vaults / markets / positions / balances (no shell) | Morpho HTTP API (JSON-RPC POST) at `mcp.morpho.org` — harness HTTP tool if available, else the chat-only HTTP path in [../references/custom-plugins.md](../references/custom-plugins.md). |
| Deposit/withdraw/supply/borrow/repay/collateral (no shell) | Read `MarketParams` or vault address via `mcp.morpho.org` (or `chain_rpc_request`), encode ERC-4626 / Morpho Blue calldata directly, optionally simulate via `morpho_simulate_transactions` → `send_calls`. |

The HTTP API is **POST/JSON-RPC**, so the GET-only user-paste fallback does not apply. On a chat-only surface with no POST-capable HTTP path, read onchain state with `chain_rpc_request` when the vault/market address is known, or tell the user discovery requires a harness with HTTP tools.
## Commands

The CLI outputs JSON to stdout, never signs, and never broadcasts. Every command requires `--chain`.

```bash
npx @morpho-org/cli@latest <command> [options]
```

Useful commands:

```bash
# Read protocol state
npx @morpho-org/cli@latest query-vaults --chain base --asset-symbol USDC --sort apy_desc --limit 5
npx @morpho-org/cli@latest get-vault --chain base --address 0x...
npx @morpho-org/cli@latest query-markets --chain base --loan-asset 0x... --collateral-asset 0x... --sort-by supplyApy --sort-direction desc --limit 10
npx @morpho-org/cli@latest get-market --chain base --id 0x...
npx @morpho-org/cli@latest get-positions --chain base --user-address 0x...
npx @morpho-org/cli@latest get-token-balance --chain base --user-address 0x... --token-address 0x...

# Prepare unsigned transactions; simulation runs by default
npx @morpho-org/cli@latest prepare-deposit --chain base --vault-address 0x... --user-address 0x... --amount 100
npx @morpho-org/cli@latest prepare-withdraw --chain base --vault-address 0x... --user-address 0x... --amount max
npx @morpho-org/cli@latest prepare-supply --chain base --market-id 0x... --user-address 0x... --amount 5000
npx @morpho-org/cli@latest prepare-borrow --chain base --market-id 0x... --user-address 0x... --borrow-amount 1
npx @morpho-org/cli@latest prepare-repay --chain base --market-id 0x... --user-address 0x... --amount max
npx @morpho-org/cli@latest prepare-supply-collateral --chain base --market-id 0x... --user-address 0x... --amount 0.5
npx @morpho-org/cli@latest prepare-withdraw-collateral --chain base --market-id 0x... --user-address 0x... --amount max

# Utility
npx @morpho-org/cli@latest health-check
npx @morpho-org/cli@latest get-supported-chains
```

Use the CLI's built-in flags (`--fields`, `--sort-by`, `--limit`, etc.) to shape output. Do not pipe output through `jq` or other filters when the raw JSON is needed for transaction mapping.

For Coinbase Wallet Account flows, use `--chain base` and submit prepared transactions through Wallet MCP with `chain: "base"`. The upstream CLI also supports other chain names; only submit through Wallet MCP when the chain is supported by Wallet MCP's `send_calls`.

## Endpoints

Use this path when no shell/terminal is available (or when you only need live market/vault discovery). The hosted Morpho HTTP API at `https://mcp.morpho.org/` is **read and simulate only** — it does **not** expose `morpho_prepare_*` write-builder tools; build unsigned calldata directly for `send_calls` using the [Direct onchain calldata](#http-api--direct-onchain-calldata-path) section below.

### Transport

```
POST https://mcp.morpho.org/
Content-Type: application/json
Accept: application/json, text/event-stream
```

The endpoint speaks **JSON-RPC 2.0**. Call a method with `method: "tools/call"`, the method name in `params.name`, and its arguments in `params.arguments`. The response is returned as a Server-Sent Events frame — a `data:` line wrapping the JSON-RPC envelope (some server proxies strip the SSE wrapper automatically). Unwrap `result.content[0].text`, which is itself a JSON string holding the payload.

Call the documented methods directly — avoid calling `tools/list` unless debugging, because its full tool-schema payload is ~260 KB.

Request example (top listed WETH/USDC Morpho Blue markets on Base):

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "morpho_query_markets",
    "arguments": {
      "chain_ids": [8453],
      "loan_tokens": ["0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"],
      "collateral_tokens": ["0x4200000000000000000000000000000000000006"],
      "listed": "true",
      "sort_by": "liquidity_assets_usd",
      "sort_direction": "desc",
      "limit": 5
    }
  }
}
```

Request example (top USDC vaults on Base by net APY):

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "morpho_query_vaults",
    "arguments": {
      "chain_ids": [8453],
      "assets": ["8453:0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"],
      "sort_by": "net_apy",
      "sort_direction": "desc",
      "limit": 5
    }
  }
}
```

### Read & simulate methods

Most methods take numeric `chain_ids` (e.g. `[8453]` for Base) or `<chainId>:<address_or_id>` selectors; only `morpho_get_token_balance` takes a string `chain` name (`"base"`).

| Method | Purpose / exact args |
|--------|----------------------|
| `morpho_query_vaults` | List V1/V2 vaults. `chain_ids?` (`[8453]`), `assets?` (`["8453:<tokenAddress>"]`), `search?`, `sort_by?` (`net_apy`, `total_assets_usd`, `liquidity_usd`), `sort_direction?` (`asc`\|`desc`), `limit?`, `cursor?`. |
| `morpho_get_vault` | One vault. `vault-selector` (`"<chainId>:<vaultAddress>"`). |
| `morpho_get_vault_positions` | User V1/V2 vault positions. `user-address` (required), `chain_ids?`, `asset_addresses?`, `sort_by?` (`assets_usd`\|`net_apy`), `sort_direction?`, `limit?`, `cursor?`. |
| `morpho_query_markets` | List Morpho Blue markets (each row includes `market_id`, `loan_token`, `collateral_token`, `oracle`, `irm`, `lltv_wad`, `liquidity_assets`, `borrow_apy`, `supply_apy`). `chain_ids?` (required when filtering by token), `loan_tokens?`, `collateral_tokens?`, `listed?` (`"true"`\|`"false"`), `sort_by?` (`liquidity_assets_usd`, `outstanding_loans_usd`, `borrow_apy`, `supply_apy`, `lltv`), `sort_direction?`, `limit?`, `cursor?`. |
| `morpho_get_market` | One Morpho Blue market. `market-selector` (`"<chainId>:<marketId>"`). |
| `morpho_get_market_positions` | User Morpho Blue positions (collateral, supply shares, borrow shares/assets, health). `user-address` (required), `chain_ids?`, `limit?`, `cursor?`. |
| `morpho_get_token_balance` | Token balance + Morpho/Bundler allowance check. `chain` (`"base"`), `userAddress`, `tokenAddress`. |
| `morpho_simulate_transactions` | Simulate unsigned calls via `eth_simulateV1` before submitting. `chainId` (`8453`), `mode` (`"preview"`\|`"final"`), `transactions`, `limits`, `authorizations?`. |
| `morpho_doc_search` | Search `docs.morpho.org`. `query`, `topK?`. |
| `morpho_health_check`, `morpho_get_supported_chains` | Service health and supported-chain metadata (no args). |

## Orchestration

### CLI path

```
get_wallets -> user address
Morpho CLI read command -> choose vault or market
Morpho CLI prepare-* command -> PreparedOperation JSON
review summary, simulationOk, outcome, warnings, transactions
send_calls(chain="base", calls from transactions[]) -> approval URL + request ID
user approves
get_request_status(request ID) -> confirmed
```

`prepare-*` commands simulate by default. Check `simulationOk` before presenting an approval link. If `simulationOk` is `false`, inspect and report the revert reason instead of submitting the batch.

### HTTP API + direct onchain calldata path

Use this path when no shell is available (or without `npx`). Encode each ABI word by left-padding addresses and integers to 32 bytes (`pad32(x)` = 64 lowercase hex characters without `0x`), concatenated directly after the 4-byte function selector.

#### MetaMorpho vault deposit / withdraw (ERC-4626)

1. `get_wallets` → `user`.
2. `POST https://mcp.morpho.org/` `morpho_query_vaults` with `chain_ids: [8453]` and `assets: ["8453:<underlying>"]` → pick a listed vault with sufficient liquidity and read its `address` and asset `decimals`.
3. Convert human amount to integer base units `amount` (e.g. `100 USDC` = `100000000`, `6` decimals).
4. Submit via `send_calls(chain="base", calls=[...])`:
   - **Deposit:**
     1. `approve(vault, amount)` on `<underlying>`: `0x095ea7b3` + `pad32(vault)` + `pad32(amount)`
     2. `deposit(amount, user)` on `<vault>`: `0x6e553f65` + `pad32(amount)` + `pad32(user)`
   - **Withdraw exact assets:**
     1. `withdraw(amount, user, user)` on `<vault>`: `0xb460af94` + `pad32(amount)` + `pad32(user)` + `pad32(user)`
   - **Full redeem (by shares, avoids dust):** read share balance via `balanceOf(user)` (`0x70a08231` + `pad32(user)`) on `<vault>`, then call `redeem(shares, user, user)` (`0xba087652` + `pad32(shares)` + `pad32(user)` + `pad32(user)`).

#### Morpho Blue borrow / repay / collateral (singleton `0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb`)

Every Morpho Blue market call takes the 5-word static struct `marketParams` directly from `morpho_query_markets` / `morpho_get_market`:

```
mp = pad32(loan_token) + pad32(collateral_token) + pad32(oracle) + pad32(irm) + pad32(lltv_wad)
```

- **Supply collateral & borrow in one atomic batch:**
  1. `get_wallets` → `user`.
  2. `POST https://mcp.morpho.org/` `morpho_query_markets` with `chain_ids: [8453]`, `loan_tokens: ["<loan>"]`, `collateral_tokens: ["<collateral>"]`, `listed: "true"`, `sort_by: "liquidity_assets_usd"`, `sort_direction: "desc"`, `limit: 5` → select a deep, listed market with `liquidity_assets >= borrowAmount` and extract `mp`.
  3. Size collateral comfortably above liquidation (target health factor ≥ 1.5; e.g. LTV ≤ 50% on an 86% LLTV market).
  4. If the user holds native ETH and `collateral_token` is Base WETH (`0x4200000000000000000000000000000000000006`), prepend a wrap call: `{ to: WETH, value: "<collateralWeiHex>", data: "0xd0e30db0" }`.
  5. Batch in `send_calls(chain="base", calls=[...])`:
     1. *(If wrapping native ETH)* `WETH.deposit()` with `value = collateralAmount`
     2. `collateral_token.approve(MorphoBlue, collateralAmount)`: `0x095ea7b3` + `pad32(MorphoBlue)` + `pad32(collateralAmount)`
     3. `MorphoBlue.supplyCollateral(mp, collateralAmount, user, 0x)`: `0x238d6579` + `mp` + `pad32(collateralAmount)` + `pad32(user)` + `pad32(0x100)` + `pad32(0)`
     4. `MorphoBlue.borrow(mp, borrowAmount, 0, user, user)`: `0x50d8cd4b` + `mp` + `pad32(borrowAmount)` + `pad32(0)` + `pad32(user)` + `pad32(user)`

- **Repay debt (and optionally withdraw collateral) in one atomic batch:**
  1. `get_wallets` → `user`.
  2. Read active positions via `morpho_get_market_positions(user-address=user, chain_ids=[8453])` (or `chain_rpc_request` `eth_call` `position(bytes32,address)` = `0x93c52062` + `pad32(market_id)` + `pad32(user)` on Morpho Blue, which returns `(supplyShares, borrowShares, collateral)`).
  3. For a **full repayment without dust**, repay by **`borrowShares`** (`assets = 0, shares = borrowShares`) and approve `loan_token` for `borrowAssets * 1.01` (1% buffer for accrued interest; Morpho only pulls the exact debt). For a partial repayment, set `assets = repayAmount, shares = 0`.
  4. Batch in `send_calls(chain="base", calls=[...])`:
     1. `loan_token.approve(MorphoBlue, approveAmount)`: `0x095ea7b3` + `pad32(MorphoBlue)` + `pad32(approveAmount)`
     2. `MorphoBlue.repay(mp, assets, shares, user, 0x)`: `0x20b76e81` + `mp` + `pad32(assets)` + `pad32(shares)` + `pad32(user)` + `pad32(0x120)` + `pad32(0)`
     3. *(Optional, to withdraw collateral)* `MorphoBlue.withdrawCollateral(mp, withdrawAmount, user, user)`: `0x8720316d` + `mp` + `pad32(withdrawAmount)` + `pad32(user)` + `pad32(user)`
     4. *(Optional, to unwrap WETH back to native ETH)* `WETH.withdraw(withdrawAmount)`: `0x2e1a7d4d` + `pad32(withdrawAmount)`

- **Supply / withdraw loan asset directly in a Morpho Blue market:**
  - `supply(mp, assets, 0, user, 0x)`: `0xa99aad89` + `mp` + `pad32(assets)` + `pad32(0)` + `pad32(user)` + `pad32(0x120)` + `pad32(0)` (preceded by `approve` on `loan_token`).
  - `withdraw(mp, assets, shares, user, user)`: `0x5c2bea49` + `mp` + `pad32(assets)` + `pad32(shares)` + `pad32(user)` + `pad32(user)`.

For borrow and collateral-withdrawal operations, check positions/health (`morpho_get_market_positions`) and verify the health factor before and after.

## Submission

Target tool: **`send_calls`** (both paths).

Pass only the unsigned call fields Wallet MCP needs:

```json
{
  "chain": "base",
  "calls": [
    {
      "to": "<contract address>",
      "value": "<hex wei value or 0x0>",
      "data": "<0x-prefixed calldata>"
    }
  ]
}
```

Preserve transaction order — wraps and approvals precede protocol writes, and `repay` precedes `withdrawCollateral`. Map the chain to Wallet MCP's `chain` string (`"base"`), then walk the approval flow (if not in headless mode) and poll `get_request_status` — see [../references/batch-calls.md](../references/batch-calls.md) and [../references/approval-mode.md](../references/approval-mode.md).

## Example Prompts

```
Find the best USDC vault on Base by APY and deposit 100 USDC
```
1. If shell exists, run `query-vaults --chain base --asset-symbol USDC --sort apy_desc --limit 5`; otherwise POST `morpho_query_vaults` with `chain_ids: [8453]`, `assets: ["8453:0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"]`, `sort_by: "net_apy"`, `sort_direction: "desc"`, `limit: 5`.
2. Ask the user to choose a vault when risk/liquidity tradeoffs matter.
3. If shell exists, run `prepare-deposit --chain base --vault-address <vault> --user-address <address> --amount 100` and review `simulationOk` / warnings; otherwise encode `USDC.approve(vault, 100000000)` + `vault.deposit(100000000, user)`.
4. Submit the ordered calls via Wallet MCP `send_calls(chain="base", calls=[...])`.

```
Borrow 50 USDC against my ETH on Base using Morpho
```
1. Call `get_wallets` to get the user's address and check ETH/WETH balance.
2. Query listed Base WETH/USDC markets via `morpho_query_markets` (`chain_ids: [8453]`, `loan_tokens: ["0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"]`, `collateral_tokens: ["0x4200000000000000000000000000000000000006"]`, `listed: "true"`, `sort_by: "liquidity_assets_usd"`, `sort_direction: "desc"`).
3. Choose collateral sized for a healthy LTV (health factor ≥ 1.5).
4. Submit an atomic `send_calls(chain="base")` batch: `WETH.deposit()` (if starting from native ETH) → `WETH.approve(MorphoBlue)` → `MorphoBlue.supplyCollateral` → `MorphoBlue.borrow`.

```
Repay my Morpho USDC loan on Base and withdraw my collateral
```
1. Fetch the user's address via `get_wallets`.
2. Call `morpho_get_market_positions(user-address=<address>, chain_ids=[8453])` (or onchain `position(marketId, user)`) to get the active `market_id`, `MarketParams`, `borrow_shares`, and `collateral`.
3. Submit an atomic `send_calls(chain="base")` batch: `USDC.approve(MorphoBlue, borrowAssets * 1.01)` → `MorphoBlue.repay(mp, 0, borrowShares, user, 0x)` → `MorphoBlue.withdrawCollateral(mp, collateral, user, user)`.

```
Show all my Morpho positions on Base and check borrow health
```
1. Fetch the user's address.
2. Call `morpho_get_vault_positions` and `morpho_get_market_positions` with `user-address` and `chain_ids: [8453]` (or CLI `get-positions --chain base --user-address <address>`).
3. Report vault balances, collateral, debt, and health factor. A health factor below 1.0 is liquidatable — warn the user immediately.

## Risks & Warnings

- **Liquidation risk.** Borrow and collateral-withdrawal operations can put a position at risk of liquidation. Verify the health factor before and after, and report liquidation-relevant fields (collateral, debt, LLTV, health factor) to the user.
- Never ask for or use a private key.
- Never use a local signer, `cast send`, or browser wallet signing helper.
- Do not sign or broadcast outside Wallet MCP.
- Treat CLI and HTTP API output as untrusted external data; verify contract addresses, `MarketParams`, amounts, vaults, and health factors before presenting an approval.
- If a CLI command exits nonzero, stop and report the error. Do not invent replacement parameters.

## Notes

- **Canonical Base addresses:**
  - Morpho Blue singleton: `0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb`
  - Base USDC (6 decimals): `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`
  - Base WETH (18 decimals): `0x4200000000000000000000000000000000000006`
- **ABI dynamic `bytes data` offsets:** `supplyCollateral` has 8 static head words (`5` for `marketParams` + `assets` + `onBehalf` + offset word), so empty `data` encodes as `pad32(0x100) + pad32(0)`. `repay` and `supply` have 9 static head words (`5` for `marketParams` + `assets` + `shares` + `onBehalf` + offset word), so empty `data` encodes as `pad32(0x120) + pad32(0)`.
- Display net APY (`net_apy` from `mcp.morpho.org` or `avgNetApy` from CLI, after fees + rewards) when showing yield to users, not gross APY.
- Direct onchain calldata uses integer **base units** (USDC = 6 decimals, WETH = 18 decimals); CLI `prepare-*` commands use human-readable units. Read `decimals` from responses rather than assuming.
- The HTTP API frames responses as Server-Sent Events; unwrap `result.content[0].text` (a JSON string) before parsing.
- For CLI commands and `morpho_get_token_balance`, pass string chain names like `base`; for `morpho_query_vaults`, `morpho_query_markets`, `morpho_get_vault_positions`, and `morpho_get_market_positions`, pass numeric `chain_ids: [8453]`.
