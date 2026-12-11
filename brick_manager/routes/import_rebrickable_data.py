"""

This module handles the loading and updating of Brick data (categories, parts, colors, and themes)

from Rebrickable CSV files into the local SQLite database.
"""

import gzip
import logging
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from copy import deepcopy
from pathlib import Path
from threading import Lock
from uuid import uuid4

import pandas as pd
import requests
from flask import Blueprint, current_app, jsonify, render_template, request
from models import db
from pandas.io.parsers import TextFileReader
from services.catalog_import_service import (
    ImportAlreadyRunning,
    catalog_csv_options,
    catalog_import_lock,
    mark_interrupted_catalog_runs,
    publish_staged_catalog,
    staged_catalog,
)
from services.part_history_service import (
    finish_catalog_generation,
    record_catalog_file,
    start_catalog_generation,
)
from sqlalchemy.engine import Engine

# pylint: disable=C0301
import_rebrickable_data_bp = Blueprint("import_rebrickable_data", __name__)

BASE_URL = "https://cdn.rebrickable.com/media/downloads"
IMPORT_DIR = "import"

FILES = [
    "part_categories.csv.gz",
    "colors.csv.gz",
    "parts.csv.gz",
    "part_relationships.csv.gz",
    "elements.csv.gz",
    "themes.csv.gz",
    "sets.csv.gz",
    "minifigs.csv.gz",
    "inventories.csv.gz",
    "inventory_parts.csv.gz",
    "inventory_sets.csv.gz",
    "inventory_minifigs.csv.gz",
]

# Lazy import to avoid circular dependency issues
MODEL_MAP = None
_CURRENT_GENERATION = ContextVar("catalog_generation", default=None)
_CURRENT_STAGING: ContextVar[Engine | None] = ContextVar(
    "catalog_staging", default=None
)
_CURRENT_DOWNLOAD_DIR: ContextVar[str | None] = ContextVar(
    "catalog_download_dir", default=None
)

_IMPORT_EXECUTOR = ThreadPoolExecutor(
    max_workers=1, thread_name_prefix="catalog-import"
)
_IMPORT_JOBS = {}
_IMPORT_JOBS_LOCK = Lock()
_ACTIVE_IMPORT_JOB_ID = None


def _display_name(file_name):
    """Return a concise label for one Rebrickable archive."""
    return file_name.removesuffix(".csv.gz").replace("_", " ").title()


def _new_import_job(job_id):
    return {
        "job_id": job_id,
        "status": "queued",
        "message": "Import queued",
        "completed": 0,
        "total": len(FILES),
        "percent": 0,
        "files": [
            {
                "name": file_name,
                "label": _display_name(file_name),
                "status": "pending",
                "records": None,
            }
            for file_name in FILES
        ],
    }


def _update_import_job(job_id, **changes):
    with _IMPORT_JOBS_LOCK:
        _IMPORT_JOBS[job_id].update(changes)


def _update_import_file(job_id, file_name, **changes):
    with _IMPORT_JOBS_LOCK:
        for file_status in _IMPORT_JOBS[job_id]["files"]:
            if file_status["name"] == file_name:
                file_status.update(changes)
                break


def _run_import_job(application, job_id):
    """Execute one catalog refresh while publishing UI-safe progress state."""
    global _ACTIVE_IMPORT_JOB_ID  # pylint: disable=global-statement

    with application.app_context():
        try:
            with catalog_import_lock(), staged_catalog() as staging:
                token = _CURRENT_STAGING.set(staging)
                if staging.url.database is None:
                    raise RuntimeError("Staging database path is missing")
                download_token = _CURRENT_DOWNLOAD_DIR.set(
                    str(Path(staging.url.database).parent)
                )
                try:
                    _execute_import_job(application, job_id)
                finally:
                    _CURRENT_DOWNLOAD_DIR.reset(download_token)
                    _CURRENT_STAGING.reset(token)
        except ImportAlreadyRunning:
            _update_import_job(
                job_id,
                status="error",
                message="Another catalog import is already running",
            )
            with _IMPORT_JOBS_LOCK:
                if job_id == _ACTIVE_IMPORT_JOB_ID:
                    _ACTIVE_IMPORT_JOB_ID = None
        except Exception:
            db.session.rollback()
            logging.exception("Catalog preparation or failure reporting failed")
            _update_import_job(
                job_id,
                status="error",
                message="Import failed; the prepared catalog was not completed",
            )
            with _IMPORT_JOBS_LOCK:
                if job_id == _ACTIVE_IMPORT_JOB_ID:
                    _ACTIVE_IMPORT_JOB_ID = None


