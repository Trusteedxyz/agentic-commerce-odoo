**English** | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md)

# Trusteed Agentic Commerce for Odoo

[![CI](https://github.com/Trusteedxyz/agentic-commerce-odoo/actions/workflows/ci.yml/badge.svg)](https://github.com/Trusteedxyz/agentic-commerce-odoo/actions/workflows/ci.yml)

Check your store first: <https://trusteed.xyz/en/audit> · Agencies and integrators: <https://trusteed.xyz/en/partners>

AI agents can now shop for people. This addon lets you decide what an agent may do in your Odoo store, and keeps a signed record of what it did where a receipt is issued.

Trusteed never holds your money and never sees card numbers: the addon does not process payments with real money, and your own Odoo payment methods stay as they are. The addon is free.

## What you get

- **Your rules, checked when an order is confirmed.** Set limits such as a maximum order amount, blocked countries, blocked categories and business hours, and decide which agents may buy. When an order is confirmed, the addon asks Trusteed to check your rules; a blocked order is refused.
- **Signed receipts, where one is issued.** A Trust Receipt is signed by Trusteed and any later change to it is detected. Whether a receipt is issued depends on how the purchase was made. The receipts issued are listed under **My Sales → AI Sales**. When you post a customer invoice or credit note, the addon asks Trusteed for the receipt of that order and, if there is one, attaches it to the invoice. A receipt is a verifiable record of what was done and of what your rules decided. It is not a qualified electronic signature or timestamp, so on its own it is not ready-made evidence for a bank or a court.
- **A view of agent activity.** See which agents came, what they bought and how often, and block or allow a specific agent. Some figures appear only when Trusteed has the data; when a figure cannot be measured, the panel says "not measured".
- **A check of what agents actually see.** **Agent Readiness** compares what your store advertises with what it actually answers, and says what could not be checked and why. It has three independent views (what others say, what you promise against what you do, what we've observed) and never merges them into a single score.

### Where each part stands

| State                      | What                                                                                                                                                                                                        |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Available                  | **Agent Readiness**                                                                                                                                                                                         |
| With guided support        | Rules at order confirmation (the latest version has not yet been verified on a real Odoo), signed receipts (list and attachment to invoices), delivery and credit-note events, optional PayPal account sync |
| In testing                 | Signature verification for agent requests (`verify-agent-signature`; on Odoo 18 it can only be reached from code)                                                                                           |
| In testing (no real money) | Payments that an agent settles itself through Trusteed (x402)                                                                                                                                               |
| Planned                    | Starting ACP and AP2 payments from this addon (`dispatch-payment-acp`, `dispatch-payment-ap2`); the `sign-trust-receipt` tool                                                                               |

## Screenshots

| Trust Center                                     | My Sales → My Orders                             | My Sales → AI Sales                               |
| ------------------------------------------------ | ------------------------------------------------ | ------------------------------------------------- |
| ![Trust Center](screenshots/01-trust-center.png) | ![My Orders](screenshots/02-my-sales-orders.png) | ![AI Sales](screenshots/03-my-sales-ai-sales.png) |

| My Sales → Keys                           | My Sales → Audit                            | Settings                                 |
| ----------------------------------------- | ------------------------------------------- | ---------------------------------------- |
| ![Keys](screenshots/04-my-sales-keys.png) | ![Audit](screenshots/05-my-sales-audit.png) | ![Settings](screenshots/06-settings.png) |

| Quick Setup Wizard                                           | Agent Readiness                                        |
| ------------------------------------------------------------ | ------------------------------------------------------ |
| ![Quick Setup Wizard](screenshots/07-quick-setup-wizard.png) | ![Agent Readiness](screenshots/08-agent-readiness.png) |

When a purchase goes through Trusteed's MCP checkout and the receipt is issued, it is a signed record in which any later change is detected (JWS Ed25519, without a qualified timestamp). It is listed under **My Sales → AI Sales**. Signing keys and an audit log are in the same **My Sales** menu, and the **Trust Center** screen shows your store's overall trust score. A receipt does not show who the agent or the buyer is. Purchases made over other routes are measured separately.

## Features

Trusteed brings a Trust Center, a signed-receipts ledger and 5 native agentic tools together in a single Odoo addon.

- Trust Center: store trust score, signed trust receipts, signing keys, audit log.
- My Sales: orders, AI-agent sales, signing keys and audit log, all in one menu.
- Agent Readiness: its own menu entry, described in [The agent readiness dashboard](#the-agent-readiness-dashboard).
- 5 native AI tools exposed via `ir.actions.server` (`usage='ai_tool'`): `sign-trust-receipt`, `verify-agent-signature`, `dispatch-payment-acp`, `dispatch-payment-x402`, `dispatch-payment-ap2`. Only some can be used today, see [Native AI tool status](#native-ai-tool-status).
- Sale order trust badge: reserved. It is not shown in this version (it is not calculated yet).
- Receipt auto-attachment: when you post a customer invoice or credit note, the addon asks Trusteed for the signed receipt of that order and, if one exists, attaches it to the invoice.
- Multi-company support: it re-bootstraps silently and shows a toast when the active company changes.
- Quick Setup wizard: a 4-step onboarding flow that connects your Odoo instance to Trusteed.
- Fail-closed defaults: SSRF-guarded outbound calls, HTTPS only, and enforcement that never silently allows an agent order when misconfigured.

### Native AI tool status

All five tools are registered on install. Toggles live under **Settings → Trusteed**; the three payment tools are off until you turn them on.

| Tool                     | Default | State today                                                                                                                                                                                            |
| ------------------------ | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `verify-agent-signature` | on      | **In testing**: Trusteed's backend checks the RFC 9421 signature; not yet verified on a production Odoo installation; on Odoo 18 the tool can only be reached from code                                |
| `dispatch-payment-x402`  | **off** | **In testing (no real money)**; opt-in, you enable it yourself                                                                                                                                         |
| `dispatch-payment-acp`   | **off** | **Planned**: the addon cannot start an ACP payment today. Calling the tool always ends in an error that says so, even when the toggle is on. ACP payments themselves are in testing (no real money)    |
| `dispatch-payment-ap2`   | **off** | **Planned**: no backend is deployed yet, so the tool always reports itself unavailable, whatever the toggle says                                                                                       |
| `sign-trust-receipt`     | on      | **Planned**: no backend is deployed yet, so the tool always reports itself unavailable, whatever the toggle says. Receipts are still issued by the checkout and readable under **My Sales → AI Sales** |

Turning a toggle on never makes a tool without a deployed backend usable. The toggle only keeps your preference for when that backend ships.

**Tool discovery.** `usage='ai_tool'` is fully supported by Odoo's AI App on **Odoo 19.0**. On the Odoo 18.x series this addon targets, the field exists but the AI App discovery UI may not surface these actions. They stay callable programmatically (`env.ref(...).run()`). Only members of the Trusteed Administrator group can call them.

## Compatibility

| Component  | Supported                                                                                               |
| ---------- | ------------------------------------------------------------------------------------------------------- |
| Odoo       | 18.0                                                                                                    |
| Deployment | Odoo.sh or on-premise; **not** available on Odoo Online (SaaS), which blocks custom third-party modules |

## Requirements

- Odoo 18.0, on Odoo.sh or an on-premise installation
- A Trusteed account ([sign up free at trusteed.xyz](https://trusteed.xyz))
- Odoo apps (installed automatically as dependencies): `base`, `web`, `mail`, `sale`, `account`, `stock`, `sale_stock`
- Python package `cryptography`: declared in the manifest's `external_dependencies`, and Odoo refuses to install the addon without it. It's used for Ed25519 verification of the rules snapshot and of agent tokens, and for RFC 8785 JCS canonicalization. Install it with `pip install cryptography` on the Odoo host (Odoo.sh: add it to your `requirements.txt`).

## Installation

### Manual install

1. **Download the installable `.zip`** from the latest GitHub Release:
   [**⬇ Download the latest release**](https://github.com/Trusteedxyz/agentic-commerce-odoo/releases/latest).
   The `.zip` asset is attached to that release. Older versions are on the
   [Releases page](https://github.com/Trusteedxyz/agentic-commerce-odoo/releases).
2. Extract it into your Odoo `addons_path`. The extracted folder must be named `trusteed`, the addon's technical name.
3. Restart Odoo: `systemctl restart odoo` (or equivalent for your deployment).
4. In the Odoo Back Office: **Settings → Activate developer mode**.
5. **Settings → Apps → Update Apps List**, then search for "Trusteed" and click **Install**.
6. Open the new **Trusteed** menu. The Quick Setup wizard opens automatically.

**Updating an existing install:** after replacing the folder with the new version, restart Odoo and update the module (**Apps → Trusteed → Upgrade**, or `-u trusteed`). Without this step Odoo keeps showing the previous panel.

### From source (build the zip yourself)

```bash
git clone https://github.com/Trusteedxyz/agentic-commerce-odoo.git
cd agentic-commerce-odoo
bash bin/build-zip.sh   # outputs dist/trusteed-agentic-commerce-odoo-<version>.zip
```

### Docker / local dev

To try the addon in Docker, run any standard Odoo 18 container (see the [official Odoo image](https://hub.docker.com/_/odoo)) and mount the extracted `trusteed` folder into a path listed in that container's `addons_path`.

Then in Odoo: **Settings → Apps → Trusteed → Install**.

## Configuration

The Quick Setup wizard (**Trusteed → Quick Setup**) walks through the whole flow:

1. **Welcome**: confirms prerequisites (a Trusteed account and outbound HTTPS from the Odoo host).
2. **Connect**: opens the Trusteed Portal at [trusteed.xyz/dashboard](https://trusteed.xyz/dashboard), where you go to **Connect a Store → Odoo**.
3. **Credentials**: paste your **Merchant ID** and **Bootstrap Secret** (64 hex characters).
4. **Test**: verifies connectivity before finishing.

Credentials can also be entered directly under **Settings → Trusteed**, without going through the wizard.

### System parameters

| `ir.config_parameter` key   | Default                    | Purpose                                                               |
| --------------------------- | -------------------------- | --------------------------------------------------------------------- |
| `trusteed.merchant_id`      | _(empty)_                  | Merchant ID issued by Trusteed                                        |
| `trusteed.bootstrap_secret` | _(empty)_                  | 64-hex-char bootstrap secret, `password=True`, gated to `group_admin` |
| `trusteed.api_base`         | `https://api.trusteed.xyz` | Trusteed backend endpoint                                             |

## Admin menus

After installation, a **Trusteed** top-level menu appears in the Odoo Back Office for members of the Trusteed Administrator group:

| Menu            | Description                                                                                                 |
| --------------- | ----------------------------------------------------------------------------------------------------------- |
| Quick Setup     | 4-step onboarding wizard                                                                                    |
| Trust Center    | Store trust score overview                                                                                  |
| My Sales        | My orders, AI Sales, Keys and Audit in one place                                                            |
| Agent Readiness | "Can AI agents buy here?" page, see below                                                                   |
| Settings        | Merchant ID, Bootstrap Secret, API base URL, returns page address, PayPal account sync and per-tool toggles |

The admin panel is a bundle shared with the WooCommerce and PrestaShop connectors. The table above is the full list of what you can open from the Odoo Back Office.

## Checkout enforcement

Beyond the Trust Center, the addon installs an enforcement layer that runs on the store's own sale orders (`models/sale_order_enforcement.py` and the files around it). What it does, at a high level:

- It intercepts sale order confirmation through all three entry paths (the UI/RPC `action_confirm`, creating an order directly with `state='sale'`, and writing `state='sale'` on an existing one), so a headless XML-RPC or JSON-RPC client cannot skip the check.
- On each confirmation it pulls your rule snapshot from Trusteed, verifies its Ed25519 JWS signature, and caches it in-process for 5 minutes.
- If an agent token is present it is verified offline. A BLOCK decision refuses the confirmation with a `trusteed:R0xx` error naming the rule that fired.
- If Trusteed or your rules cannot be reached, a person's order goes through; only your own rules that apply to everyone (for example an order amount cap), applied locally from the last signed copy, can still stop it. An agent's order follows the fallback mode: `strict` blocks it; `balanced` and `permissive` let it through. Even then, an agent order carrying a token is held when the signed rules cannot be loaded or fail their signature check. The kill-switch stops agent orders only. A failure in our own code never lets an agent order through.
- A scheduled action, "Trusteed CEL: Refresh Rule Snapshot" (`data/cron.xml`), warms that snapshot cache every 5 minutes so the first order of each interval does not pay the cold-pull latency. You can find and disable it under **Settings → Technical → Automation → Scheduled Actions**.

## What leaves your store

All requests use HTTPS and go to Trusteed's API (`api.trusteed.xyz` unless you set another trusteed.xyz address). In short:

- **When an order is confirmed, including ordinary customers' orders with no AI agent involved** (the check needs rules that Trusteed evaluates): the order total, currency, number of lines, billing and shipping country, payment method id, coupon codes, each line's product id, quantity and unit price, and signals derived from the order (product categories, lowest stock, subscription, stored-value amount, whether the customer is a company, price difference against list price, and a yes/no flag when the shipping street looks like a PO box). Not the customer's name, email, phone or street address.
- **Rules download**: the addon downloads your signed rules from Trusteed. A scheduled action refreshes them every 5 minutes. Only your merchant and installation identifiers travel in that request.
- **When a Trusteed administrator runs one of the addon's AI tools**: that tool's arguments.
- **If the order carries an agent token**: the agent identifier, the token's single-use code and its expiry, to detect a reused token.
- **When a delivery is validated** (an outgoing transfer linked to a sale order), for every order and not only agent orders: the order id and number, the transfer id and name, the company id, the order and delivery dates, the hours between them, the total and currency, and the agent identifier when there is one.
- **When a customer credit note is posted**: the order reference, the credit note id and number, the reversed invoice id, the amount, the currency, the company id, whether the buyer or someone else cancelled, and the agent identifier when there is one. Reversals of invoices that are unpaid or more than 90 days old are not sent.
- **When you post a customer invoice or credit note**: a request for the receipt of that order. It carries the order reference (the invoice's source document or number) and a short-lived signed token with your merchant id, the database name and the company id. The system parameter `trusteed.jws_agent_orders_only` set to `1` limits it to invoices of agent orders.
- **When the addon is installed or its version changes**: its version and which cart signals it can provide.
- **If you set the returns page**: that page's address and the date you set it. Empty means nothing is sent.
- **If you turn on Sync PayPal account** (off by default): the PayPal REST client id and secret of Odoo's PayPal provider, sent from your server to Trusteed when you turn it on and again if they change.
- **When you open the panel**: your Bootstrap Secret is exchanged for a short-lived token to read the panel data.
- **When you uninstall the addon**: Trusteed is told to deactivate your store. If Trusteed cannot be reached, the uninstall goes on.

## FAQ

**What data is sent?** See [What leaves your store](#what-leaves-your-store). The addon does not send customers' names, email addresses, phone numbers or street addresses, and no payment card data ever passes through Trusteed. It does send the cart at order confirmation, for ordinary customers too.

**Which agents are supported?** Agents that buy through Trusteed's MCP checkout, for example Claude or ChatGPT. The addon's own AI tools can be called by any client that supports them, including Claude Desktop, but only `verify-agent-signature` is usable today, and only from code on Odoo 18 (see [Native AI tool status](#native-ai-tool-status)), and Odoo's own AI App only surfaces these tools reliably on Odoo 19.0.

**Does it slow down my store?** Rules are checked synchronously when an order is confirmed. The addon waits at most 5 seconds for the check, and rules are cached for 5 minutes. When you post an invoice, it also waits a few seconds at most for the receipt lookup.

**What if Trusteed cannot be reached?** A person's order is never blocked because of it. Only your own rules that apply to everyone, such as an order amount cap, are applied locally from the last signed copy of your rules. What happens to an agent's order depends on the fallback mode: see [Checkout enforcement](#checkout-enforcement).

**Can I install this on Odoo Online (SaaS)?** No. Odoo Online does not allow custom third-party modules, and the installer refuses to run there. Use Odoo.sh or an on-premise deployment.

## The agent readiness dashboard

**Can AI agents buy here?** is a page inside your admin panel that answers one
question: when an AI shopping agent visits your store, does it get what you
think it gets?

It never shows a single score. Three columns, never averaged, because they
answer different questions and can legitimately disagree:

| Column                                   | What it is                                                                                                                                                             |
| ---------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **What a third party says**              | The verdict of an external scanner, quoted verbatim. Never reinterpreted into a scale of ours: the moment we rescale someone else's grade, we are grading our own exam |
| **Does what you say match what you do?** | 16 checks that contrast what your store _advertises_ against what it _actually answers_. This is the part no external scanner can do: it needs your credentials        |
| **What we have seen**                    | Real agent traffic in the selected window: which agents arrived, which tools they used, how far they got, and where they failed                                        |

A check that could not run is reported as "not checked", with the reason. It is
never silently dropped and never counted as a pass. "We could not look" and
"we looked and it was fine" are different answers, and the page says which one
it is.

### What each check looks at

| Check | What it detects                                                      |
| ----- | -------------------------------------------------------------------- |
| C1    | You advertise tools your store does not serve                        |
| C2    | You advertise a checkout protocol whose endpoint does not answer     |
| C3    | The catalogue price is not the price charged                         |
| C4    | Things are advertised as available when they are not                 |
| C5    | Your return policy says different things depending on where you look |
| C6    | You advertise as available something that is switched off            |
| C7    | Rules switched on that cannot act for lack of data                   |
| C8    | Your rules observe but do not block                                  |
| C9    | The identification method you advertise does not work                |
| C10   | An agent can buy any amount without your confirmation                |
| C11   | The point of sale is using expired rules                             |
| C12   | Operations with no signed receipt                                    |
| C13   | Advertised addresses that do not work                                |
| C14   | Agents are seeing stale data from your store                         |
| C15   | Identity credentials about to expire                                 |
| C16   | The delivery time you promise is not the one you meet                |

Some checks need more than your settings to run, and the page says so instead of
leaving a gap:

- Needs your store connected (C3, C4, C5, C14): they compare against your
  real catalogue, and without credentials there is nothing to compare with.
- Needs delivered orders (C16): it compares what you promise against what
  you actually met, and that cannot be done without history.
- Nothing to compare this time: for example, C12 has nothing to check until
  an agent has actually completed a purchase. That is not a failing grade.

The checks run once a day and the page shows the result with its date, so a
verdict from yesterday looks like a verdict from yesterday. A cached "all good"
presented as current would be exactly the kind of self-deception this page
exists to catch.

## Security Acknowledgements

We thank **MD Rabbi Hossain** ([LinkedIn](https://www.linkedin.com/in/csrrabbi/) · [X](https://x.com/csrrabbi)) for a responsible disclosure report against our identity provider, `auth.trusteed.xyz`.

The report's central claim is accurate: our OAuth dynamic client registration endpoint (`/oidc/register`, RFC 7591) accepts requests without a credential. That is deliberate — our MCP connectors, including Claude's, self-register through this endpoint before they can authorize at all, and requiring a credential there would break them. The access it enables is consent phishing, a property of any open dynamic-registration flow rather than unauthenticated access, and it does not reach checkout: our payment path requires a verified agent-identity claim that a token obtained this way does not carry.

Investigating the report surfaced something it did not flag: an OAuth scope (`mcp:admin`) was published across our discovery documents and offered on the consent screen, but no code enforced it — a token holding it carried the exact same privileges as `mcp:read`. That scope has been retired platform-wide. The fix lives in our private API and dashboard, not in this module, but we record the credit here as agreed with the reporter.

## Changelog

### 18.0.1.2.14

- The module panel no longer creates global JavaScript variables in the admin page, where they could clash with other scripts and leave the panel blank.
- Fixed: the module panel, which earlier releases shipped out of date: counters say purchases "needed approval" instead of suggesting they are still waiting.
- Added: a "Declared name" column for agents in My sales and invited agents (what the agent says; not verified by Trusteed).
- Update the module as usual (`-u trusteed`) and reload the browser page. No database change.

### 18.0.1.2.13

- Fixed: with online payment, an order rejected by a rule could be charged and left unconfirmed. Rules are now checked before charging.

- Fixed: if an order that was already paid breaks a rule, it is confirmed and a task is created to review it; it only waits for your decision if an agent with a verified credential paid it.
- Fixed: the message a buyer reads when an order is rejected is a plain sentence in their language, without internal codes; store staff also see which rule applied.
- Fixed: product, category, stock, quantity, coupon, gift card, PO box and business-without-purchase-order rules now apply to the whole order.
- Fixed: strict mode no longer rejects agents that comply with your rules.
- Changed: in the panel's payment methods, the "Disconnect" button is now "Delete saved credentials" and asks for confirmation first ("Yes, delete them" / "Cancel").
- Changed: the impact view of My rules now notes that rules in observe mode only count if no earlier rule has blocked the purchase.
- Changed: the tool list labels `await_checkout_approval` as "Wait for the buyer's approval".
- Improved: your store's rules now apply to more orders. Review which ones are active before updating.
- Check these rules before updating, if you have them on: return policy (rejects services bought by an agent), minimum stock (rejects agents buying out-of-stock products, even if you keep selling them), business without purchase order (applies to every business buying through an agent) and maximum units (also on quotations your team confirms).
- Update with `-u trusteed`. Until then customers can keep buying, and the log and a task give you the exact command; the pre-payment check starts once you update. Orders paid more than an hour ago and never confirmed are not confirmed automatically: the update creates a task for each one so you can decide.

### 18.0.1.2.12

- Changed: the panel's texts about receipts now say that a signed receipt is issued when a purchase goes through the Trusteed checkout with protection on, instead of promising one for every sale.
- Changed: the x402 and ACP payment lanes are labelled as in testing (no real money).
- Changed: a few rule descriptions no longer use technical jargon.
- Changed: the `get_site_map` and `get_page_content` tools are now labelled as Trusteed documentation ("Look up the Trusteed site map" / "Read a Trusteed page"), not as pages of your store.
- Fixed: accessibility attributes (role) in the setup wizard.
- No database or settings changes: there is nothing to run after updating.

### 18.0.1.2.11

- Added: new "Agencies with access" tab in the panel Settings: you see which agencies can view your store's data, when each one last accessed it and its access log. You can confirm a pending access or withdraw it whenever you want.
- Added: "Sales by agent": the sales agents made in the last 30 days, by agent and by channel. It appears when Trusteed has the data.
- Added: a selector for the trust step of your rules for agents, and the option to block or allow a specific agent.
- Changed: rule amounts are shown in the store currency instead of cents, and the "required field" warning appears only when the field is missing.
- Changed: when a figure cannot be measured, the panel says "not measured" instead of showing 0.
- Changed: clearer wording of agent actions in receipts and in the trust-step and agents screens.
- No database or settings changes: there is nothing to run after updating.

### 18.0.1.2.8 — Spanish panel without English leftovers

- Fixed: the Spanish panel no longer shows English text left over from the translation: the receipt detail title read "Detalle de Receipt" and now says "Detalle del recibo", the order ID column and the operator agents screen are translated.

### 18.0.1.2.7 — Spanish panel wording

- Added: the agent-readiness panel names the new "merchant decision" probe result ("Your choice" / "Decisión tuya") instead of showing it as an unrecognised state.
- Fixed: the "Client types" labels in the Spanish panel read "Tipos de Client" (a mixed-language leftover); they now say "Tipos de cliente".
- Fixed: the "ChatGPT / OpenAI" client type description in the Spanish panel read as if a word was missing; it now says "los GPT creados con ChatGPT y Codex".

### 18.0.1.2.6 — PayPal settles in your own PayPal account

- Added: optional sync (Settings → Trusteed → "Sync PayPal account", off by default) that sends the PayPal REST client id and secret of Odoo's PayPal provider (`payment_paypal`, Odoo 18) to Trusteed once, after the transaction commits, and again whenever they or the provider state change. Provider `test` is sent as sandbox, `enabled` as production; `disabled`, or emptied credentials, disconnect PayPal in Trusteed. The secret is never logged or copied: only a sha256 fingerprint is kept. Single attempt, 2 s + 4 s timeout, only to Trusteed API hosts. Not verified on a real Odoo (`cr.postcommit` and the `payment_paypal` field names were not checked against Odoo 18 source).

### 18.0.1.2.5 — People are never blocked by our outages or by the kill-switch

- Fixed: the agent token's issue time was not checked. A token whose `iat` was in the future (beyond 30 s of clock tolerance) or older than 120 s was accepted as long as its `exp - iat` window was within 330 s, so a token with an advanced `iat` lived far beyond its real lifetime. Both now make the token invalid, the same as the WooCommerce verifier. Not verified on a real Odoo.
- Fixed: the agent kill-switch stopped every order, including those placed by people. It now stops agent orders only (orders that carry an agent token, valid or not).
- Changed: the fallback mode (`strict` / `balanced` / `permissive`) now applies to agent orders only. A person's order is never blocked because our rules service or rule snapshot is unavailable, in any mode; during an outage only your own rules that apply to everyone (for example the order amount cap) can still block it. Before, `strict` blocked every order during an outage, and a rule meant for agents only (such as the "estricto" preset) also blocked people.
- Changed: if our own code fails while checking an order, a person's order goes through and an agent's order is held, in every mode. Before, a failure while verifying an agent token let the agent through in `balanced` and `permissive`, and in `strict` it was reported as rule R001.
- Changed: a fallback mode value the addon does not recognise now holds agent orders during an outage instead of letting them through.
- Fixed: rules saved from the panel with their full code (such as `R030.simple-controls`), and every rule from R031 onwards, now reach the rules service; before, a store configured from the panel never had them evaluated.
- Agent orders sent to the rules service are now marked as agent traffic; orders placed by people are sent exactly as before.
- Fixed (security): a rule snapshot that failed its signature check was handled like an unavailable one, and with the default `balanced` mode an agent order went through without any check of its token. Such a snapshot now holds agent orders in every mode; so does a snapshot that cannot be loaded when the order carries an agent token. Before declaring a signature invalid the addon downloads the key list once more, in case the key was rotated. People's orders are never held for this.
- Fixed: no agent token could be verified. Trusteed sends the list of agent keys as a list and the addon only read an older format, so every agent order with a token was refused with R001. Both formats are now accepted.
- Fixed: the call to the rules service and the one-time use check of agent tokens were signed with an installation ID and secret read from the rule snapshot, which never carries them, so neither call was ever made: every order with rules evaluated by the service was handled as if the service were down. Both calls now use the installation ID and secret from your settings (the same ones that download the snapshot). As a result, the rules evaluated by the service now apply to orders for the first time.
- Fixed: confirming an agent order checked it twice (the confirmation itself saves the new state), and the second check saw the order's own token as reused. Each confirmation is now checked once.
- Changed: the agent identity is stored on the order only when its token verified and was recorded as used for the first time; a reused token, or one that could not be recorded, lets the order through where your mode allows it but does not store the identity. The field can no longer be set from outside the addon (for example over XML-RPC).
- Changed: with Trusteed CEL disabled for the company, or the addon not configured, nothing is checked and no order is held (this was already the effective behaviour; it is now stated).
- Fixed: large rule sets are now read. When the store's signed rules pass about 50 KB (for example, with many registered agents) Trusteed sends them compressed, and the addon took them for rules whose signature does not verify: with the change above, every agent order would have been held. They are now decompressed only after their signature verifies, and never beyond 2 MB; rules that still cannot be read, or that declare an unknown compression, are treated as unavailable, not as tampered.
- Fixed (security): an RPC caller could put its own values into the signals sent to the rules service by passing them in the request `context` when confirming an order (for example a zero stored-value amount or a "not revoked" flag), and so slip past rules that read them. The signals now come only from the addon's own calculation; nothing in the caller's `context` changes what is checked.
- Fixed (security): the agent identity could still be set from outside the addon by creating an order with a `default_x_trusteed_agent_did` entry in the `context`. That entry is now discarded. In the same way, a `default_state` of `sale` or a `default_x_trusteed_agent_token` in the `context` are now taken into account when deciding whether an order created directly in `sale` is checked (before, they were applied after the check had looked at the values).
- Changed: an order carrying an agent token can no longer be created directly in the `sale` state; the create is refused with `CEL-HEADLESS-CONFIRM-REQUIRED` before the token is checked or used up. Create the quotation and confirm it with `action_confirm`, passing the token: only there do the real order id and amount exist for the token to be tied to, and the rules service, the offline safety valve and the amount cap are evaluated. Before, that path let a legitimate token through without those checks and with a token that was not tied to the order amount. Orders created by people in `sale` are not held for that reason; a later entry below describes the check they now get.
- Fixed (security): an agent token that was reused (a replay) no longer travels to the rules service with the agent's identity. In `balanced` and `permissive` the order goes as an anonymous agent order: no agent DID and no trust score, so the agent's allowlist entry or history cannot let it through; the replay flag is still sent. In `strict` a reused token is still refused (R002). If the replay check itself is unavailable the identity is still sent (the token's signature did verify) but is never stored on the order.
- Fixed: when the key list (JWKS) cannot confirm a rule snapshot's signature, the addon downloaded it a second time on every checkout. It now remembers the failed retry for 60 seconds per key ID, so a persistent failure or a man in the middle cannot make each checkout call our servers again; within that window the snapshot is classified with the key list already known (tampered, or unavailable if there is none). A key rotation that resolves on the retry is unaffected.
- Fixed (security): a rule snapshot past its signed `validUntil` is now treated as unavailable, like in the other platforms (an old, validly signed snapshot could otherwise be replayed). A snapshot without `validUntil`, or with one that cannot be read, is now treated the same way: Trusteed always signs it, so its absence is a malformed document (unavailable, not tampered); this also applies to the addon's own cached copy. The snapshot download is now streamed and capped at 4 MiB (over the cap it is discarded: the last known good copy is used if it is still valid, otherwise the snapshot is unavailable), and a JWS header with a `crit` field is rejected, as RFC 7515 requires of a receiver that does not understand the extension.
- Fixed (security): creating an order for a person (no agent token) directly in `sale` was not checked at all, not even by the rules that apply to everyone (for example the R030 order amount cap) that the same person's `action_confirm` already enforces. It now gets the same offline safety valve: after the order is created, the rules of the store's signed snapshot that apply to people are evaluated against it (with the company of the order itself); if one blocks, the create is refused and rolled back. It never calls the rules service and never blocks because of an outage: with the snapshot missing, tampered, expired or unreachable, the company undeterminable, or an error of our own, the person's order goes through. Agent orders are unchanged. Not verified here against a real Odoo: that the order total and state are available on the created record, and that raising after the create rolls the transaction back.
- Fixed (security): a JWS header with a `crit` field (even an empty list) now makes an agent token invalid, as RFC 7515 requires of a receiver that does not understand the extension; before, only the rule snapshot verifier rejected it.
- Fixed: database errors while checking an order (`psycopg2` errors such as a serialization failure or deadlock, and Odoo's `ConcurrencyError`) are no longer turned into a decision (person passes / agent held). They are re-raised as they are so that Odoo can retry the transaction. Any other unexpected error keeps the behaviour above.
- Fixed (security): which company's settings govern an order no longer depends on the caller. Over RPC a user with several companies chose, through `allowed_company_ids` in the `context`, whose fallback mode, credentials and rule snapshot applied to an order that belongs to another company (an order of a `strict` company B could be checked with the `balanced` settings of company A). Confirming or saving an order now uses the order's own company (`order.company_id`); creating an order directly uses the `company_id` in the values you send, and the `context` (`allowed_company_ids`, `default_company_id`, `force_company`) no longer changes it. If the company cannot be determined with certainty (a create without `company_id` in its values), an agent order is held with `R000-COMPANY-UNRESOLVED`, which names an outage and not a rule; a person's order is not blocked. Odoo itself still rejects a `company_id` outside the user's companies. Single-company databases behave as before. Not verified here against a real Odoo (no Odoo available): the ORM's own handling of `allowed_company_ids`, the default company of a new order and `with_company`.
- Fixed: an agent token in the canonical shape was rejected. The addon demanded a `jti` claim on top of the `nonce` that the token schema defines and that Trusteed's own token generator issues, so a valid token without `jti` could never verify. The single-use identifier is now the `nonce` (16 to 64 characters from `A-Z a-z 0-9 _ -`, read from the signed token); `jti` is accepted only as a legacy alias when the token has no `nonce`, with the same limits. A token that has a malformed `nonce` is not rescued by its `jti`, and when both are present and different the `nonce` is the one recorded as used.

### 18.0.1.2.4: Security hardening

- Hardened: the agent-token verification now rejects any unexpectedly-shaped input cleanly instead of risking an internal error. Not an exploitable bug here: unlike other platforms in this family, no path here lets an order through because of that error. Hardened for consistency after a security report against the PrestaShop module. See [GHSA-2j2x-5q52-g48m](https://github.com/Trusteedxyz/agentic-commerce-prestashop/security/advisories/GHSA-2j2x-5q52-g48m).

### 18.0.1.2.3

- New: a check that could not run now says why in one of four groups (nothing to do, needs configuration, waiting for data, or one of our own checks failed) instead of one flat list of unexplained grays.
- New: the panel now shows which of our servers answered your request, as a short opaque label. Useful when comparing what you see here with what support sees. It never reveals a hostname or service name.

### 18.0.1.2.2

- New: Settings now lets you choose which tools your store serves to agents. If you never saved a list, the panel tells you that what you serve is the basic set the platform ships with, and not a choice of yours.
- New: a button to re-run the readiness check without waiting for the daily sweep, and the panel remembers what changed since the previous run.
- Changed: our own outages no longer count as your store's mismatches. The panel keeps them separate, because there is nothing you can do about them.

### 18.0.1.2.1

- Fixed: the agent readiness page shipped without its stylesheet, so the panel rendered unstyled.
- Fixed: the panel could show its shell in one language and the diagnosis in another. The resolved language now travels with the texts instead of being detected twice.
- Fixed: the panel did not pass the Odoo user's language, so the diagnosis came back in the browser's language rather than theirs.
- New: every finding carries a link to where it is fixed, and the merchant's own claims (the delivery promise and the rest) appear with the backing each one has.
- Changed: a store with no run yet reads as "checking" instead of "checked once a day": opening the panel already triggers the first run in the background.

### 18.0.1.2.0

- New: agent readiness dashboard. _Can agents find me?_ now ships in the admin panel. It contrasts what your store advertises against what it actually answers, in 16 checks, and shows all sixteen, not only the ones that fail. A check that could not run says why (store not connected, no delivered orders yet, nothing to compare this time) instead of leaving a gap that reads like a fault. See "The agent readiness dashboard" above.
- Fixed: the diagnosis was written in Spanish inside the API and shown verbatim, so a merchant with the panel in English read English headings above Spanish findings. The checks now emit language-neutral codes and the text is composed when served, in the language you are using.
- Fixed: check C1 ("you advertise tools your store does not serve") counted the full public catalogue as served when no tool list was configured, reporting 46 of 48 answering when the server actually serves 12. It failed in the flattering direction, which is the one this panel exists to catch.
- Fixed: check C6 ("you advertise as available something that is switched off") reported a capability as off whenever its flag was unset, even for flags that are on by default. It was a false alarm on every store.

### 18.0.1.1.2

- Fixed: the admin panel bundle (`static/src/js/admin-spa.js`) shipped unminified: 869 KB / 25,064 lines instead of the 490 KB / 41 lines the documented build command (`pnpm run build:odoo`) actually produces. It still worked, but its provenance could not be verified, because no diff against the source could confirm what it contained. Rebuilt from source. The compiled bundle now matches character-for-character what the build command produces.
- Fixed: `R047.customer-confirmation` (the rule that asks the buyer to confirm an agent order out of band, by email or SMS) had no form field in the admin panel: its amount threshold existed in the schema but could only be set via the API. Also fixed: rendering a merchant-supplied category name printed the raw prompt-injection delimiters (`<<<MERCHANT_CONTENT_START>>> … <<<MERCHANT_CONTENT_END>>>`) around it instead of stripping them for display.

### 18.0.1.1.1

- Fixed: `_DOCS_URL` sent merchants to `https://docs.trusteed.xyz/embed/odoo-onprem`, a host that returns NXDOMAIN. Every merchant who followed the in-app docs link got a browser error instead of the integration guide. Now points at `https://trusteed.xyz/en/integrations/odoo`.

### 18.0.1.1.0

- Security fix: the agent token verifier's replay detection hung off `if nonce:`, so a token that simply omitted the `nonce` claim skipped offline replay detection entirely. The claim is now mandatory (16–64 characters, as the canonical token schema requires) and a token without it is rejected. This is fail-closed, matching the WooCommerce, PrestaShop and Magento connectors.
- Added: the addon now reports which cart signals this installation can project (`POST /api/v1/enforcement/capabilities`, HMAC-signed, sent from the post-init hook, which is exactly when the addon version changes). Without it, a rule whose signal never arrives returns `NO_SIGNAL` on every checkout: it passes silently, and the merchant sees a rule in ENFORCE that blocks nothing. The report never propagates a failure, so a network error there cannot break an install or upgrade.

### 18.0.1.0.0

- Initial public release: Trust Center, Mis ventas (orders, AI sales, keys, audit), Quick Setup wizard, Settings integration, 5 native AI tools, sale-order trust badge, JWS receipt auto-attachment, multi-company support.

## Support

- Support email: support@trusteed.xyz
- GitHub issues: [github.com/Trusteedxyz/agentic-commerce-odoo/issues](https://github.com/Trusteedxyz/agentic-commerce-odoo/issues)

## License

LGPL-3.0. See [LICENSE](LICENSE) for full text. It matches the license declared in `__manifest__.py`.
