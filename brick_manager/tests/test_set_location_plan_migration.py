"""Migrate a disposable older collection and exercise real SQLite writer races."""

import shutil
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import pytest
from flask import Flask
from models import SetLocationPlan, db
from services import set_location_batch_service as locations
from services.migration_service import apply_sqlite_migrations, backup_sqlite_database
from sqlalchemy.exc import IntegrityError


@pytest.fixture
def migrated(tmp_path):
    source = tmp_path / "source.db"
    with closing(sqlite3.connect(source)) as conn:
        conn.executescript("""
            CREATE TABLE user_sets (id INTEGER PRIMARY KEY, set_num TEXT NOT NULL, storage_location TEXT);
            INSERT INTO user_sets VALUES (1,'shared','Regal Alt'), (2,'shared',NULL),
              (3,'a','Turm 2 / Position 4 von unten'), (4,'b','Turm 02 / Position 04 von unten');
        """)
    working = tmp_path / "copy.db"
    backup_sqlite_database(source, working)
    migrations = tmp_path / "migrations"
    migrations.mkdir()
    migration = Path(__file__).parents[1] / "migrations/20261214_set_location_plans.sql"
    shutil.copyfile(migration, migrations / migration.name)
    assert apply_sqlite_migrations(working, migrations) == []
    assert apply_sqlite_migrations(working, migrations) == []
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{working.as_posix()}"
    db.init_app(app)
    with app.app_context():
        yield app
        db.session.remove()
        db.engine.dispose()
    with closing(sqlite3.connect(source)) as conn:
        assert conn.execute(
            "SELECT storage_location FROM user_sets WHERE id=1"
        ).fetchone() == ("Regal Alt",)
        assert conn.execute("PRAGMA table_info(set_location_plans)").fetchall() == []


def target(box_id):
    return {"box_id": box_id, "tower": 1, "position": 1}


def test_legacy_location_audit_and_replay_survive_reopen(migrated):
    old = locations.list_locations()
    assert old["total"] == 4
    plan = locations.preview([target(1)])
    assert plan["changes"][0]["before"] == "Regal Alt"
    assert locations.list_locations() == old
    receipt = locations.apply(plan["plan_id"], True)
    db.engine.dispose()
    row = db.session.get(SetLocationPlan, receipt["plan_id"])
    assert row.applied_at == receipt["applied_at"]
    assert locations.apply(plan["plan_id"], True) == {
        **receipt,
        "already_applied": True,
    }
    # Historical shared positions keep their distinct raw labels.
    assert locations.list_locations(tower=2)["items"] == old["items"][2:]


def test_confirmation_receipt_and_positions_rollback_together(migrated):
    old = locations.list_locations()
    plan = locations.preview([target(1)])
    with db.engine.begin() as conn:
        conn.exec_driver_sql("""CREATE TRIGGER reject_receipt BEFORE UPDATE ON set_location_plans
                       BEGIN SELECT RAISE(ABORT,'receipt unavailable'); END;""")
    with pytest.raises(IntegrityError):
        locations.apply(plan["plan_id"], True)
    assert locations.list_locations() == old
    assert db.session.get(SetLocationPlan, plan["plan_id"]).applied_at is None


def test_concurrent_confirmations_cannot_claim_same_target(migrated):
    first, second = (locations.preview([target(box)])["plan_id"] for box in (1, 2))
    barrier = Barrier(2)

    def confirm(plan_id):
        with migrated.app_context():
            barrier.wait(timeout=10)
            try:
                return locations.apply(plan_id, True)
            except locations.LocationBatchError as exc:
                return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(confirm, [first, second]))
    assert results.count("occupied_position") == 1
    assert sum(isinstance(result, dict) for result in results) == 1
    assert locations.list_locations(tower=1)["total"] == 1


def test_expired_plan_refuses_without_changing_boxes(migrated):
    plan = locations.preview([target(1)])
    with db.engine.begin() as conn:
        conn.exec_driver_sql("UPDATE set_location_plans SET created_at=1")
    with pytest.raises(locations.LocationBatchError) as error:
        locations.apply(plan["plan_id"], True)
    assert error.value.status == 410
    assert (
        locations.list_locations(box_id=1)["items"][0]["storage_location"]
        == "Regal Alt"
    )
