"""The shared server helper must clean up after itself: a leaked port or a
swapped-out run store would make unrelated tests fail in confusing ways."""

import json
import urllib.error
import urllib.request

import pytest

from socio_sim.web import app
from socio_sim.web.store import RunStore
from tests.live_server import start_live_server


def test_stop_closes_the_port_and_restores_the_store(tmp_path):
    before = app._STORE
    srv = start_live_server(store=RunStore(tmp_path / "db.sqlite"))
    assert json.loads(urllib.request.urlopen(srv.base + "/api/runs").read())["count"] == 0
    srv.stop()
    srv.stop()
    assert app._STORE is before
    with pytest.raises(urllib.error.URLError):
        urllib.request.urlopen(srv.base + "/api/health", timeout=2)
