#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초당월급 보드 안 '내 월급' 입력 검증.

- 보드 안 입력칸(만원)에 230을 입력하면 초·분·시간당 금액과 김밥·아메리카노·치킨 시간이 즉시 바뀌고,
  세전 모드에서는 아래 계산기 월급 칸·슬라이더·연봉 환산까지 같이 움직인다.
- 실수령 모드에서는 입력한 실수령액 ÷ 209시간으로 바로 계산하고, 아래 계산기 값은 건드리지 않는다.
- 예시 칩(230·300·350·500만)과 세전/실수령 전환이 동작한다.
- 360·390px에서 보드가 첫 화면 안에 들어오고 가로 오버플로가 없다.
"""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8766"
FAILS = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def num(text):
    return int(float(text.replace(",", "").replace("원", "").strip()))


with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- 동작 ----------
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto(BASE + "/index.html", wait_until="load")
    pg.wait_for_timeout(500)

    ok(pg.input_value("#ppSalary") == "350", "보드 입력칸 기본값 350만원")
    ok(pg.get_attribute("[data-pp-basis=gross]", "aria-pressed") == "true", "기본 기준은 세전")
    base_second = pg.text_content("#ppSecond")
    base_miles = pg.eval_on_selector_all("#perpay .perpay-time", "els => els.map(e => e.textContent)")

    # 보드 안 입력칸에 230 입력 (세전 230만원)
    pg.fill("#ppSalary", "")
    pg.type("#ppSalary", "230")
    pg.wait_for_timeout(250)
    mini_net = num(pg.text_content("#miniNet"))
    expected_hour = round(mini_net / 209)
    ok(pg.input_value("#salaryInput") == "2,300,000", "세전 입력 시 아래 계산기 월급 칸 동기화: " + pg.input_value("#salaryInput"))
    ok(pg.input_value("#salaryRange") == "2300000", "급여 슬라이더 동기화")
    ok(pg.text_content("#annualSalary") == "2,760만원", "연봉 환산 갱신: " + pg.text_content("#annualSalary"))
    ok(num(pg.text_content("#ppHour")) == expected_hour, f"시간당 실수령 계산 {pg.text_content('#ppHour')} (기대 {expected_hour:,}원)")
    ok(pg.text_content("#ppSecond") == f"{mini_net / 209 / 3600:.2f}원",
       "초당 실수령 계산 " + pg.text_content("#ppSecond"))
    ok(pg.text_content("#ppSecond") != base_second, f"초당 값 즉시 갱신 {base_second} → {pg.text_content('#ppSecond')}")
    miles_230 = pg.eval_on_selector_all("#perpay .perpay-time", "els => els.map(e => e.textContent)")
    ok(all(a != b for a, b in zip(base_miles, miles_230)), f"김밥·아메리카노·치킨 시간 즉시 갱신 {base_miles} → {miles_230}")
    ok(pg.text_content("#ppTease").find(f"{mini_net / 209 / 3600:.2f}") >= 0, "상태 문구도 새 초당 금액 기준: " + pg.text_content("#ppTease"))

    # 실수령 직접 입력 모드
    pg.click("[data-pp-basis=net]")
    pg.wait_for_timeout(250)
    ok(pg.get_attribute("[data-pp-basis=net]", "aria-pressed") == "true", "실수령 버튼 활성 표시")
    ok(pg.text_content("#ppBasisWord") == "실수령", "스크린리더용 기준 문구 전환")
    ok(pg.input_value("#ppSalary") == "209", "실수령 전환 시 현재 실수령액(209만)으로 시작: " + pg.input_value("#ppSalary"))
    calc_net_before = pg.text_content("#miniNet")

    pg.fill("#ppSalary", "")
    pg.type("#ppSalary", "230")
    pg.wait_for_timeout(250)
    ok(pg.text_content("#ppSecond") == "3.06원", "실수령 230만 → 초당 3.06원: " + pg.text_content("#ppSecond"))
    ok(pg.text_content("#ppMinute") == "183원", "실수령 230만 → 분당 183원: " + pg.text_content("#ppMinute"))
    ok(pg.text_content("#ppHour") == "11,005원", "실수령 230만 → 시간당 11,005원: " + pg.text_content("#ppHour"))
    net_miles = pg.eval_on_selector_all("#perpay .perpay-time", "els => els.map(e => e.textContent)")
    ok(net_miles == ["약 19분", "약 25분", "약 2시간 5분"], "실수령 230만 마일스톤: " + str(net_miles))
    ok(pg.text_content("#miniNet") == calc_net_before, "실수령 모드는 아래 계산기 값을 바꾸지 않음: " + calc_net_before)
    ok(pg.input_value("#salaryInput") == "2,300,000", "실수령 모드에서도 계산기 월급 칸 유지")

    # 예시 칩 (실수령 모드)
    pg.click("[data-pp-chip='500']")
    pg.wait_for_timeout(250)
    ok(pg.input_value("#ppSalary") == "500", "칩 클릭 시 입력칸 500만")
    ok(pg.text_content("#ppHour") == "23,923원", "실수령 500만 → 시간당 23,923원: " + pg.text_content("#ppHour"))
    ok(pg.get_attribute("[data-pp-chip='500']", "aria-pressed") == "true", "선택한 칩 활성 표시")

    # 세전으로 복귀 → 계산기와 다시 동기화
    pg.click("[data-pp-basis=gross]")
    pg.wait_for_timeout(250)
    ok(pg.input_value("#ppSalary") == "230", "세전 복귀 시 계산기 월급(230만) 표시: " + pg.input_value("#ppSalary"))
    ok(num(pg.text_content("#ppHour")) == expected_hour, "세전 복귀 시 계산기 기준으로 복원")

    # 세전 모드 칩 → 계산기까지 변경
    pg.click("[data-pp-chip='500']")
    pg.wait_for_timeout(300)
    ok(pg.input_value("#salaryInput") == "5,000,000", "세전 모드 칩이 계산기 월급도 변경: " + pg.input_value("#salaryInput"))
    ok(pg.text_content("#ppSecond") != "", "칩 후 초당 금액 표시")
    ok(not errs, f"콘솔·페이지 에러 없음 {errs[:2]}")
    ctx.close()

    # ---------- 모바일 레이아웃 ----------
    for w, h in [(390, 844), (360, 800)]:
        ctx = b.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE + "/index.html", wait_until="load")
        pg.wait_for_timeout(700)
        ov = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        box = pg.locator("#perpay").bounding_box()
        ok(ov <= 1, f"{w}px 가로 오버플로 {ov}")
        ok(box["y"] + box["height"] <= h,
           f"{w}px 보드가 첫 화면 안(bottom={box['y'] + box['height']:.0f}, vh={h})")
        # 입력칸·칩이 보드 밖으로 넘치지 않는지
        inside = pg.evaluate("""() => {
            const b = document.querySelector('#perpay').getBoundingClientRect();
            return [...document.querySelectorAll('#perpay .pt-salary input, #perpay .pt-chip, #perpay .pt-basis-btn')]
                .every(e => { const r = e.getBoundingClientRect(); return r.left >= b.left - 1 && r.right <= b.right + 1; });
        }""")
        ok(inside, f"{w}px 입력·칩이 보드 안에 들어옴")
        pg.locator("#perpay").screenshot(path=f"/workspace/work/sbc-shots/board-input-{w}.png")
        ok(not errs, f"{w}px 에러 없음")
        ctx.close()

    b.close()

print("failures:", len(FAILS))
sys.exit(1 if FAILS else 0)
