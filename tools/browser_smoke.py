"""Drive both student journeys in a real Chromium browser and retain review screenshots."""

import os
import socket
import threading
import time
from pathlib import Path
import uvicorn
from playwright.sync_api import sync_playwright, expect
from app.config import ROOT, settings
from app.main import app


def read_retry_journey(browser, url):
    page = browser.new_page()
    failed_reads = []

    def busy(route):
        failed_reads.append(route.request.url)
        route.fulfill(
            content_type="text/event-stream",
            body='event: stage\ndata: "read"\n\nevent: error\ndata: '
            '{"code":"provider_busy","message":"The provider is temporarily busy."}\n\n',
        )

    page.route("**/api/sessions/*/read", busy, times=2)
    page.goto(url)
    page.get_by_role("button", name="Quadratic formula", exact=False).click()
    for _ in range(2):
        expect(page.get_by_role("alert").filter(has_text="temporarily busy")).to_be_visible()
        expect(page.locator(".spinner")).to_have_count(0)
        page.get_by_role("button", name="Retry reading").click()
    expect(page.get_by_role("button", name="Looks right")).to_be_visible()
    assert len(failed_reads) == 2 and failed_reads[0] == failed_reads[1]
    session_id = page.evaluate("sessionStorage.getItem('kalam-session')")
    assert failed_reads[0] == f"{url}/api/sessions/{session_id}/read"
    page.close()


def keyboard_journey(browser, url):
    page = browser.new_page(viewport={"width": 360, "height": 800})
    devtools = page.context.new_cdp_session(page)
    devtools.send("Network.enable")
    devtools.send(
        "Network.emulateNetworkConditions",
        {
            "offline": False,
            "latency": 180,
            "downloadThroughput": 190_000,
            "uploadThroughput": 75_000,
            "connectionType": "cellular3g",
        },
    )
    page.goto(url)

    def tab_to(target):
        target.wait_for()
        for _ in range(90):
            if target.evaluate("element => element === document.activeElement"):
                return
            page.keyboard.press("Tab")
        raise AssertionError("Keyboard focus did not reach the requested control")

    tab_to(page.get_by_role("button", name="Quadratic formula", exact=False))
    page.keyboard.press("Enter")
    tab_to(page.get_by_role("button", name="Looks right"))
    page.keyboard.press("Enter")
    for text in ["+7", "3 and 1/2", "2 and 7", "3 and 8"]:
        if text in ("2 and 7", "3 and 8"):
            round_label = "Twin problem 1 of 2" if text == "2 and 7" else "Twin problem 2 of 2"
            expect(page.locator(".twinbox b")).to_have_text(round_label)
        tab_to(page.locator("#reply"))
        page.keyboard.insert_text(text)
        page.keyboard.press("Control+Enter")
        expect(page.locator(".bubble.student").last).to_contain_text(text)
    expect(page.get_by_text("You carried the idea across.")).to_be_visible()
    page.close()
    page = browser.new_page(viewport={"width": 360, "height": 800})
    page.goto(url)
    page.locator("#language").select_option("hi")
    page.get_by_role("button", name="Algebraic identities", exact=False).click()
    page.get_by_role("button", name="पढ़ाई सही है").click()
    expect(page.locator(".bubble.tutor").first).to_contain_text("क्या")
    assert "शिक्षक के नोट्स" in page.locator("main").aria_snapshot()
    page.close()
    print(
        "Keyboard-only journey passed under throttled 3G. Hindi tutor and accessibility-tree checks passed."
    )


def run():
    settings.llm_mode = "replay"
    output = ROOT / "docs" / "screenshots"
    output.mkdir(parents=True, exist_ok=True)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    settings.rate_limit_per_min = 500
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    worker.start()
    while not server.started:
        time.sleep(0.03)
    url = f"http://127.0.0.1:{port}"
    browser_path = os.getenv("BROWSER_EXECUTABLE")
    if not browser_path and os.name == "nt":
        edge = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft/Edge/Application/msedge.exe"
        if edge.is_file():
            browser_path = str(edge)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=browser_path, headless=True)
            for width, sample, replies, answers in [
                (1280, "Quadratic formula", ["+7", "3 and 1/2"], ["2 and 7", "3 and 8"]),
                (
                    360,
                    "Algebraic identities",
                    ["I'm stuck", "samajh nahi aaya", "just tell me", "middle term", "x^2 + 4x + 4", "2"],
                    ["4", "3"],
                ),
            ]:
                page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme="light")
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
                page.route(
                    "**/*",
                    lambda route: route.continue_() if route.request.url.startswith(url) else route.abort(),
                )
                page.goto(url)
                expect(page.get_by_role("heading", name="Start a notebook")).to_be_visible()
                page.evaluate("document.fonts.ready")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if width == 1280:
                    page.screenshot(path=str(output / "workspace.png"), full_page=True)
                page.get_by_role("button", name=sample, exact=False).click()
                page.get_by_role("button", name="Looks right").wait_for()
                expect(page.locator(".mistake-box")).to_have_count(0)
                page.reload()
                page.get_by_role("button", name="Looks right").click()
                expect(page.locator("#reply")).to_be_visible(timeout=25000)
                expect(page.locator(".mistake-box")).to_have_count(1)
                expect(page.locator(".mistake-box")).to_have_attribute(
                    "data-step", "3" if width == 1280 else "2"
                )
                if width == 1280:
                    page.screenshot(path=str(output / "notebook.png"), full_page=True)
                for text in replies:
                    page.locator("#reply").fill(text)
                    page.get_by_role("button", name="Send", exact=True).click()
                    expect(page.locator(".bubble.student").last).to_contain_text(text, timeout=20000)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if width == 360 and text == "samajh nahi aaya":
                        page.screenshot(path=str(output / "mobile.png"), full_page=True)
                for round_number, answer in enumerate(answers, 1):
                    expect(page.locator(".twinbox b")).to_have_text(f"Twin problem {round_number} of 2")
                    expect(page.locator(".finish")).to_have_count(0)
                    page.locator("#reply").fill(answer)
                    page.get_by_role("button", name="Send", exact=True).click()
                expect(page.get_by_text("You carried the idea across.")).to_be_visible()
                expect(page.locator(".mistake-box")).to_have_count(0)
                page.reload()
                expect(page.get_by_text("You carried the idea across.")).to_be_visible()
                assert not errors, errors
                print(
                    f"{width}px: {sample}, reload, twin passed; zero horizontal overflow or console errors"
                )
                page.close()
            read_retry_journey(browser, url)
            keyboard_journey(browser, url)
            browser.close()
    finally:
        server.should_exit = True
        worker.join(6)


if __name__ == "__main__":
    run()
