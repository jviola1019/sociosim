"""Preferences, the daily exchange rate, a backup, and deleting everything."""

import socket
import sqlite3
import threading
from datetime import date

import pytest

from socio_sim.api import exchange
from socio_sim.api.app import create_app
from socio_sim.api.exchange import RateUnavailable, fetch_rate
from socio_sim.api.jobs import JobRunner
from socio_sim.api.models import Preferences
from socio_sim.scenario import Scenario
from socio_sim.storage import RunStore
from tests.studio import FILE

ECB = ("<Cube time='2026-12-24'><Cube currency='USD' rate='1.0695'/><Cube currency='GBP' rate='0.8300'/>"
       "<Cube currency='IDR' rate='17512.35'/></Cube>")

SMALL = Scenario.model_validate(FILE)


class Answer:
    def __init__(self, body=ECB, status=200):
        self.status, self.left = status, body.encode()

    def read1(self, n):
        part, self.left = self.left[:n], self.left[n:]
        return part


@pytest.fixture
def ecb(monkeypatch):
    """ecb(answer) makes the bank answer with that text, Answer or exception."""
    asked = []

    class Connection:
        def __init__(self, host, timeout):
            asked.append((host, timeout))

        def request(self, method, path, headers=None):
            asked.append((method, path, headers))
            if isinstance(self.answer, Exception):
                raise self.answer

        def getresponse(self):
            return self.answer if isinstance(self.answer, Answer) else Answer(self.answer)

        def close(self):
            asked.append("closed")

    def answer(x):
        Connection.answer = x
        return asked
    monkeypatch.setattr(exchange, "HTTPSConnection", Connection)
    answer(ECB)
    return answer


def test_rate_is_worked_out_across_the_euro(ecb):
    r = fetch_rate("USD", "GBP")
    assert (r.value, r.as_of, r.source) == ("0.776064", date(2026, 12, 24), "ECB")
    assert fetch_rate("EUR", "USD").value == "1.0695"
    assert fetch_rate("USD", "IDR").value == "16374.3"
    assert fetch_rate("IDR", "EUR").value == "0.0000571026"         # never "5.7E-5"
    assert ecb(ECB)[:3] == [("www.ecb.europa.eu", 10),
                            ("GET", "/stats/eurofxref/eurofxref-daily.xml", None), "closed"]


@pytest.mark.parametrize("answer", [
    OSError("no network"), TimeoutError(), Answer("moved", 302), Answer("", 500), "<html>Sorry</html>", "",
    ECB.replace("2026-12-24", "2026-13-99"), ECB.replace("1.0695", "0"), ECB + " " * 200_000],
    ids=["offline", "slow", "sent elsewhere", "broken", "a web page", "empty", "no such day", "zero", "huge"])
def test_offline_slow_huge_or_odd_answers_give_one_clear_sentence(ecb, answer):
    asked = ecb(answer)
    with pytest.raises(RateUnavailable, match=r"^SocioSim couldn't get a rate from the European Central Bank\. "
                                              r"Check your connection, or type a rate\.$"):
        fetch_rate("USD", "GBP")
    assert asked[-1] == "closed"


def test_an_answer_that_never_ends_is_given_up_on(ecb, monkeypatch):
    class Drip(Answer):
        def read1(self, n):
            clock[0] += 1
            return b" "
    clock = [0]
    monkeypatch.setattr(exchange.time, "monotonic", lambda: clock[0])
    ecb(Drip())
    with pytest.raises(RateUnavailable):
        fetch_rate("USD", "GBP")
    assert clock[0] < 15


def test_currency_not_in_the_file_says_so(ecb):
    with pytest.raises(RateUnavailable, match=r"^The European Central Bank has no rate for KWD\. Type one instead\.$"):
        fetch_rate("USD", "KWD")


@pytest.fixture
def no_network(monkeypatch):
    """Every address looked up outside this computer, which then fails."""
    outside, real = [], socket.getaddrinfo

    def look_up(host, *args, **kwargs):
        if host in ("127.0.0.1", "localhost", "::1"):
            return real(host, *args, **kwargs)
        outside.append(host)
        raise OSError("no network")
    monkeypatch.setattr(socket, "getaddrinfo", look_up)
    return outside


def test_only_the_button_goes_online(live, no_network):
    run = live.run(FILE)["id"]
    reads = [path for path, does in create_app(None).openapi()["paths"].items() if "get" in does]
    assert "/api/preferences" in reads and "/api/backup" in reads
    for path in reads:
        status, _ = live.raw("GET", path.replace("{run_id}", run) + "?campaign=0&click=0&buy=0", headers={})
        assert status in (200, 404), path           # 404: made-up plan, job or file name
    live.ok("PUT", "/api/preferences", {"theme": "dark"})
    assert no_network == []
    status, answer = live("POST", "/api/preferences/rate", {"base": "USD", "quote": "EUR"})
    assert (status, no_network) == (503, ["www.ecb.europa.eu"])
    assert answer["error"].endswith("or type a rate.")


def test_the_button_answers_with_a_rate(live, ecb):
    assert live.ok("POST", "/api/preferences/rate", {"base": "USD", "quote": "GBP"}) == {
        "value": "0.776064", "as_of": "2026-12-24", "source": "ECB"}
    assert live("POST", "/api/preferences/rate", {"base": "USD", "quote": "http://x"})[0] == 422


