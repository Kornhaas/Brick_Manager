"""Migrate an old SQLite collection without changing ownership or labels."""

import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

from models import User_Set, db
from services.migration_service import apply_sqlite_migrations, backup_sqlite_database
from sqlalchemy import create_engine
from sqlalchemy.dialects.sqlite import dialect
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateTable


def test_old_set_locations_migrate_idempotently_and_restore_from_backup(tmp_path):
    database = tmp_path / "old.db"
    with closing(sqlite3.connect(database)) as connection:
        for table in db.metadata.sorted_tables:
            if table.name == "user_sets":
                connection.execute(
                    "CREATE TABLE user_sets (id INTEGER PRIMARY KEY, set_num TEXT NOT NULL REFERENCES rebrickable_sets(set_num), status TEXT NOT NULL, label_printed BOOLEAN NOT NULL)"
                )
            else:
                connection.execute(str(CreateTable(table).compile(dialect=dialect())))
        connection.execute(
            "INSERT INTO rebrickable_themes (id, name) VALUES (1, 'Theme')"
        )
        connection.execute(
            "INSERT INTO rebrickable_sets (set_num, name, year, theme_id, num_parts) VALUES ('s-1', 'Set', 2024, 1, 10)"
        )
        connection.execute("INSERT INTO user_sets VALUES (187, 's-1', 'sealed', 1)")
        connection.commit()
    backup = tmp_path / "backup.db"
    backup_sqlite_database(database, backup)
    migrations = tmp_path / "migrations"
    migrations.mkdir()
    artifact = (
        Path(__file__).resolve().parents[1]
        / "migrations/20261210_set_storage_location.py"
    )
    shutil.copyfile(artifact, migrations / artifact.name)
    assert apply_sqlite_migrations(database, migrations) == []
    assert apply_sqlite_migrations(database, migrations) == []
    engine = create_engine(f"sqlite:///{database}")
    try:
        with Session(engine) as session:
            copy = session.get(User_Set, 187)
            assert (
                copy.set_num,
                copy.status,
                copy.label_printed,
                copy.storage_location,
            ) == ("s-1", "sealed", True, None)
            copy.storage_location = "Turm C · unten"
            session.commit()
        with Session(engine) as session:
            assert session.get(User_Set, 187).storage_location == "Turm C · unten"
    finally:
        engine.dispose()
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert (
            connection.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0]
            == 1
        )
    restored = tmp_path / "restored.db"
    shutil.copyfile(backup, restored)
    with closing(sqlite3.connect(restored)) as connection:
        assert connection.execute("SELECT * FROM user_sets").fetchall() == [
            (187, "s-1", "sealed", 1)
        ]
        assert "storage_location" not in {
            row[1] for row in connection.execute("PRAGMA table_info(user_sets)")
        }
