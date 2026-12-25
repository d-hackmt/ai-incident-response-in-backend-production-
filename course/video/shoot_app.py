"""Sharp screenshots of our own web pages (ChaiCart, incident console, Bifrost) at 2x.

Usage: uv run --with playwright python course/video/shoot_app.py OUT_DIR normal|broken
  normal: healthy shop, a full order, the console with AI reports, Bifrost logs
  broken: run while payments is broken -> the customer sees "Payment declined"
Needs env SHOP, AGENT, BIFROST (URLs) and BIFROST_PW for the Bifrost login.
"""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT, MODE = Path(sys.argv[1]), sys.argv[2]
SHOP, AGENT, BIFROST = os.environ["SHOP"], os.environ["AGENT"], os.environ["BIFROST"]


def snap(page, name: str, wait: int = 1200, full: bool = False) -> None:
    page.wait_for_timeout(wait)
    page.screenshot(path=OUT / f"{name}.png", full_page=full)
    print("saved", name)


def fill_cart(page) -> None:
    page.goto(SHOP)
    page.wait_for_selector(".card")
    for name in ("Masala Chai", "Masala Chai", "Samosa", "Jalebi"):
        card = page.locator(".card", has_text=name)
        btn = card.get_by_role("button", name="Add")
        (btn if btn.count() else card.get_by_label("Add one")).click()
    page.fill("#note", "Extra hot please")


def normal(page) -> None:
    page.goto(SHOP)
    page.wait_for_selector(".card")
    snap(page, "shop-home")
    fill_cart(page)
    snap(page, "shop-cart")
    page.click("#checkout")
    page.wait_for_selector("#modal:not([hidden])")
    snap(page, "shop-ordered")

    page.goto(AGENT)
    page.wait_for_selector(".alert, .calm")
    snap(page, "console-home", 2500)
    page.locator("[data-incident]").first.click()
    snap(page, "console-incident", 1500, full=True)
    page.locator(".step details").nth(1).locator("summary").click()
    snap(page, "console-evidence")
    page.fill("#question", "Is ChaiCart healthy right now?")
    page.click("#ask-btn")
    page.wait_for_selector("#answer:not([hidden])", timeout=180_000)
    snap(page, "console-ask", full=True)

    page.goto(BIFROST)
    page.locator("input").first.fill("admin")
    page.locator("input[type=password]").fill(os.environ["BIFROST_PW"])
    page.keyboard.press("Enter")
    snap(page, "bifrost-dashboard", 5000)
    page.goto(f"{BIFROST}/workspace/logs")
    snap(page, "bifrost-logs", 4000)
    page.locator("tr", has_text="CHAT").first.click()
    snap(page, "bifrost-request", 3000)


def broken(page) -> None:
    fill_cart(page)
    page.click("#checkout")
    snap(page, "shop-payment-failed", 2500)
    page.goto(AGENT)
    snap(page, "console-incident-open", 2500)


with sync_playwright() as p:
    OUT.mkdir(parents=True, exist_ok=True)
    browser = p.chromium.launch(channel="msedge")
    tab = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    normal(tab) if MODE == "normal" else broken(tab)
    browser.close()
