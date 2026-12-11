"""Fail-closed access to a shared collection from a read-only development app."""

from pathlib import Path

from flask import current_app, jsonify, request
from models import db
from sqlalchemy import event
from sqlalchemy.engine import make_url


def prepare_database_config(application):
    """Resolve read-only SQLite access before Flask-SQLAlchemy creates its engine."""
    url = make_url(application.config["SQLALCHEMY_DATABASE_URI"])
    readonly = application.config.get("READ_ONLY", False)
    required = readonly or application.config.get("REQUIRE_EXISTING_DATABASE", False)
    if url.drivername != "sqlite" or not url.database or url.database == ":memory:":
        if required:
            raise RuntimeError("An existing file-backed SQLite collection is required")
        return
    path = Path(url.database)
    if not path.is_absolute():
        path = Path(application.instance_path) / path
    if required and (not path.is_file() or path.stat().st_size == 0):
        raise RuntimeError("Collection database is missing; import it before starting")
    options = dict(application.config.get("SQLALCHEMY_ENGINE_OPTIONS") or {})
    options["connect_args"] = {**options.get("connect_args", {}), "timeout": 45}
    application.config["SQLALCHEMY_ENGINE_OPTIONS"] = options
    if readonly:
        application.config["SQLALCHEMY_DATABASE_URI"] = url.set(
            database=path.resolve().as_uri(), query={"mode": "ro", "uri": "true"}
        ).render_as_string(hide_password=False)


def configure_database_access(application):
    """Add a connection-level guard as well as read-only file opening."""
    if not application.config.get("READ_ONLY", False):
        return
    with application.app_context():
        engine = db.engine

        @event.listens_for(engine, "connect")
        def query_only(connection, _record):
            connection.execute("PRAGMA query_only=ON")

    application.before_request(guard_readonly_request)


def guard_readonly_request():
    if current_app.config.get("READ_ONLY", False) and request.method not in {
        "GET",
        "HEAD",
        "OPTIONS",
    }:
        return jsonify(
            status="read_only",
            message="Entwicklung mit echtem Bestand: Änderungen sind gesperrt.",
        ), 423
    return None


def enable_local_wal(application):
    """Opt in only for a local production volume, never from a read-only app."""
    if application.config.get("READ_ONLY", False) or not application.config.get(
        "SQLITE_WAL", False
    ):
        return
    with db.engine.connect() as connection:
        if db.engine.dialect.name == "sqlite":
            mode = connection.exec_driver_sql("PRAGMA journal_mode=WAL").scalar()
            if str(mode).lower() != "wal":
                raise RuntimeError("Could not enable WAL on the collection volume")
