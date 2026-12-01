#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초당 월급 라이브 보드: 첫 화면 노출·자동 시작·일시정지·목표 진행·연동 검증."""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8766"
OUT = "/workspace/work/sbc-shots"
FAILS = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in [(1440, 900), (1280, 800), (1024, 768), (768, 1024), (430, 900), (390, 844), (360, 800)]:
        ctx = b.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE + "/index.html", wait_until="load")
        pg.wait_for_timeout(2200)
        box = pg.locator("#perpay").bounding_box()
        cnt = pg.locator("#ppCount").bounding_box()
        c0 = pg.text_content("#ppCount")
        pg.wait_for_timeout(1100)
        c1 = pg.text_content("#ppCount")
        ok(box is not None and cnt["y"] + cnt["height"] <= h,
           f"{w}x{h}: 카운터가 첫 화면 안(y={cnt['y']:.0f}, vh={h})")
        ok(box["y"] + box["height"] <= h, f"{w}x{h}: 카드 전체가 첫 화면 안(bottom={box['y'] + box['height']:.0f})")
        ok(float(c0.replace(",", "")) > 0 and float(c1.replace(",", "")) > float(c0.replace(",", "")),
           f"{w}x{h}: 자동 시작 {c0} → {c1}")
        ok(not errs, f"{w}x{h}: 콘솔 에러 없음 {errs[:2]}")
        ov = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        ok(ov <= 1, f"{w}x{h}: 가로 오버플로 {ov}")
        if w in (1440, 1024, 390, 360):
            print("   box", {k: round(v) for k, v in box.items()})
            pg.screenshot(path=f"{OUT}/top-{w}.png")
        if w == 390:
            pg.locator("#perpay").screenshot(path=f"{OUT}/ticker-390.png")
        pg.click("#ppToggle")
        v1 = pg.text_content("#ppCount")
        pg.wait_for_timeout(900)
        v2 = pg.text_content("#ppCount")
        ok(v1 == v2, f"{w}x{h}: 일시정지 중 값 고정 ({v1})")
        ok(pg.text_content("#ppToggle") in ("이어서", "시작"), f"{w}x{h}: 일시정지 후 버튼 문구")
        pg.click("#ppToggle")
        pg.wait_for_timeout(700)
        v3 = pg.text_content("#ppCount")
        ok(float(v3.replace(",", "")) > float(v2.replace(",", "")), f"{w}x{h}: 이어서 동작 {v2} → {v3}")
        pg.click("#ppReset")
        pg.wait_for_timeout(300)
        v4 = pg.text_content("#ppCount")
        ok(float(v4.replace(",", "")) < 30, f"{w}x{h}: 처음부터 초기화 {v4}")
        ctx.close()

    # 급여 연동 + 목표 진행 + 문구
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/index.html", wait_until="load")
    unit0 = pg.text_content("#ppSecond")
    goal0 = pg.text_content("#ppGoalLabel")
    left0 = pg.text_content("#ppGoalLeft")
    pg.fill("#salaryInput", "")
    pg.type("#salaryInput", "5000000")
    pg.wait_for_timeout(300)
    unit1 = pg.text_content("#ppSecond")
    print("unit", unit0, "->", unit1, "| goal", goal0, "|", left0)
    ok(unit0 != unit1, f"급여 변경 시 초당 값 갱신 {unit0} → {unit1}")
    ok("김밥" in goal0 and "남음" in left0, "목표 문구 표시")
    pg.wait_for_timeout(1200)
    ok(pg.text_content("#ppGoalLeft") != left0, "남은 금액이 줄어듦")
    t0 = pg.text_content("#ppTease")
    pg.wait_for_timeout(7000)
    t1 = pg.text_content("#ppTease")
    ok(t0 != t1, f"상태 문구 로테이션: '{t0}' → '{t1}'")
    pg.fill("#salaryInput", "0")
    pg.wait_for_timeout(300)
    ok(pg.text_content("#ppSecond") == "0원", "월급 0원일 때 0원 표시: " + pg.text_content("#ppSecond"))
    pg.evaluate("document.documentElement.dataset.theme='dark'")
    pg.wait_for_timeout(200)
    pg.screenshot(path=f"{OUT}/top-dark.png")
    ok(not errs, f"페이지 에러 없음 {errs[:2]}")
    ctx.close()
    b.close()

print("failures:", len(FAILS))
sys.exit(1 if FAILS else 0)
