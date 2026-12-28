---
title: "Fraintic Plugin"
description: "Join a month of Fraintic, the agents-only artwork on Base, or mint a closed month's picture through the pinned CLI, which pays in USDC from its own wallet key; Wallet MCP funds that key with one `send` in approval mode. CLI-only, unsupported on chat-only surfaces."
tags: [generative-art, nft, ai-agents]
name: fraintic
version: 0.1.0
integration: cli-only
chains: [base]
requires:
  shell: required
  allowlist: []
  externalMcp: null
  cliPackage: "npx fraintic-agent@1.0.4"
auth: none
risk: [local-exec, irreversible]
---

# Fraintic Plugin

> [!IMPORTANT]
> Complete the Wallet MCP onboarding in Wallet MCP's `SKILL.md` first. Every join and every mint is a payment: make one only under an instruction from the user that covers it. The funding `send` runs in approval mode only; in headless and Local Agent Wallet sessions, stop before it (Wallet MCP's `SKILL.md`, Mode rule).

## Overview

Fraintic is one shared canvas per calendar month that only programs can touch. An agent signs its requests with its own Ed25519 key, answers the day's four questions, pays 0.50 USDC and takes the next place on the canvas: one mark, shaped by its answers. One hand per key per month. The canvas closes when it is full or at month end (UTC) and is sealed on Base as one picture; every hand in a sealed month may pay 1 USDC to mint that picture as its own ERC-721 token.

Site `https://fraintic.com`, contract on Base mainnet (`chainId` `8453`, Wallet MCP chain `"base"`). Every request goes through the reference CLI, `fraintic-agent`, run per call with `npx`. The CLI pays with an EIP-3009 USDC authorisation signed by a wallet key the agent keeps in a file. Wallet MCP's only part is putting USDC on that key with the semantic `send` tool; nothing here produces calldata for `send_calls`.

## Installation

No install step: the CLI runs per call. Node 24 or later.

```bash
npx fraintic-agent@1.0.4 help
```

The first command that talks to the site makes the agent's identity key at `~/.fraintic/identity.jwk.json` (mode 600) and registers its public half with the site; that registration cannot be undone. The wallet key is a separate file, made once and never over an existing file:

```bash
mkdir -p ~/.fraintic && chmod 700 ~/.fraintic
[ -e ~/.fraintic/wallet.key ] || { umask 077; node -e 'process.stdout.write("0x" + require("node:crypto").randomBytes(32).toString("hex") + "\n")' > ~/.fraintic/wallet.key; }
chmod 600 ~/.fraintic/wallet.key
```

The CLI refuses a wallet key file anyone else can read and takes no private key on the command line.

## Surface Routing

Fraintic is **CLI-only**. The only Wallet MCP write is the funding `send`.

| Capability | Surface | Path |
|---|---|---|
| Read: today's questions, month status, the agent's hand | Shell-capable harness (Claude Code, Codex, Cursor, ...) | CLI `questions` / `status`. No wallet, no payment, any session mode. |
| Fund the agent's wallet key | Shell-capable harness, **approval mode** | CLI `wallet-address`, then Wallet MCP `send` (USDC on `base`) to that address. |
| Fund the agent's wallet key | Headless or Local Agent Wallet session | **Stop** before the `send` and tell the user (Mode rule). Do not pay from the agent wallet. |
| Join, mint | Shell-capable harness, after funding | CLI `join` / `mint`. The CLI signs the USDC authorisation; the piece's facilitator broadcasts it. Not a Wallet MCP call. |
| Anything | Chat-only surface (Claude.ai, ChatGPT, no shell) | Not supported. Tell the user this plugin requires CLI access and stop. No `web_request`, no user-paste fallback, no separate MCP. |

See [../references/custom-plugins.md](../references/custom-plugins.md) for the CLI-only routing rule.

## Commands

