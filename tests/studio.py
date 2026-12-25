"""A studio to test against: a real server with an empty store of its own.
The fixtures `start` and `live` in conftest.py make one."""

import http.client
import json
import time

from tests.live_server import start_live_server

JSON = {"Content-Type": "application/json"}
BLANK = {"currency": "USD", "products": [{}], "audience": {}, "campaigns": [{}]}
FILE = {"name": "Small", "currency": "USD",
        "products": [{"name": "Shoe", "price_minor": 5000, "unit_cost_minor": 2000}],
        "audience": {"people": 10_000}, "campaigns": [{"budget_minor": 25_000, "weeks": 1}],
        "run": {"simulated_people": 100, "repeat_check": False}}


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
