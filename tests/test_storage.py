"""Plans, preferences and runs survive upgrades, mistakes and a second window."""

import json
import sqlite3
import threading
from contextlib import closing
from pathlib import Path

import pytest

from socio_sim.storage import (
    Conflict, NewerDatabase, RunStore, default_db, store as store_module)

OLD_PAYLOAD = {"summary": {"n_posts": 3}, "report_md": "# report"}
#: The table as the console made it before the studio.
OLD_TABLE = """CREATE TABLE runs (
    id TEXT PRIMARY KEY, created_at REAL NOT NULL, label TEXT, config_hash TEXT NOT NULL,
    stream_hash TEXT NOT NULL, profile TEXT, jurisdictions TEXT, content_mode TEXT,
    n_agents INTEGER, n_ticks INTEGER, n_events INTEGER, elapsed_s REAL, implausibility REAL,
    replay_ok INTEGER, harmful_rate REAL, mod_precision REAL, mod_recall REAL,
    payload TEXT NOT NULL)"""


@pytest.fixture
def old_db(tmp_path):
    path = tmp_path / "sociosim.db"
    with closing(sqlite3.connect(path)) as cx, cx:
        cx.execute(OLD_TABLE)
        cx.executemany(
            "INSERT INTO runs (id, created_at, label, config_hash, stream_hash, payload) "
            "VALUES (?, ?, ?, 'c', 's', ?)",
            [(f"run-{i}", 1000.0 + i, f"Old {i}", json.dumps(OLD_PAYLOAD)) for i in range(200)])
    return path


@pytest.fixture
def store(tmp_path):
    return RunStore(tmp_path / "db.sqlite")


def ask(path, sql):
    with closing(sqlite3.connect(path)) as cx:
        return cx.execute(sql).fetchone()[0]


def count_rows(path):
    return ask(path, "SELECT COUNT(*) FROM runs")


def user_version(path):
    return ask(path, "PRAGMA user_version")


def save_run(store, run_id="r1", plan_hash="h", **more):
    store.save_run(run_id, **{
        "name": "Shoe", "scenario": {"name": "Shoe"}, "plan_hash": plan_hash,
        "headline": {"spend_minor": 5}, "report": {"version": 1}, "elapsed_s": 2.5} | more)


# Opening a database made by another version

def test_old_database_is_backed_up_then_opened(old_db):
    store = RunStore(old_db)
    assert len(store.runs()) == 200 and store.runs()[0]["scenario"] is None
    assert store.runs()[0]["name"] == "Old 199"
    assert store.run("run-0")["payload"] == OLD_PAYLOAD
    backup = old_db.with_name(old_db.name + ".before-studio.bak")
    assert count_rows(backup) == 200 and user_version(backup) == 0
    assert user_version(old_db) == store_module.SCHEMA_VERSION


def test_opening_again_makes_no_second_backup(old_db):
    RunStore(old_db)
    RunStore(old_db)
    assert len(list(old_db.parent.glob("*.bak"))) == 1


def test_new_or_empty_database_needs_no_backup(tmp_path):
    RunStore(tmp_path / "new.db")
    with closing(sqlite3.connect(tmp_path / "empty.db")) as cx, cx:
        cx.execute(OLD_TABLE)
    RunStore(tmp_path / "empty.db")
    assert not list(tmp_path.glob("*.bak"))


def test_backup_is_never_replaced(old_db):
    first = old_db.with_name(old_db.name + ".before-studio.bak")
    first.write_bytes(b"precious")
    RunStore(old_db)
    assert first.read_bytes() == b"precious"
    assert count_rows(old_db.with_name(old_db.name + ".before-studio-2.bak")) == 200


def test_failed_upgrade_leaves_the_database_as_it_was(old_db, monkeypatch):
    monkeypatch.setattr(store_module, "_UPGRADES", (*store_module._UPGRADES, ("NOT SQL",)))
    monkeypatch.setattr(store_module, "SCHEMA_VERSION", store_module.SCHEMA_VERSION + 1)
    with pytest.raises(sqlite3.OperationalError):
        RunStore(old_db)
    assert user_version(old_db) == 0 and count_rows(old_db) == 200
    with closing(sqlite3.connect(old_db)) as cx:
        assert "scenario" not in [c[1] for c in cx.execute("PRAGMA table_info(runs)")]
    monkeypatch.undo()
    assert len(RunStore(old_db).runs()) == 200
    assert len(list(old_db.parent.glob("*.bak"))) == 1      # the failed try left none behind


def test_two_stores_can_open_an_old_database_at_once(old_db):
    barrier, errors = threading.Barrier(2), []

    def open_store():
        barrier.wait()
        try:
            assert len(RunStore(old_db).runs()) == 200
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=open_store) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert len(list(old_db.parent.glob("*.bak"))) == 1


def test_newer_database_is_refused(tmp_path):
    path = tmp_path / "db.sqlite"
    with closing(sqlite3.connect(path)) as cx:
        cx.execute(f"PRAGMA user_version = {store_module.SCHEMA_VERSION + 1}")
    with pytest.raises(NewerDatabase, match="made by a newer version of SocioSim"):
        RunStore(path)
    assert user_version(path) == store_module.SCHEMA_VERSION + 1


