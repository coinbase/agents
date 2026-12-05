---
title: "Cleave Protocol Plugin"
description: "Split-route swaps on one chain or between chains, planned by the Cleave Protocol HTTP API → send_calls on Ethereum, Arbitrum, Base, BNB Chain, Polygon and Optimism."
tags: [swap, dex, trading]
name: cleave
version: 0.1.0
integration: http-api
chains: [ethereum, arbitrum, base, bsc, polygon, optimism]
requires:
  shell: none
  allowlist: [api.cleave.fi]
  externalMcp: null
  cliPackage: null
auth: none
risk: [slippage, irreversible]
---

# Cleave Protocol Plugin

> [!IMPORTANT]
> Complete the Wallet MCP onboarding flow in `SKILL.md` before calling any Cleave endpoint. Cleave Protocol is a third-party service that Coinbase doesn't operate. It only plans: every call it returns is unsigned, and the user approves the batch in their wallet. The wallet address comes from `get_wallets` when a plan needs it.

## Overview

Cleave Protocol is a swap API that splits trades across several pools and routes instead of sending each one through a single pool. It plans swaps on Ethereum, Arbitrum, Base, BNB Chain, Polygon and Optimism, and swaps from one of these chains to another. The plugin calls Cleave's keyless agent REST API, which returns **unsigned calldata**: any token approvals first, then the swap. The plugin submits the calls through `send_calls` on the chain the tokens are sold on. The amounts in a plan are already net of fees.

## Surface Routing

| Capability | Harness surface (Claude Code, Cursor, Codex) | Chat-only surface (Claude.ai, ChatGPT) |
|---|---|---|
| Find a token (`POST /find_token`) | Harness HTTP tool, no allowlist needed | `web_request`, requires `api.cleave.fi` allowlisted |
| Plan a swap (`POST /plan_swap`) | Harness HTTP tool, no allowlist needed | `web_request`, requires `api.cleave.fi` allowlisted |
| Track a swap (`POST /track_swap`) | Harness HTTP tool, no allowlist needed | `web_request`, requires `api.cleave.fi` allowlisted |
| Published contracts (`GET /v1/meta`) | Harness HTTP tool, no allowlist needed | `web_request`, requires `api.cleave.fi` allowlisted |
| Submit the plan | `send_calls`, all surfaces | `send_calls`, all surfaces |

The planning endpoints are `POST` with a JSON body, so the user-paste fallback doesn't apply. On a chat-only surface where `web_request` rejects `api.cleave.fi`, tell the user the swap can't be planned there and stop. Do **not** improvise a workaround. For the full decision tree, see [../references/custom-plugins.md](../references/custom-plugins.md).

## Endpoints

Base URL: `https://api.cleave.fi/agent/v1`

Send `Content-Type: application/json` with the fields in the body (16 KiB at most). No API key is needed. Query parameters and unknown fields are refused, and requests that carry an `Origin` header are refused with `403`. The OpenAPI document is at `https://api.cleave.fi/agent/v1/openapi.json`.

### POST /plan_swap

```json
{
  "fromChainId": 8453,
  "sellToken": "USDC",
  "buyToken": "ETH",
  "amount": "5",
  "wallet": "<walletAddress>"
}
```

| Field | Required | Notes |
|---|---|---|
| `fromChainId` | yes | Chain id of the token sold: `1`, `42161`, `8453`, `56`, `137` or `10` |
| `toChainId` | | Chain id of the token bought. Defaults to `fromChainId`; another value makes the swap cross-chain |
| `sellToken`, `buyToken` | yes | A listed symbol or a contract address. Native coin: the symbol or `0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE` |
| `amount` | yes | Decimal amount of `sellToken` in token units, such as `"25.5"` (not base units) |
| `wallet` | yes | The Wallet MCP address that sells the token and approves the calls |
| `recipient` | | Defaults to `wallet`. Use another address only when the user gives it |
| `maxSlippageBps` | | `0` to `5000`; `50` when omitted |

Response shape (same-chain, some fields left out):

