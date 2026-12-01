#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초당 월급 마일스톤: 목표 금액을 작게 바꾼 임시 사본으로 달성 토스트·표시·마무리 문구 확인."""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SRC = Path("/workspace/work/sbc/index.html")
TMP = Path("/workspace/work/sbc/__ticker_fixture.html")
FAILS = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


html = SRC.read_text(encoding="utf-8")
html = html.replace('data-price="3500"', 'data-price="6"')
html = html.replace('data-price="4500"', 'data-price="9"')
html = html.replace('data-price="23000"', 'data-price="12"')
TMP.write_text(html, encoding="utf-8")
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + str(TMP), wait_until="load")
        pg.wait_for_timeout(4200)
        toast = pg.text_content("#toast")
        hits = pg.evaluate("document.querySelectorAll('#perpay .perpay-mile.is-hit').length")
        label = pg.text_content("#ppGoalLabel")
        left = pg.text_content("#ppGoalLeft")
        cnt = pg.text_content("#ppCount")
        print("count", cnt, "| toast", toast, "| hit", hits, "| goal", label, "|", left)
        ok("벌었어요" in toast, f"목표 달성 토스트 표시: {toast}")
        ok(hits == 3, f"달성한 목표 3개 표시: {hits}")
        ok("치킨값" in label and "메뉴" in left, f"전부 달성 후 문구: {label} / {left}")
        bar = pg.evaluate("document.getElementById('ppGoalBar').style.width")
        ok(bar == "100%", f"목표 바 100%: {bar}")
        ok(not errs, f"페이지 에러 없음 {errs[:2]}")
        pg.locator("#perpay").screenshot(path="/workspace/work/sbc-shots/ticker-done.png")
        b.close()
finally:
    TMP.unlink(missing_ok=True)

print("failures:", len(FAILS))
sys.exit(1 if FAILS else 0)
