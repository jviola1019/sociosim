"""Tests must never open the user's own runs in out/sociosim.db, so a store
without a path gets a temporary one."""

import tempfile
from pathlib import Path

from socio_sim.storage import RunStore


def pytest_configure(config):
    folder = Path(tempfile.mkdtemp(prefix="sociosim_test_"))
    original = RunStore.__init__
    RunStore.__init__ = lambda self, path=None: original(self, path or folder / "test.db")
