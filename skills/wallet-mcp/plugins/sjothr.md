---
title: "Sjothr Plugin"
description: "Startup fundraising on Base: invest in raises with USDC or tokenized stocks, vote on tranches, manage loans against stocks, back cover portfolios and trade startup tokens, via Sjothr's HTTP agent API → send_calls on Base."
tags: [fundraising, tokenized-stocks, lending, insurance, marketplace]
name: sjothr
version: 0.1.0
integration: http-api
chains: [base]
requires:
  shell: none
  allowlist: [sjothr.xyz]
  externalMcp: null
  cliPackage: null
auth: none
risk: [irreversible, liquidation, low-liquidity]
---

# Sjothr Plugin

> [!IMPORTANT]
> Complete the short Wallet MCP onboarding flow defined in `SKILL.md` before calling anything here. The user's wallet address, required for positions and writes, is fetched lazily via `get_wallets`.

## Overview

Sjothr runs startup fundraising on Base (8453). Backers invest in a raise with USDC or tokenized stocks; the capital is released to the founder in tranches that backers vote on, and a raise that misses its goal refunds its backers. Backers can also keep a stock as collateral and invest the USDC borrowed against it. Guarantors back cover portfolios whose claims are settled by the Sjothr tribunal, and startup tokens trade on the Sjothr Market. This plugin reads state and gets **unsigned calldata** from Sjothr's public agent API with `web_request`, then submits it with `send_calls`.

## Surface Routing

| Capability | Harness with an HTTP tool (Claude Code, Codex, Cursor) | Chat-only surface (Claude.ai, ChatGPT) |
| ---------- | ------------------------------------------------------ | -------------------------------------- |
| Rules and tool catalogue (read before any write) | GET `https://sjothr.xyz/api/agents` | `web_request` GET if `sjothr.xyz` is allowlisted; otherwise the user pastes the same URL |
| Reads (raises, positions, portfolios, tribunal, market) | POST `https://sjothr.xyz/api/agents/<tool>` | `web_request` POST if allowlisted; otherwise the user pastes the GET URL |
| Writes (invest, vote, stock loans, market, founder actions) | POST `https://sjothr.xyz/api/agents/<tool>` → `send_calls` | `web_request` POST if allowlisted; otherwise the user pastes the GET URL; then `send_calls` |
| Cover actions (`sjothr_risk_prepare`) | POST `https://sjothr.xyz/api/agents/sjothr_risk_prepare` → `send_calls` | `web_request` POST if allowlisted; otherwise **stop**: this tool can carry a signature and answers only to POST. Tell the user to use a harness with HTTP tools or `https://sjothr.xyz/credit-risk` |

On a chat-only surface, use `web_request` when `sjothr.xyz` is allowlisted. When it is not, use the GET user-paste fallback of [custom-plugins.md](../references/custom-plugins.md): build the full URL `https://sjothr.xyz/api/agents/<tool>?<argument>=<value>` with every argument URL-encoded, ask the user to paste it into the chat, then read the same JSON response.

## Endpoints

- `GET https://sjothr.xyz/api/agents` — the catalogue: `rules` (what to do and never do before acting), `network` (Base, chain 8453), `contracts`, and `tools[]`, each with `name`, `description` and `inputSchema`. The tool list is the source of truth; do not call a tool it does not list.
- `POST https://sjothr.xyz/api/agents/<tool>` — body: the tool's arguments as JSON (amounts as text in token units, e.g. `"25.5"` USDC). Every tool except `sjothr_risk_prepare` also answers `GET` with the same arguments as query parameters. Response: `{ "ok": true, "result": … }` or `{ "ok": false, "error": "…" }`. A `_prepare` tool checks the action against the contract for the given `wallet` and returns `result.transactions[]` (`step`, `description`, `from`, `to`, `data`, `value`) and a ready `result.sendCalls` payload (`chainId`, `from`, `calls[]` of `{ to, data, value }`).

Main tools: `sjothr_campaigns`, `sjothr_campaign`, `sjothr_rules`, `sjothr_prepare` (invest), `sjothr_backer` / `sjothr_backer_prepare` (votes, refunds, redemptions), `sjothr_founder` / `sjothr_founder_prepare`, `sjothr_stock_loans` / `sjothr_stock_loan_prepare`, `sjothr_risk_portfolios`, `sjothr_risk_portfolio`, `sjothr_risk_positions`, `sjothr_risk_prepare`, `sjothr_tribunal`, `sjothr_code`, `sjothr_market` / `sjothr_market_prepare`, `search`, `fetch`.

## Orchestration

1. `get_wallets` for the user's Base address.
2. `web_request` GET `https://sjothr.xyz/api/agents` and follow its `rules`.
3. Read the state the action depends on (for an investment: `sjothr_campaigns`, then `sjothr_campaign` with its id).
4. Call the matching `_prepare` tool with `wallet` and the arguments from its `inputSchema`. If it answers `ok: false`, show the `error` to the user and stop: nothing was sent.
5. Explain each transaction of `result.transactions` in plain words and confirm the amounts with the user.
6. Submit (see `## Submission`), then read the position again to confirm.

## Submission

Target tool: `send_calls`. Use `chain: "base"` and pass `result.sendCalls.calls` unchanged, in order: each call is `{ to, data, value }` with `value` as a hex string (`"0x0"` when no ETH is sent). Calls that need a token approval already include it as an earlier call.

## Example Prompts

- "Show me the open startup raises on Sjothr." → 2, then `sjothr_campaigns`; summarize goal, raised amount and deadline.
- "Invest 100 USDC in this raise." → 1–2, `sjothr_campaign`, then `sjothr_prepare` with the amount; confirm; `send_calls`.
- "Vote to release the next tranche of my raise." → 1–2, `sjothr_backer`, then `sjothr_backer_prepare`; confirm; `send_calls`.
- "Repay my stock loan and take my stock back." → 1–2, `sjothr_stock_loans`, then `sjothr_stock_loan_prepare`; confirm; `send_calls`.

## Risks & Warnings

- **irreversible** — investments, votes and cover deposits are onchain; raise capital and cover deposits stay committed until their terms end. Confirm the amount and the raise with the user before `send_calls`.
- **liquidation** — a stock loan is liquidated if the stock's value falls below its threshold. Show the loan's threshold before opening or adding to it.
- **low-liquidity** — startup tokens on the Sjothr Market can trade thinly. Show the price and the amount received before a sale or a purchase.
- Never invent amounts, addresses or calldata: use only what the API returns.