```json
{
  "requestId": "<requestId>",
  "blocked": false,
  "requiresConfirmation": false,
  "route": { "class": "same_chain", "outcomeKind": "at_least", "etaSec": 1 },
  "send": { "chainId": 8453, "token": "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913", "symbol": "USDC", "amount": "5" },
  "pullsAtMost": "5",
  "receive": { "chainId": 8453, "token": "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee", "symbol": "ETH", "expected": "0.003212625314022469", "minimum": "0.003196562187452356", "fallback": null, "refund": null },
  "fees": [],
  "notices": [],
  "quotedAt": 1796402194,
  "validUntil": 1796402254,
  "calls": [
    { "chainId": 8453, "from": "<walletAddress>", "to": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", "data": "0x095ea7b3...", "value": "0x0" },
    { "chainId": 8453, "from": "<walletAddress>", "to": "<swapContract>", "data": "0xab33b1ec...", "value": "0x0", "gas": "0x116bdd" }
  ]
}
```

Read a plan in this order:

1. `blocked` and `notices`. A notice with `level: "block"` means `calls` is empty. `receive` can still hold the amounts, for example when the wallet's balance is too low.
2. `requiresConfirmation`. Some `warn` notices, such as `high_slippage`, and a recipient other than the wallet set it. Show every `warn` notice to the user either way. `no_native_gas` means the wallet has no native coin left for gas, so tell the user the swap needs gas unless their wallet pays for it another way.
3. `route.outcomeKind` and `receive`: the expected amount, the minimum, a `fallback` token the route may name if a swap on arrival fails, and a `refund` (chain and token) if a cross-chain transfer goes unfilled. None of these is guaranteed. `outcomeKind` is `exact`, `at_least`, `token_else_fallback`, `exact_or_refund_later` or `at_least_or_refund_later`.
4. `fees`: costs charged by others on the way, such as a bridge fee. `receive` is already net of them. Network gas isn't listed.
5. `pullsAtMost`: the most the calls can take from the wallet, in `sellToken` units.
6. `validUntil` (unix seconds, about a minute after the plan): calls sent later are stale.
7. `calls[]`: `{chainId, from, to, data, value}` in signing order: any approvals, then the swap. `value` is hex. The last call can carry `gas`, a recommended gas limit in hex.
8. `requestId`: Cleave's id for this plan. Keep it for `/track_swap`.

### POST /find_token

```json
{ "chainId": 8453, "query": "USDC" }
```

`query` is a symbol or a contract address. The answer is `{ ambiguous, candidates[] }`, each candidate `{ address, decimals, listed, symbol, name, flags }`. A symbol shared by several listed tokens returns up to ten candidates with `ambiguous: true`. An unlisted token is found only by its address, without a symbol or name. `flags` can hold `native`, or `lookalike` when the token copies a listed one.

### POST /track_swap

```json
{ "chainId": 8453, "txHash": "<txHash>", "requestId": "<plan requestId>" }
```

Returns `status`: `pending`, `in_flight`, `held_for_recipient`, `delivered`, `refund_pending`, `refunded` or `failed`, plus `matchesPlan`, `arrived` (chain, token, amount and transaction, when known), `next` (what to do next) and `pollAfterSec`.

### GET /v1/meta

`GET https://api.cleave.fi/v1/meta` lists Cleave's published contracts. Use it to check a plan's calls:

- `chains[]`: per `chainId`, `execution` (`shell`, `selector`, `approvalSpender`) for same-chain swaps and `measuredExecution` for tokens that take a fee on transfer.
- `lanes[]`: per `chainId` and `toChainId`, the cross-chain `router.address` and its function selectors, and `orderTargets`: the order contracts a cross-chain plan may call instead, each with its `address`, `function` and `selector`.

### Errors

A refusal has an HTTP error status and `{ "error": { "code", "reason", "message", "detail", "retryable", "retryAfterSec", "suggestion" } }`. `reason`, `retryAfterSec` and `suggestion` appear only when they apply.

- `400` `invalid_param`: `detail` names the problem. With reason `ambiguous_token`, `suggestion.candidates` lists the contract addresses that share the symbol.
- `403` `forbidden_origin`: the request carried an `Origin` header.
- `413` `payload_too_large`: the body is over 16 KiB.
- `429` with reason `agent_limit`: planning capacity is busy. Wait `retryAfterSec`, then try again.

## Orchestration

### Swap (same chain or cross-chain)

