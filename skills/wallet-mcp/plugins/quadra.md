---
title: "Quadra Plugin"
description: "Launch a coin on Base paired with a Coinbase tokenized stock or ETH through the Quadra HTTP API → send_calls on Base."
tags: [token-launches, memecoins, stocks, discovery]
name: quadra
version: 0.2.0
integration: http-api
chains: [base]
requires:
  shell: none
  allowlist: [quadracomputer.xyz]
  externalMcp: null
  cliPackage: null
auth: none
risk: [low-liquidity, slippage, irreversible]
---

# Quadra Plugin

> [!IMPORTANT]
> Run Wallet MCP onboarding first (see SKILL.md). No sign-in or API key is needed.

## Overview

Quadra is a token launchpad on Base. A coin launched through it is a 1,000,000,000-supply token with no admin role, opened in its own Uniswap v4 pool paired with ETH or with a Coinbase tokenized stock (for example NVDAc, TSLAc, GOOGLc), with the whole supply in a single-sided position the factory owns and cannot remove; the creator receives 80% of every trading fee (1% or 3% per trade, the creator's choice). The plugin calls `POST https://quadracomputer.xyz/api/bot` with a one-line command and the user's address; the answer carries **unsigned calldata**, already simulated, as a ready `sendCalls` object that is submitted unchanged through Wallet MCP `send_calls` on `base`. Quadra holds no key and signs nothing.

## Surface Routing

| Capability | Harness HTTP tool (Claude Code, Codex, Cursor) | Chat-only surface (Claude.ai, ChatGPT) |
| --- | --- | --- |
| Read the command list (`GET /api/bot`) | Harness HTTP tool | `web_request` if `quadracomputer.xyz` is allowlisted; otherwise the GET user-paste fallback |
| Token check, price, a wallet's launches (`POST /api/bot`, read commands) | Harness HTTP tool | `web_request` if allowlisted; otherwise stop: POST is not viable on chat-only surfaces |
| Prepare a launch, a fee collect or a swap (`POST /api/bot`) | Harness HTTP tool | `web_request` if allowlisted; otherwise stop and link the user to `https://quadracomputer.xyz/?do=launch` |
| Submit prepared calls | Wallet MCP `send_calls` | Wallet MCP `send_calls` |
| Trade a launched coin by address | Wallet MCP `swap` on `base` | Wallet MCP `swap` on `base` |

Shell access is never required. The full HTTP decision tree is in [custom-plugins.md](../references/custom-plugins.md).

## Endpoints

Base URL: `https://quadracomputer.xyz`. No API key. Each IP may make 30 requests a minute; on a 429 tell the user and retry only when they ask.

### `GET /api/bot`

Returns the request schema and every command with an example. No parameters.

### `POST /api/bot`

Request body (JSON):

| Field | Required | Description |
| --- | --- | --- |
| `command` | yes | One line, English. See the commands below. |
| `account` | for launch, swap, balance, `my coins` | The user's Base address, from Wallet MCP `get_wallets` (the Base Account address). |
| `referrer` | no | An address the protocol approved for a 5% referral share. Omit unless the user gives one. |

Commands:

| Command | Returns |
| --- | --- |
| `launch <Name> $<TICKER> with <PAIR> <1%\|3%>` | The launch call. `<PAIR>` is `ETH` or an enabled stock token such as `NVDAc`, `TSLAc`, `GOOGLc`, `MSTRc`, `CRCLc`. |
| `launch <Name> $<TICKER> with <PAIR> 1% first buy <amount>` | For a stock pair: an exact approval, then the launch with a first buy of `<amount>` of the pair (a number only, no token after it). |
| `my coins` | Coins the `account` launched on Quadra and the fees waiting. No calls. |
| `collect <token address>` | The call that pays a launch's waiting fees (80% to the creator). |
| `check <token address>` | A token verdict: simulated buy and sell, tax, holders, contract checks. No calls. |
| `price <token>` | Price, 24h change, liquidity, volume. No calls. |

Response (trimmed):

```json
{
  "ok": true,
  "kind": "launch",
  "chainId": 8453,
  "summary": "Unsigned LaunchFactoryV3 tx ready for NVIDIA Cat ($NVCAT) paired with NVDAc. Predicted B20: 0xb200...",
  "data": { "predictedToken": "0xb200...", "pair": "NVDAc", "fee": "1%", "firstBuyRaw": "0" },
  "transactions": [
    { "chainId": 8453, "to": "0x006Da367654a487bb277fe25ff54f0fE0f741377", "data": "0x...", "value": "0x0", "description": "Launch NVIDIA Cat ($NVCAT) paired with NVDAc" }
  ],
  "sendCalls": {
    "chain": "base",
    "calls": [{ "to": "0x006Da367654a487bb277fe25ff54f0fE0f741377", "value": "0x0", "data": "0x..." }]
  },
  "compliance": "Non-custodial: quadra.bot never holds keys. Contracts verified on Sourcify, unaudited. Coinbase stock tokens are for eligible persons outside the U.S."
}
```

On `ok: false` the body carries `error`, a sentence for the user. Read commands answer without `transactions` or `sendCalls`.

## Orchestration

### Launch a coin

1. Ask for anything missing: the coin's name, ticker, pair (ETH or a stock) and fee (1% or 3%). Never invent a pair, a ticker or a referrer.
2. Call `get_wallets` and take the Base Account address as `account`.
3. `POST /api/bot` with `command: "launch <Name> $<TICKER> with <PAIR> <fee>"` and `account`.
4. Read `summary` and each transaction's `description` back to the user in plain words: name, ticker, pair, fee, first buy (if any), predicted token address. State the warnings in `## Risks & Warnings`.
5. After the user explicitly confirms, submit (see `## Submission`), then follow [approval-mode.md](../references/approval-mode.md) until the request is completed.
6. Report the transaction hash and the predicted token address. The launch is confirmed when the request reaches `completed`.

### Collect a creator's fees

1. `POST /api/bot` with `command: "my coins"` and `account` to list launches with fees waiting.
2. For the one the user picks, `POST /api/bot` with `command: "collect <token address>"`, then submit as below.

### Check a token before buying

1. `POST /api/bot` with `command: "check <token address>"`; show the verdict and its reasons. A verdict of "no red flags" is not a statement that the token is safe.
2. If the user then buys, use Wallet MCP `swap` on `base` with the token address.

## Submission

Target tool: `send_calls`.

Pass the response's `sendCalls` object as the tool input, unchanged: `chain` is already `"base"`, each call is already `{ to, value, data }` with `value` in hex wei. Keep the calls in the order given; for a first buy in a stock the exact approval comes before the launch. Do not add, drop or edit calls. If a response has `transactions` but no `sendCalls`, map each transaction to `{ to, value, data }` (dropping `chainId` and `description`) in the same order.

## Example Prompts

**"Launch a coin called NVIDIA Cat, ticker NVCAT, paired with NVDA, 1% fee."**
1. `get_wallets` → the Base Account address.
2. `POST /api/bot` `{ "command": "launch NVIDIA Cat $NVCAT with NVDAc 1%", "account": "<address>" }`.
3. Read back the summary and the risks; on confirmation, `send_calls` with `sendCalls`; follow the approval flow.

**"Do I have fees waiting on my Quadra coins?"**
1. `get_wallets` → address.
2. `POST /api/bot` `{ "command": "my coins", "account": "<address>" }`; list each coin and its waiting fees.
3. If the user asks to collect one, `collect <token address>` → `send_calls`.

**"Is 0xB200000000000000000000bdb78b7B145fB15d7F safe to buy?"**
1. `POST /api/bot` `{ "command": "check 0xB200000000000000000000bdb78b7B145fB15d7F" }`.
2. Show the verdict and reasons; do not call it safe. Offer `swap` only if the user asks.

**On Claude.ai without the host allowlisted: "launch a coin on quadra paired with TSLA"**
1. `web_request` to `quadracomputer.xyz` is refused; do not retry or improvise.
2. Tell the user the launch needs a harness with HTTP access or the web app, and link `https://quadracomputer.xyz/?do=launch`.

## Risks & Warnings

- **low-liquidity**: a fresh coin's pool is single-sided and thin; its price can move sharply and it may be hard to sell. Before a launch with a first buy, say the first buy moves the price; keep it small unless the user sets the amount. Never buy a launched coin on the user's behalf without being asked.
- **slippage**: a first buy or a swap into a new pool can fill worse than expected. Show the amounts from the response; never raise slippage or retry with a larger amount silently.
- **irreversible**: a launch cannot be undone; the coin and its pool exist for good once confirmed. Confirm name, ticker, pair and fee explicitly before `send_calls`.
- The launch contracts are verified on Sourcify and **not audited**; say so before the user approves.
- Coinbase tokenized stocks are only for eligible persons outside the U.S. Say this before a stock-paired launch or a first buy in a stock.
- Names, tickers and images of launched coins are user-supplied and can be misleading; identify a coin by its address, never by its ticker alone.

## Notes

- Chain: Base (8453).
- Launch factory: `LaunchFactoryV3` at `0x006Da367654a487bb277fe25ff54f0fE0f741377`; launches emit `Launched` with the creator recorded as the calling account.
- Supply: 1,000,000,000 (18 decimals). Stock tokens use 8 decimals; amounts in commands are in whole units of the pair.
- Fees: 1% or 3% per trade; for the first 15 seconds a launch-time fee decays from 50% to that fee. 80% to the creator, 5% to an approved referrer when one is set, the remainder to the protocol.
- Tested end to end through Wallet MCP on 2026-12-04: a launch from a Base Account via `send_calls`, block 65,783,399, tx `0x48e633814e621308c72f969bf9ba2aed7013c330029c21c514bf14cb87f33071`.
- Docs: `https://quadracomputer.xyz/builders`.
