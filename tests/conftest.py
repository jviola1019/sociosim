"""Tests must never open the user's own runs in out/sociosim.db, so a store
without a path gets a temporary one."""

import tempfile
from pathlib import Path

import pytest

from socio_sim.storage import RunStore


def pytest_configure(config):
    folder = Path(tempfile.mkdtemp(prefix="sociosim_test_"))
    original = RunStore.__init__
    RunStore.__init__ = lambda self, path=None: original(self, path or folder / "test.db")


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
