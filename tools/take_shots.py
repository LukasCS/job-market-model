"""Takes real browser screenshots of the static page (1280x800) into shots/browser-*.png.

    python -m pip install playwright
    python -m playwright install chromium
    python tools/take_shots.py

Serves site/ on this computer (run `node tools/build_site.mjs` first), opens it in Chromium, waits
until the page says the model loaded, then shows the dashboard, the country profiles and a query typed
into the "Ask the model" box. Needs no internet access: the page loads everything from site/.
Not run on the build machine, which had no browser.
"""
import functools
import http.server
import pathlib
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
SHOTS = ROOT / "shots"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    SHOTS.mkdir(exist_ok=True)
    errors = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(url)
            page.wait_for_selector("body[data-ready]", timeout=120_000)
            if page.get_attribute("body", "data-ready") != "yes":
                raise SystemExit("the page did not load: " + page.inner_text("#status"))
            page.wait_for_timeout(2000)
            page.screenshot(path=SHOTS / "browser-1-dashboard.png")
            page.get_by_role("button", name="Country profiles (nested)").click()
            page.wait_for_timeout(2000)
            page.screenshot(path=SHOTS / "browser-2-country-profiles.png")
            page.fill("#own", "postings -> {\n  group_by: salary_band\n  aggregate: posting_count, avg_salary_usd\n}")
            page.click("#own-run")
            page.wait_for_timeout(2000)
            page.locator("#own").scroll_into_view_if_needed()
            page.screenshot(path=SHOTS / "browser-3-own-query.png")
            browser.close()
    finally:
        srv.shutdown()
    print("wrote shots/browser-1-dashboard.png, browser-2-country-profiles.png, browser-3-own-query.png")
    if errors:
        print("browser console errors:")
        for e in errors:
            print("  ", e)


if __name__ == "__main__":
    main()
