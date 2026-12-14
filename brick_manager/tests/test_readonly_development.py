"""A development preview reads the real-shaped data without writing it."""

import hashlib
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from flask import Flask
from models import User_Set, db
from services.runtime_mode_service import (
    configure_database_access,
    prepare_database_config,
)
from sqlalchemy import create_engine, text


def test_readonly_connection_blocks_orm_raw_sql_and_post(tmp_path):
    path = tmp_path / "shared collection.db"
    engine = create_engine(f"sqlite:///{path}")
    db.metadata.create_all(engine)
    engine.dispose()
    with sqlite3.connect(path) as c:
        c.execute(
            "INSERT INTO user_sets(id,set_num,status,label_printed) VALUES (17,'fixture','unknown',0)"
        )
    before = hashlib.sha256(path.read_bytes()).digest()
    app = Flask("readonly-test")
    app.config.update(READ_ONLY=True, SQLALCHEMY_DATABASE_URI=f"sqlite:///{path}")
    prepare_database_config(app)
    db.init_app(app)
    configure_database_access(app)

    @app.route("/edit", methods=["GET", "POST"])
    def edit():
        return "unexpected write route"

    with app.app_context():
        assert db.session.execute(text("SELECT id FROM user_sets")).scalar() == 17
        with pytest.raises(Exception, match="readonly|read-only"):
            db.session.execute(text("UPDATE user_sets SET id=18"))
        db.session.rollback()
        db.session.add(User_Set(set_num="new", status="unknown"))
        with pytest.raises(Exception, match="readonly|read-only"):
            db.session.flush()
        db.session.rollback()
        db.session.remove()
        db.engine.dispose()
    result = app.test_client().post("/edit")
    assert result.status_code == 423
    assert result.json["status"] == "read_only"
    assert hashlib.sha256(path.read_bytes()).digest() == before


def test_readonly_startup_never_creates_a_missing_database(tmp_path):
    path = tmp_path / "missing.db"
    app = Flask("missing-readonly")
    app.config.update(READ_ONLY=True, SQLALCHEMY_DATABASE_URI=f"sqlite:///{path}")
    with pytest.raises(RuntimeError, match="missing"):
        prepare_database_config(app)
    assert not path.exists()


def test_real_readonly_startup_skips_migrations_creation_and_jobs(tmp_path):
    path = tmp_path / "collection.db"
    with sqlite3.connect(path) as c:
        c.execute("CREATE TABLE user_sets (id INTEGER PRIMARY KEY)")
        c.execute("INSERT INTO user_sets VALUES (17)")
    before = hashlib.sha256(path.read_bytes()).digest()
    root = Path(__file__).parents[2]
    env = {
        **os.environ,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}",
        "BRICK_MANAGER_READ_ONLY": "true",
        "FLASK_SKIP_DOTENV": "1",
        "PYTHONPATH": str(root / "brick_manager"),
        "TEST_LOGS": str(tmp_path / "logs"),
    }
    code = """
import os
from unittest.mock import patch
from config import Config
Config.LOG_FOLDER=os.environ['TEST_LOGS']
with patch('services.migration_service.apply_sqlite_migrations') as migration, \
     patch('models.db.create_all') as create, \
     patch('apscheduler.schedulers.background.BackgroundScheduler') as scheduler, \
     patch('services.part_lookup_service.load_part_lookup', return_value={}):
    from app import app, db
    from sqlalchemy import text
    assert app.config['SESSION_COOKIE_NAME']=='brick_manager_preview'
    migration.assert_not_called()
    create.assert_not_called()
    scheduler.assert_not_called()
    with app.app_context():
        assert db.session.execute(text('SELECT id FROM user_sets')).scalar()==17
        assert db.session.execute(text('PRAGMA query_only')).scalar()==1
    assert app.test_client().post('/import_data/start').status_code==423
    for action in ('preview', 'apply'):
        response = app.test_client().post(f'/api/v1/set-locations/{action}')
        assert response.status_code == 423 and response.json['status'] == 'read_only'
    assert app.test_client().get('/health').status_code==200
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert hashlib.sha256(path.read_bytes()).digest() == before
