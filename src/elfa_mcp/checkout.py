"""Checkout preparation for containerstore.com.

Reality check, encoded on purpose: The Container Store has no public
cart/checkout API, and the site is bot-protected. An MCP server therefore
cannot silently place an order, and must never handle payment credentials.
What it CAN do reliably:

1. Turn a layout into an exact cart manifest (SKU, finish, quantity, price).
2. Give a per-item product-search URL on containerstore.com (search by SKU).
3. Give a browser-agent task brief so a host agent WITH a browser can add
   every item, verify finish/size/quantity, and stop at the cart for the
   human to review totals and pay.
4. Export the manifest as CSV/JSON for manual or in-store pickup use.

Payment, account sign-in, and final order submission stay with the human.
"""
from __future__ import annotations

import csv
import io
import json
from urllib.parse import quote_plus

from .catalog import CatalogProvider
from .design import bill_of_materials, total_price, validate_layout
from .models import LayoutRequest

SITE = "https://www.containerstore.com"


def product_search_url(sku: str) -> str:
    """Site search by SKU. Product pages use /s/...?productId=..., and the
    catalog baseline stores SKUs, not productIds, so SKU search is the
    stable deep link we can honestly generate."""
    return f"{SITE}/s/?q={quote_plus(sku)}"


def build_checkout(req: LayoutRequest, catalog: CatalogProvider,
                   fulfillment: str = "ship", zip_code: str | None = None) -> dict:
    if fulfillment not in ("ship", "pickup"):
        raise ValueError("fulfillment must be 'ship' or 'pickup'")
    issues = validate_layout(req)
    lines = bill_of_materials(req, catalog)
    items, unpriced = [], []
    for line in lines:
        item = {
            "component": line.component,
            "finish": line.finish,
            "sku": line.sku,
            "quantity": line.quantity,
            "unit_price_usd": line.unit_price_usd,
            "line_total_usd": line.line_total_usd,
            "notes": line.notes,
            "url": product_search_url(line.sku) if line.sku else None,
        }
        (items if line.sku else unpriced).append(item)
    total = total_price(lines)
    return {
        "valid": not any(i.severity == "error" for i in issues),
        "issues": [i.model_dump() for i in issues],
        "fulfillment": fulfillment,
        "zip_code": zip_code,
        "items": items,
        "items_without_sku": unpriced,
        "item_count": sum(i["quantity"] for i in items),
        "estimated_total_usd": total,
        "caveat": "Baseline list prices; live price, sale discounts, tax, "
                  "shipping/delivery surcharge and stock are only known on "
                  "containerstore.com at checkout. Verify every SKU, finish "
                  "and quantity in the cart before paying.",
        "manual_steps": [
            "Open each item URL (site search by SKU) and open the matching product.",
            "Select the exact finish/size named in the manifest, set the quantity, Add to Cart.",
            f"Choose fulfillment: {'ship to home' if fulfillment == 'ship' else 'store pickup'}"
            + (f" (ZIP {zip_code})" if zip_code else "") + ".",
            "In the cart, reconcile SKU-by-SKU against this manifest; remove any "
            "duplicate or wrong-finish lines the site suggested.",
            "Check for Elfa sale pricing, delivery surcharge on long items "
            "(tracks/standards), and tax before entering payment.",
            "Pay on containerstore.com yourself. This MCP never collects or "
            "submits payment credentials.",
        ],
        "browser_agent_task": browser_agent_task(items, fulfillment, zip_code, total),
    }


def browser_agent_task(items: list[dict], fulfillment: str,
                       zip_code: str | None, total: float) -> str:
    """Brief for a host agent that has a real browser. Stops before payment."""
    lines = "\n".join(
        f"- {i['quantity']} x {i['component']} | finish={i['finish']} | "
        f"SKU {i['sku']} | {i['url']}" for i in items)
    return (
        "Add these exact Elfa items to the cart on containerstore.com, then STOP "
        "at the cart for human review. Do not sign in unless the human asks, do "
        "not enter payment details, and do not submit an order.\n"
        f"Fulfillment: {fulfillment}" + (f", ZIP {zip_code}" if zip_code else "") + "\n"
        f"Expected baseline total: ${total:,.2f} before tax/shipping/sale pricing.\n"
        f"Items:\n{lines}\n"
        "For each item: open its URL, open the product matching the SKU, select "
        "the named finish/size, set quantity, add to cart. If a SKU is out of "
        "stock, discontinued, or the finish/size cannot be matched exactly, do "
        "NOT substitute; note it and continue with the rest. If a bot check "
        "appears, stop and hand the browser to the human. Finish by reporting: "
        "cart line count, each SKU/quantity/finish in the cart, live subtotal, "
        "shipping/delivery surcharge, tax estimate if shown, and any items "
        "that could not be added."
    )


def manifest_csv(checkout: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["sku", "component", "finish", "quantity", "unit_price_usd",
                "line_total_usd", "url"])
    for i in checkout["items"]:
        w.writerow([i["sku"], i["component"], i["finish"], i["quantity"],
                    i["unit_price_usd"], i["line_total_usd"], i["url"]])
    return buf.getvalue()


def manifest_json(checkout: dict) -> str:
    return json.dumps({k: checkout[k] for k in
                       ("fulfillment", "zip_code", "items", "items_without_sku",
                        "item_count", "estimated_total_usd")}, indent=2)
