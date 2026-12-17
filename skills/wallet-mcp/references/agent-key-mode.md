---
title: "Local Agent Wallet"
description: "Create a self-custodial wallet with a brand-new private key the agent holds, ready to fund and already set up as a smart wallet, using the bundled helper script."
---

# Local Agent Wallet

Experimental. Use this when the user wants the agent to have **its own wallet** from a brand-new private key, with no sign-in on keys.coinbase.com and no person approving each transaction. It is EVM only: the wallet has no Solana address, so it can't hold, receive, send or swap anything on Solana. If the user wants Solana, say so before creating anything and offer the hosted agent wallet instead (see "Solana needs a hosted agent wallet" in `SKILL.md`). That includes a request to receive on Solana: offer the hosted agent wallet, never this wallet's EVM address, a Base funding link or a QR code (see "Receiving: the requested chain is binding" in `SKILL.md`). It needs a harness that can run commands (Claude Code, Cursor, Codex, or similar). Chat-only surfaces can't use it: direct the user to the standard Coinbase Wallet MCP setup instead (https://docs.cdp.coinbase.com/ai-agents/coinbase-for-agents/wallet-mcp#quickstart).

The key never leaves this machine: it's created here, kept in the OS keychain, and only signatures go to Coinbase Wallet MCP. Coinbase Wallet MCP prepares each operation, sets the wallet up on a new chain and waits for transactions to land; the helper script recomputes every hash from the operation before signing and Coinbase Wallet MCP submits what it prepared. The script refuses a wallet setup that isn't the pinned Coinbase Smart Wallet with this key as sole owner, or an operation with a wrong sender, unknown EntryPoint, zero chain ID, a self-call with calldata, a swap that approves a spender other than its own router, a `perps_deposit` that moves non-USDC, exceeds the requested amount, or targets a contract other than a pinned Relay depository, or a `predictions_deposit` that approves non-USDC, exceeds `amountUsd`, approves a spender other than its router, or calls an ERC-20 `approve`/`transfer`/`transferFrom` selector as its router call (the swap-service router address itself is not pinned). For Hyperliquid L1 perps actions (`perps_place_order`, `perps_modify_order`, `perps_cancel`, `perps_update_leverage`, `perps_update_isolated_margin`, `perps_enable_unified_account`), Coinbase Wallet MCP only sends the opaque `Agent.connectionId` hash, so the script checks the domain, schema, and per-tool round limit but cannot bind `connectionId` to the call arguments. Always compare the `signed` summary with what the user asked.

These checks cover what Coinbase Wallet MCP asks the script to sign. They don't limit the agent. The OS keychain returns the key, with no prompt, to any command that runs as this user. So anything that runs shell commands as the agent, including a prompt injection, can read the key and sign without the script. Fund the wallet only with an amount the user is willing to lose.

## How to behave

- **Do the work, don't ask.** When the user asks for a wallet with a new key, run the steps below to the end and then report. Don't ask for confirmation between steps (the exceptions are the sandbox question in step 2 of "Create the wallet", the naming question, funding wait and price confirmation in "Name the wallet", and the starter tasks and cost confirmations in "After the first funding"). Before creating the wallet, ask at most the one optional nickname question in step 2 of "Create the wallet" (never wait on it: Coinbase Wallet MCP names the wallet otherwise), and don't stop before the smart-wallet setup: it's part of creating the wallet, it's free, and it only lets this address act as a Coinbase Smart Wallet.
- **Don't show code.** Never write your own signing or HTTP code for this mode, and don't paste commands, JSON or script output into the chat (the one exception is naming the `create` command in the sandbox question in step 2 of "Create the wallet"). Use only the helper script, and tell the user the results in plain words. **Do not delegate wallet creation to a subagent (especially a background subagent)** — run `create`, `funding-link`, and the read-only Basename/ENS checks directly in the main conversation so the summary, both verbatim disclaimers, and the `AskUserQuestion` naming prompt all happen in one uninterrupted turn.
- **Keep replies short and plain.** Follow "Talking to the user" in `SKILL.md`: two or three short lines on what happened and what the user should do next. Unless the user asks for technical details, don't mention "EIP-7702 delegation", "smart-wallet setup", "EntryPoint", "paymaster", "UserOperation", the script's field names (`uri`, `qrUrl`, `requestId`, `idempotencyKey`, `signed`, `signInNotice`) or full `0x` hashes. Say "your wallet is set up on Base" and "transaction link" instead. This never shortens or replaces the disclaimers and warnings below: show them in full.
- **Never reveal the key.** The script never prints it. Don't read it from the keychain yourself.
- **Don't install the skill or edit harness settings yourself.** If `scripts/agent-wallet.mjs` isn't already installed locally in the user's skills folder, stop immediately and give the user the install command (`npx skills add coinbase/agents --skill wallet-mcp`) and sandbox setup below to run once, then continue on their next message.

