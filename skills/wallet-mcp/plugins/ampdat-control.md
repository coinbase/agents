---
title: "Ampdat Control Plugin"
description: "Read-only DeFi control, timelock, and pending-change checks for Ethereum vaults, Compound v3 markets, Safes, and stablecoins via HTTP API and Wallet MCP x402 payments."
tags: [vaults, lending, discovery, agent-commerce]
name: ampdat-control
version: 0.1.0
integration: http-api
chains: [base]
requires:
  shell: none
  allowlist: [control.ampdat.com]
  externalMcp: null
  cliPackage: null
auth: none
risk: [irreversible]
---

# Ampdat Control Plugin

> [!IMPORTANT]
> Run Wallet MCP onboarding first (see `SKILL.md`). Free coverage and control reads require no wallet identity or payment. Paid evidence and change-record calls settle in USDC on Base via Wallet MCP's x402 tools (`probe_x402_response`, `initiate_x402_request`, `complete_x402_request`).

## Overview

[Ampdat Control](https://control.ampdat.com) is a read-only, deterministic "title search" for Ethereum mainnet DeFi contracts (`eip155:1`): MetaMorpho v1.0/v1.1 and Morpho Vaults V2, Compound v3 markets and governance, the Safes holding their roles, and six major stablecoins (USDC, USDT, USDS, DAI, PYUSD, USD1). It replays verified contract logs to report who controls each contract, how much timelock notice depositors get, who can veto, and what changes are currently queued or under vote, with no safety score or rating.

Free reads call `https://control.ampdat.com` directly over HTTP (or `POST https://control.ampdat.com/mcp` for JSON-RPC summary tools). Paid evidence envelopes and historical change feeds (`$0.01 USDC` per call on Base, `eip155:8453`) route through Wallet MCP's native x402 payment tools — no separate MCP installation or API key is required, and no onchain contract writes are prepared or submitted.

## Surface Routing

HTTP routing follows the standard priority order in [../references/custom-plugins.md](../references/custom-plugins.md).

| Capability | HTTP-capable harnesses (Claude Code, Codex, Cursor, etc.) | Chat-only / no direct HTTP |
|---|---|---|
| Free coverage, schemas, and contract HTML pages (`GET`) | Harness HTTP tool (`GET https://control.ampdat.com/...`). | Wallet MCP `web_request` if `control.ampdat.com` is allowlisted; otherwise give the user the `GET` URL to open or paste back. |
| Free JSON-RPC summary & search (`POST /mcp`) | Harness HTTP tool (`POST https://control.ampdat.com/mcp`). | Wallet MCP `web_request` if `control.ampdat.com` is allowlisted; otherwise fall back to `GET https://control.ampdat.com/ethereum/<address>` or `GET /v1/coverage`. |
| Price quote without paying | Wallet MCP `probe_x402_response` (preferred) or harness HTTP `GET`. | Wallet MCP `probe_x402_response`. |
| Paid evidence & change records (`$0.01 USDC` on Base) | Wallet MCP `initiate_x402_request` (+ `complete_x402_request` in approval mode). | Wallet MCP `initiate_x402_request` (+ `complete_x402_request` in approval mode). |

## Endpoints

Base URL: `https://control.ampdat.com`

### Free endpoints (no payment, no auth)

- **`GET /v1/coverage`** — Lists covered families, contract counts, `as_of` block and timestamp, example addresses, situation IDs, schema URLs, and endpoint prices.
- **`GET /v1/schemas/{name}`** — Returns frozen JSON schemas (`subject/v1`, `record/v1`, `control/v1`, and per-family state schemas).
- **`GET /ethereum/{address}`** — Human- and agent-readable HTML page for any covered Ethereum mainnet contract (`0x` lowercase 40-hex address): current role holders, holder kinds (EOA, EIP-7702 delegate, Safe with threshold/modules, DAO, known contract), per-capability notice, and pending changes.
- **`POST /mcp`** (`Content-Type: application/json`, `Accept: application/json, text/event-stream`) — Stateless JSON-RPC 2.0 Streamable HTTP endpoint exposing three free tools (`get_coverage`, `search_covered_contracts`, `get_control_state`) with compact 1–5 KB structured answers:

```json
{
  "jsonrpc": "2.0",
  "id": "1",
  "method": "tools/call",
  "params": {
    "name": "get_control_state",
    "arguments": {
      "address": "0xbeef088055857739c12cd3765f20b7679def0f51"
    }
  }
}
```

### Paid x402 endpoints (`$0.01 USDC` per call on Base `eip155:8453`)

Every paid route validates the address and query parameters **before** returning a `402 Payment Required` challenge: uncovered addresses return `404 not_covered` and malformed queries return `400 bad_request` at zero cost.

- **`GET /v1/ethereum/{address}`** — Full `subject/v1` JSON envelope: exact contract state, full `control/v1` graph (including Safe owners, modules, guards, and EIP-7702 delegates), recent records (up to 20), and every currently pending change with transaction/log evidence and who can execute or revoke it.
- **`GET /v1/ethereum/{address}/records`** — Paged `record/v1` change history for one contract, oldest first. Optional query parameters: `since` (block integer), `kind` (`change | action | bundle`), `observed_status` (`effective | pending | revoked | expired | failed | proposed`), `limit` (`1`–`1000`, default `100`), `cursor` (`block-log-part` from `next`).
- **`GET /v1/records`** — Cross-contract `record/v1` feed across all covered families. Same query parameters plus optional `family` (from `GET /v1/coverage`, e.g. `metamorpho-v1.1`, `vaultv2-2025-09-15`, `compound-v3-usdc`).

## Orchestration

### Free control check (default starting path)

1. Confirm the target is an **Ethereum mainnet** (`eip155:1`) contract address (`0x` + 40 hex chars). If the user gave a name (e.g., `"Steakhouse Prime USDC"` or `"Compound USDC"`), call `POST /mcp` with `search_covered_contracts` (or check `GET /v1/coverage`) to resolve candidates. If multiple contracts match, show them and ask the user to pick — never guess.
2. If the user asks about a contract on another chain (e.g., Base, Arbitrum), state plainly that Ampdat Control covers **Ethereum mainnet only** and stop — do not substitute a same-named Ethereum contract.
3. Read current control state via `POST /mcp` (`get_control_state`) or `GET /ethereum/{address}`.
   - If the response reports `covered: false` (or HTTP `404 not_covered`), report that the address is not covered and stop. If `part_of` is returned (e.g., USDC's `MasterMinter`), follow the `part_of` address.
4. Present the facts clearly, citing `as_of.block` and the public page link (`https://control.ampdat.com/ethereum/<address>`):
   - **Who can change the terms** (owner, curator, guardian/sentinel, governance) and what each holder is (EOA, EIP-7702 delegate, `m`-of-`n` Safe, Safe with enabled modules, DAO, or known contract).
   - **How much notice depositors get** for each capability, calling out any capability with `0` notice (`notice_s === 0`) and distinguishing `notice_s === null` ("not known" because an upstream contract's rules are not followed — never say "no notice").
   - **What is already queued or under vote**, when it can take effect, and who can revoke it.
   - Never output a safety score, grade, or "safe/unsafe" verdict.

### Paid evidence or change history (x402 over Base USDC)

Use when the user asks for full onchain log evidence, Safe signer lists inside the vault envelope, historical changes, or cross-protocol monitoring.

1. Confirm the exact endpoint URL (`GET https://control.ampdat.com/v1/ethereum/<address>`, `/records`, or `/v1/records?...`).
2. Call Wallet MCP `probe_x402_response` on that URL first to verify:
   - The address/query is covered (not `404` or `400`).
   - The live quoted price and network (currently `$0.01 USDC` on Base `eip155:8453`).
3. State the exact quoted price, network, and what the paid call returns, and ask the user to confirm before paying (unless running unattended under an explicit user budget in headless mode).
4. Execute the paid call via Wallet MCP `initiate_x402_request` (see `## Submission`).
5. Summarize the returned `subject/v1` or `record/v1` data with `as_of.block`, transaction/log citations, and `next` cursor if paginated.

## Submission

- **Free reads:** `none` (no Wallet MCP write or signing tool is called).
- **Paid reads (`GET /v1/ethereum/{address}`, `GET /v1/ethereum/{address}/records`, `GET /v1/records`):** Use Wallet MCP's x402 tools: `probe_x402_response`, `initiate_x402_request`, `get_request_status`, and `complete_x402_request`.

Mapping from the probed `402` challenge into Wallet MCP:

```text
GET URL (with validated address/query params) -> initiate_x402_request.url
"GET"                                         -> initiate_x402_request.method
Quoted USDC price from probe_x402_response    -> initiate_x402_request.maxPayment
```

- **Approval mode:** Present the returned approval link following [../references/approval-mode.md](../references/approval-mode.md). Wait for the user to confirm approval in their Base Account, check `get_request_status(requestId)` once, then call `complete_x402_request(requestId)` to receive the JSON response.
- **Headless mode:** `initiate_x402_request` settles inline within the bound agent wallet's spend limit and returns the response directly. If refused (spend limit, disabled tool, insufficient Base USDC), report the refusal and stop — do not silently switch modes.

## Example Prompts

**"Who controls Steakhouse Prime USDC on Ethereum, and how much notice do depositors get?"**
1. Call `POST https://control.ampdat.com/mcp` with `search_covered_contracts` (`query: "Steakhouse Prime USDC"`) to confirm `0xbeef088055857739c12cd3765f20b7679def0f51`.
2. Call `get_control_state` (free) for that address.
3. Report the owner (`VaultV2Supervisor`), curator (3-of-9 Safe), sentinel, per-capability timelocks (distinguishing 0s vs 7-day vs `null` upstream delays), any pending queue items, `as_of.block`, and the link `https://control.ampdat.com/ethereum/0xbeef088055857739c12cd3765f20b7679def0f51`.

**"Pull the full evidence-backed control report and recent changes for `0x4ef53d2caa51c447fdfeeedee8f07fd1962c9ee6`."**
1. Call `probe_x402_response` on `GET https://control.ampdat.com/v1/ethereum/0x4ef53d2caa51c447fdfeeedee8f07fd1962c9ee6` to verify coverage and confirm the `$0.01 USDC` Base quote.
2. Tell the user the price and confirm they want to pay.
3. Call `initiate_x402_request` (`method: "GET"`, `url`, `maxPayment` from probe), walk through approval + `get_request_status` + `complete_x402_request` (or receive inline in headless mode).
4. Present the `control/v1` graph (including Safe signers and enabled modules), pending records with transaction hashes, and `as_of.block`.

**"Who can freeze, mint, or upgrade USDC on Ethereum?"**
1. Call `get_control_state` (free) on `0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48` (or read `https://control.ampdat.com/ethereum/0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48`).
2. List the proxy admin, owner, pauser, blacklister, and MasterMinter roles and holder kinds from the response, noting that onchain reads cannot see whether an offchain MPC wallet backs an EOA.

**"Check what is queued in Compound v3 USDC governance (chat-only surface when `control.ampdat.com` is not allowlisted)."**
1. Construct the free `GET` URL `https://control.ampdat.com/ethereum/0xc3d688b66703497daa19211eedff47f25384cdc3`.
2. Ask the user to open it or paste the URL back into chat per [../references/custom-plugins.md](../references/custom-plugins.md), or use Wallet MCP `probe_x402_response` + `initiate_x402_request` on `https://control.ampdat.com/v1/ethereum/0xc3d688b66703497daa19211eedff47f25384cdc3` if they want the paid machine-readable JSON directly.

## Risks & Warnings

- **`irreversible`:** x402 USDC payments on Base cannot be reversed once settled. Always run `probe_x402_response` first, verify the live price matches expectations (do not hardcode prices or `payTo` addresses), confirm with the user before calling `initiate_x402_request` in approval mode, and never pay silently on your own initiative.
- **Scope & interpretation guardrails:**
  - **Ethereum mainnet data only:** Covered contracts live on Ethereum mainnet (`eip155:1`), even though x402 settlement uses USDC on Base (`eip155:8453`). Never apply an Ethereum vault's control report to a Base or Arbitrum vault with the same name.
  - **Title search, not a rating:** Never describe a contract as "safe," "audited," or assign a score/grade. Report deterministic onchain facts only.
  - **Known blind spots:** Onchain state cannot tell whether an EOA is backed by an offchain MPC wallet, whether Safe signers are independent people, or what an undecoded Safe module does. Report `notice_s: null` as "not known," never "zero notice."

## Notes

- **Networks:** Data covers **Ethereum mainnet (`eip155:1`)** contracts; paid x402 settlement is **USDC on Base mainnet (`eip155:8453`)**.
- **Covered families (live):** MetaMorpho v1.0 & v1.1, Morpho Vaults V2, Compound v3 (6 markets + governance), 239 role-holding Safes, and 6 stablecoins (USDC, USDT, USDS, DAI, PYUSD, USD1). Check `GET /v1/coverage` for current counts.
- **Reference Ethereum mainnet addresses:**
  - Steakhouse Prime USDC (Morpho Vault V2): `0xbeef088055857739c12cd3765f20b7679def0f51`
  - Listing example vault: `0x2371e134e3455e0593363cbf89d3b6cf53740618`
  - Compound v3 USDC market: `0xc3d688b66703497daa19211eedff47f25384cdc3`
  - USDC token: `0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48`
- **Optional standalone MCP connector:** Users who also want Ampdat Control's tools registered directly outside Wallet MCP can connect `https://control.ampdat.com/mcp` (MCP Registry: `com.ampdat/control`).
- **Terms & documentation:** https://control.ampdat.com/terms · https://github.com/ampdat/control
