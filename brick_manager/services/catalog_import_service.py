"""Prepare catalogs separately and publish one complete generation on SQLite."""

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from models import CatalogGeneration, db
from sqlalchemy import Boolean, Float, Integer, String, create_engine


class ImportAlreadyRunning(RuntimeError):
    pass


def catalog_csv_options(model):
    """Keep external text IDs exact and reject invalid numeric/boolean values."""
    dtypes = {}
    for column in model.__table__.columns:
        if isinstance(column.type, String):
            dtypes[column.name] = str
        elif isinstance(column.type, Boolean):
            dtypes[column.name] = "boolean"
        elif isinstance(column.type, Integer):
            dtypes[column.name] = "Int64"
        elif isinstance(column.type, Float):
            dtypes[column.name] = "float64"
    return {
        "dtype": dtypes,
        "keep_default_na": False,
        "na_values": [""],
        "true_values": ["True", "true", "T", "t", "1"],
        "false_values": ["False", "false", "F", "f", "0"],
    }


@contextmanager
def catalog_import_lock():
    """OS ownership survives request boundaries and is released on process exit."""
    database = db.engine.url.database
    directory = (
        Path(database).resolve().parent
        if database and database != ":memory:"
        else Path(tempfile.gettempdir())
    )
    directory.mkdir(parents=True, exist_ok=True)
    label = (
        Path(database).name
        if database and database != ":memory:"
        else f"memory-{id(db.engine)}"
    )
    path = directory / ("." + label + ".catalog-import.lock")
    with path.open("a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ImportAlreadyRunning("A catalog import is already running") from error
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


@contextmanager
def staged_catalog():
    # Container /tmp (or the OS temp directory), never the synced legacy folder.
    with tempfile.TemporaryDirectory(prefix=".catalog-stage-") as work:
        engine = create_engine(f"sqlite:///{Path(work) / 'catalog.db'}")
        try:
            db.metadata.create_all(engine)
            yield engine
        finally:
            engine.dispose()


def publish_staged_catalog(engine, models):
    """Touch catalog tables only; keep latest user state and referenced old rows."""
    tables = [
        table
        for table in db.metadata.sorted_tables
        if table.name in {model.__tablename__ for model in models.values()}
    ]
    if not tables:
        raise ValueError("No catalog tables to publish")
    required = {
        "rebrickable_part_categories",
        "rebrickable_colors",
        "rebrickable_parts",
        "rebrickable_themes",
        "rebrickable_sets",
        "rebrickable_inventories",
    }
    with engine.connect() as staged:
        for table in tables:
            if (
                table.name in required
                and staged.execute(table.select().limit(1)).first() is None
            ):
                raise ValueError("Prepared catalog is incomplete")
    quote = db.engine.dialect.identifier_preparer.quote
    with db.engine.connect() as connection:
        connection.exec_driver_sql(
            "ATTACH DATABASE ? AS prepared_catalog", (engine.url.database,)
        )
        connection.commit()
        try:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            connection.exec_driver_sql("PRAGMA defer_foreign_keys=ON")
            try:
                # Preserve reference rows used by the current collection, plus
                # their parents. New CSV rows take precedence for existing keys.
                # Every source remains in main until this closure is complete.
                while True:
                    added = 0
                    for table in db.metadata.sorted_tables:
                        for foreign_key in table.foreign_keys:
                            target = foreign_key.column.table
                            if target not in tables:
                                continue
                            source_schema = (
                                "prepared_catalog" if table in tables else "main"
                            )
                            name = quote(target.name)
                            columns = ",".join(
                                quote(col.name) for col in target.columns
                            )
                            old_columns = ",".join(
                                "old." + quote(col.name) for col in target.columns
                            )
                            keys = " AND ".join(
                                "new." + quote(col.name) + "=old." + quote(col.name)
                                for col in target.primary_key
                            )
                            sql = (
                                f"INSERT OR IGNORE INTO prepared_catalog.{name} ({columns}) "
                                f"SELECT {old_columns} FROM main.{name} old "
                                f"JOIN {source_schema}.{quote(table.name)} src ON "
                                f"src.{quote(foreign_key.parent.name)}=old.{quote(foreign_key.column.name)} "
                                f"WHERE NOT EXISTS (SELECT 1 FROM prepared_catalog.{name} new WHERE {keys})"
                            )
                            added += connection.exec_driver_sql(sql).rowcount
                    if added == 0:
                        break
                for table in reversed(tables):
                    connection.exec_driver_sql(f"DELETE FROM main.{quote(table.name)}")
                for table in tables:
                    columns = ",".join(quote(col.name) for col in table.columns)
                    connection.exec_driver_sql(
                        f"INSERT INTO main.{quote(table.name)} ({columns}) SELECT {columns} FROM prepared_catalog.{quote(table.name)}"
                    )
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
        finally:
            connection.exec_driver_sql("DETACH DATABASE prepared_catalog")
            connection.commit()
    db.session.expire_all()


def mark_interrupted_catalog_runs():
    """Call while owning the OS lock, so another process cannot be importing."""
    for generation in CatalogGeneration.query.filter_by(status="running").all():
        generation.status = "failed"
        generation.errors = sorted(
            set((generation.errors or []) + ["interrupted_import"])
        )
        generation.revision += 1
    db.session.commit()
