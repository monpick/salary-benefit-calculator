#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""월급탐정 전 페이지 검증: 콘솔/페이지 에러, 실패 요청, 가로 오버플로(360~1440), 깨진 이미지, 깨진 내부 링크."""
import json
import ssl
import socket
import functools
import http.server
import socketserver
import threading
from pathlib import Path
from urllib.parse import urljoin, urlparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8777
PAGES = ["/", "/guides.html", "/about.html", "/privacy.html"] + [
    "/guide/" + p.name for p in sorted((ROOT / "guide").glob("*.html"))
]
WIDTHS = [1440, 1280, 1024, 768, 430, 390, 360]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


srv = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=str(ROOT)))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()

report = {"pages": {}}
with sync_playwright() as p:
    browser = p.chromium.launch()
    for path in PAGES:
        entry = {"console": [], "pageerror": [], "failed": [], "overflow": [], "broken_images": [], "bad_links": [], "http": None}
        for w in WIDTHS:
            ctx = browser.new_context(viewport={"width": w, "height": 900})
            page = ctx.new_page()
            page.on("console", lambda m, e=entry: e["console"].append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err, e=entry: e["pageerror"].append(str(err)))
            page.on("requestfailed", lambda r, e=entry: e["failed"].append(r.url) if "127.0.0.1" in r.url else None)
            resp = page.goto("http://127.0.0.1:%d%s" % (PORT, path), wait_until="load")
            entry["http"] = resp.status if resp else None
            page.wait_for_timeout(150)
            res = page.evaluate(
                """() => {
                    const de = document.documentElement;
                    return {overflow: de.scrollWidth - window.innerWidth,
                            imgs: [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.currentSrc || i.src)};
                }"""
            )
            if res["overflow"] > 1:
                entry["overflow"].append((w, res["overflow"]))
            if res["imgs"]:
                entry["broken_images"].extend(res["imgs"])
            if w == 1440:
                links = page.evaluate("""() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))""")
                for h in links:
                    if h.startswith(("http", "mailto", "tel", "#", "javascript", "data:")):
                        continue
                    url = urljoin("http://x" + path, h)
                    p2 = urlparse(url).path
                    if p2.endswith("/") or p2 == "":
                        local = ROOT / p2.lstrip("/") / "index.html"
                    else:
                        local = ROOT / p2.lstrip("/")
                    if not local.exists():
                        entry["bad_links"].append(h)
            ctx.close()
        report["pages"][path] = entry
    browser.close()
srv.shutdown()

bad = False
for path, e in report["pages"].items():
    problems = {k: v for k, v in e.items() if k in ("console", "pageerror", "failed", "overflow", "broken_images", "bad_links") and v}
    if e["http"] != 200:
        problems["http"] = e["http"]
    if problems:
        bad = True
        print("FAIL", path, json.dumps(problems, ensure_ascii=False)[:800])
    else:
        print("ok  ", path)
print("PAGES:", len(report["pages"]), "WIDTHS:", WIDTHS)
print("RESULT:", "FAIL" if bad else "ALL PASS")