# Runs

def test_run_comes_back_with_its_plan_and_report(store):
    save_run(store)
    listed, = store.runs()
    assert listed["name"] == "Shoe" and listed["scenario"] == {"name": "Shoe"}
    assert listed["headline"] == {"spend_minor": 5} and listed["elapsed_s"] == 2.5
    assert "report" not in listed and "payload" not in listed
    assert store.run("r1") == {**listed, "report": {"version": 1}}
    assert store.run("missing") is None


def test_runs_of_the_same_plan(store):
    save_run(store, "a")
    save_run(store, "b")
    save_run(store, "c", plan_hash="other")
    assert [r["id"] for r in store.same_plan("h")] == ["b", "a"]


def test_run_can_be_renamed(store):
    save_run(store)
    assert store.rename_run("r1", "Shoe, second try") and not store.rename_run("missing", "x")
    assert store.run("r1")["name"] == "Shoe, second try"


def test_deleted_run_can_be_restored_until_it_is_purged(store):
    save_run(store)
    assert store.delete_run("r1") and not store.delete_run("r1")
    assert store.runs() == [] and store.run("r1") is None and store.same_plan("h") == []
    store.purge()                                           # deleted less than a minute ago
    assert store.restore_run("r1") and not store.restore_run("r1")
    assert store.run("r1")["report"] == {"version": 1}
    store.delete_run("r1")
    store.purge(older_than_s=-1)
    assert not store.restore_run("r1")


# Plans

def test_saving_over_a_newer_copy_is_refused(store):
    first = store.save_plan({"name": "A"})
    store.save_plan({"name": "B"}, plan_id=first["id"], seen=first["updated_at"])
    with pytest.raises(Conflict):
        store.save_plan({"name": "C"}, plan_id=first["id"], seen=first["updated_at"])
    assert store.plan(first["id"])["name"] == "B"


def test_unfinished_plan_keeps_exactly_what_was_typed(store):
    typed = {"name": "", "campaigns": [{"budget_minor": "12,x"}], "note": "ü 💡"}
    saved = store.save_plan(typed)
    assert store.plan(saved["id"])["file"] == typed
    assert store.plan("missing") is None


def test_saving_a_plan_that_is_gone_says_so(store):
    plan = store.save_plan({"name": "A"})
    store.delete_plan(plan["id"])
    with pytest.raises(LookupError):
        store.save_plan({"name": "B"}, plan_id=plan["id"], seen=plan["updated_at"])


def test_a_plan_leaves_the_list_once_run_and_returns_when_changed(store):
    plan = store.save_plan({"name": "A"})
    assert [p["id"] for p in store.plans()] == [plan["id"]]
    store.plan_was_run(plan["id"], "r1")
    assert store.plans() == [] and store.plan(plan["id"])["run_id"] == "r1"
    store.save_plan({"name": "A"}, plan_id=plan["id"])      # nothing changed
    assert store.plans() == []
    store.save_plan({"name": "A2"}, plan_id=plan["id"])
    assert [p["name"] for p in store.plans()] == ["A2"]


def test_plan_changed_during_its_run_stays_in_the_list(store):
    plan = store.save_plan({"name": "A"})
    store.save_plan({"name": "A2"}, plan_id=plan["id"])
    store.plan_was_run(plan["id"], "r1", seen=plan["updated_at"])
    assert [p["name"] for p in store.plans()] == ["A2"]


def test_deleted_plan_can_be_restored(store):
    plan = store.save_plan({"name": "A"})
    assert store.delete_plan(plan["id"]) and store.plans() == [] and store.plan(plan["id"]) is None
    assert store.restore_plan(plan["id"]) and store.plan(plan["id"])["name"] == "A"
    store.delete_plan(plan["id"])
    store.purge(older_than_s=-1)
    assert not store.restore_plan(plan["id"])


# Preferences, backup, clear

def test_preferences_are_kept(store):
    assert store.preferences() == {}
    store.set_preferences({"theme": "dark"})
    store.set_preferences({"theme": "light"})
    assert RunStore(store.path).preferences() == {"theme": "light"}


def test_backup_holds_everything_and_clear_leaves_nothing(store, tmp_path):
    save_run(store, report={"secret": "in the report"})
    store.save_plan({"name": "A"})
    store.set_preferences({"theme": "dark"})
    copy = RunStore(store.backup(tmp_path / "copy.db"))
    assert len(copy.runs()) == len(copy.plans()) == 1 and copy.preferences()
    store.clear()
    assert (store.runs(), store.plans(), store.preferences()) == ([], [], {})
    assert b"in the report" not in store.path.read_bytes()


def picture_of(of, picture):
    return {"name": "A", "products": [{"name": of, "picture": picture}]}


