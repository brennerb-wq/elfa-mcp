# Agent protocol (hosted-by-retailer target)

This MCP is designed to be hosted by The Container Store and called by
shopping agents (e.g. Instinct, Muse) on behalf of a human. Design rules:

1. **Read-only by default.** Search, validate, render, install guide and
   `prepare_checkout` never mutate retailer state and need no auth.
2. **No payment in the MCP.** Agents stop at a verified cart; the human
   reviews exact total and pays in the retailer's own checkout (or via the
   agent host's wallet approval flow, outside this server).
3. **Exactness over substitution.** Every cart line is SKU + finish + size +
   quantity. Out-of-stock or mismatched items are reported, never swapped.
4. **Confirmation gate.** Any future mutating tool (create cart, reserve
   pickup, place order) must require an explicit human-approved manifest
   hash + exact total, be idempotent (client-supplied idempotency key), and
   return order/cart IDs the agent can re-verify.
5. **Prices are labelled.** Baseline list prices are estimates with source
   and date; only retailer-hosted live pricing may be presented as current.
6. **Bot protection is the retailer's call.** Hosted deployment should use
   authenticated agent access / signed requests instead of scraping, so
   agents never need to bypass bot checks.
7. **Structured handoffs.** `prepare_checkout.browser_agent_task` is the
   fallback for agents with a browser when no hosted cart API exists; it
   carries the same stop-before-payment and no-substitution rules.


## Live test findings (2026-12-20, containerstore.com, birch Closet A)

- 9 of 10 manifest lines added exactly; stopped at cart, no sign-in/payment.
- SKU search: 8/10 redirect to the correct variant, 1 returns 2 results
  needing disambiguation, 1 dead SKU (renumbered variant). Hosted version
  needs a SKU->variant lookup with alias/renumbering handling.
- Matching must key on SKU, not names: site labels use feet (2'/3'/4'),
  85" not 86", and shorter names than the catalog.
- Finish swatches can be unlabeled until clicked; matte-white-only items
  show finish only in the title.
- Live pricing was 40% off Elfa; baseline list prices were stale both ways.
  Only hosted live pricing is trustworthy.
- Pickup store defaults by geolocation (Walnut Creek) with no prompt; ZIP
  entry does not change pickup store, a separate Change Store flow does,
  and "available at this store" can still mean ship-to-store with a later
  consolidated ready date. Hosted version should expose store selection,
  per-line fulfillment state and ready dates explicitly.
