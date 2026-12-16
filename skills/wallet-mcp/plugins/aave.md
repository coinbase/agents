---
title: "Aave v3 Plugin"
description: "Supply collateral, borrow, repay, withdraw, and check health on Aave v3 via onchain chain_rpc_request reads and send_calls on Base, Ethereum, Arbitrum, Optimism, and Polygon."
tags: [lending, borrowing, yield]
name: aave
version: 0.1.0
integration: semantic-base-tool
chains: [base, ethereum, arbitrum, optimism, polygon]
requires:
  shell: none
  allowlist: []
  externalMcp: null
  cliPackage: null
auth: none
risk: [liquidation, irreversible]
---

# Aave v3 Plugin

> [!IMPORTANT]
> Complete the short Wallet MCP onboarding flow defined in `SKILL.md` before calling any Aave v3 contract. Fetch the user's wallet address lazily via `get_wallets` when a flow needs it. This plugin is **100% onchain**: it makes no HTTP calls and needs no allowlist.

## Overview

Aave v3 is a decentralized liquidity protocol supporting overcollateralized lending and variable-rate borrowing across Base, Ethereum, Arbitrum, Optimism, and Polygon. This plugin reads account health and reserve data directly onchain via Wallet MCP `chain_rpc_request` (`eth_call`) and builds **unsigned calldata** for the canonical Aave v3 `Pool` contract, submitted via Wallet MCP `send_calls`. No external API, CLI, or MCP server is required.

## Surface Routing

Every read and write uses Wallet MCP's own onchain tools (`chain_rpc_request` and `send_calls`), so this plugin works identically on all surfaces (terminal harnesses and chat-only surfaces alike) with no shell and no allowlist.

| Capability | Path | Surface notes |
|------------|------|---------------|
| Check account health, collateral, debt, available borrows | `chain_rpc_request` (`eth_call` → `Pool.getUserAccountData`) | Works everywhere; block-fresh. |
| Supply / withdraw / borrow / repay | `chain_rpc_request` (optional pre-checks) → `send_calls` against `Pool` | Works everywhere. Wrap native ETH/POL to WETH/WPOL before supplying. |

## Orchestration

All reads use `chain_rpc_request{ chain, method: "eth_call", params: [{ to, data }, "latest"] }`. Encode calldata by left-padding each address or integer argument to 32 bytes (`pad32(x)` = 64 lowercase hex characters without `0x`) after the 4-byte function selector. Always pass the Wallet MCP chain name (`base`, `ethereum`, `arbitrum`, `optimism`, `polygon`), never a numeric chain ID.

### Check positions and health

```
1. get_wallets → user
2. Pool.getUserAccountData(user):
   eth_call to=<Pool> data="0xbf92857c" + pad32(user)
   Returns 6 uint256 words:
     word 0: totalCollateralBase      (USD, 8 decimals)
     word 1: totalDebtBase            (USD, 8 decimals)
     word 2: availableBorrowsBase     (USD, 8 decimals)
     word 3: currentLiquidationThreshold (bps, 4 decimals; e.g. 8250 = 82.50%)
     word 4: ltv                      (bps, 4 decimals)
     word 5: healthFactor             (18 decimals; 1e18 = 1.0; maxUint256 when debt == 0)
```

### Supply collateral

To supply native ETH (or POL on Polygon), wrap it to WETH (or WPOL) first in the same `send_calls` batch via `deposit()` (`0xd0e30db0`) with `value = amount`.

```
1. get_wallets → user
2. Convert human amount to integer base units (USDC = 6 decimals, WETH/WPOL = 18 decimals).
3. send_calls(chain, calls=[
     // If supplying native ETH/POL:
     { to: <WETH_or_WPOL>, value: "<hex wei>", data: "0xd0e30db0" },
     // Approve Pool to pull the ERC-20:
     { to: <asset>, value: "0x0", data: "0x095ea7b3" + pad32(Pool) + pad32(amount) },
     // Pool.supply(asset, amount, onBehalfOf, referralCode=0):
     { to: <Pool>, value: "0x0", data: "0x617ba037" + pad32(asset) + pad32(amount) + pad32(user) + pad32(0) }
   ])
4. User approves (if in approval mode) → get_request_status(requestId) → confirmed.
```

### Borrow (variable rate)

Always use `interestRateMode = 2` (variable rate; stable rate is deprecated on Aave v3). You can combine collateral supply and borrow into one atomic `send_calls` batch.

```
1. get_wallets → user
2. Read Pool.getUserAccountData(user) (or compute post-supply LTV if supplying collateral in the same batch).
   Ensure post-borrow health factor stays comfortably above 1.5.
3. send_calls(chain, calls=[
     // Optional: WETH.deposit() + asset.approve(Pool) + Pool.supply(...) if supplying collateral in the same batch
     // Pool.borrow(asset, amount, interestRateMode=2, referralCode=0, onBehalfOf):
     { to: <Pool>, value: "0x0", data: "0xa415bcad" + pad32(asset) + pad32(borrowAmount) + pad32(2) + pad32(0) + pad32(user) }
   ])
4. User approves → get_request_status(requestId) → confirmed.
5. Re-read Pool.getUserAccountData(user) and report the resulting health factor.
```

### Repay debt (and optionally withdraw collateral)

For a **full repayment without dust**, pass `amount = maxUint256` (`0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff`) to `Pool.repay`, and approve the `Pool` for slightly more than the current debt (e.g. `debt * 1.01`, or `maxUint256` only when the user agrees) so accrued interest is covered; Aave pulls only the exact debt owed.