1. `get_wallets` → `walletAddress`. Confirm that the source chain is in this plugin's `chains`.
2. Resolve what the user asked for on your own, before planning. Call `POST /find_token` for the token to sell on the source chain and for the token to receive on the destination chain, and keep each address and `decimals`. If a symbol is ambiguous, show the candidates and let the user pick. Never choose a `lookalike` or unlisted token silently. Convert the user's amount to base units with the sold token's `decimals`.
3. `GET /v1/meta` once per session and keep `chains[]` and `lanes[]` for the call checks.
4. `POST /plan_swap` with `fromChainId`, `sellToken`, `buyToken`, `amount` and `wallet`. Set `toChainId` only when the user asked to receive on another chain, and pass `recipient` or `maxSlippageBps` only when the user gave them.
5. If `blocked` is true, a notice has `level: "block"`, or `calls` is empty, give the user the notices and stop. Otherwise show the expected and minimum amounts from `receive`, any `fallback` or `refund`, the `fees`, every `warn` notice and, for a cross-chain plan, the expected time (`route.etaSec`). Get an explicit yes, and always when `requiresConfirmation` is true.
6. Check the calls (see `## Submission`). If any check fails or can't be completed, stop and don't submit.
7. Right before `send_calls`, compare the time with `validUntil`. If it has passed, plan again. A replacement plan goes back to step 5: run every check again, and ask again if the amounts, fees or warnings changed.
8. `send_calls(chain, calls)` → `approvalUrl` and a Wallet MCP `requestId`. Present the approval link and ask the user to approve now: the plan is priced for about a minute.
9. Poll `get_request_status` with the Wallet MCP `requestId` once the user says they approved. Report success only at `completed`, with its `txHash`. If the link expires while pending, let it lapse and confirm with `get_request_status` and `get_transaction_history` that nothing was sent before opening a new request.
10. `POST /track_swap` with the source `chainId`, that `txHash` and the plan's Cleave `requestId`. If `matchesPlan` is `false`, tell the user the transaction doesn't match the plan. On `failed`, stop and report it. Tell the user about `held_for_recipient` and `refund_pending` as they appear. A cross-chain swap stays `in_flight` until it arrives: poll after `pollAfterSec` until `delivered` or `refunded`.

Never send again on an uncertain outcome. Check `get_request_status`, `get_transaction_history` and `/track_swap` first.

### Quote only

Steps 1, 2 and 4, then report the expected and minimum amounts, with the notices' messages if the plan is blocked. Don't submit, and don't offer to execute unless the user asks.

### Track an earlier swap

`POST /track_swap` with the chain, the transaction hash and, when known, the plan's `requestId`. Report `status` and `arrived`, and follow `next`.

## Submission

Target tool: **`send_calls`**

Before submitting, check the plan against what the user asked for and against `/v1/meta`:

- `send.token` is the sold token's address from step 2, and `pullsAtMost` in base units is no more than the user's amount in base units.
- Every call has `chainId` equal to `fromChainId` and `from` equal to the wallet address.
- The calls have one of these shapes: `[swap]`, `[approve, swap]` or `[approve 0, approve, swap]`. Selling the native coin allows only `[swap]`.
- Each approval is an ERC-20 `approve` (selector `0x095ea7b3`) on `send.token` with `value` `0x0` and the swap call's `to` as spender. Its amount is exactly `pullsAtMost` in base units, or `0` for the reset before it.
- On the same chain, the swap call's `to` is `chains[].execution.shell` for `fromChainId` and its `data` starts with `chains[].execution.selector`, or the same pair from `chains[].measuredExecution`. Cross-chain, the `to` is either the `router.address` of the `lanes[]` entry for `fromChainId` and `toChainId`, with `data` starting with one of that router's selectors, or an `address` in that entry's `orderTargets`, with `data` starting with its `selector`. If the target isn't listed in `/v1/meta`, stop.
- The swap call's `value` is `0x0` when an ERC-20 is sold, and no more than `pullsAtMost` in wei when the native coin is sold.

The plan reads the wallet's current allowance. If it already covers the swap, the plan has no approval. If it's above zero but too low, the plan first resets it to `0` and then approves the amount.

Map the calls into `send_calls` unchanged and in the same order, keeping only `to`, `value` and `data`. `value` is already hex (`"0x0"` when no native coin is sent). Drop `chainId`, `from` and `gas`.

**ERC-20 sold, approval needed: approval + swap**

```json
{
  "chain": "base",
  "calls": [
    { "to": "<calls[0].to>", "value": "0x0", "data": "<calls[0].data>" },
    { "to": "<calls[1].to>", "value": "0x0", "data": "<calls[1].data>" }
  ]
}
```

**Native coin sold, or allowance already in place: one call**