def _execute_import_job(application, job_id):
    global _ACTIVE_IMPORT_JOB_ID
    with application.app_context():
        generation_id = None
        generation_token = None
        try:
            _update_import_job(
                job_id, status="running", message="Checking database tables"
            )
            ensure_table_structure()
            mark_interrupted_catalog_runs()
            generation_id = start_catalog_generation(job_id)
            generation_token = _CURRENT_GENERATION.set(generation_id)
            model_map = _get_model_map()

            for index, file_name in enumerate(FILES, start=1):
                _update_import_file(job_id, file_name, status="downloading")
                _update_import_job(
                    job_id,
                    message=f"Downloading and extracting {_display_name(file_name)}",
                )
                csv_path = download_and_extract_csv(file_name)

                _update_import_file(job_id, file_name, status="importing")
                _update_import_job(
                    job_id, message=f"Importing {_display_name(file_name)}"
                )
                record_count = import_csv_to_sqlite(csv_path, model_map[file_name])
                record_catalog_file(
                    generation_id,
                    file_name,
                    record_count if isinstance(record_count, int) else None,
                )

                _update_import_file(
                    job_id,
                    file_name,
                    status="completed",
                    records=record_count,
                )
                _update_import_job(
                    job_id,
                    completed=index,
                    percent=round(index / len(FILES) * 100),
                )

            _update_import_job(job_id, message="Applying the prepared catalog")
            publish_staged_catalog(_CURRENT_STAGING.get(), model_map)
            finish_catalog_generation(generation_id)
            _update_import_job(
                job_id,
                status="completed",
                message="All catalog files imported successfully",
                percent=100,
            )
        except Exception:
            db.session.rollback()
            if generation_id is not None:
                finish_catalog_generation(generation_id, failed=True)
            logging.exception("Background catalog import failed")
            with _IMPORT_JOBS_LOCK:
                job = _IMPORT_JOBS[job_id]
                for file_status in job["files"]:
                    if file_status["status"] in {"downloading", "importing"}:
                        file_status["status"] = "error"
                job.update(
                    status="error",
                    message="Import failed. Existing data for the current file was preserved.",
                )
        finally:
            if generation_token is not None:
                _CURRENT_GENERATION.reset(generation_token)
            with _IMPORT_JOBS_LOCK:
                if job_id == _ACTIVE_IMPORT_JOB_ID:
                    _ACTIVE_IMPORT_JOB_ID = None


def _get_model_map():
    """Get MODEL_MAP with lazy import to avoid circular dependencies."""
    global MODEL_MAP  # pylint: disable=global-statement
    if MODEL_MAP is None:
        from models import (  # pylint: disable=import-outside-toplevel
            RebrickableColors,
            RebrickableElements,
            RebrickableInventories,
            RebrickableInventoryMinifigs,
            RebrickableInventoryParts,
            RebrickableInventorySets,
            RebrickableMinifigs,
            RebrickablePartCategories,
            RebrickablePartRelationships,
            RebrickableParts,
            RebrickableSets,
            RebrickableThemes,
        )

        MODEL_MAP = {
            "part_categories.csv.gz": RebrickablePartCategories,
            "colors.csv.gz": RebrickableColors,
            "parts.csv.gz": RebrickableParts,
            "part_relationships.csv.gz": RebrickablePartRelationships,
            "elements.csv.gz": RebrickableElements,
            "themes.csv.gz": RebrickableThemes,
            "sets.csv.gz": RebrickableSets,
            "minifigs.csv.gz": RebrickableMinifigs,
            "inventories.csv.gz": RebrickableInventories,
            "inventory_parts.csv.gz": RebrickableInventoryParts,
            "inventory_sets.csv.gz": RebrickableInventorySets,
            "inventory_minifigs.csv.gz": RebrickableInventoryMinifigs,
        }
    return MODEL_MAP


def download_and_extract_csv(file_name):
    """

    Download and extract a gzipped CSV file from Rebrickable.


    Args:
        file_name (str): Name of the gzipped file to download

    Returns:
        str: Path to the extracted CSV file
    """
    directory = _CURRENT_DOWNLOAD_DIR.get() or IMPORT_DIR
    os.makedirs(directory, exist_ok=True)

    gz_path = os.path.join(directory, file_name)
    csv_path = os.path.join(directory, file_name.replace(".gz", ""))
    partial_gz_path = f"{gz_path}.part"
    partial_csv_path = f"{csv_path}.part"
    url = f"{BASE_URL}/{file_name}"
    logging.info(f"Downloading {url} ...")
    try:
        with requests.get(url, stream=True, timeout=30) as response:
            response.raise_for_status()
            with open(partial_gz_path, "wb") as output:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        output.write(chunk)
        os.replace(partial_gz_path, gz_path)

        logging.info(f"Extracting {gz_path} ...")
        with (
            gzip.open(gz_path, "rb") as compressed,
            open(partial_csv_path, "wb") as extracted,
        ):
            shutil.copyfileobj(compressed, extracted)
        os.replace(partial_csv_path, csv_path)
    except Exception:
        for partial_path in (partial_gz_path, partial_csv_path):
            if os.path.exists(partial_path):
                os.remove(partial_path)
        raise
    finally:
        if os.path.exists(gz_path):
            os.remove(gz_path)
    return csv_path


def ensure_table_structure():
    """

    Ensures all tables are created with proper SQLAlchemy model definitions

    This preserves primary keys, foreign keys, and other constraints
    """
    logging.info("Ensuring database tables match model definitions...")

    db.create_all()
    logging.info("✅ All tables are properly structured")


