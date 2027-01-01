"""Explicit, offline collection-volume initialization without application startup."""

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import literal_column, select, table
from sqlalchemy.dialects import sqlite

MARKER = "collection-volume.json"


def _sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _readonly(path):
    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5
    )
    connection.execute("PRAGMA query_only=ON")
    return connection


def inspect_collection(path, *, require_marker=False):
    path = Path(path).resolve()
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Collection database is missing or empty")
    if require_marker:
        marker = path.parent / MARKER
        if (
            not marker.is_file()
            or json.loads(marker.read_text())["database"] != path.name
        ):
            raise ValueError("Collection volume has not been explicitly initialized")
    with closing(_readonly(path)) as connection:
        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Collection integrity check failed")
        sets, maximum = connection.execute(
            "SELECT count(*),max(id) FROM user_sets"
        ).fetchone()
        # Report pre-existing catalog inconsistencies; never delete collection rows.
        violations = len(connection.execute("PRAGMA foreign_key_check").fetchall())
    return {
        "database": path.name,
        "sets": sets,
        "max_box": maximum,
        "integrity_check": "ok",
        "foreign_key_violations": violations,
    }


def _source_files(path):
    return [path] + [
        Path(str(path) + suffix)
        for suffix in ("-journal", "-wal", "-shm")
        if Path(str(path) + suffix).exists()
    ]


def _fingerprints(path):
    result = {}
    for file in _source_files(path):
        before = file.stat()
        digest = _sha(file)
        after = file.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError(
                "Source is changing; keep server stopped and wait for sync"
            )
        result[file.name] = {
            "size": after.st_size,
            "mtime_ns": after.st_mtime_ns,
            "sha256": digest,
        }
    return result


def _contents(path):
    """Compare every table, including private fields, without exposing their values."""
    with closing(_readonly(path)) as connection:
        tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        result = {}
        for (name,) in tables:
            digest = hashlib.sha256()
            count = 0
            statement = select(literal_column("*")).select_from(table(name))
            cursor = connection.execute(
                str(statement.compile(dialect=sqlite.dialect()))
            )
            for row in cursor:
                # Stable scalar encoding for SQLite values, including binary fields.
                digest.update(repr(row).encode("utf-8"))
                digest.update(b"\n")
                count += 1
            result[name] = (count, digest.hexdigest())
        return result


def seed_collection(source, target, backup_folder):
    """Copy a stopped, synchronized source, recover only the copy, refuse overwrite."""
    source, target = Path(source).resolve(), Path(target).resolve()
    backup_folder = Path(backup_folder).resolve()
    if target.exists() or (target.parent / MARKER).exists():
        raise FileExistsError(
            "Target already contains a database; nothing was overwritten"
        )
    if source == target or not source.is_file():
        raise ValueError("A separate existing source database is required")
    target.parent.mkdir(parents=True, exist_ok=True)
    before = _fingerprints(source)
    with tempfile.TemporaryDirectory(
        prefix=".collection-seed-", dir=target.parent
    ) as work:
        work = Path(work)
        captured = work / source.name
        for file in _source_files(source):
            shutil.copyfile(file, work / file.name)
            if _sha(work / file.name) != before[file.name]["sha256"]:
                raise ValueError("Source changed during copy")
        if _fingerprints(source) != before:
            raise ValueError("Source or journal changed during copy")
        # Opening this private copy may apply its journal. The source stays read-only.
        with closing(sqlite3.connect(captured)) as connection:
            if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError(
                    "Source and journal do not form a consistent collection"
                )
        expected = inspect_collection(captured)
        ready = work / "ready.db"
        with (
            closing(_readonly(captured)) as src,
            closing(sqlite3.connect(ready)) as dst,
        ):
            src.backup(dst)
        if inspect_collection(ready) != {
            **expected,
            "database": "ready.db",
        } or _contents(ready) != _contents(captured):
            raise ValueError("Prepared collection differs from recovered source")
        if _fingerprints(source) != before:
            raise ValueError("Source changed before installation")
        backup_folder.mkdir(parents=True, exist_ok=True)
        backup = (
            backup_folder
            / f"before-volume-start-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex}.db"
        )
        pending = backup.with_suffix(".pending")
        try:
            with ready.open("rb") as src, pending.open("xb") as dst:
                shutil.copyfileobj(src, dst)
                dst.flush()
                os.fsync(dst.fileno())
            if _sha(pending) != _sha(ready):
                raise ValueError("Safety backup differs from prepared collection")
            os.replace(pending, backup)
        finally:
            pending.unlink(missing_ok=True)
        # Hard-link publication is atomic, on the same volume, and fails if a
        # concurrent initializer created the target. It never replaces a database.
        with ready.open("r+b") as handle:
            handle.flush()
            os.fsync(handle.fileno())
        os.link(ready, target)
        receipt = {
            **expected,
            "database": target.name,
            "seeded_at": datetime.now().isoformat(),
            "source_fingerprints": before,
            "backup": backup.name,
            "sha256": _sha(target),
        }
        marker = target.parent / MARKER
        with marker.open("x", encoding="utf-8") as handle:
            json.dump(receipt, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check")
    check.add_argument("database", type=Path)
    check.add_argument("--require-marker", action="store_true")
    seed = commands.add_parser("seed")
    seed.add_argument("source", type=Path)
    seed.add_argument("target", type=Path)
    seed.add_argument("backup_folder", type=Path)
    args = parser.parse_args()
    if args.command == "seed":
        result = seed_collection(args.source, args.target, args.backup_folder)
    else:
        result = inspect_collection(args.database, require_marker=args.require_marker)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
