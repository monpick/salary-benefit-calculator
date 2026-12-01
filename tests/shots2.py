#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8766"
OUT = Path("/workspace/work/sbc-shots")

with sync_playwright() as p:
    b = p.chromium.launch()
    # 연말정산: 표 구간과 예시 박스 확대 확인
    for w, tag in [(1440, "d"), (390, "m")]:
        ctx = b.new_context(viewport={"width": w, "height": 1100})
        page = ctx.new_page()
        page.goto(BASE + "/guide/year-end-tax.html", wait_until="load")
        page.locator(".example").first.screenshot(path=str(OUT / f"ye-example-{tag}.png"))
        page.locator("#deduction .table-wrap").first.screenshot(path=str(OUT / f"ye-card-table-{tag}.png"))
        ctx.close()
    ctx = b.new_context(viewport={"width": 390, "height": 1100})
    page = ctx.new_page()
    page.goto(BASE + "/guide/unemployment-benefit.html", wait_until="load")
    page.locator("#days .table-wrap").first.screenshot(path=str(OUT / "un-days-m.png"))
    page.locator(".example").first.screenshot(path=str(OUT / "un-example-m.png"))
    ctx.close()
    ctx = b.new_context(viewport={"width": 1440, "height": 1100})
    page = ctx.new_page()
    page.goto(BASE + "/guide/severance-pay.html", wait_until="load")
    page.locator(".example").nth(1).screenshot(path=str(OUT / "sv-tax-example-d.png"))
    ctx.close()
    b.close()
print("ok")