## The helper script

`scripts/agent-wallet.mjs` in this skill's folder (Node 18+, self-contained with zero runtime dependencies — no `npm install` needed). Every command prints one JSON object with `ok` and either results or an `error` written for the user. If `node` 18+ isn't available (missing or older than 18), don't install Node silently or write a workaround: ask the user first (with your harness's multiple-choice question tool if it has one, such as `AskUserQuestion` in Claude Code) whether to let you install Node 18+, install it themselves (https://nodejs.org), or switch to the standard Coinbase Wallet MCP setup — only install Node with their approval, and only fall back to standard Coinbase Wallet MCP if they choose it.

| Command | What it does |
|---|---|
| `node <skill-dir>/scripts/agent-wallet.mjs create [--name "<wallet name>"] --src <source>` | Creates the key, stores it in the OS keychain, logs in, completes the Base smart-wallet setup, and returns the address, the wallet's `name` and `baseSetup` (`live`, or `pending` when the setup was sent but its answer was lost or it has not landed yet: the wallet still works, and the first operation on Base completes the setup). `--name` (optional, 1 to 40 printable characters) names the wallet; without it Coinbase Wallet MCP picks a friendly two-word name. `--src` is the Coinbase Wallet MCP source (see step 2 of "Create the wallet"); the script saves it and adds it to every request it sends to Coinbase Wallet MCP. |
| `node <skill-dir>/scripts/agent-wallet.mjs address` | Read-only: returns the wallet's `address` from the local session without reading the private key or calling the server. |
| `node <skill-dir>/scripts/agent-wallet.mjs tools [tool]` | Read-only: lists available Coinbase Wallet MCP tools with their descriptions and argument schemas (`inputSchema`), or just the named tool. Never signs an operation. |
| `node <skill-dir>/scripts/agent-wallet.mjs funding-link [chain]` | Read-only: gets a funding page for the wallet (defaults to `base`) and opens it in the user's browser. On Base it's a one-time wallet.coinbase.com page for buying with a card or bank (it expires after about 10 minutes and works once); otherwise, or when that isn't available, it's the deposit QR page. Returns `opened` (whether the browser opened), `url` (the page, to share when `opened` is false), `address` (the wallet the page funds) and the `fund` result with the deposit payment link (`uri`) and QR link (`qrUrl`) of its `crypto_receive` rail. It opens only wallet.coinbase.com funding pages, never any other URL. Never signs an operation or moves funds. If Coinbase Wallet MCP asks for a signature, it stops. It logs in again first (to get the one-time page), as `call` does when the session has expired. |
| `node <skill-dir>/scripts/agent-wallet.mjs call <tool> '<json args>'` | Calls any Coinbase Wallet MCP tool, logging in again by itself when needed. For user-op writes (`send`, `swap`, `send_calls`, `perps_deposit`, `predictions_deposit`), pass a unique `idempotencyKey` (UUID) in the JSON args and reuse it on any retry; the script signs what Coinbase Wallet MCP asks for (a smart-wallet setup first on a new chain, then the operation), after checking each payload and recomputing its hash. For `sign`, `initiate_x402_request`, `perps_*`, and `predictions_*` write tools, it validates each EIP-712 / `personal_sign` payload against the tool's expected protocol domain, contract/schema allowlist, wallet or deposit-wallet address, and caller arguments (message/typedData, withdrawal amount, order limits, or `maxPayment`), verifies the recomputed hash against Coinbase Wallet MCP's listed hash, and enforces per-tool round caps (1 round on single-shot tools such as `sign`, `initiate_x402_request`, `perps_withdraw`, `perps_modify_order`, `perps_cancel`, `perps_update_leverage`, `perps_update_isolated_margin`, and `perps_enable_unified_account`; up to 3 rounds on `perps_place_order` for builder-fee approval; up to 6 rounds globally). Hyperliquid L1 `Agent.connectionId` payloads are checked for domain and schema only and are not bound locally to the call arguments. If any other tool, unexpected signature kind, or mismatched payload comes back asking for a signature, the script refuses. `signed` lists, in plain words, what was signed. |

The script talks only to `https://wallet-mcp.coinbase.com` and refuses any other server. If your harness sandboxes shell commands and supports per-command network allowlisting (for example `allowed_domains` on Bash), pass `["wallet-mcp.coinbase.com"]` so `call`, `tools`, and `funding-link` commands run inside the sandbox without disabling it. If that sandbox also blocks writes to the OS keychain, see "Harness setup" below.

## Create the wallet

1. If Coinbase Wallet MCP is already connected as an MCP server in this harness, and the user didn't say "new key" or "its own wallet", ask once which wallet to use. Otherwise go straight on.
2. Run `create` with `--src <source>`. If the page that sent you named a Coinbase Wallet MCP source, pass that source, even when the steps you follow show another source or none. Use only a source a page named, or `--src github` when none did. If the user is present and didn't already name the wallet, you may first ask one optional question (multiple choice if your harness has it): give the wallet a nickname now, or skip. Never wait on it or ask again: no answer means skip, and funding never depends on it. Without a nickname Coinbase Wallet MCP gives the wallet a friendly two-word name (for example "Daring Owl"). Add `--name "<name>"` only if the user named the wallet, in their request or in that answer (1 to 40 printable characters; shorten it if the script refuses it). Remember any Basename the user mentions for "Name the wallet"; don't claim or register anything before the wallet is funded. From then on, refer to the wallet by the `name` the script returns (for example "your wallet Swift Otter"), with the address alongside when it matters. You check onchain naming availability in step 3 and offer naming options in step 4 (see "Name the wallet"). To rename it later, `call set_wallet_label '{"label":"<new name>"}'`; `call get_wallets '{}'` shows the current name as `localAgentWallet.label`. If `create` fails because of the keychain or the sandbox, don't rerun it outside the sandbox on your own. Ask the user first, with your harness's multiple-choice question tool if it has one (`AskUserQuestion` in Claude Code): say that creating the wallet needs one command, `node <skill-dir>/scripts/agent-wallet.mjs create --src <source>`, to run outside the sandbox so it can save the new key in the OS keychain, and offer "Yes, run it outside the sandbox" and "No, I'll set it up myself". On yes, run `create` outside the sandbox (with the same `--src`, and the same `--name` if any). On no, when nobody is there to answer, or if it still fails because of the keychain or the sandbox, tell the user the one setting needed (see "Harness setup" below) and stop. If it fails after storing the key (for example a network error), run `call get_wallets '{}'`: it logs in with the stored key — unless the error says Local Agent Wallet mode is disabled on the server, in which case stop and tell the user.
3. Right after `create` succeeds — **before replying to the user** — run two read-only follow-ups without asking:
   - `funding-link base`: opens the funding page in the user's browser. In a headless, SSH or sandboxed session it can't open a browser and returns `opened: false`; that's fine, share `url` instead.
   - Steps 1–2 of **Name the wallet** below (make the slug from the returned wallet `name` and check Basename availability/price + ENS status), then continue to step 4 of **Create the wallet**.
4. In the **main conversation**, reply with all of the following in plain words (no JSON, no command output, no field names) **and immediately ask the naming question in the same turn**:
   - the wallet's name and its new address, in full, so the user can copy it;
   - that it's ready to use on Base (setup fee covered by Coinbase) and works on Ethereum and other supported networks (don't describe the setup itself);
   - how to fund it: if `opened` is true, that the funding page is open in their browser; if it's false, the `url` link (written out in full so it also works in a terminal) to open themselves. Ask them to check that the page shows this wallet's `address` before paying. When `funding-link` falls back to `fund`, also include the `crypto_receive` option's QR page (`qrUrl`, written out in full as a link) and payment URI (`uri`, which starts with `ethereum:` and opens only in a wallet app, as copyable text — never as a link). Suggest some ETH on Base for network fees plus any USDC the agent should use, and remind the user to fund the wallet only with an amount they are willing to lose;
   - both disclaimers below, verbatim (do not paraphrase or omit either):

     > By using the Coinbase Wallet MCP, you agree to the [Coinbase Wallet Terms of Service](https://wallet.coinbase.com/terms-of-service). Coinbase Wallet MCP provides access to plugins that are built by third parties, not Coinbase. Coinbase doesn't operate, endorse, or audit them, and isn't responsible for the protocols you interact with. Swap and network fees may apply; ask your agent for fee details. Transactions are irreversible — always review before approving.

     > Your agent controls this wallet's private key. Coinbase Wallet MCP does not store, secure, or recover it. Anyone who gets the key can move your funds. If the key is lost and you have no backup, you can permanently lose access. Before funding, check how your agent stores the key and how you can recover it. Never paste the key into chat or share it.

   Bad (don't do this):

   > `{"ok":true,"address":"0x3f5c…","delegation":{"type":"eip7702","entryPoint":"0x0000…"},"sponsored":true}` Completed EIP-7702 delegation to the Coinbase Smart Wallet implementation via a paymaster-sponsored UserOperation.

   Good (followed by both disclaimers above, in full):

   > Created your wallet — it's ready to use on Base (Coinbase covered the setup fee) and works on Ethereum and other supported networks. Add USDC on Base to get started, plus a little ETH on Base for network fees (for example 0.0005 ETH). Only add an amount you're willing to lose.
   >
   > Send them on Base to your wallet address: `0x…` (the full address)
   >
   > Or open this page and scan the QR code with a wallet app: https://… (the full link)
   >
   > Payment link for a wallet app: `ethereum:…`

   - **In this same turn (do not end your turn before asking)**, ask the naming question from step 3 of **Name the wallet** below using your harness's multiple-choice question tool (`AskUserQuestion` in Claude Code) or a numbered list if your harness has no question tool. Only skip asking when running completely unattended with no user present.

## Name the wallet

The wallet already has a name from step 2, so this never blocks: if nobody is there to answer, or the user ignores the question or says no, keep that name and carry on.

1. **Make the onchain slug** from the name: first strip a trailing `.base.eth` or `.eth` (any case), so `alice.base.eth` and `alice.eth` both give `alice`, then lowercase it, turn spaces and underscores into `-`, drop anything other than `a`–`z`, `0`–`9` and `-`, collapse repeated `-` and trim `-` from both ends. For example "Daring Owl" becomes `daring-owl`. The local label keeps the name exactly as the user wrote it (suffix included); only the onchain names use the slug. Always show the resulting `<slug>.base.eth` and `<slug>.eth` in full in the options, so the user sees the exact onchain names even when the slug differs from what they typed. If the slug is empty or shorter than 3 characters, show both onchain names as unavailable.
2. **Check both onchain names** (read-only: no signing, no payment; if either check fails, never skip step 3 — still ask the naming question and mark the failed check as "couldn't check"):
   - **Basename** (`<slug>.base.eth`): load the `basenames` plugin (`call describe_app '{"id":"basenames"}'` if `search_apps` lists it, otherwise `plugins/basenames.md`, as described in "Loading referenced files" in `SKILL.md`) and, following it, read whether the name is available and its price for one year with `call chain_rpc_request` on `base`.
   - **ENS** (`<slug>.eth`): no allowlisted plugin registers ENS names in Local Agent Wallet mode, so only check it. Try to resolve `<slug>.eth` with a read-only lookup, for example `call get_portfolio '{"address":"<slug>.eth"}'`. If it resolves to an address, it's taken. Only a clean not-found result (the lookup succeeded and the name doesn't resolve) means it may be available, to be confirmed when registering. Any error (for example the server rejects addresses that aren't the user's, or a network or server error) means you couldn't check it: never call it "may be available" then.
3. **Ask one question** with your harness's multiple-choice question tool if it has one (`AskUserQuestion` in Claude Code), otherwise as a numbered list, and say they can also type a different name:
   1. **Local label "<name>"**: free and off-chain, only the user and the agent see it. Always available, even when the onchain names below aren't.
   2. **Basename `<slug>.base.eth`**: an onchain name on Base that others can send to, about `<price>` ETH for one year plus network fees, paid from this wallet once it has ETH on Base. If `claim_free_basename` is listed in this session's tools (`tools claim_free_basename`), offer it as a **free Basename** instead: free for one year (no price, no network fee), claimed once the wallet is funded; the paid option stays available if the free claim isn't. If it isn't available, show it plainly as unavailable (for example "`daring-owl.base.eth` is taken") instead of offering it. If the lookup failed, show the name with no price and mark it `"couldn't check"` (never invent a price or call it taken).
   3. **ENS `<slug>.eth`**: an onchain Ethereum name, registered by the user in the ENS app, not by the agent (see step 5). Always show its status from step 2: "may be available", "taken, not available" or "couldn't check".

   Good (as a numbered list):

   > Your wallet is called Daring Owl. Want to keep that name?
   >
   > 1. Local label "Daring Owl" (free, only you and I see it)
   > 2. Basename daring-owl.base.eth (about 0.001 ETH for a year, paid from this wallet once it has ETH on Base)
   > 3. ENS daring-owl.eth: taken, not available
   >
   > Or type a different name.
4. **If the user types a different name** instead of picking an option, that exact text becomes the new name (1 to 40 printable characters after trimming spaces; if it's longer, ask them to shorten it). Make its slug, check both onchain names again (steps 1 and 2) and ask again with the new options: the local label with their exact text, the Basename and the ENS name. Don't set anything until they pick. Do this every time they type a new name.
5. **When they pick:**
   - **Local label**: if it's the wallet's current name, there's nothing to do. Otherwise `call set_wallet_label '{"label":"<name>"}'`. This works for any name, including one whose Basename or ENS name is taken. Confirm in one line ("Your wallet is now called <name>.").
   - **Basename**: it needs ETH on Base. If `call get_portfolio '{}'` shows the ETH on Base doesn't cover the price plus network fees, say how much more to add (the funding link from step 3 of "Create the wallet", or `funding-link base` again if it expired) and ask them to tell you once it's funded; don't try to register. Then:
     - Give the user the notice `references/plugins.md` lists for the plugin (or the one `describe_app` returns), as `SKILL.md` requires before acting.
     - Following the plugin, read the availability and price again, tell the user the price and confirm before paying. No spend limit applies to this wallet, so their confirmation is the only check. If it's now taken or they decline, offer the local label with that name, or another name (step 4).
     - Register it with `call send_calls`, as the plugin describes, with a new `idempotencyKey` (reuse it on any retry), and check that `signed` matches.
     - Make sure the registration confirmed: if `send_calls` returned pending or outcome unknown, check `call get_request_status '{"requestId":"…"}'` until it confirms or fails. If it reverts or fails, don't set the `.base.eth` label; tell the user the registration didn't go through (with the transaction link if there is one) and offer the local label or another name (step 4).
     - Only once it has confirmed, set the local label to the new name with `call set_wallet_label '{"label":"<slug>.base.eth"}'`, then tell the user in one line that `<slug>.base.eth` now points to their wallet, with the transaction link.
   - **Free Basename** (only when `claim_free_basename` is listed): it needs the wallet funded first, so continue with "After the first funding"; never hold up the funding link for it. Then:
     - `call claim_free_basename '{"name":"<slug>"}'`. It checks eligibility and returns `approval_required` with `claim`, `termsText` and an `approval` object; nothing is prepared or signed. Show the user the full name, the wallet address and `termsText` in plain words and ask them to approve. Never approve on their behalf, and don't continue without an explicit yes.
     - Only after an explicit yes, `call claim_free_basename '{"name":"<slug>","approval":<the approval object, unchanged>,"idempotencyKey":"<new unique value>"}'` (reuse the same key on any retry). The script signs only that approved claim and refuses anything else. Check that `signed` describes it.
     - If it is refused (the name is taken, the wallet isn't eligible or funded, or claims are unavailable), say so plainly and offer another name, the paid Basename, the local label, or skip. Never retry with a paid registration on your own.
     - Make sure it confirmed: check `call get_request_status '{"requestId":"…"}'` until `basenameCheck` is `verified` (it may say `pending` for a short while). If the outcome is unknown, check status later; never submit a second claim while uncertain. Only after explicit rejection may you preview again with fresh approval and a new key. If it reverts or `basenameCheck` is `mismatch`, don't set the `.base.eth` label; tell the user.
     - Once verified, `call set_wallet_label '{"label":"<slug>.base.eth"}'` and tell the user in one line that `<slug>.base.eth` is theirs for a year and points to this wallet, with the transaction link.
   - **ENS**: Coinbase Wallet MCP can't register ENS names from a Local Agent Wallet yet, so don't build the calls yourself or use another plugin or `send_calls` for it. Tell the user plainly that this step is outside Coinbase Wallet MCP: they can register `<slug>.eth` themselves in the ENS app (https://app.ens.domains) from a wallet they control on Ethereum, and set its address to this wallet's address so it points here. Offer to set "<name>" as the local label meanwhile.
   - **An unavailable name**: say it's taken and offer the local label with that exact name, or another name (step 4).

## After the first funding

Do this in the conversation where you created the wallet, when the user comes back and says it's funded ("done", "funded", "sent it", "paid" or similar).

1. **Check the balance, never assume it.** Run `call get_portfolio '{}'` and report in one line what the wallet actually holds, for example "Your wallet Daring Owl now has 20 USDC and 0.0005 ETH on Base." Never repeat the amount the user said they sent or the funding page showed, and never say a payment or purchase went through unless the balance shows it.
2. **If the funds don't show yet**, don't say it's funded and don't show the starter tasks. Say plainly that you don't see the funds yet, and give the next step: card and bank purchases can take a few minutes, so ask the user to tell you when to check again; ask them to check they paid this wallet's address (in full); or offer a new funding page with `funding-link base` (each one expires after about 10 minutes and works once). If a token the user sent is missing, confirm it with a read-only `call chain_rpc_request` on that chain before saying it hasn't arrived. If `get_portfolio` fails, say you couldn't check the balance right now and offer to try again; don't guess.
3. **Finish what was waiting for funds first.** If an onboarding step was waiting for funds (for example a Basename or free Basename the user picked in "Name the wallet"), continue it now, with its own price check or approval. Offer the starter tasks once it's done or the user skips it.
4. **Offer the starter tasks once.** Once the balance shows funds, show this, word for word:

   > To get started, try one of these. I’ll tell you what each one costs:
   >
   > 1. Analyze a recent IPO filing and summarize the risks.
   > 2. Draft a 30-second marketing video script for my product.
   > 3. You have $5 for data. Spend it however you need to tell me which tokens gained the most holders this week.
   > 4. Find three ways to grow sales for a small online store.
   >
   > Or tell me what you’d like to do.

   Offer it only this once, in this onboarding conversation. Don't offer it on later balance checks or top-ups, in later conversations, or again if the user ignores it; show it again only if the user asks. If the user's message already asks for something, do that instead. Showing the list, or the user picking from it, never authorizes a payment.
5. **When the user picks** a number (1 to 4), one of the tasks in their own words, or their own task, handle it like any other request:
   - **Prefer free sources.** Use your own tools and free public sources where they can do the job; then say it's free and do it.
   - **Say what it costs and ask first.** Before anything that costs money, tell the user what it is, what it costs (per step and the total you expect), and wait for their explicit yes. Ask again before any cost outside what they agreed to.
   - **Respect limits.** A budget the user gives (such as the $5 in task 3) is a ceiling for the whole task, not a target. Stay within it, any spending limits that already apply, and the wallet's balance; stop and ask before going over.
   - **Report what you actually spent**, from the results rather than the quoted price. If an outcome is unclear, say so and check `call get_portfolio '{}'` before spending again.
   - **Fall back honestly.** If a paid option isn't available or doesn't work, tell the user plainly that nothing was spent, and offer to do the task with free sources or to stop. Never work around it another way.

## Use the wallet

Call tools through `call`. Run `tools` (or `tools <tool>`) first if unsure of a tool's description or arguments. Examples:

- Balance: `call get_portfolio '{}'`
- Send: `call send '{"recipient":"0x…","amount":"0.001","asset":"ETH","chain":"base","idempotencyKey":"<uuid>"}'`

For a send, report in one line the amount, token, recipient, chain and a link to the transaction (or the shortened hash). Show the recipient address in full unless the user supplied that exact address in this conversation (in which case you may shorten it to `0x1234…abcd`) or used a name like `alice.base.eth` — because agent-key mode signs without an approval prompt, the send report is the user's chance to verify the destination and spot lookalike addresses. Example: "Sent 0.001 ETH to `0x…` on Base. [View transaction](https://…)." The agent's account pays the network fee; on chains other than Base it needs that chain's native token (for example POL on Polygon). A send on a new chain first sets the smart wallet up there (free); the script signs that too and continues. Don't mention that setup to the user unless they ask. Before reporting, check that `signed` describes what the user asked for; if it doesn't, say so.

A native plugin's write (for example lending on Moonwell or Morpho) follows the plugin's instructions and ends in a `call` of `send_calls`, `send` or `swap` with a new `idempotencyKey`, after the user approves the exact action (see the mode rule under "Plugins" in `SKILL.md`). Then check the outcome as "Batched contract calls" in `SKILL.md` says.

If a user-op write (`send`, `swap`, `send_calls`, `perps_deposit`, `predictions_deposit`) says the outcome is unknown (for example after a gateway error), never start a new operation with a new `idempotencyKey` for the same purpose: that is how a payment goes out twice. Check `call get_request_status '{"requestId":"…"}'`, then repeat the same call with the same `idempotencyKey`: within 24 hours Coinbase Wallet MCP returns the pending request, the next step or the result, and never runs the operation twice. After 24 hours the key expires, so check the wallet's recent transactions before acting again. The other write tools take no `idempotencyKey`, and calling one again prepares a new request. After an unknown outcome on `initiate_x402_request`, don't pay again for the same purchase: check the wallet's recent transactions and ask the user first. On a `perps_*` action, check the account (positions, account summary, resting orders) before calling it again. `sign` and the other `predictions_*` tools can be run again: Coinbase Wallet MCP sends nothing for them itself. If a result says the setup is still pending, wait a few seconds and repeat the same call with the same `idempotencyKey` (the result shows it); do the same to retry after any other error. The script already retries a sign-in that hits a brief server or network error; if the error says to wait a minute, wait a minute first.

If a result includes `signInNotice`, the script couldn't keep its sign-in, so every command signs in again. Carry on, and tell the user once, in plain words, that allowing the script to run outside the sandbox (see "Harness setup") makes longer tasks faster and more reliable. Don't change the harness settings yourself.

## Harness setup

Creating a new wallet (`create`) writes the key to the OS keychain, which sandboxes may block. Later `call`, `tools`, and `funding-link` commands can run inside a sandbox that allows network access to `wallet-mcp.coinbase.com`, but if that sandbox blocks writes to the keychain, the script can't keep its sign-in and every command signs in again. That's slower, a sign-in can fail now and then, and one network gets only a few sign-ins a minute, so multi-step work such as a plugin's workflow can stall. For that work, use the allowlist below. Because the script runs with access to the key, install this skill in your harness's user-level skills folder (outside any project directory the agent can write to), never inside a project folder. If your harness sandboxes shell commands and blocks `create` or writes, allowlist `<skill-dir>/scripts/agent-wallet.mjs` outside the sandbox rather than disabling the sandbox as a whole. Without the allowlist, the agent asks the user before it runs `create` outside the sandbox, so unattended runs need the allowlist.

**Claude Code example (`~/.claude/settings.json`):**

```json
{
  "permissions": {
    "allow": [
      "Bash(node ~/.claude/skills/wallet-mcp/scripts/agent-wallet.mjs *)"
    ]
  },
  "sandbox": {
    "excludedCommands": [
      "node ~/.claude/skills/wallet-mcp/scripts/agent-wallet.mjs *"
    ]
  }
}
```

Run the script with that exact path so the rule matches. Don't edit the script; if it's missing or changed, reinstall the skill instead.

The script runs on macOS, Linux, and Windows. On macOS it uses the built-in `security` keychain CLI; on Linux it needs `secret-tool` with an unlocked Secret Service keyring such as GNOME Keyring or KWallet (it won't use the kernel keyring, which forgets keys on reboot); on Windows it encrypts entries with Windows DPAPI (`CurrentUser` scope) under `%LOCALAPPDATA%` via PowerShell. If no secure store is available, the script stops instead of saving the key in plaintext. It talks only to `https://wallet-mcp.coinbase.com` and refuses any other `WALLET_MCP_BASE`.
