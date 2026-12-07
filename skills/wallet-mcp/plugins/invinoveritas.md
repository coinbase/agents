---
title: "invinoveritas Plugin"
description: "Independent, chain-only check of an x402 payment on Base: did it settle, and would paying again pay twice? A read-only HTTP check; it never submits through Wallet MCP."
tags: [agent-commerce, payments, verification]
name: invinoveritas
version: 0.1.0
integration: http-api
chains: [base]
requires:
  shell: none
  allowlist: [api.babyblueviper.com]
  externalMcp: null
  cliPackage: null
auth: none
risk: []
---

# invinoveritas Plugin

> [!IMPORTANT]
> Run Wallet MCP onboarding first (see SKILL.md). This plugin only reads: it never pays, signs or submits, so it needs no approval and spends nothing.

## Overview

[invinoveritas](https://api.babyblueviper.com) runs a free, read-only check for x402 payments on Base USDC: `GET /x402/payment-status`. Given a settlement transaction hash, or the payer and the EIP-3009 authorization nonce, it reads the chain and answers one of five states: settled, pending, expired, failed, or unknown. It says whether paying again would pay a second time. It reads only public chain data (the transaction receipt's `AuthorizationUsed` and `Transfer` logs, and USDC's `authorizationState`), so the answer doesn't depend on the wallet's own records. Use it when Wallet MCP's own idempotency can't settle the question: the `idempotencyKey` has expired, a status stays `unknown` or `reconciliation_required`, or the user needs evidence for a seller or a dispute. The plugin returns no calldata and lands on no Wallet MCP write tool.

## Surface Routing

| Capability | Harness with HTTP (Claude Code, Codex, Cursor) | Chat-only (Claude.ai, ChatGPT) |
|---|---|---|
| Payment status (read) | Harness HTTP tool, `GET` the endpoint directly | `web_request` only if `api.babyblueviper.com` is on the allowlist (it isn't today). Otherwise use the GET-only user-paste fallback from [custom-plugins.md](../references/custom-plugins.md): build the URL, ask the user to open it and paste the JSON back. |
| Pre-payment payee check | Wallet MCP `search_x402_services` + `probe_x402_response` (no plugin host involved) | Same |

There is no write path, so no surface ever stops for lack of a shell.

## Endpoints

### `GET https://api.babyblueviper.com/x402/payment-status`

Free, no auth, read-only.

| Parameter | Required | Meaning |
|---|---|---|
| `tx` | one of `tx`, or `payer` + `nonce` | Settlement transaction hash, `0x` + 64 hex. |
| `payer` | with `nonce`; also with `tx` for non-EIP-3009 (e.g. Permit2) payments | The paying address (the `from` of the authorization). |
| `nonce` | with `payer` | The EIP-3009 authorization nonce, `0x` + 64 hex. |
| `valid_before` | optional | The authorization's `validBefore` (unix seconds). Without it, an unused nonce is treated as still able to settle. |
| `token` | optional | Token contract. Default: USDC on Base, `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`. |
| `chain` | optional | `base` (default) / `eip155:8453`. Base only today. |

Response (JSON), fields used by this plugin:

| Field | Meaning |
|---|---|
| `answer` | `settled_do_not_pay_again` · `pending_do_not_pay_again` · `expired_safe_to_pay_again` · `failed_safe_to_pay_again` · `unknown` |
| `why` | One-sentence reason, including what to pass when the answer is `unknown`. |
| `settlement` | When a successful tx is found: `block`, `block_time`, `depth` (`latest` / `safe` / `finalized`), `payee`, `amount_atomic` (USDC has 6 decimals). |
| `authorization_used` | `true` / `false` from USDC `authorizationState(payer, nonce)`; `null` if not read. |
| `scheme` | `eip3009`, or `not_eip3009 (e.g. Permit2)` when the tx has no `AuthorizationUsed` log and the payer's `Transfer` was read instead. |
| `does_not_show` | What the check cannot establish (delivery, correctness of the response). |

A transaction with more than one `AuthorizationUsed` log, or more than one `Transfer` from the payer, returns `unknown` rather than picking one. A failed chain read also returns `unknown`, never a "safe" answer.

## Orchestration

### After an uncertain x402 payment

1. Follow Wallet MCP's own recovery first: in approval mode retry `complete_x402_request` with the original `requestId`; in headless mode poll `get_request_status(requestId)`. **Never re-initiate** while that path can answer.
2. If the outcome is still unclear (status `unknown` / `reconciliation_required`, the `idempotencyKey` has expired, or the response was lost), get the transaction hash from `get_request_status` (`txHash`) or from `get_transaction_history` (chain `base`, asset USDC, a recent transfer to the seller's `payTo`).
3. `GET /x402/payment-status?tx=<txHash>`. Get the payer address from `get_wallets`, and add `&payer=<address>` when the payment may not be EIP-3009 (e.g. an `upto` payment through Permit2).
4. Act on `answer`:
   - `settled_do_not_pay_again` → the payment happened. Do **not** call `initiate_x402_request` again for the same purchase. If the content never arrived, ask the seller to re-deliver, citing the tx hash and `settlement`.
   - `pending_do_not_pay_again` → wait and check again; never sign a second payment while the first can still land.
   - `expired_safe_to_pay_again` / `failed_safe_to_pay_again` → the original can never settle; a new payment, with the user's confirmation, will not double-pay.
   - `unknown` → report `why` to the user; do not pay again on an `unknown`.
5. Tell the user the answer in one line, with the tx hash and `depth`.

### Before paying (payee check, no plugin host)

1. `probe_x402_response(url)` to read the served 402 terms (`payTo`, amount, network).
2. `search_x402_services` for the same resource on that network, and compare its listed `payTo` and price with the probe.
3. On a mismatch, stop and show both to the user before any `initiate_x402_request`. A Bazaar listing is not an endorsement, but a payee that only the seller's own response vouches for is the case to stop on.

## Submission

**`none`.** The plugin never submits through Wallet MCP. Its only output is the `answer`, which decides whether the agent may call `initiate_x402_request` again (and only with the user's confirmation, per the approval flow in [approval-mode.md](../references/approval-mode.md)). No calldata, no `send_calls`, `swap` or `sign`.

## Example Prompts

**"My x402 call to the market-data API timed out. Did I get charged?"**
1. Wallet MCP recovery first (`## Orchestration` step 1).
2. `get_request_status(requestId)` → `txHash`.
3. `GET /x402/payment-status?tx=<txHash>` → `settled_do_not_pay_again`, `depth: finalized`, `amount_atomic: 8000`.
4. Reply: "Yes, 0.008 USDC settled in block 67415357 (finalized). Don't pay again; I'll ask the seller to re-send the response."

**"Retry that paid request from yesterday, it never returned anything."**
1. The `idempotencyKey` is past 24 hours, so look up the transfer with `get_transaction_history` (base, USDC, to the seller's `payTo`).
2. `GET /x402/payment-status?tx=<hash>&payer=<agent wallet>`.
3. `settled_do_not_pay_again` → don't re-pay; ask the seller to re-deliver. `expired_safe_to_pay_again` → confirm with the user, then `initiate_x402_request` once.

**"Before you pay that endpoint, check it's really their wallet." (chat-only surface)**
1. `probe_x402_response` → served `payTo`.
2. `search_x402_services` → listed `payTo` for the same resource.
3. If they differ, stop and show both. No plugin host is needed.

**"Can you prove I paid for this, for the seller?" (Claude.ai)**
1. Build `https://api.babyblueviper.com/x402/payment-status?tx=<hash>` and ask the user to open it and paste the JSON (`## Surface Routing`).
2. Quote `answer`, `settlement.block`, `payee` and `amount_atomic` back; the seller can open the same URL or read the tx on a block explorer.

## Notes

- USDC on Base: `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` (6 decimals). `amount_atomic` 8000 = 0.008 USDC.
- EIP-3009 events read: `AuthorizationUsed(address,bytes32)` `0x98de5035…10a5`, `Transfer(address,address,uint256)` `0xddf252ad…b3ef`; state read: `authorizationState(address,bytes32)` selector `0xe94a0102`.
- A used authorization nonce can never settle again; an unused one can, until its `validBefore`. That is why the check refuses to call an unused, unexpired authorization "safe".
- `depth: finalized` means the block is at or below Base's finalized head; `safe` and `latest` are progressively newer.
- Scope today: Base only. Polygon, Arbitrum and Solana x402 payments return `unknown` (unsupported chain).
- The check reads public RPCs. It establishes settlement and retry safety, not that the seller delivered or that the response was correct.
