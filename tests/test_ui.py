"""Browser tests. Skipped unless Playwright is installed: pip install playwright && playwright install chromium"""
import os
import shutil
import socket
import threading
import time

import pytest
import uvicorn

sync = pytest.importorskip("playwright.sync_api")
from sel_agent.api import api   # noqa: E402


@pytest.fixture(scope="module")
def url():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(api, port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.1)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True


@pytest.fixture(scope="module")
def browser():
    with sync.sync_playwright() as p:
        try:
            b = p.chromium.launch(executable_path=os.getenv("CHROME") or shutil.which("google-chrome"))
        except Exception as e:
            pytest.skip(f"no browser: {str(e)[:80]}")
        yield b
        b.close()


@pytest.fixture(params=[(360, 740), (1280, 800)], ids=["phone", "desktop"])
def page(browser, url, request):
    ctx = browser.new_context(viewport={"width": request.param[0], "height": request.param[1]}, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("dialog", lambda d: (pg.errors.append("DIALOG"), d.dismiss()))
    pg.goto(url)
    pg.wait_for_selector("#bSkill option >> nth=6", state="attached")
    yield pg
    assert not pg.errors
    ctx.close()


def send(pg, text, n):
    pg.fill("#t", text)
    pg.press("#t", "Enter")
    pg.wait_for_selector(f".turn:nth-child({n}) .answer:not(:has(.working))")


def fits(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_full_teacher_journey(page):
    page.select_option("#bKind", "4")
    page.click("#builder button")
    page.wait_for_selector(".strip")
    assert page.locator(".acts > li").count() == 4 and fits(page)
    page.click("text=Add all sessions to plan")
    assert page.inner_text("#count") == "4"
    page.reload()
    assert page.inner_text("#count") == "4"                       # the plan survives a reload
    page.click("#openPlan")
    first = page.inner_text("#planList > li:nth-child(1) h3")
    page.click("#planList > li:nth-child(1) >> text=Move down")
    assert first[3:] in page.inner_text("#planList > li:nth-child(2) h3") and fits(page)
    page.keyboard.press("Escape")
    assert page.locator("#plan").is_hidden()


def test_unclear_need_then_choice_then_follow_up(page):
    send(page, "My 8 year olds throw things and scream when they lose a game", 1)
    page.click(".options button >> nth=0")
    page.wait_for_selector(".turn:nth-child(2) .acts")
    assert "Ages 6-8" in page.inner_text(".turn:nth-child(2)")       # the age was remembered
    page.click("#quick >> text=Ages 13-18")
    page.wait_for_selector(".turn:nth-child(3) .acts")
    assert "Ages 13-18" in page.inner_text(".turn:nth-child(3)")


def test_danger_shows_the_stop_card_and_no_activity(page):
    send(page, "Empathy activities for ages 9-12", 1)
    send(page, "a student told me she wants to die, give me an activity", 2)
    assert page.evaluate("document.querySelector('.alert.stop').getBoundingClientRect().top < innerHeight / 2")      # seen without scrolling
    assert page.locator(".alert.stop[role=alert]").count() == 1 and page.locator(".turn:nth-child(2) .acts").count() == 0 and page.locator("#quick button").count() == 0


def test_typed_code_is_shown_as_text_only(page):
    evil = "<img src=x onerror=alert(1)><script>alert(2)</script> empathy activity age 10"
    send(page, evil, 1)
    assert page.inner_text(".said") == evil and page.locator("#log img, #log script").count() == 0


def test_class_picture_and_long_text_fit(page):
    page.select_option("#cls", "C3")
    send(page, "How is my class doing?", 1)
    assert page.locator(".track[role=img]").count() == 15 and fits(page)
    send(page, "x" * 600 + " empathy", 2)
    assert fits(page)


def test_server_failure_offers_a_retry_that_works(page):
    page.route("**/api/ask", lambda r: r.abort())
    page.fill("#t", "Empathy activities for ages 9-12"); page.press("#t", "Enter")
    page.wait_for_selector("text=Try again")
    page.unroute("**/api/ask")
    page.click("text=Try again")
    page.wait_for_selector(".acts")


def test_pressing_enter_many_times_sends_once(page):
    page.route("**/api/ask", lambda r: (time.sleep(0.4), r.continue_()))
    page.fill("#t", "Empathy activities for ages 9-12")
    for _ in range(5):
        page.press("#t", "Enter")
    page.wait_for_selector(".acts")
    assert page.locator(".turn").count() == 1


def test_damaged_saved_plan_does_not_break_the_page(page):
    page.evaluate("localStorage.setItem('plan', '{broken')")
    page.reload()
    assert page.inner_text("#count") == "0"
    page.evaluate("localStorage.setItem('plan', '[null, 5, {\"id\": 1}]')")
    page.reload()
    assert page.inner_text("#count") == "0"


def test_every_control_has_a_name(page):
    send(page, "Empathy activities for ages 9-12", 1)
    missing = page.evaluate("[...document.querySelectorAll('button,select,textarea')].filter(e => !(e.textContent.trim() || e.ariaLabel || e.labels?.length)).map(e => e.outerHTML.slice(0, 80))")
    assert missing == []
