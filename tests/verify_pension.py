#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""신규 가이드 + 허브 페이지 검증: 콘솔/페이지 에러, 오버플로, 표 내부 스크롤, 이미지, 링크·앵커, 중복 id, JSON-LD."""
import json
import functools
import http.server
import socketserver
import threading
from pathlib import Path
from urllib.parse import urljoin, urlparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8783
NEW = "/guide/pension-tax-credit-2026.html"
PAGES = ["/", "/guides.html", "/about.html", NEW, "/guide/year-end-tax.html"]
WIDTHS = [1440, 1280, 1024, 768, 430, 390, 360]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
PORT = srv.server_address[1]
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()

fails = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    for path in PAGES:
        console, perrs, failed, overflow, tbl = [], [], [], [], []
        http_status = None
        for w in WIDTHS:
            ctx = browser.new_context(viewport={"width": w, "height": 900})
            page = ctx.new_page()
            page.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: perrs.append(str(e)))
            page.on("requestfailed", lambda r: failed.append(r.url) if "127.0.0.1" in r.url else None)
            resp = page.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="load")
            http_status = resp.status if resp else None
            page.wait_for_timeout(120)
            res = page.evaluate("""() => {
                const de = document.documentElement;
                const out = {overflow: de.scrollWidth - window.innerWidth, imgs: [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src), tables: []};
                document.querySelectorAll('.table-wrap').forEach((t, i) => {
                    const over = t.scrollWidth - t.clientWidth;
                    if (over > 1) out.tables.push({i, over, cols: t.querySelector('table') ? t.querySelector('table').rows[0].cells.length : 0});
                });
                return out;
            }""")
            if res["overflow"] > 1:
                overflow.append((w, res["overflow"]))
            if res["imgs"]:
                failed.extend(res["imgs"])
            if res["tables"]:
                tbl.append((w, res["tables"]))
            if w == 1440:
                links = page.evaluate("""() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))""")
                for h in links:
                    if h.startswith(("http", "mailto", "tel", "#", "javascript", "data:")):
                        continue
                    url = urljoin("http://x" + path, h)
                    pp = urlparse(url)
                    lp = pp.path
                    local = ROOT / lp.lstrip("/")
                    if lp.endswith("/") or lp == "":
                        local = ROOT / lp.lstrip("/") / "index.html"
                    if not local.exists():
                        fails.append((path, "bad_link", h))
                    if lp.endswith("index.html"):
                        fails.append((path, "index.html_link", h))
                dup = page.evaluate("""() => {const m={};document.querySelectorAll('[id]').forEach(e=>m[e.id]=(m[e.id]||0)+1);return Object.entries(m).filter(([k,v])=>v>1);}""")
                if dup:
                    fails.append((path, "dup_id", dup))
                anchors = page.evaluate("""() => [...document.querySelectorAll('a[href^="#"]')].map(a=>a.getAttribute('href')).filter(h=>h.length>1)""")
                missing = [a for a in anchors if not page.evaluate("(s)=>!!document.querySelector(s)", a)]
                if missing:
                    fails.append((path, "bad_anchor", missing))
            ctx.close()
        label = "ok  "
        if console or perrs or failed or overflow or tbl or http_status != 200:
            label = "FAIL"
            fails.append((path, {k: v for k, v in {"http": http_status, "console": console[:3], "pageerror": perrs[:3], "failed": failed[:5], "overflow": overflow, "tables": tbl}.items() if v and v != 200}))
        print(label, path, "overflow", overflow, "tables", tbl)
    # JSON-LD 단건 검사
    ctx = browser.new_context()
    page = ctx.new_page()
    page.goto(f"http://127.0.0.1:{PORT}{NEW}", wait_until="load")
    ld = page.evaluate("""() => [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => s.textContent)""")
    for block in ld:
        data = json.loads(block)
        kinds = [d.get("@type") for d in data]
        print("JSON-LD:", kinds)
        for d in data:
            if d.get("@type") == "FAQPage":
                print("FAQ count:", len(d["mainEntity"]))
    cards_g = page.goto(f"http://127.0.0.1:{PORT}/guides.html").status
    cnt_g = page.evaluate("() => document.querySelectorAll('.guide-card').length")
    cnt_i = None
    page.goto(f"http://127.0.0.1:{PORT}/").status
    cnt_i = page.evaluate("() => document.querySelectorAll('.guide-card').length")
    print("guide cards — guides.html:", cnt_g, "index.html:", cnt_i)
    ctx.close()
    browser.close()
srv.shutdown()
print("RESULT:", "FAIL" if fails else "ALL PASS")
for f in fails:
    print(" -", json.dumps(f, ensure_ascii=False)[:600])