def test_preferences_are_kept(live, tmp_path):
    first = live.ok("GET", "/api/preferences")
    assert Preferences.model_validate(first["preferences"]) == Preferences()
    assert first["folder"] == str(tmp_path.resolve())
    wanted = {"new_currency": "GBP", "also_show": "EUR", "theme": "dark", "motion": "reduced",
              "rates": {"GBP/EUR": {"value": "1.2048", "as_of": None, "source": "typed"}}}
    assert live.ok("PUT", "/api/preferences", wanted)["preferences"] == wanted
    assert live.ok("GET", "/api/preferences")["preferences"] == wanted


@pytest.mark.parametrize("wrong", [
    {"new_currency": "XXX"}, {"theme": "neon"}, {"rates": {"gbp to eur": {"value": "1"}}},
    {"rates": {"GBP/EUR": {"value": "0"}}}, {"rates": {"GBP/EUR": {"value": "-1"}}},
    {"rates": {"GBP/EUR": {"value": "1,2"}}}, {"rates": {"GBP/EUR": {"value": "NaN"}}}])
def test_impossible_preferences_are_refused(live, wrong):
    assert live("PUT", "/api/preferences", wrong)[0] == 422
    assert Preferences.model_validate(live.ok("GET", "/api/preferences")["preferences"]) == Preferences()


def test_changing_every_preference_leaves_the_fingerprint_identical(live):
    before = live.run(FILE)["report"]["evidence"]["fingerprint"]
    live.ok("PUT", "/api/preferences", {
        "new_currency": "JPY", "also_show": "EUR", "theme": "dark", "motion": "reduced",
        "rates": {"USD/EUR": {"value": "0.5", "as_of": None, "source": "typed"}}})
    assert live.run(FILE)["report"]["evidence"]["fingerprint"] == before


def test_backup_opens_as_a_database_with_every_run_and_plan(live, tmp_path):
    run, plan = live.run(FILE), live.plan(FILE | {"name": "Waiting"})
    gone = live.plan(FILE | {"name": "Thrown away"})
    live.ok("DELETE", f"/api/plans/{gone['id']}")
    status, body = live.raw("GET", "/api/backup", headers={})
    assert status == 200
    copy = tmp_path / "copy.db"
    copy.write_bytes(body)
    store = RunStore(copy)
    assert store.run(run["id"])["report"] == live.store.run(run["id"])["report"]
    assert [p["id"] for p in store.plans()] == [plan["id"]]
    assert sqlite3.connect(copy).execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert b"Thrown away" not in body           # not even in the file's unused parts
    live.ok("POST", f"/api/plans/{gone['id']}/restore")         # Undo still works


def test_clear_needs_the_words_and_no_run_going(live, tmp_path):
    live.plan(FILE)
    job = live.ok("POST", f"/api/plans/{live.plan(FILE | {'run': {'simulated_people': 1000}})['id']}/run")
    assert live("POST", "/api/clear", {"confirm": "yes"}) == (
        422, {"error": 'Type "delete everything" to confirm.'})
    assert live("POST", "/api/clear", {"confirm": "delete everything"}) == (
        409, {"error": "Small is still running. Stop it first, or wait until it is done."})
    live.ok("POST", f"/api/job/{job['id']}/stop")
    live.finish(job)
    live.ok("PUT", "/api/preferences", {"theme": "dark"})
    copy = tmp_path / "studio.db.before-studio.bak"
    copy.write_text("an older copy")
    assert live.ok("POST", "/api/clear", {"confirm": "delete everything"}) == {"still_there": [str(copy)]}
    assert live.ok("GET", "/api/plans")["plans"] == live.ok("GET", "/api/runs")["saved"] == []
    assert live.ok("GET", "/api/preferences")["preferences"]["theme"] == "system"
    assert b"Small" not in (tmp_path / "studio.db").read_bytes()


def test_a_backup_leaves_no_copy_on_the_computer(live, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path / "temp"))
    (tmp_path / "temp").mkdir()
    before = set(tmp_path.rglob("*"))
    assert live.raw("GET", "/api/backup", headers={})[0] == 200
    assert set(tmp_path.rglob("*")) == before


def test_clear_waits_for_a_run_of_the_old_page_too(live):
    job = live.ok("POST", "/api/run", {"profile": "test", "n_agents": 60, "n_ticks": 48})["job_id"]
    assert live("POST", "/api/clear", {"confirm": "delete everything"}) == (
        409, {"error": "A simulation is still running. Stop it first, or wait until it is done."})
    assert live.finish({"id": job})["status"] == "done"
    live.ok("POST", "/api/clear", {"confirm": "delete everything"})
    assert live("GET", f"/api/job/{job}")[0] == 404             # its result was still in memory


def test_no_run_starts_while_everything_is_being_deleted(tmp_path):
    store = RunStore(tmp_path / "studio.db")
    jobs, order, clear = JobRunner(store), [], store.clear
    other = threading.Thread(target=lambda: order.append(jobs.start_plan(SMALL, None)))

    def slow_clear():
        other.start()
        other.join(0.3)
        order.append("cleared")
        clear()
    store.clear = slow_clear
    jobs.clear()
    other.join()
    assert order[0] == "cleared"
    jobs.stop(order[1])
    while jobs.current():
        pass
