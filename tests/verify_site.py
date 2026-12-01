#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""월급탐정 13페이지 검증: 콘솔/페이지 에러, 실패 요청, 가로 오버플로, 깨진 이미지, 중복 id, 내부 링크."""
import json
import re
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8766"
ROOT = Path("/workspace/work/sbc")
PAGES = ["/index.html", "/guides.html", "/about.html", "/privacy.html"] + [
    "/guide/" + p.name for p in sorted((ROOT / "guide").glob("*.html"))
]
WIDTHS = [1440, 1280, 1024, 768, 430, 390, 360]

report = {"pages": {}, "errors": []}

with sync_playwright() as p:
    browser = p.chromium.launch()
    for path in PAGES:
        entry = {"console": [], "pageerror": [], "failed": [], "overflow": [], "broken_images": [], "dup_ids": []}
        for w in WIDTHS:
            ctx = browser.new_context(viewport={"width": w, "height": 900})
            page = ctx.new_page()
            page.on("console", lambda m, e=entry: e["console"].append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err, e=entry: e["pageerror"].append(str(err)))
            page.on("requestfailed", lambda r, e=entry: e["failed"].append(r.url))
            resp = page.goto(BASE + path, wait_until="load")
            if resp is None or resp.status != 200:
                entry["console"].append(f"HTTP {resp.status if resp else 'none'}")
            page.wait_for_timeout(120)
            res = page.evaluate(
                """() => {
                    const de = document.documentElement;
                    const overflow = de.scrollWidth - window.innerWidth;
                    const imgs = [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.currentSrc || i.src);
                    const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
                    const dup = ids.filter((v, i) => ids.indexOf(v) !== i);
                    return {overflow, imgs, dup: [...new Set(dup)]};
                }"""
            )
            if res["overflow"] > 1:
                entry["overflow"].append({"width": w, "px": res["overflow"]})
            for i in res["imgs"]:
                entry["broken_images"].append({"width": w, "src": i})
            for d in res["dup"]:
                entry["dup_ids"].append(d)
            ctx.close()
        report["pages"][path] = entry

    # 내부 링크·앵커 검사 (1440 기준)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    links = set()
    for path in PAGES:
        page.goto(BASE + path, wait_until="domcontentloaded")
        hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))")
        for h in hrefs:
            if not h or h.startswith(("http://", "https://", "mailto:", "#", "data:")):
                continue
            links.add((path, h))
    broken = []
    for src, h in sorted(links):
        target, _, frag = h.partition("#")
        if target == "":
            continue
        base_dir = Path(src).parent
        resolved = (base_dir / target).as_posix()
        resolved = re.sub(r"/\./", "/", resolved)
        f = ROOT / resolved.lstrip("/")
        if not f.exists():
            broken.append({"from": src, "href": h, "reason": "missing file"})
            continue
        try:
            code = urllib.request.urlopen(BASE + "/" + resolved.lstrip("/")).status
        except Exception as e:  # noqa
            code = str(e)
        if code != 200:
            broken.append({"from": src, "href": h, "reason": f"http {code}"})
        if frag and frag != "":
            html = f.read_text(encoding="utf-8")
            if f'id="{frag}"' not in html:
                broken.append({"from": src, "href": h, "reason": "missing anchor"})
    report["internal_links_checked"] = len(links)
    report["broken_links"] = broken
    ctx.close()
    browser.close()

issues = 0
for path, e in report["pages"].items():
    bad = e["console"] or e["pageerror"] or e["failed"] or e["overflow"] or e["broken_images"] or e["dup_ids"]
    if bad:
        issues += 1
print("pages:", len(report["pages"]), "widths:", len(WIDTHS))
print("pages with issues:", issues)
print("internal links checked:", report["internal_links_checked"], "broken:", len(report["broken_links"]))
if issues:
    for path, e in report["pages"].items():
        if any(e.values()):
            print(path, json.dumps(e, ensure_ascii=False)[:800])
for b in report["broken_links"][:20]:
    print("BROKEN", b)
sys.exit(1 if issues or report["broken_links"] else 0)
