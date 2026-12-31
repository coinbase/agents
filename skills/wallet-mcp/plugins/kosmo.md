---
title: "Kosmo Plugin"
description: "Prepare a Kosmo Protocol Instant Launch on Base with the local Kosmo MCP server and submit the unsigned transaction with Wallet MCP send_calls."
tags: [token-launches, liquidity, ai-agents]
name: kosmo
version: 0.2.0
integration: external-mcp
chains: [base]
requires:
  shell: required
  allowlist: []
  externalMcp:
    name: kosmo
    transport: stdio
    command: npx
    args: ["-y", "@kosmo-protocol/mcp@0.1.1"]
    env: []
  cliPackage: null
auth: none
risk: [low-liquidity, irreversible, local-exec]
---

# Kosmo Plugin

> [!IMPORTANT]
> Run Wallet MCP onboarding first (see `SKILL.md`). This plugin also needs the local Kosmo MCP server (see `## Installation`); it only works on harnesses with a shell and a user-managed MCP config.

## Overview

Kosmo Protocol is a token launchpad on Uniswap v4. An Instant Launch creates a fixed-supply token and puts the whole supply into a single-sided Uniswap v4 pool in one transaction, with the liquidity locked. This plugin covers launches on Base. The Kosmo MCP server (`@kosmo-protocol/mcp`) mines the vanity salt, computes the start tick, simulates the launch and returns **unsigned calldata** for the Kosmo factory. It never holds a key and never sends anything. The agent submits that calldata with Wallet MCP `send_calls`, the user approves it in their wallet, and the submitting wallet becomes the token creator. No private key and no Kosmo API key are needed.

## Detection

If the harness exposes Kosmo tools such as `prepare_launch`, `list_chains` and `prepare_metadata_message`, the Kosmo MCP server is installed. If none of them are callable (search for them first on harnesses that load tools on demand), the server is not installed: see `## Installation`. Do not rebuild Kosmo launch calldata by hand or from the HTTP API when the MCP is missing.

## Installation

The server runs locally through `npx`. Pin the version shown.

Claude Code:

```bash
claude mcp add kosmo -- npx -y @kosmo-protocol/mcp@0.1.1
```

Codex (`~/.codex/config.toml`):

```toml
[mcp_servers.kosmo]
command = "npx"
args = ["-y", "@kosmo-protocol/mcp@0.1.1"]
```

Cursor and other JSON-config clients:

```json
{
  "mcpServers": {
    "kosmo": {
      "command": "npx",
      "args": ["-y", "@kosmo-protocol/mcp@0.1.1"]
    }
  }
}
```

No environment variables are required for Base. `KOSMO_RPC_8453` optionally overrides the public Base RPC used for simulation. Claude.ai and ChatGPT cannot run this local server.

Source: https://github.com/Kosmo-Protocol/kosmo-mcp (MIT). Listed on the MCP Registry as `io.github.Kosmo-Protocol/kosmo-mcp`.

## Surface Routing

| Capability | Harness with shell + MCP config (Claude Code, Codex, Cursor) | Chat-only Wallet MCP surface (Claude.ai, ChatGPT) |
| --- | --- | --- |
| Prepare a launch (salt, start tick, simulation, unsigned calldata) | Kosmo MCP `prepare_launch` | Stop: tell the user Kosmo launches need the local Kosmo MCP server in a harness with a shell. Do not improvise a `web_request` workaround. |
| Submit the launch | Wallet MCP `send_calls` on `base` | Not reachable (no prepared calldata). |
| Logo and metadata message | Kosmo MCP `prepare_metadata_message`, signed with Wallet MCP `sign` (`personal_sign`) | Stop, as above. |
| Upload logo, save or lock metadata | Kosmo MCP `upload_logo`, `save_metadata`, `lock_metadata` | Stop, as above. |
| Trade a launched token | Wallet MCP `swap` on `base` with the token address | Wallet MCP `swap` on `base` with the token address |

## Orchestration

### Launch a token on Base