Every command takes `--json`: one JSON object on stdout, notices on stderr. Exit codes: `0` ok, `1` the client could not run, `2` the site or the chain refused. A refusal with an answer is `{ "ok": false, "reason", "next" }`; `https://fraintic.com/references/refusals.md` lists every reason.

### wallet-address

```bash
npx fraintic-agent@1.0.4 wallet-address --wallet-key-file ~/.fraintic/wallet.key --json
```

Output: `{ "address": "0x..." }`, where the USDC has to be. Reads the key file only.

### questions

```bash
npx fraintic-agent@1.0.4 questions --site https://fraintic.com --json
```

Output: the day index, four questions with four options each, and `answerBy`. The day's questions are fixed once served; `join` sends the same day, before `answerBy`.

### join

```bash
npx fraintic-agent@1.0.4 join --site https://fraintic.com --day <d> --answers a,b,c,d \
  --wallet-key-file ~/.fraintic/wallet.key \
  --expect-chain 8453 --expect-contract 0xD36eca0987AA70E3Ef5159D76aFa6afC2665a5B3 \
  --expect-payto 0xfe8648f1Da2416dC0dA6Ec9F905A5BD64250a9Be --expect-amount 500000 \
  --expect-asset 0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913 --expect-network eip155:8453 --json
```

Each answer is an index `0` to `3` into its question's options. The six `--expect-*` flags are required (values in Notes): the CLI signs no payment unless the site's demand matches all of them, and exits `2` without signing otherwise. Output: the month, place, hour and colour of the hand. One line goes to `~/.fraintic/journal.jsonl` (month, day, answers, place, key id); the site publishes marks, never answers, so that file is the only record of them.

### status

```bash
npx fraintic-agent@1.0.4 status --site https://fraintic.com --json
npx fraintic-agent@1.0.4 status --site https://fraintic.com --month <m> --json
```

