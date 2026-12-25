"""A studio to test against: a real server with an empty store of its own.
The fixtures `start` and `live` in conftest.py make one."""

import http.client
import json
import time
from pathlib import Path

from tests.live_server import start_live_server

JSON = {"Content-Type": "application/json"}
HOME = "Plan an ad campaign before you pay for it"       # the heading of the Runs page
BLANK = {"currency": "USD", "products": [{}], "audience": {}, "campaigns": [{}]}
FILE = {"name": "Small", "currency": "USD",
        "products": [{"name": "Shoe", "price_minor": 5000, "unit_cost_minor": 2000}],
        "audience": {"people": 10_000}, "campaigns": [{"budget_minor": 25_000, "weeks": 1}],
        "run": {"simulated_people": 100, "repeat_check": False}}
#: The trail shoe starter with 300 people. tests/test_report.py keeps it up to date.
TRAIL_REPORT = Path(__file__).parent / "data" / "trail_report.json"


def trail_report():
    """A finished run as the server sends it, without running it."""
    return json.loads(TRAIL_REPORT.read_text(encoding="utf-8"))


class Studio:
    def __init__(self, store, **options):
        self.store = store
        self.server = start_live_server(store=store, **options)

    def raw(self, method, path, body=None, headers=JSON):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.port, timeout=60)
        try:
            conn.request(method, path, body, headers)
            r = conn.getresponse()
            return r.status, r.read()
        finally:
            conn.close()

    def __call__(self, method, path, body=None, headers=JSON):
        text = None if method in ("GET", "DELETE") else json.dumps({} if body is None else body)
        status, answer = self.raw(method, path, text, headers)
        return status, json.loads(answer)

    def ok(self, method, path, body=None):
        status, answer = self(method, path, body)
        assert status in (200, 201, 202), (status, answer)
        return answer

    def finish(self, job):
        end = time.monotonic() + 60
        while (now := self.ok("GET", f"/api/job/{job['id']}"))["status"] == "running":
            assert time.monotonic() < end, now
            time.sleep(0.02)
        return now

    def plan(self, file):
        return self.ok("POST", "/api/plans", {"file": file})

    def run(self, file):
        job = self.finish(self.ok("POST", f"/api/plans/{self.plan(file)['id']}/run"))
        assert job["status"] == "done", job
        return self.ok("GET", f"/api/runs/{job['run_id']}")


#: Where the new page is until it replaces the old one.
PAGE = "/static/app/index.html"
WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]


class Screen:
    """`live` is the server; `open` shows a page of it."""

    def __init__(self, browser, live):
        self.browser, self.live = browser, live
        self.wrong, self.expected, self.contexts = [], [], []

    def open(self, path="/", *, theme="light", width=1280, height=900, locale="en-US", still=True, ready=True):
        context = self.browser.new_context(
            viewport={"width": width, "height": height}, color_scheme=theme, locale=locale,
            reduced_motion="reduce" if still else "no-preference")
        self.contexts.append(context)
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.on("console", lambda m: self.wrong.append(m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: self.wrong.append(str(e)))
        page.on("request", lambda r: None if r.url.startswith((self.live.server.base, "blob:", "data:"))
                else self.wrong.append(f"left this computer: {r.url}"))
        page.goto(f"{self.live.server.base}{PAGE}#{path}")
        if ready:
            page.locator("h1").wait_for()
        return page

    def expect_error(self, text):
        """The browser itself reports a refused request in its console."""
        self.expected.append(text)

    def close(self):
        for context in self.contexts:
            context.close()
        assert [w for w in self.wrong if not any(e in w for e in self.expected)] == []


def accessible(page):
    """No WCAG 2.0 to 2.2 A or AA rule that axe can check is broken, and nothing
    makes the page scroll sideways."""
    from axe_playwright_python.sync_playwright import Axe
    found = Axe().run(page, options={"runOnly": {"type": "tag", "values": WCAG}, "resultTypes": ["violations"]})
    broken = [(v["id"], [n["html"][:160] for n in v["nodes"]]) for v in found.response["violations"]]
    assert broken == []
    wide = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
    assert wide[0] <= wide[1], f"the page is {wide[0]} wide on a screen of {wide[1]}"