```json
{
  "chain": "base",
  "calls": [
    { "to": "<calls[0].to>", "value": "<calls[0].value>", "data": "<calls[0].data>" }
  ]
}
```

Chain strings by `fromChainId`: `1` → `ethereum`, `42161` → `arbitrum`, `8453` → `base`, `56` → `bsc`, `137` → `polygon`, `10` → `optimism`. Never reorder, split or edit the batch. After `send_calls` returns an approval URL, follow [../references/approval-mode.md](../references/approval-mode.md).

## Example Prompts

**"Swap 100 USDC to ETH on Base"**

1. `get_wallets` → address. `POST /find_token` for USDC and ETH on Base, then `GET /v1/meta`.
2. `POST /plan_swap` with `{ "fromChainId": 8453, "sellToken": "USDC", "buyToken": "ETH", "amount": "100", "wallet": "<walletAddress>" }`.
3. Show `receive.expected` and `receive.minimum` in ETH and any notices, and confirm with the user.
4. Check the calls (see `## Submission`), check `validUntil`, then `send_calls("base", calls)` with the checked `calls` array.
5. Present the approval link, poll `get_request_status`, then `POST /track_swap`.

**"Move 50 USDC from Arbitrum to Base"**

1. `get_wallets` → address. `POST /find_token` for USDC on Arbitrum and on Base, then `GET /v1/meta`.
2. `POST /plan_swap` with `{ "fromChainId": 42161, "toChainId": 8453, "sellToken": "USDC", "buyToken": "USDC", "amount": "50", "wallet": "<walletAddress>" }`.
3. Show the expected amount on Base, the `fees`, the `refund` the route names if the transfer goes unfilled, and `route.etaSec`. Confirm with the user.
4. Check the calls (see `## Submission`). If the swap call's target isn't in `/v1/meta`, stop and tell the user the plan can't be verified. Otherwise check `validUntil` and `send_calls("arbitrum", calls)`.
5. Present the approval link and poll `get_request_status`.
6. `POST /track_swap` until `delivered` or `refunded`.

**"How much WETH would I get for 2,000 USDC on Ethereum?"** *(read-only)*

1. `POST /plan_swap` with `{ "fromChainId": 1, "sellToken": "USDC", "buyToken": "WETH", "amount": "2000", "wallet": "<walletAddress>" }`.
2. Report `receive.expected` and `receive.minimum`. Submit nothing.

**"Did my Cleave swap arrive?"**

1. `POST /track_swap` with the chain, the `txHash` and the plan's `requestId`.
2. Report `status` and `arrived`, and follow `next`.

## Risks & Warnings

- **Slippage:** the price can move between the plan and the swap. `receive.minimum` follows `maxSlippageBps`, which is 50 bps when omitted. Don't raise `maxSlippageBps` unless the user asks for it, and state the value when it's above 100 bps. A high value adds a `high_slippage` warning and sets `requiresConfirmation`; show the warning text as returned and get an explicit yes. If the user approves after `validUntil`, the swap can fail, or on a cross-chain route end in a refund. While an approval link is still pending, never plan or submit the same swap again: check `get_request_status` first, and plan again only once that request has failed or expired.
- **Irreversible:** submitted calls can't be undone. A cross-chain transfer can't be recalled once sent. It ends with `delivered`, or, if no one fills it, with a refund to the source chain that can take hours or more and isn't guaranteed. Some routes name a `fallback` token instead of the one asked for. Before sending a plan again, call `POST /track_swap`: a plan that is still `in_flight` and is sent twice can pay twice.

## Notes

**Native coin:** `0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE`. ETH and BNB work as symbols. On Polygon, `POL` is shared by two listed tokens, so pass the native address for POL.

**The token to receive must be on Cleave's token list.** An unlisted `buyToken` returns a `block` notice with code `unlisted_token`.

**Testing status:** the Cleave endpoints above were checked live. The Wallet MCP part, `send_calls` and `get_request_status` followed by `/track_swap` on a Base Account transaction, follows the documented tools but hasn't been run end to end yet.

**Limits without a key:** 40 requests per 10 seconds and 120 per minute per IP address. All keyless agents share one planning capacity, and a cross-chain plan counts twice. When it is busy, the answer is `429` with reason `agent_limit`.

**Docs and terms:** https://cleave.fi/docs/agents/rest · Terms of Use: https://cleave.fi/terms · Privacy Policy: https://cleave.fi/privacy