def import_csv_to_sqlite(csv_path, model_class):
    """

    Import CSV data into SQLite database using SQLAlchemy model.


    Args:
        csv_path (str): Path to the CSV file to import
        model_class: SQLAlchemy model class to import data into
    """
    logging.info(f"Importing {csv_path} into {model_class.__tablename__} ...")

    target = _CURRENT_STAGING.get()
    if target is None:
        db.create_all()
    standalone_generation = None
    if _CURRENT_GENERATION.get() is None:
        standalone_generation = start_catalog_generation(uuid4().hex)
    records = 0
    try:
        with (target or db.engine).begin() as connection:
            connection.execute(model_class.__table__.delete())
            reader = pd.read_csv(
                csv_path, chunksize=20000, **catalog_csv_options(model_class)
            )
            try:
                for frame in reader:
                    frame.to_sql(
                        model_class.__tablename__,
                        connection,
                        if_exists="append",
                        index=False,
                        chunksize=2000,
                    )
                    records += len(frame)
            finally:
                if isinstance(reader, TextFileReader):
                    reader.close()
    except Exception:
        if standalone_generation is not None:
            finish_catalog_generation(standalone_generation, failed=True)
        raise
    db.session.expire_all()
    if standalone_generation is not None:
        record_catalog_file(
            standalone_generation, os.path.basename(csv_path) + ".gz", records
        )
        finish_catalog_generation(standalone_generation)

    # Clean up the CSV file
    os.remove(csv_path)

    logging.info(
        f"Successfully imported {records} records into {model_class.__tablename__}"
    )
    return records


@import_rebrickable_data_bp.post("/import_data/start")
def start_import():
    """Start one background catalog import or reconnect to the active job."""
    global _ACTIVE_IMPORT_JOB_ID  # pylint: disable=global-statement

    with _IMPORT_JOBS_LOCK:
        if _ACTIVE_IMPORT_JOB_ID:
            return (
                jsonify(
                    {
                        "status": "running",
                        "job_id": _ACTIVE_IMPORT_JOB_ID,
                        "already_running": True,
                    }
                ),
                202,
            )

        job_id = uuid4().hex
        _IMPORT_JOBS.clear()
        _IMPORT_JOBS[job_id] = _new_import_job(job_id)
        _ACTIVE_IMPORT_JOB_ID = job_id

    application = current_app.app_context().app
    try:
        _IMPORT_EXECUTOR.submit(_run_import_job, application, job_id)
    except Exception:
        logging.exception("Could not schedule catalog import")
        _update_import_job(
            job_id, status="error", message="Import could not be started"
        )
        with _IMPORT_JOBS_LOCK:
            if job_id == _ACTIVE_IMPORT_JOB_ID:
                _ACTIVE_IMPORT_JOB_ID = None
        return jsonify(status="error", message="Import could not be started"), 503
    return jsonify({"status": "queued", "job_id": job_id}), 202


@import_rebrickable_data_bp.get("/import_data/status/<job_id>")
def import_status(job_id):
    """Return a snapshot of background import progress."""
    with _IMPORT_JOBS_LOCK:
        job = _IMPORT_JOBS.get(job_id)
        if job is None:
            return jsonify(
                {"status": "not_found", "message": "Import job not found"}
            ), 404
        return jsonify(deepcopy(job))


@import_rebrickable_data_bp.route("/import_data", methods=["GET", "POST"])
def import_data():
    """

    Load and update Brick data (categories, parts, colors, and themes)

    from the Rebrickable API into the local database.

    Handles POST requests to fetch and store categories, parts, colors, and themes in the database.
    """
    if request.method == "POST":
        global _ACTIVE_IMPORT_JOB_ID
        with _IMPORT_JOBS_LOCK:
            if _ACTIVE_IMPORT_JOB_ID:
                return jsonify(status="running", job_id=_ACTIVE_IMPORT_JOB_ID), 409
            job_id = uuid4().hex
            _IMPORT_JOBS[job_id] = _new_import_job(job_id)
            _ACTIVE_IMPORT_JOB_ID = job_id
        _run_import_job(current_app.app_context().app, job_id)
        with _IMPORT_JOBS_LOCK:
            succeeded = _IMPORT_JOBS[job_id]["status"] == "completed"
        if succeeded:
            return jsonify(
                status="success", message="CSV data imported into SQLite!"
            ), 200
        return jsonify(
            status="error", message="An unexpected error occurred. Changes rolled back."
        ), 500
    return render_template("import_data.html")


def main():
    """

    Main function to import all Rebrickable CSV files.

    Downloads and imports all required data files from Rebrickable.
    """
    logging.basicConfig(level=logging.INFO)

    # The standalone CLI needs an application context supplied by its caller.
    job_id = uuid4().hex
    with _IMPORT_JOBS_LOCK:
        _IMPORT_JOBS[job_id] = _new_import_job(job_id)
    _run_import_job(current_app.app_context().app, job_id)
    if _IMPORT_JOBS[job_id]["status"] != "completed":
        raise RuntimeError("Catalog import failed")


if __name__ == "__main__":
    main()
