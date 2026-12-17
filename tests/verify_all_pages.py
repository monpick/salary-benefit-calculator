#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""전 페이지 검증: 콘솔/페이지 에러, 실패 요청, 문서 가로 오버플로, 깨진 이미지, 중복 id, 내부 링크·앵커."""
import functools
import http.server
import json
import socketserver
import threading
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["/index.html", "/guides.html", "/about.html", "/privacy.html"] + [
    "/guide/" + p.name for p in sorted((ROOT / "guide").glob("*.html"))
]
WIDTHS = [1440, 1024, 768, 430, 390, 360]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
PORT = srv.server_address[1]
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()

problems = []
total_tables = 0
table_scroll = {}
with sync_playwright() as p:
    browser = p.chromium.launch()
    for path in PAGES:
        console, perrs, failed, overflow, imgs, dup = [], [], [], [], [], []
        for w in WIDTHS:
            ctx = browser.new_context(viewport={"width": w, "height": 900})
            page = ctx.new_page()
            page.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: perrs.append(str(e)))
            page.on("requestfailed", lambda r: failed.append(r.url) if "127.0.0.1" in r.url else None)
            resp = page.goto(f"http://127.0.0.1:{PORT}{path}", wait_until="load")
            if not resp or resp.status != 200:
                problems.append((path, "http", resp.status if resp else None))
            page.wait_for_timeout(100)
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
            if res["tables"]:
                table_scroll.setdefault(path, {})[w] = res["tables"]
            if w == 1440:
                total_tables = max(total_tables, page.evaluate("() => document.querySelectorAll('.table-wrap').length"))
                links = page.evaluate("""() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))""")
                for h in links:
                    if h.startswith(("http", "mailto", "tel", "#", "javascript", "data:")):
                        continue
                    lp = urlparse(urljoin("http://x" + path, h)).path
                    local = ROOT / lp.lstrip("/")
                    if lp.endswith("/") or lp == "":
                        local = ROOT / lp.lstrip("/") / "index.html"
                    if not local.exists():
                        problems.append((path, "bad_link", h))
                    if lp.endswith("index.html"):
                        problems.append((path, "index.html_link", h))
                d = page.evaluate("""() => {const m={};document.querySelectorAll('[id]').forEach(e=>m[e.id]=(m[e.id]||0)+1);return Object.entries(m).filter(([k,v])=>v>1);}""")
                if d:
                    dup.extend(d)
                anchors = page.evaluate("""() => [...document.querySelectorAll('a[href^="#"]')].map(a=>a.getAttribute('href')).filter(h=>h.length>1)""")
                miss = [a for a in anchors if not page.evaluate("(s)=>!!document.querySelector(s)", a)]
                if miss:
                    problems.append((path, "bad_anchor", miss))
            ctx.close()
        if console or perrs or failed or overflow or imgs or dup:
            problems.append((path, {k: v for k, v in {"console": console[:3], "pageerror": perrs[:3],
                              "failed": failed[:3], "overflow": overflow, "imgs": imgs[:3], "dup": dup}.items() if v}))
        print(("FAIL " if (console or perrs or failed or overflow or imgs or dup) else "ok   ") + path)
    browser.close()
srv.shutdown()
print("pages:", len(PAGES), "widths:", WIDTHS)
print("table-wrap 내부 스크롤 남은 페이지:", json.dumps({k: v for k, v in table_scroll.items()}, ensure_ascii=False))
print("RESULT:", "FAIL" if problems else "ALL PASS")
for x in problems:
    print(" -", json.dumps(x, ensure_ascii=False)[:500])
