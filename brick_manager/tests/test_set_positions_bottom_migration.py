"""Tower height includes physical boxes without a resolved collection ID."""

import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

from services.migration_service import apply_sqlite_migrations, backup_sqlite_database


def test_bottom_migration_preserves_gaps_legacy_values_and_restorable_backup(tmp_path):
    path = tmp_path / "collection.db"
    values = [
        (1, "Turm 28 / Position 10 von oben"),
        (2, "Turm 01 / Position 01 von oben"),
        (3, "Turm 22 / Position 02 von oben"),
        (4, "Turm 27 / Position 08 von oben"),
        (5, "Turm 28 / Position 07 von oben"),
        (6, "Turm 28 / Position 07 von oben"),
        (7, "Regal A"),
        (8, None),
        (9, "Turm 99 / Position 01 von oben"),
        (10, "Turm 02 / Position 03 von unten"),
    ]
    with closing(sqlite3.connect(path)) as c:
        c.execute(
            "CREATE TABLE user_sets(id INTEGER PRIMARY KEY, storage_location TEXT, status TEXT, label_printed INTEGER)"
        )
        c.executemany("INSERT INTO user_sets VALUES(?,?, 'complete',1)", values)
        c.commit()
    backup = tmp_path / "before.db"
    backup_sqlite_database(path, backup)
    migrations = tmp_path / "migrations"
    migrations.mkdir()
    artifact = (
        Path(__file__).parents[1]
        / "migrations/20261210_set_storage_positions_from_bottom.py"
    )
    shutil.copyfile(artifact, migrations / artifact.name)
    assert apply_sqlite_migrations(path, migrations) == []
    expected = [
        "Turm 28 / Position 01 von unten",
        "Turm 01 / Position 14 von unten",
        "Turm 22 / Position 03 von unten",
        "Turm 27 / Position 02 von unten",
        "Turm 28 / Position 04 von unten",
        "Turm 28 / Position 04 von unten",
        "Regal A",
        None,
        "Turm 99 / Position 01 von oben",
        "Turm 02 / Position 03 von unten",
    ]
    with closing(sqlite3.connect(path)) as c:
        assert c.execute(
            "select storage_location from user_sets order by id"
        ).fetchall() == [(v,) for v in expected]
        assert c.execute(
            "select distinct status,label_printed from user_sets"
        ).fetchall() == [("complete", 1)]
    assert apply_sqlite_migrations(path, migrations) == []
    with closing(sqlite3.connect(path)) as c:
        assert c.execute(
            "select storage_location from user_sets order by id"
        ).fetchall() == [(v,) for v in expected]
    with closing(sqlite3.connect(backup)) as c:
        assert (
            c.execute(
                "select id,storage_location from user_sets order by id"
            ).fetchall()
            == values
        )


def test_tower_with_unknown_changed_height_is_not_guessed(tmp_path):
    import importlib.util

    artifact = (
        Path(__file__).parents[1]
        / "migrations/20261210_set_storage_positions_from_bottom.py"
    )
    spec = importlib.util.spec_from_file_location("bottom_migration", artifact)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with closing(sqlite3.connect(tmp_path / "uncertain.db")) as c:
        c.execute(
            "CREATE TABLE user_sets(id INTEGER PRIMARY KEY, storage_location TEXT)"
        )
        c.executemany(
            "insert into user_sets values(?,?)",
            [
                (1, "Turm 01 / Position 01 von oben"),
                (2, "Turm 01 / Position 15 von oben"),
            ],
        )
        module.upgrade(c)
        assert c.execute(
            "select storage_location from user_sets order by id"
        ).fetchall() == [
            ("Turm 01 / Position 01 von oben",),
            ("Turm 01 / Position 15 von oben",),
        ]
