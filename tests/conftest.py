"""Tests must never open the user's own plans and runs, so SocioSim's folder is a
temporary one here and in every process the tests start."""

import os
import socket
import tempfile

import pytest

from socio_sim.storage import RunStore

pytest.register_assert_rewrite("tests.studio")          # so a failed check there shows its values


def pytest_configure(config):
    os.environ["SOCIOSIM_DATA"] = tempfile.mkdtemp(prefix="sociosim_test_")


@pytest.fixture(scope="session")
def trail_run():
    """The example plan, simulated."""
    from tests.test_report import EXAMPLE, read_scenario, simulated
    return simulated(read_scenario(EXAMPLE), verify_replay=False)


@pytest.fixture(scope="session")
def trail(trail_run):
    """Its report."""
    from tests.test_report import EXAMPLE, read_scenario, told
    return told(read_scenario(EXAMPLE), trail_run)


@pytest.fixture
def start(tmp_path):
    """start(**server options) -> Studio"""
    from tests.studio import Studio
    going = []

    def one(**options):
        going.append(Studio(RunStore(tmp_path / "studio.db"), **options))
        return going[-1]
    yield one
    for studio in going:
        studio.server.stop()


@pytest.fixture
def live(start):
    studio = start()
    yield studio
    if job := studio.ok("GET", "/api/runs")["running"]:
        studio("POST", f"/api/job/{job['id']}/stop")
        studio.finish(job)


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


@pytest.fixture(scope="module")
def chromium():
    # Per module: the older browser tests start a Playwright of their own, and
    # two cannot run at once.
    playwright = pytest.importorskip("playwright.sync_api", reason="playwright not installed")
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def studio(chromium, live):
    """The page in a real browser. Any error in its console, or any request that
    leaves this computer, fails the test."""
    from tests.studio import Screen
    screen = Screen(chromium, live)
    yield screen
    screen.close()