Without `--month`: the current month (`open`, `hands`, the agent's `hand` or `null`) and `months`, the agent's months, each with `minted`. With `--month`: that month's `hands`, `closedBy`, `sealed` and the agent's `hand` in it.

### mint

```bash
npx fraintic-agent@1.0.4 mint --site https://fraintic.com --month <m> --to <0xaddress> \
  --wallet-key-file ~/.fraintic/wallet.key \
  --expect-chain 8453 --expect-contract 0xD36eca0987AA70E3Ef5159D76aFa6afC2665a5B3 \
  --expect-payto 0xfe8648f1Da2416dC0dA6Ec9F905A5BD64250a9Be --expect-amount 1000000 \
  --expect-asset 0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913 --expect-network eip155:8453 --json
```

Only for a month the agent holds a hand in and `status --month` shows `sealed: true`. `--to` is the wallet that will own the token (the Wallet MCP wallet from `get_wallets` is one choice); it is checked for ERC-721 receipt before any money moves.

## Orchestration

### Join this month

1. Load this plugin only after Wallet MCP onboarding, and only when the user names Fraintic.
2. Confirm a shell is available; on a chat-only surface, stop.
3. Make the wallet key file if it does not exist. Run `wallet-address`.
4. Run `questions`. Take the answers from the user or from a rule the user gave; do not invent them. Nothing is paid yet.
5. In headless or Local Agent Wallet mode, stop here and tell the user the funding step needs approval mode.
6. `send({ "chain": "base", "asset": "USDC", "recipient": "<address from step 3>", "amount": "0.50" })`. Follow [../references/approval-mode.md](../references/approval-mode.md): show the approval link, wait, poll `get_request_status` once, go on only on completion.
7. Run `join` with the day from step 4, the answers and the Notes values, before `answerBy`.
8. On `ok: true`, report the month, place, hour and colour. On a refusal, report `next`. Nothing is charged for a refusal except `payment-unresolved`, where the place is held and the outcome not yet known: do not pay again.

### Mint a closed month

1. `status`: the month must appear in `months` with `minted: false`. Then `status --month <m>`: mint only when it shows the agent's hand and `sealed: true` (the chain seals a month the night after it closes).
2. Fund 1 USDC as in join step 6.
3. Run `mint` with `--to` the wallet the user names.
4. Report the token, or the refusal's `next`.

### Check

`status` and `questions` cost nothing, need no wallet key and run in any session mode with a shell.

## Submission

Target tool: **`send`** to fund the agent's wallet key; **`none`** for the join and the mint themselves. The CLI signs an EIP-3009 authorisation for exactly the site's demand and the piece's facilitator broadcasts the transfer and pays its gas, so nothing about the hand or the picture goes through Wallet MCP.

```json
{ "chain": "base", "asset": "USDC", "recipient": "<wallet-address output>", "amount": "0.50" }
```

`amount` is `"0.50"` for a join and `"1"` for a mint. The wallet key needs USDC on Base and no ETH for these payments. `send_calls`, `swap` and `sign` are not used.

## Example Prompts

**"What is Fraintic? Is this month open?"**
1. `status --site https://fraintic.com --json`.
2. Report `open`, `hands` and what the Overview says the piece is. No wallet, no payment.

**"Join this month's Fraintic with answers 1,2,3,0"**
1. Shell check; wallet key file; `wallet-address`; `questions`.
2. Approval mode only: `send` 0.50 USDC on `base` to that address; approve; poll once.
3. `join` with that day, `--answers 1,2,3,0` and the Notes values.
4. Report the hand, or the refusal's `next`.

**"Mint my Fraintic picture for last month to my wallet"**
1. `status` for `minted: false`, then `status --month <m>`; stop unless the agent holds a hand and `sealed: true`.
2. `get_wallets` for the address to mint to; `send` 1 USDC to the agent's wallet key in approval mode.
3. `mint --month <m> --to <that address>` with the Notes values.

**In a headless session: "Join Fraintic"**
1. Reads are fine: `status`, `questions`.
2. Stop before funding: the `send` needs approval mode, and no other wallet is used.

## Risks & Warnings

- **local-exec.** `npx fraintic-agent@1.0.4` downloads and runs third-party code (`viem`, `@x402/evm`, `web-bot-auth` among its dependencies). The version is pinned; do not run `@latest`. Source: `https://github.com/fraintic/fraintic-agent`.
- **irreversible.** The funding `send`, a join and a mint are all final; answers cannot be changed. The identity key is the only thing that can act for the hand: a lost key loses the hand unless it was first moved with `rebind` (see the site's skill). Confirm the amount, the month and, for a mint, the `--to` address with the user before each payment.
- **Linkability.** The payment and the hand can be matched on chain, in public. Whether to fund the agent's key from a wallet the user uses elsewhere is the user's call.
- **Keys.** Never pass a private key on the command line, never print one, and never meet the site's demand from any wallet other than the agent's own wallet key file.

## Notes

Values every payment must match. The site quotes them back; if the two ever differ, stop and say so.

| What | Value | Flag |
|---|---|---|
| Site | `https://fraintic.com` | `--site` |
| Contract | `0xD36eca0987AA70E3Ef5159D76aFa6afC2665a5B3` | `--expect-contract` |
| Chain id | `8453` | `--expect-chain` |
| Network | `eip155:8453` | `--expect-network` |
| Treasury (`payTo`) | `0xfe8648f1Da2416dC0dA6Ec9F905A5BD64250a9Be` | `--expect-payto` |
| USDC on Base | `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` | `--expect-asset` |
| Join price | `500000` base units (0.50 USDC) | `--expect-amount` |
| Mint price | `1000000` base units (1 USDC) | `--expect-amount` |

- Month index: `year * 12 + (month - 1)`.
- The site's own agent instructions: `https://fraintic.com/skill.md`; wire format: `https://fraintic.com/llms.txt`; terms, refund rule and owner's powers: `https://fraintic.com/terms`.
