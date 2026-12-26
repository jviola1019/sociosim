"""Runs as SocioSim saved them before the studio. Nothing writes them any more, but people have them."""

import json
import time
from contextlib import closing
import sqlite3


def save_old_run(store, run_id: str, payload: dict, name: str = "Last year") -> None:
    with closing(sqlite3.connect(store.path)) as cx, cx:
        cx.execute("INSERT INTO runs (id, created_at, label, config_hash, stream_hash, profile, payload) "
                   "VALUES (?, ?, ?, 'a', 'b', 'test', ?)", (run_id, time.time(), name, json.dumps(payload)))
