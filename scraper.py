"""
Watch Stock Tracker
--------------------
Loads watches.json, visits each product URL with a headless browser,
figures out if it's in stock or out of stock, and:
  - saves the result to status.json (read by the dashboard)
  - sends a WhatsApp message (via CallMeBot) when something goes
    out_of_stock -> in_stock
"""

import json
import os
import re
from datetime import datetime, timezone

import requests
from playwright.sync_api import sync_playwright

WATCHES_FILE = "watches.json"
STATUS_FILE = "status.json"

# Phrases that usually mean "you can't buy this right now"
OUT_OF_STOCK_PATTERNS = [
    r"out of stock",
    r"sold out",
    r"currently unavailable",
    r"notify me when available",
    r"email me when available",
    r"temporarily unavailable",
    r"coming soon",
]

# Phrases that usually mean "you can buy this"
IN_STOCK_PATTERNS = [
    r"add to cart",
    r"add to bag",
    r"buy now",
    r"in stock",
]


def check_url(page, url):
    """Returns one of: 'in_stock', 'out_of_stock', 'unknown', 'error'"""
    try:
        page.goto(url, timeout=45000, wait_until="networkidle")
        page.wait_for_timeout(2500)  # let lazy-loaded stock widgets settle
        text = page.inner_text("body").lower()
    except Exception as e:
        return "error", str(e)

    has_oos = any(re.search(p, text) for p in OUT_OF_STOCK_PATTERNS)
    has_in = any(re.search(p, text) for p in IN_STOCK_PATTERNS)

    if has_oos and not has_in:
        return "out_of_stock", None
    if has_in and not has_oos:
        return "in_stock", None
    if has_in and has_oos:
        # Some sites show a disabled "Add to Cart" alongside stock text.
        # Treat explicit "out of stock"/"sold out" as authoritative.
        if re.search(r"out of stock|sold out", text):
            return "out_of_stock", None
        return "in_stock", None
    return "unknown", None


def send_whatsapp(message):
    phone = os.environ.get("CALLMEBOT_PHONE")
    apikey = os.environ.get("CALLMEBOT_APIKEY")
    if not phone or not apikey:
        print("[warn] CALLMEBOT_PHONE / CALLMEBOT_APIKEY not set, skipping WhatsApp send")
        return
    try:
        r = requests.get(
            "https://api.callmebot.com/whatsapp.php",
            params={"phone": phone, "text": message, "apikey": apikey},
            timeout=20,
        )
        print(f"[whatsapp] status={r.status_code} body={r.text[:200]}")
    except Exception as e:
        print(f"[whatsapp] failed: {e}")


def main():
    with open(WATCHES_FILE) as f:
        watches = json.load(f)

    if os.path.exists(STATUS_FILE):
        with open(STATUS_FILE) as f:
            status = json.load(f)
    else:
        status = {}

    changes = []
    now = datetime.now(timezone.utc).isoformat()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            )
        )

        for watch in watches:
            name = watch["name"]
            status.setdefault(name, {})

            for site_entry in watch["urls"]:
                site = site_entry["site"]
                url = site_entry["url"]

                result, err = check_url(page, url)
                prev_entry = status[name].get(site, {})
                prev_state = prev_entry.get("state")

                status[name][site] = {
                    "state": result,
                    "url": url,
                    "checked_at": now,
                    "error": err,
                }

                print(f"[check] {name} @ {site}: {prev_state} -> {result}")

                if prev_state == "out_of_stock" and result == "in_stock":
                    changes.append(f"🎉 {name} is BACK IN STOCK at {site}!\n{url}")

        browser.close()

    with open(STATUS_FILE, "w") as f:
        json.dump(status, f, indent=2)

    for msg in changes:
        send_whatsapp(msg)


if __name__ == "__main__":
    main()
