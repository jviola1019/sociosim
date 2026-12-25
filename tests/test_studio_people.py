"""Three people, each doing a whole job in the studio: every run here is a real one."""

import csv
import io
import re

import pytest

from tests.studio import FILE, HOME, accessible
from tests.test_studio_evidence import AGAIN, cells, opened, save
from tests.test_studio_running import begin
from tests.test_studio_setup import heading, on_next, section

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect


def finished(page):
    """The summary of the run that was just started, and the run's id."""
    page.wait_for_url(re.compile(r"#/runs/\w+/summary$"), timeout=60_000)
    page.locator(".figures").wait_for()
    return page.url.split("/")[-2]


def figures(page):
    """The row of figures: {name: amount}."""
    return dict(page.locator(".figures > div").evaluate_all(
        "all => all.map(d => [d.querySelector('dt').innerText.trim(), d.querySelector('b').innerText.trim()])"))


def test_marketing_user_plans_runs_and_exports(studio):
    page = studio.open()
    heading(page, HOME)
    page.get_by_role("button", name="Blank plan").click()
    page.get_by_label("Product name").fill("Rain jacket")
    page.get_by_label("Price", exact=True).fill("90")
    page.get_by_label("Cost of one sale").fill("35")
    on_next(page)
    page.get_by_label("How many people?").fill("20,000")
    on_next(page)
    page.get_by_label("Budget", exact=True).fill("500")
    on_next(page)
    section(page, "Advanced")
    page.get_by_label("Exact number of people").fill("100")
    page.get_by_role("switch").uncheck()
    begin(page)
    run_id = finished(page)
    shown = figures(page)
    report = studio.live.ok("GET", f"/api/runs/{run_id}")["report"]
    assert report["scenario"]["campaigns"][0]["budget_minor"] == 50_000
    assert shown["Spent on ads"] == f"${report['campaigns'][0]['spend_minor'] / 100:,.0f}"

    for tab in ("Feed", "Marketing", "Evidence"):
        page.get_by_role("link", name=tab, exact=True).click()
        expect(page.get_by_role("link", name=tab, exact=True)).to_have_attribute("aria-current", "page")
        expect(page.get_by_role("heading", level=1)).to_be_visible()
        accessible(page)
    rows = list(csv.reader(io.StringIO(save(page, "Spreadsheet").path().read_text(encoding="utf-8-sig"))))
    spent = next(r for r in rows if r[0] == "Spent on ads")
    assert float(spent[1]) == pytest.approx(report["campaigns"][0]["spend_minor"] / 100)
    page.get_by_role("button", name="Save report").click()
    page.get_by_role("menuitem", name="Report to print").click()
    expect(page.get_by_role("heading", level=1).first).to_have_text("Rain jacket")
    expect(page.locator(".paper .chapter")).to_have_count(4)


def test_finance_user_compares_two_budgets_in_euros(studio):
    page = studio.open()
    page.get_by_role("button", name="Preferences").click()
    page.get_by_label("New plans use").select_option("EUR")
    page.keyboard.press("Escape")
    page.get_by_role("button", name="Blank plan").click()
    page.get_by_label("Product name").fill("Lamp")
    page.get_by_label("Price", exact=True).fill("80")
    page.get_by_label("Cost of one sale").fill("30")
    page.get_by_role("link", name="Audience").click()
    page.get_by_label("How many people?").fill("20000")
    page.get_by_role("link", name="Advertising").click()
    page.get_by_label("Budget", exact=True).fill("300")
    page.get_by_label("Market price for 1,000 views").fill("7.50")      # ours is in dollars only, so the studio asks
    page.get_by_role("link", name="Review and run").click()
    section(page, "Advanced")
    page.get_by_label("Exact number of people").fill("100")
    page.get_by_role("switch").uncheck()
    begin(page)
    first = finished(page)
    assert figures(page)["Spent on ads"].startswith("€")

    page.get_by_role("button", name="Edit and run again").click()
    page.get_by_label("Plan name").or_(page.get_by_label("Product name")).first.wait_for()
    page.get_by_role("link", name="Advertising").click()
    page.get_by_label("Budget", exact=True).fill("600")
    page.get_by_role("link", name="Review and run").click()
    page.get_by_label("Name").fill("Lamp, double budget")
    begin(page)
    page.wait_for_url(re.compile(r"#/jobs/"))
    second = finished(page)
    assert second != first

    page.get_by_role("link", name="Runs", exact=True).click()
    page.get_by_role("checkbox", name="Compare Lamp", exact=True).check()
    page.get_by_role("checkbox", name="Compare Lamp, double budget").check()
    page.get_by_role("button", name="Compare 2 runs").click()
    expect(page.get_by_role("heading", level=1)).to_contain_text("leave")
    assert cells(page, "What is different") == [["Budget", "€300", "€600"]]
    spent = next(r for r in cells(page, "What happened") if r[0] == "Spent")
    assert all(x.startswith("€") for x in spent[1:3])
    assert "$" not in page.locator("main").inner_text()
    accessible(page)


def test_quant_user_repeats_a_run_and_gets_the_same_fingerprint(studio):
    run = studio.live.run({**FILE, "name": "Base", "run": {"simulated_people": 100, "repeat_check": True}})
    page = studio.open(f"/runs/{run['id']}/evidence")
    opened(page, "For a check")
    expect(page.locator(".check")).to_contain_text("Passed. A second run with the same seed gave the same events.")
    mine = run["report"]["evidence"]["fingerprint"]
    expect(page.locator(".check")).to_contain_text(mine)

    page.get_by_role("button", name="Edit and run again").click()
    heading(page, "What are you selling?")
    page.get_by_role("link", name="Review and run").click()
    begin(page)
    page.wait_for_url(re.compile(r"#/jobs/"))
    same = finished(page)
    assert studio.live.ok("GET", f"/api/runs/{same}")["report"]["evidence"]["fingerprint"] == mine

    for _ in range(2):                                          # and two more seeds, from the page
        page.get_by_role("link", name="Evidence").click()
        page.get_by_role("button", name=AGAIN).click()
        page.wait_for_url(re.compile(r"#/jobs/"))
        other = finished(page)
        assert studio.live.ok("GET", f"/api/runs/{other}")["report"]["evidence"]["fingerprint"] != mine
    page.get_by_role("link", name="Evidence").click()
    expect(page.locator(".rug path")).to_have_count(3)
    expect(page.locator(".lede")).to_contain_text("3 runs of this plan, changing only the random seed, ")
