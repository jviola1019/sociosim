"""Runs, plans and preferences in one SQLite file.

A run keeps the plan it was made from and its whole report, so it can be reopened,
compared or repeated later. Runs saved before the studio have a `payload` instead,
and no plan.
"""

from __future__ import annotations

import json
import sqlite3
import tempfile
import threading
import time
import uuid
from collections.abc import Iterator
from contextlib import closing, contextmanager
from itertools import count
from pathlib import Path

from socio_sim.storage.folder import default_db

#: What each version adds to the one before. A new file starts at 0, with no tables,
#: and so did files from before the studio.
_UPGRADES = ((
    """CREATE TABLE IF NOT EXISTS runs (
    id            TEXT PRIMARY KEY,
    created_at    REAL NOT NULL,
    label         TEXT,
    config_hash   TEXT NOT NULL,
    stream_hash   TEXT NOT NULL,
    profile       TEXT,
    jurisdictions TEXT,
    content_mode  TEXT,
    n_agents      INTEGER,
    n_ticks       INTEGER,
    n_events      INTEGER,
    elapsed_s     REAL,
    implausibility REAL,
    replay_ok     INTEGER,
    harmful_rate  REAL,
    mod_precision REAL,
    mod_recall    REAL,
    payload       TEXT NOT NULL
)""",
    "ALTER TABLE runs ADD COLUMN scenario TEXT",
    "ALTER TABLE runs ADD COLUMN plan_hash TEXT",
    "ALTER TABLE runs ADD COLUMN headline TEXT",
    "ALTER TABLE runs ADD COLUMN deleted_at REAL",
    """CREATE TABLE plans (
    id         TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    file       TEXT NOT NULL,
    run_id     TEXT,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    deleted_at REAL
)""",
    "CREATE TABLE preferences (id INTEGER PRIMARY KEY CHECK (id = 1), value TEXT NOT NULL)",
), (
    # Files whose plans and runs were copied into this one.
    "CREATE TABLE imported (path TEXT PRIMARY KEY, at REAL NOT NULL)",
), (
    # `of` is the name a plan keeps the pictures of a product or rival under.
    """CREATE TABLE pictures (
    id         TEXT PRIMARY KEY,
    of         TEXT NOT NULL,
    asked      TEXT NOT NULL,
    made       TEXT NOT NULL,
    seed       INTEGER NOT NULL,
    letters    TEXT NOT NULL,
    fine       INTEGER NOT NULL,
    image      BLOB NOT NULL,
    created_at REAL NOT NULL
)""",
    "CREATE INDEX pictures_of ON pictures (of)",
    # `picture` is NULL where a person wants the name instead.
    "CREATE TABLE chosen (of TEXT PRIMARY KEY, picture TEXT)",
))
#: Kept in the file as `PRAGMA user_version`.
SCHEMA_VERSION = len(_UPGRADES)
# Only these fixed names are ever put into SQL text; every value is bound with "?".
_RUN = "id, created_at, label AS name, scenario, plan_hash, headline, elapsed_s"
_PLAN = "id, name, file, run_id, created_at, updated_at"


class NewerDatabase(RuntimeError):
    """The file was written by a version of SocioSim that this one cannot read."""


class Conflict(Exception):
    """The plan was changed somewhere else since it was read."""