```
1. get_wallets → user
2. Read Pool.getUserAccountData(user) to confirm active debt.
3. send_calls(chain, calls=[
     { to: <debtAsset>, value: "0x0", data: "0x095ea7b3" + pad32(Pool) + pad32(approveAmount) },
     // Pool.repay(asset, amountOrMaxUint256, interestRateMode=2, onBehalfOf):
     { to: <Pool>, value: "0x0", data: "0x573ade81" + pad32(debtAsset) + pad32(repayAmount) + pad32(2) + pad32(user) },
     // Optional: Pool.withdraw(collateralAsset, withdrawAmountOrMaxUint256, to):
     { to: <Pool>, value: "0x0", data: "0x69328dec" + pad32(collateralAsset) + pad32(withdrawAmount) + pad32(user) }
   ])
4. User approves → get_request_status(requestId) → confirmed.
```

### Withdraw supplied asset

Pass `amount = maxUint256` to withdraw the entire supplied balance (only safe when debt is zero or the remaining collateral keeps health factor > 1.5).

```
1. get_wallets → user
2. If debt > 0, check Pool.getUserAccountData(user) to verify remaining health factor > 1.5.
3. send_calls(chain, calls=[
     // Pool.withdraw(asset, amount, to):
     { to: <Pool>, value: "0x0", data: "0x69328dec" + pad32(asset) + pad32(amount) + pad32(user) }
   ])
4. User approves → get_request_status(requestId) → confirmed.
```

## Submission

Target tool: **`send_calls`**.

```json
{
  "chain": "base",
  "calls": [
    {
      "to": "<contract address>",
      "value": "<hex wei or 0x0>",
      "data": "<0x-prefixed calldata>"
    }
  ]
}
```

Preserve call ordering: wraps and ERC-20 `approve` calls precede `Pool.supply` / `Pool.repay`, `Pool.supply` precedes `Pool.borrow`, and `Pool.repay` precedes `Pool.withdraw`. Walk the approval flow (if not in headless mode) and poll `get_request_status` — see [../references/batch-calls.md](../references/batch-calls.md) and [../references/approval-mode.md](../references/approval-mode.md).

## Example Prompts

```
Borrow 50 USDC against my ETH on Base using Aave
```
1. Call `get_wallets` and check the wallet's Base ETH/WETH balance.
2. Size WETH collateral so the post-borrow health factor is comfortably above 1.5.
3. Submit one atomic `send_calls(chain="base")` batch: `WETH.deposit()` → `WETH.approve(Pool)` → `Pool.supply(WETH, ...)` → `Pool.borrow(USDC, 50000000, 2, 0, user)`.
4. Read `Pool.getUserAccountData(user)` after confirmation and report collateral, debt, and health factor.

```
Repay my Aave USDC loan on Base and withdraw my collateral
```
1. Call `get_wallets` and read `Pool.getUserAccountData(user)` on Base.
2. Submit one atomic `send_calls(chain="base")` batch: `USDC.approve(Pool, debtWithBuffer)` → `Pool.repay(USDC, maxUint256, 2, user)` → `Pool.withdraw(WETH, maxUint256, user)`.
3. Confirm via `get_request_status` and verify `totalDebtBase == 0`.

```
Check my Aave v3 health factor on Base
```
1. Call `get_wallets` → `user`.
2. Call `chain_rpc_request` `eth_call` `Pool.getUserAccountData(user)` on `base`.
3. Report collateral USD, debt USD, available borrows USD, and health factor. Warn immediately if health factor is below 1.1.

## Risks & Warnings

- **Liquidation risk.** Borrowing or withdrawing collateral while debt is open can cause liquidation if the health factor drops below `1.0`. Always read `Pool.getUserAccountData(user)` before and after a borrow or collateral withdrawal, target health factor ≥ 1.5, and surface the exact numbers to the user.
- **Irreversible onchain writes.** Confirm chain, asset, amount, and post-action health factor before submitting writes.
- Never ask for or use a private key, local signer, or signing helper outside Wallet MCP.

## Notes

### Canonical contract addresses (verified onchain)

| Chain | Wallet MCP `chain` | Aave v3 `Pool` | Native USDC (6 dec) | Wrapped Native (18 dec) |
|-------|--------------------|----------------|---------------------|-------------------------|
| Base | `base` | `0xA238Dd80C259a72e81d7e4664a9801593F98d1c5` | `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` | `0x4200000000000000000000000000000000000006` (WETH) |
| Ethereum | `ethereum` | `0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2` | `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48` | `0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2` (WETH) |
| Arbitrum | `arbitrum` | `0x794a61358D6845594F94dc1DB02A252b5b4814aD` | `0xaf88d065e77c8cC2239327C5EDb3A432268e5831` | `0x82aF49447D8a07e3bd95BD0d56f35241523fBab1` (WETH) |
| Optimism | `optimism` | `0x794a61358D6845594F94dc1DB02A252b5b4814aD` | `0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85` | `0x4200000000000000000000000000000000000006` (WETH) |
| Polygon | `polygon` | `0x794a61358D6845594F94dc1DB02A252b5b4814aD` | `0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359` | `0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270` (WPOL) |

### Function selectors

| Function | Selector |
|----------|----------|
| `ERC20.approve(address,uint256)` | `0x095ea7b3` |
| `WETH.deposit()` | `0xd0e30db0` |
| `WETH.withdraw(uint256)` | `0x2e1a7d4d` |
| `Pool.supply(address,uint256,address,uint16)` | `0x617ba037` |
| `Pool.withdraw(address,uint256,address)` | `0x69328dec` |
| `Pool.borrow(address,uint256,uint256,uint16,address)` | `0xa415bcad` |
| `Pool.repay(address,uint256,uint256,address)` | `0x573ade81` |
| `Pool.getUserAccountData(address)` | `0xbf92857c` |