def test_pictures_go_with_the_last_plan_or_run_that_names_them(store):
    def keep(of):
        store.choose_picture(of, store.save_picture(of, asked="", made="own", seed=0, letters="", fine=True, image=b"x"))
    for of in ("shared", "gone", "in-a-run", "named-nowhere"):
        keep(of)
    first = store.save_plan(picture_of("Shoe", "shared"))
    store.save_plan(picture_of("Shoe", "shared"))
    gone = store.save_plan(picture_of("Hat", "gone"))
    kept = store.save_plan(picture_of("Bag", "in-a-run"))
    save_run(store, scenario=picture_of("Bag", "in-a-run"))
    for plan in (first, gone, kept):
        store.delete_plan(plan["id"])
    store.purge()                                   # can still be undone
    assert store.pictures("gone")
    store.purge(0)
    assert [bool(store.pictures(of)) for of in ("shared", "gone", "in-a-run", "named-nowhere")] == [True, False, True, True]
    assert store.chosen_picture("gone") == (False, None) and store.chosen_picture("shared")[0]
    store.delete_run("r1")
    assert b"in-a-run" not in store.export() and store.pictures("in-a-run")
    store.purge(0)
    assert not store.pictures("in-a-run")


def test_old_history_hides_studio_runs_and_deleted_ones(old_db):
    """The old page reads fields that studio runs do not have."""
    store = RunStore(old_db)
    save_run(store)
    store.delete_run("run-0")
    assert store.count() == len(store.list(limit=500)) == 199


# One place for the data, however SocioSim is started

def test_the_folder_does_not_depend_on_where_sociosim_starts(monkeypatch, tmp_path):
    monkeypatch.delenv("SOCIOSIM_DATA")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.chdir(tmp_path)
    before = default_db()
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")
    assert default_db() == before == tmp_path / "SocioSim" / "sociosim.db"


def test_a_person_can_name_another_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("SOCIOSIM_DATA", str(tmp_path / "mine"))
    assert RunStore().path == tmp_path / "mine" / "sociosim.db"
    assert (tmp_path / "mine" / "sociosim.db").exists()


@pytest.fixture
def two(tmp_path):
    """The data file of a start folder, with something in it, and a new store."""
    (tmp_path / "out").mkdir()
    old = RunStore(tmp_path / "out" / "sociosim.db")
    save_run(old)
    old.save_plan({"name": "Mine"})
    old.set_preferences({"currency": "EUR"})
    return old, RunStore(tmp_path / "data" / "sociosim.db")


def test_old_data_comes_over_once_and_the_original_stays(two):
    old, new = two
    before = old.path.read_bytes()
    assert new.bring_over(old.path) == 2
    assert new.run("r1") == old.run("r1") and new.plans() == old.plans()
    assert new.preferences() == {"currency": "EUR"}
    new.delete_run("r1")
    new.purge(0)
    assert new.bring_over(old.path) == 0 and new.runs() == []      # what was deleted stays deleted
    assert old.path.read_bytes() == before
    for folder in (old.path.parent, new.path.parent):
        assert [p.name for p in folder.iterdir()] == ["sociosim.db"]


def test_what_is_already_there_is_kept(two):
    old, new = two
    new.set_preferences({"currency": "USD"})
    save_run(new, name="Newer")
    assert new.bring_over(old.path) == 1                           # only the plan
    assert new.run("r1")["name"] == "Newer" and new.preferences() == {"currency": "USD"}


def test_what_was_deleted_does_not_come_over(two):
    old, new = two
    old.delete_run("r1")
    assert new.bring_over(old.path) == 1 and new.runs() == []


def test_deleting_everything_keeps_old_data_away_and_names_where_it_still_is(two):
    old, new = two
    new.bring_over(old.path)
    new.clear()
    assert new.bring_over(old.path) == 0 and new.runs() == []
    assert new.brought_from() == [old.path.resolve()]


def test_a_file_from_before_the_studio_comes_over_too(old_db, tmp_path):
    before = old_db.read_bytes()
    new = RunStore(tmp_path / "data" / "sociosim.db")
    assert new.bring_over(old_db) == 200
    assert new.run("run-7")["payload"] == OLD_PAYLOAD
    assert old_db.read_bytes() == before and not list(tmp_path.rglob("*.bak"))


def test_nothing_comes_over_from_no_file_or_from_itself(two):
    _, new = two
    assert new.bring_over(new.path.with_name("none.db")) == new.bring_over(new.path) == 0


def test_a_file_from_the_first_studio_gains_the_new_tables_and_keeps_its_runs(tmp_path):
    path = tmp_path / "first.db"
    with closing(sqlite3.connect(path)) as cx, cx:
        for statement in store_module._UPGRADES[0]:
            cx.execute(statement)
        cx.execute("PRAGMA user_version = 1")
        cx.execute("INSERT INTO runs (id, created_at, config_hash, stream_hash, scenario, payload) "
                   "VALUES ('a', 1, '', '', '{}', '{}')")
    assert len(RunStore(path).runs()) == 1
    assert user_version(path) == store_module.SCHEMA_VERSION
    assert ask(path, "SELECT COUNT(*) FROM imported") == 0 and not list(tmp_path.glob("*.bak"))
