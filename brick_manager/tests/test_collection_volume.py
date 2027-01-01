"""Offline volume initialization recovers only copies and never overwrites data."""

import hashlib
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from services.collection_volume_service import inspect_collection, seed_collection


def seed_source(path):
    with sqlite3.connect(path) as c:
        c.execute(
            "CREATE TABLE user_sets(id INTEGER PRIMARY KEY, status TEXT, label_printed INT, storage_location TEXT)"
        )
        c.execute(
            "INSERT INTO user_sets VALUES(17,'unknown',1,'Turm 01 / Position 01 von unten')"
        )
        c.execute("CREATE TABLE private_data(value TEXT)")
        c.execute("INSERT INTO private_data VALUES('preserve this value')")


def hashes(directory):
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in directory.iterdir()
        if p.is_file()
    }


def test_seed_keeps_source_all_tables_and_verified_backup(tmp_path):
    origin = tmp_path / "origin"
    origin.mkdir()
    source = origin / "brick_manager.db"
    seed_source(source)
    with sqlite3.connect(source) as c:
        c.execute('CREATE TABLE "custom ""table"" name"(value TEXT)')
        c.execute('INSERT INTO "custom ""table"" name" VALUES (?)', ("example",))
    before = hashes(origin)
    target = tmp_path / "volume/brick_manager.db"
    backups = tmp_path / "synchronized-backups"
    receipt = seed_collection(source, target, backups)
    assert hashes(origin) == before
    assert receipt["sets"] == 1 and receipt["max_box"] == 17
    assert inspect_collection(target, require_marker=True)["integrity_check"] == "ok"
    for path in (target, backups / receipt["backup"]):
        with sqlite3.connect(path) as c:
            assert c.execute("SELECT * FROM user_sets").fetchall() == [
                (17, "unknown", 1, "Turm 01 / Position 01 von unten")
            ]
            assert c.execute(
                'SELECT value FROM "custom ""table"" name"'
            ).fetchall() == [("example",)]
            assert c.execute("SELECT * FROM private_data").fetchall() == [
                ("preserve this value",)
            ]
    previous = target.read_bytes()
    with pytest.raises(FileExistsError):
        seed_collection(source, target, backups)
    assert target.read_bytes() == previous


def test_seed_recovers_hot_journal_on_copy_without_changing_original(tmp_path):
    origin = tmp_path / "origin"
    origin.mkdir()
    source = origin / "brick_manager.db"
    seed_source(source)
    code = """
import os,sqlite3,sys
c=sqlite3.connect(sys.argv[1])
c.execute('PRAGMA cache_size=1')
c.execute('BEGIN IMMEDIATE')
c.execute("UPDATE user_sets SET status='unfinished'")
c.execute("INSERT INTO private_data VALUES(?)", ('x'*200000,))
os._exit(0)
"""
    subprocess.run([sys.executable, "-c", code, str(source)], check=True)
    assert Path(str(source) + "-journal").exists()
    before = hashes(origin)
    target = tmp_path / "volume/brick_manager.db"
    seed_collection(source, target, tmp_path / "backups")
    assert hashes(origin) == before
    with sqlite3.connect(target) as c:
        assert c.execute("SELECT status FROM user_sets").fetchone() == ("unknown",)
        assert c.execute("SELECT count(*) FROM private_data").fetchone() == (1,)


def test_seed_rejects_bad_source_without_publishing_a_database(tmp_path):
    source = tmp_path / "source.db"
    source.write_bytes(b"not a SQLite database")
    target = tmp_path / "volume/brick_manager.db"
    with pytest.raises(sqlite3.DatabaseError):
        seed_collection(source, target, tmp_path / "backups")
    assert not target.exists()
    assert source.read_bytes() == b"not a SQLite database"


def test_seed_preserves_committed_wal_and_discards_uncommitted_work(tmp_path):
    origin = tmp_path / "origin"
    origin.mkdir()
    source = origin / "brick_manager.db"
    seed_source(source)
    code = """
import os,sqlite3,sys
c=sqlite3.connect(sys.argv[1])
c.execute('PRAGMA journal_mode=WAL')
c.execute('PRAGMA wal_autocheckpoint=0')
c.execute("INSERT INTO private_data VALUES('committed in WAL')")
c.commit()
c.execute("UPDATE user_sets SET status='unfinished'")
os._exit(0)
"""
    subprocess.run([sys.executable, "-c", code, str(source)], check=True)
    assert Path(str(source) + "-wal").is_file()
    before = hashes(origin)
    target = tmp_path / "volume/brick_manager.db"
    seed_collection(source, target, tmp_path / "backups")
    assert hashes(origin) == before
    with sqlite3.connect(target) as c:
        assert c.execute("SELECT status FROM user_sets").fetchone() == ("unknown",)
        assert c.execute(
            "SELECT value FROM private_data ORDER BY rowid"
        ).fetchall() == [("preserve this value",), ("committed in WAL",)]


def test_check_refuses_an_uninitialized_or_missing_volume(tmp_path):
    path = tmp_path / "brick_manager.db"
    with pytest.raises(ValueError, match="missing"):
        inspect_collection(path, require_marker=True)
    assert not path.exists()
    seed_source(path)
    with pytest.raises(ValueError, match="initialized"):
        inspect_collection(path, require_marker=True)