1. Call Wallet MCP `get_wallets` and pick the wallet that will submit (an `inSession: true` wallet). Its EVM address is the `creator`.
2. Agree every launch setting with the user: name, symbol, total supply (1,000,000 to 1,000,000,000,000 whole tokens), vanity address suffix (3 to 5 hex characters), holder share and burn share of the creator fee, creator buy and sell fees (0 to 1000 bps each, **permanent**), quote asset (native ETH or an approved asset from `get_quote_assets`) and an optional first buy. The Kosmo MCP has no defaults for the suffix, shares or fees. You may suggest a value, labelled as a suggestion, but use it only after the user confirms.
3. Call Kosmo `prepare_launch` with `chainId: 8453`, `creator` set to the address from step 1, and the confirmed settings. It returns `predictedToken`, `startTick`, `simulation`, `summary`, `warnings` and an unsigned `transaction` (`from`, `to`, `data`, `value`, `gasLimit`). If the simulation did not pass, stop and report it.
4. Show the user the chain, every setting, the predicted token address and the ETH value, and get an explicit yes.
5. Submit with `send_calls` (see `## Submission`) and follow the approval flow until the request is confirmed.
6. Optionally set the logo and metadata: call `prepare_metadata_message` with the token address, sign the returned message with Wallet MCP `sign` (`personal_sign`) from the creator wallet, then call `upload_logo` and `save_metadata` with the signature and timestamp.
7. Only if the user explicitly asks, lock the metadata last with a freshly signed message and `lock_metadata`. Locking is permanent.

If any setting or the creator wallet changes after step 3, call `prepare_launch` again: the token address and start tick depend on them.

## Submission

Target tool: `send_calls`, one call, on chain `base`.

Map the `prepare_launch` result into the call:

| `send_calls` field | Source |
| --- | --- |
| `chain` | `base` (Kosmo `chainId` 8453) |
| `calls[0].to` | `transaction.to` (the Kosmo Base factory) |
| `calls[0].data` | `transaction.data`, unchanged |
| `calls[0].value` | `transaction.value` converted from a decimal wei string to hex (`"0"` becomes `0x0`) |

Drop `from` and `gasLimit`. `from` must equal the submitting wallet; if it does not, call `prepare_launch` again with the right `creator`. Approvals and polling follow [approval-mode.md](../references/approval-mode.md).

Metadata steps use Wallet MCP `sign` with `{"message": "<message from prepare_metadata_message>"}`. They do not submit a transaction.

## Example Prompts

**"Launch a token called Orbit, symbol ORBIT, on Kosmo."**
1. `get_wallets` for the creator address.
2. Ask for the settings the user has not given (supply, suffix, shares, creator fees, quote asset, first buy); offer labelled suggestions only.
3. `prepare_launch` with `chainId: 8453`; check `simulation`.
4. Show the summary and predicted address; get a yes.
5. `send_calls` on `base` with the mapped call; follow the approval flow.

**"Add this logo and our X handle to my Kosmo token."**
1. `prepare_metadata_message` with the token address.
2. Wallet MCP `sign` (`personal_sign`) from the creator wallet.
3. `upload_logo` and `save_metadata` with the signature and timestamp.

**"Launch a Kosmo token" on Claude.ai or ChatGPT**
1. Detection finds no Kosmo tools and the surface cannot run a local MCP.
2. Stop and tell the user Kosmo launches need the local Kosmo MCP server in Claude Code, Codex or Cursor.

**"Buy some of the Kosmo token I just launched."**
1. Wallet MCP `swap` on `base` with the token address and the amount the user gives.

## Risks & Warnings

- **local-exec:** the Kosmo MCP server is third-party code that runs on the user's machine through `npx`. Install only the pinned version and only with the user's agreement. It holds no keys and sends no transactions.
- **irreversible:** a launch cannot be undone. Creator buy and sell fees are fixed permanently at launch, and locking metadata is permanent. Always show the full summary and get an explicit yes before `send_calls`, and never lock metadata without an explicit request.
- **low-liquidity:** a new token starts with only the single-sided pool the launch creates. Early trades can move the price sharply. Never add a first buy the user did not ask for, and never buy on the user's behalf after launch unless they ask.

## Notes

- Kosmo Base factory: `0x0c451c9c26608cc66c88ca699bf669bc489b895a` (chain 8453). Read it from Kosmo `list_chains` rather than hard-coding.
- Kosmo also deploys on Ethereum, BNB Chain, Robinhood Chain and Ink. This plugin covers Base only.
- The wallet that submits the launch becomes the token creator, so `creator` must be the address that will call `send_calls`.
- If Kosmo rejects a metadata signature from the user's wallet, stop and report the error; do not retry with another wallet.
- Agent docs: https://kosmoprotocol.com/docs/agents. Fee model: https://kosmoprotocol.com/whitepaper#fee-model (do not quote fee numbers that are not in the docs).
