#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""라이브 검증: HTTP 200, 콘솔/페이지 에러, 문서 오버플로, 표 내부 스크롤, 깨진 이미지·앵커, 카드 수."""
import json
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

BASE = "https://monpick.github.io/salary-benefit-calculator"
NEW = "/guide/medical-education-credit-2026.html"
PAGES = [NEW, "/guides.html", "/", "/about.html", "/guide/year-end-tax.html"]
WIDTHS = [1440, 768, 430, 390, 360]

problems = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    for path in PAGES:
        console, perrs, failed, overflow, imgs, tbl = [], [], [], [], [], []
        status = None
        for w in WIDTHS:
            ctx = browser.new_context(viewport={"width": w, "height": 900})
            page = ctx.new_page()
            page.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: perrs.append(str(e)))
            page.on("requestfailed", lambda r: failed.append(r.url) if "monpick.github.io" in r.url else None)
            resp = page.goto(BASE + path, wait_until="load")
            status = resp.status if resp else None
            page.wait_for_timeout(400)
            res = page.evaluate("""() => {
                const de = document.documentElement;
                const bad = [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src);
                const t = [];
                document.querySelectorAll('.table-wrap').forEach((x, i) => {
                    const over = x.scrollWidth - x.clientWidth;
                    if (over > 1) t.push([i, over]);
                });
                return {overflow: de.scrollWidth - window.innerWidth, imgs: bad, tables: t};
            }""")
            if res["overflow"] > 1:
                overflow.append((w, res["overflow"]))
            if res["imgs"]:
                imgs.extend(res["imgs"])
            if path == NEW and res["tables"]:
                tbl.append((w, res["tables"]))
            if w == 1440:
                anchors = page.evaluate("""() => [...document.querySelectorAll('a[href^="#"]')].map(a=>a.getAttribute('href')).filter(h=>h.length>1)""")
                miss = [a for a in anchors if not page.evaluate("(s)=>!!document.querySelector(s)", a)]
                if miss:
                    problems.append((path, "bad_anchor", miss))
                if path in ("/guides.html", "/"):
                    print("cards", path, page.evaluate("() => document.querySelectorAll('.guide-card').length"))
            ctx.close()
        label = "ok   "
        if console or perrs or failed or overflow or imgs or tbl or status != 200:
            label = "FAIL "
            problems.append((path, {k: v for k, v in {"http": status, "console": console[:3], "pageerror": perrs[:3],
                             "failed": failed[:3], "overflow": overflow, "imgs": imgs[:3], "tables": tbl}.items() if v and v != 200}))
        print(label, path, "http", status, "overflow", overflow, "tables", tbl, "console", len(console), "failed", len(failed))
    browser.close()
print("RESULT:", "FAIL" if problems else "ALL PASS")
for x in problems:
    print(" -", json.dumps(x, ensure_ascii=False)[:600])