class RunStore:
    """Safe to share between threads; one writer at a time."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else default_db()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._upgrade()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """One transaction: kept if the block ends well, undone if it does not."""
        with closing(sqlite3.connect(self.path, timeout=10)) as cx, cx:
            cx.row_factory = sqlite3.Row
            yield cx

    # -- opening the file --------------------------------------------------
    def _upgrade(self) -> None:
        # isolation_level=None: Python would otherwise commit where it likes.
        with closing(sqlite3.connect(self.path, timeout=10, isolation_level=None)) as cx:
            if self._version(cx) == SCHEMA_VERSION:
                return
            cx.execute("BEGIN IMMEDIATE")
            copy = None
            try:
                # Again, now that nobody else can write: another window may
                # have done the upgrade while this one waited.
                version = self._version(cx)
                if version == 0:        # later versions only add tables
                    copy = self._copy_before_upgrade(cx)
                for upgrade in _UPGRADES[version:]:
                    for statement in upgrade:
                        cx.execute(statement)
                cx.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                cx.execute("COMMIT")
            except BaseException:
                cx.execute("ROLLBACK")
                if copy:
                    copy.unlink()       # the file is as it was, so the copy adds nothing
                raise

    @staticmethod
    def _version(cx: sqlite3.Connection) -> int:
        version = cx.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise NewerDatabase(
                "Your saved runs were made by a newer version of SocioSim. "
                "Update SocioSim to open them.")
        return version

    def _copy_before_upgrade(self, cx: sqlite3.Connection) -> Path | None:
        has_table = cx.execute("SELECT 1 FROM sqlite_master WHERE name = 'runs'").fetchone()
        if not has_table or not cx.execute("SELECT 1 FROM runs LIMIT 1").fetchone():
            return None
        for n in count(1):
            to = self.path.with_name(
                f"{self.path.name}.before-studio{'' if n == 1 else f'-{n}'}.bak")
            try:
                to.touch(exist_ok=False)
            except FileExistsError:
                continue
            try:
                return self.backup(to)
            except BaseException:       # a full disk, say: half a copy is worse than none
                to.unlink()
                raise

    def bring_over(self, old: Path) -> int:
        """Copy the plans, runs and preferences of another data file into this one, once.
        Returns how many plans and runs came. `old` itself is only read, and what is
        already here is kept."""
        old = Path(old).resolve()
        if not old.is_file() or old == self.path.resolve() or old in self.brought_from():
            return 0
        with tempfile.TemporaryDirectory(dir=self.path.parent) as folder:
            copy = Path(folder) / "copy.db"
            with closing(sqlite3.connect(old, timeout=10)) as cx, closing(sqlite3.connect(copy)) as to:
                cx.backup(to)
            RunStore(copy)              # brings the copy to today's version
            with self._lock, closing(sqlite3.connect(self.path, timeout=10, isolation_level=None)) as cx:
                cx.execute("ATTACH ? AS old", (str(copy),))
                cx.execute("BEGIN IMMEDIATE")
                try:
                    came = sum(cx.execute(
                        f"INSERT OR IGNORE INTO {table} SELECT * FROM old.{table} "  # nosec B608
                        "WHERE deleted_at IS NULL").rowcount for table in ("runs", "plans"))
                    cx.execute("INSERT OR IGNORE INTO preferences SELECT * FROM old.preferences")
                    cx.execute("INSERT INTO imported VALUES (?, ?)", (str(old), time.time()))
                    cx.execute("COMMIT")
                except BaseException:
                    cx.execute("ROLLBACK")
                    raise
        return came

    def brought_from(self) -> list[Path]:
        with self._connect() as cx:
            return [Path(r["path"]) for r in cx.execute("SELECT path FROM imported ORDER BY at")]

    # -- runs --------------------------------------------------------------
    def save_run(self, run_id: str, *, name: str, scenario: dict, plan_hash: str,
                 headline: dict, report: dict, elapsed_s: float) -> None:
        row = {"id": run_id, "created_at": time.time(), "label": name,
               "scenario": json.dumps(scenario), "plan_hash": plan_hash,
               "headline": json.dumps(headline), "payload": json.dumps(report),
               "elapsed_s": elapsed_s, "config_hash": "", "stream_hash": ""}
        with self._lock, self._connect() as cx:
            cx.execute(f"INSERT INTO runs ({','.join(row)}) "  # nosec B608
                       f"VALUES ({','.join('?' * len(row))})", list(row.values()))

    def runs(self) -> list[dict]:
        """Newest first, without reports. Runs from before the studio have no scenario."""
        return self._runs("deleted_at IS NULL")

    def same_plan(self, plan_hash: str) -> list[dict]:
        return self._runs("deleted_at IS NULL AND plan_hash = ?", plan_hash)

    def _runs(self, where: str, *values) -> list[dict]:
        with self._connect() as cx:
            rows = cx.execute(f"SELECT {_RUN} FROM runs WHERE {where} "  # nosec B608
                              "ORDER BY created_at DESC, rowid DESC", values).fetchall()
        return [_read(r) for r in rows]

    def run(self, run_id: str) -> dict | None:
        """One run with its `report`, or its `payload` if it is from before the studio."""
        with self._connect() as cx:
            r = cx.execute(f"SELECT {_RUN}, payload FROM runs "  # nosec B608
                           "WHERE id = ? AND deleted_at IS NULL", (run_id,)).fetchone()
        if r is None:
            return None
        found = _read(r)
        if found["scenario"] is not None:
            found["report"] = found.pop("payload")
        return found

    def rename_run(self, run_id: str, name: str) -> bool:
        return self._change("UPDATE runs SET label = ? WHERE id = ? AND deleted_at IS NULL",
                            name, run_id)

    def delete_run(self, run_id: str) -> bool:
        """Hidden, so it can be restored until `purge`."""
        return self._hide("runs", run_id)

    def restore_run(self, run_id: str) -> bool:
        return self._show("runs", run_id)

    # -- plans -------------------------------------------------------------
    def save_plan(self, file: dict, *, plan_id: str | None = None,
                  seen: float | None = None) -> dict:
        """Keep a plan as typed, finished or not. `seen` is the `updated_at` this
        change was made on: `Conflict` if the plan has changed since."""
        now, text = time.time(), json.dumps(file)
        name = file.get("name")
        name = name if isinstance(name, str) else ""
        with self._lock, self._connect() as cx:
            if plan_id is None:
                plan_id = uuid.uuid4().hex[:12]
                cx.execute("INSERT INTO plans (id, name, file, created_at, updated_at) "
                           "VALUES (?, ?, ?, ?, ?)", (plan_id, name, text, now, now))
            else:
                # Two windows can be two processes, which the lock does not cover.
                cx.execute("BEGIN IMMEDIATE")
                old = cx.execute("SELECT file, updated_at FROM plans "
                                 "WHERE id = ? AND deleted_at IS NULL", (plan_id,)).fetchone()
                if old is None:
                    raise LookupError(plan_id)
                if old["file"] != text:
                    if seen is not None and seen != old["updated_at"]:
                        raise Conflict(plan_id)
                    # Windows' clock stands still for up to 16 ms; two changes
                    # must never carry the same time.
                    cx.execute("UPDATE plans SET name = ?, file = ?, updated_at = ?, run_id = NULL "
                               "WHERE id = ?",
                               (name, text, max(now, old["updated_at"] + 0.001), plan_id))
        return self.plan(plan_id)

    def plan(self, plan_id: str) -> dict | None:
        found = self._plans("id = ?", plan_id)
        return found[0] if found else None

    def plans(self) -> list[dict]:
        """Plans not run since their last change, newest first."""
        return self._plans("run_id IS NULL")

    def _plans(self, where: str, *values) -> list[dict]:
        with self._connect() as cx:
            rows = cx.execute(f"SELECT {_PLAN} FROM plans "  # nosec B608
                              f"WHERE deleted_at IS NULL AND {where} "
                              "ORDER BY updated_at DESC, rowid DESC", values).fetchall()
        return [_read(r) for r in rows]

    def plan_was_run(self, plan_id: str, run_id: str, *, seen: float | None = None) -> None:
        """Take the plan off the list, unless it has changed since `seen`."""
        self._change("UPDATE plans SET run_id = ? WHERE id = ? "
                     "AND updated_at = COALESCE(?, updated_at)", run_id, plan_id, seen)

    def delete_plan(self, plan_id: str) -> bool:
        return self._hide("plans", plan_id)

    def restore_plan(self, plan_id: str) -> bool:
        return self._show("plans", plan_id)

    # -- pictures ----------------------------------------------------------
    def save_picture(self, of: str, *, asked: str, made: str, seed: int, letters: str, fine: bool,
                     image: bytes) -> str:
        picture_id = uuid.uuid4().hex[:12]
        self._change("INSERT INTO pictures VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     picture_id, of, asked, made, seed, letters, fine, image, time.time())
        return picture_id

    def pictures(self, of: str) -> list[dict]:
        """Oldest first, without the images."""
        with self._connect() as cx:
            return [dict(r) | {"fine": bool(r["fine"])} for r in cx.execute(
                "SELECT id, asked, made, seed, letters, fine FROM pictures WHERE of = ? ORDER BY rowid", (of,))]

    def picture(self, picture_id: str) -> bytes | None:
        with self._connect() as cx:
            r = cx.execute("SELECT image FROM pictures WHERE id = ?", (picture_id,)).fetchone()
        return r and r["image"]

    def pictures_saved(self) -> tuple[int, int]:
        """How many, and their size in bytes."""
        with self._connect() as cx:
            return tuple(cx.execute("SELECT COUNT(*), COALESCE(SUM(LENGTH(image)), 0) FROM pictures").fetchone())

    def choose_picture(self, of: str, picture_id: str | None) -> None:
        self._change("INSERT OR REPLACE INTO chosen VALUES (?, ?)", of, picture_id)

    def chosen_picture(self, of: str) -> tuple[bool, str | None]:
        """Whether a person chose, and what: None is the name set large."""
        with self._connect() as cx:
            r = cx.execute("SELECT picture FROM chosen WHERE of = ?", (of,)).fetchone()
        return r is not None, r and r["picture"]

    def clear_pictures(self) -> None:
        self._empty("pictures", "chosen")

    # -- everything --------------------------------------------------------
    def preferences(self) -> dict:
        with self._connect() as cx:
            r = cx.execute("SELECT value FROM preferences").fetchone()
        return json.loads(r["value"]) if r else {}

    def set_preferences(self, value: dict) -> None:
        self._change("INSERT OR REPLACE INTO preferences (id, value) VALUES (1, ?)",
                     json.dumps(value))

    def purge(self, older_than_s: float = 60) -> None:
        """Remove for good what was deleted longer ago than this."""
        with self._lock, self._connect() as cx:
            _remove_deleted(cx, time.time() - older_than_s)

    def export(self) -> bytes:
        """A file SocioSim can open, without a trace of what was deleted. Made in
        memory, so no copy is left on this computer."""
        with closing(sqlite3.connect(self.path, timeout=10)) as cx, \
                closing(sqlite3.connect(":memory:")) as copy:
            cx.backup(copy)
            _remove_deleted(copy, time.time())
            copy.commit()
            copy.execute("VACUUM")
            return copy.serialize()

    def backup(self, to: Path) -> Path:
        """Copy the file as it is."""
        with closing(sqlite3.connect(self.path, timeout=10)) as cx, \
                closing(sqlite3.connect(to)) as copy:
            cx.backup(copy)
        return Path(to)

    def clear(self) -> None:
        self._empty("runs", "plans", "preferences", "pictures", "chosen")

    def _empty(self, *tables: str) -> None:
        with self._lock, self._connect() as cx:
            for table in tables:
                cx.execute(f"DELETE FROM {table}")  # nosec B608
        with self._lock, closing(sqlite3.connect(self.path, timeout=10)) as cx:
            cx.execute("VACUUM")        # deleted rows stay readable in the file until then

    def _change(self, sql: str, *values) -> bool:
        with self._lock, self._connect() as cx:
            return cx.execute(sql, values).rowcount > 0

    def _hide(self, table: str, row_id: str) -> bool:
        return self._change(f"UPDATE {table} SET deleted_at = ? "  # nosec B608
                            "WHERE id = ? AND deleted_at IS NULL", time.time(), row_id)

    def _show(self, table: str, row_id: str) -> bool:
        return self._change(f"UPDATE {table} SET deleted_at = NULL "  # nosec B608
                            "WHERE id = ? AND deleted_at IS NOT NULL", row_id)

    # -- the old page, until it goes ---------------------------------------

    def save(self, run_id: str, result: dict, label: str = "") -> dict:
        """Persist a finished run's result payload + summary columns."""
        s = result.get("summary", {})
        cfg = result.get("config", {})
        he = s.get("harmful_exposure", {})
        mod = s.get("moderation", {})
        row = {
            "id": run_id,
            "created_at": time.time(),
            "label": label or self._auto_label(cfg, result),
            "config_hash": result["manifest"]["config_hash"],
            "stream_hash": result["manifest"]["stream_hash"],
            "profile": cfg.get("profile") or _infer_profile(cfg),
            "jurisdictions": ",".join(cfg.get("jurisdictions", [])),
            "content_mode": result.get("content_mode", "template"),
            "n_agents": cfg.get("n_agents"),
            "n_ticks": cfg.get("n_ticks"),
            "n_events": result.get("n_events"),
            "elapsed_s": result.get("elapsed_s"),
            "implausibility": result.get("implausibility"),
            # C-01: NULL=skipped, 0=checked+failed, 1=checked+ok
            "replay_ok": (
                None if not (result.get("replay") or {}).get("checked")
                else int(bool((result.get("replay") or {}).get("ok")))
            ),
            "harmful_rate": he.get("rate"),
            "mod_precision": mod.get("precision"),
            "mod_recall": mod.get("recall"),
            "payload": json.dumps(result),
        }
        cols = ",".join(row)
        ph = ",".join("?" for _ in row)
        with self._lock, self._connect() as cx:
            cx.execute(f"INSERT OR REPLACE INTO runs ({cols}) VALUES ({ph})",
                       list(row.values()))
        return self.meta(run_id)

    @staticmethod
    def _auto_label(cfg: dict, result: dict) -> str:
        juris = "+".join(cfg.get("jurisdictions", []) or ["?"])
        n = cfg.get("n_agents", "?")
        return f"{juris} · {n} agents · {result.get('content_mode', 'template')}"

    def list(self, limit: int = 100) -> list[dict]:
        with self._connect() as cx:
            rows = cx.execute(
                "SELECT id,created_at,label,profile,jurisdictions,content_mode,"
                "n_agents,n_ticks,n_events,elapsed_s,implausibility,replay_ok,"
                "harmful_rate,mod_precision,mod_recall "
                "FROM runs WHERE scenario IS NULL AND deleted_at IS NULL "
                "ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def meta(self, run_id: str) -> dict | None:
        with self._connect() as cx:
            r = cx.execute(
                "SELECT id,created_at,label,profile,jurisdictions,content_mode,"
                "n_agents,n_ticks,n_events,elapsed_s,implausibility,replay_ok,"
                "harmful_rate,mod_precision,mod_recall "
                "FROM runs WHERE id=?", (run_id,)).fetchone()
        return dict(r) if r else None

    def payload(self, run_id: str) -> dict | None:
        with self._connect() as cx:
            r = cx.execute("SELECT payload FROM runs WHERE id=?",
                           (run_id,)).fetchone()
        return json.loads(r["payload"]) if r else None

    def delete(self, run_id: str) -> bool:
        with self._lock, self._connect() as cx:
            cur = cx.execute("DELETE FROM runs WHERE id=?", (run_id,))
        return cur.rowcount > 0

    def count(self) -> int:
        with self._connect() as cx:
            return cx.execute("SELECT COUNT(*) AS c FROM runs WHERE scenario IS NULL "
                              "AND deleted_at IS NULL").fetchone()["c"]


def _remove_deleted(cx: sqlite3.Connection, until: float) -> None:
    # Pictures go with the last plan or run that names them.
    every = "SELECT file AS text, deleted_at FROM plans UNION ALL SELECT scenario, deleted_at FROM runs"
    names = "instr(text, '\"' || of || '\"')"
    for table in ("pictures", "chosen"):
        cx.execute(f"DELETE FROM {table} WHERE "  # nosec B608
                   f"EXISTS (SELECT 1 FROM ({every}) WHERE deleted_at <= ? AND {names}) AND NOT "
                   f"EXISTS (SELECT 1 FROM ({every}) WHERE (deleted_at IS NULL OR deleted_at > ?) AND {names})",
                   (until, until))
    for table in ("runs", "plans"):
        cx.execute(f"DELETE FROM {table} WHERE deleted_at <= ?", (until,))  # nosec B608


def _read(row: sqlite3.Row) -> dict:
    found = dict(row)
    for key in ("scenario", "headline", "payload", "file"):
        if found.get(key) is not None:
            found[key] = json.loads(found[key])
    return found


def _infer_profile(cfg: dict) -> str:
    # Scale numbers derive from the RunConfig factories (A-05: same
    # single-source rule as api/run_request.profile_scales -- the previous
    # hand-copied {200,1000,10000} map could silently drift).
    from socio_sim.config import RunConfig
    n = cfg.get("n_agents")
    for name in ("test", "quick", "standard"):
        if n == getattr(RunConfig, name)().n_agents:
            return name
    return "custom"
