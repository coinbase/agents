# Bundle: Launch a business

Read this file only when the user picks "Launch a business" or asks for a matching goal (register a domain, build or host a website). Follow "Goal-oriented bundles" in `SKILL.md` for shared wallet-mode, connection, probing and safety rules.

**Bundle rule:** **Free first.** Draft names, copy and the site itself (HTML, CSS, JavaScript) in the conversation at no cost. Only registration and hosting need paid x402 calls. **A domain registration can't be undone.**

## Register a domain

1. **Draft name concepts (free).** Brainstorm business and domain name concepts with the user in the chat to build a shortlist — don't lock in a final name until availability is checked.
2. **Check availability (with optional registrar suggestions).** Search `search_x402_services` (for example `query: "register domain"`). A known x402 registrar is **StableDomains** (USDC on Base); its paid endpoints are listed at `https://stabledomains.net/.well-known/x402` (the x402 Bazaar lists only its drops feed, so a search may not show them):
   - `GET https://stabledomains.net/api/v1/availability/bulk`: cross-check availability for the shortlisted name concepts (about $0.10).
   - `GET https://stabledomains.net/api/v1/suggest/bulk` **(optional)**: registrar-generated domain suggestions only if the user wants more ideas beyond free brainstorming (about $0.02).
   - `POST https://stabledomains.net/api/v1/register`: registration (returns exact price before paying).
3. **Pick the final name, confirm and register.** Review the available candidates with the user so they pick the actual name to register. Probe the registration call, confirm the exact domain, years and price (and note that registration can't be undone), then pay after an explicit yes.

## Build and host a site

1. **Build the site (free).** Write the landing page (HTML, CSS, JavaScript) in the conversation first and show it to the user for changes.
2. **Find hosting.** Search `search_x402_services` with `curatedOnly: true` first (for example `query: "deploy static site"` or `"launch site"`), then without it if nothing fits. Don't invent hosting endpoints.
3. **Confirm and deploy.** A curated option today is **StableUpload**, `https://stableupload.dev/api/site` (about $0.005 on Base), which buys an upload slot for a zip archive served as a static site. Probe it, confirm the hosting terms and cost (and note whether DNS/domain connection must be done manually), then pay after an explicit yes.
