#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""새 가이드 3편과 목록 페이지 스크린샷."""
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8766"
OUT = Path("/workspace/work/sbc-shots")
OUT.mkdir(parents=True, exist_ok=True)
SHOTS = [
    ("guide/year-end-tax.html", "year-end"),
    ("guide/severance-pay.html", "severance"),
    ("guide/unemployment-benefit.html", "unemploy"),
    ("guides.html", "guides"),
]

with sync_playwright() as p:
    b = p.chromium.launch()
    for path, name in SHOTS:
        for w, tag in [(1440, "desktop"), (390, "mobile")]:
            ctx = b.new_context(viewport={"width": w, "height": 1000}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(BASE + "/" + path, wait_until="load")
            page.wait_for_timeout(200)
            page.screenshot(path=str(OUT / f"{name}-{tag}.png"), full_page=True)
            ctx.close()
    b.close()
print("done")
