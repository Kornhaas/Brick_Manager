"""Catalog publication preserves collection state and survives partial failure."""

import pytest
from flask import Flask
from models import (
    CatalogGeneration,
    RebrickableColors,
    RebrickableInventories,
    RebrickablePartCategories,
    RebrickableParts,
    RebrickableSets,
    RebrickableThemes,
    User_Parts,
    User_Set,
    db,
)
from routes import import_rebrickable_data as importer
from services.catalog_import_service import (
    ImportAlreadyRunning,
    catalog_import_lock,
    mark_interrupted_catalog_runs,
    publish_staged_catalog,
    staged_catalog,
)
from services.part_history_service import finish_catalog_generation
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError


def file_app(path):
    app = Flask("catalog-concurrency")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{path}"
    db.init_app(app)
    return app


def catalog(engine=None, *, number="old", name="Original"):
    tables = [
        RebrickablePartCategories,
        RebrickableColors,
        RebrickableThemes,
        RebrickableParts,
        RebrickableSets,
        RebrickableInventories,
    ]
    rows = [
        dict(id=1, name="Category"),
        dict(id=1, name="Color", rgb="FFFFFF", is_trans=False),
        dict(id=1, name="Theme"),
        dict(part_num=number, name=name, part_cat_id=1),
        dict(set_num=number, name=name, year=2026, theme_id=1, num_parts=1),
        dict(id=1, version=1, set_num=number),
    ]
    with (engine or db.engine).begin() as c:
        for model, row in zip(tables, rows, strict=True):
            c.execute(model.__table__.insert(), row)


def owned():
    catalog()
    copy = User_Set(
        set_num="old",
        status="assembled",
        label_printed=True,
        storage_location="Turm 01 / Position 01 von unten",
    )
    db.session.add(copy)
    db.session.flush()
    db.session.add(
        User_Parts(
            user_set_id=copy.id,
            part_num="old",
            color_id=1,
            quantity=4,
            have_quantity=3,
            is_spare=False,
        )
    )
    db.session.commit()
    return copy.id


def test_publish_preserves_current_owned_rows_and_discontinued_catalog_parents():
    identifier = owned()
    with staged_catalog() as stage:
        catalog(stage, number="new", name="Updated")
        publish_staged_catalog(stage, importer._get_model_map())
    assert db.session.get(RebrickableSets, "new").name == "Updated"
    assert db.session.get(RebrickableSets, "old").name == "Original"
    copy = db.session.get(User_Set, identifier)
    assert (copy.status, copy.label_printed, copy.storage_location) == (
        "assembled",
        True,
        "Turm 01 / Position 01 von unten",
    )
    assert [(p.quantity, p.have_quantity, p.part_num) for p in copy.parts_in_set] == [
        (4, 3, "old")
    ]


def test_publish_failure_rolls_back_all_catalog_tables_and_keeps_collection():
    identifier = owned()

    def fail(_connection, _cursor, statement, _parameters, _context, _many):
        if statement.startswith("INSERT INTO main.rebrickable_sets"):
            raise RuntimeError("Injected publication failure")

    with staged_catalog() as stage:
        catalog(stage, number="new")
        event.listen(db.engine, "before_cursor_execute", fail)
        try:
            with pytest.raises(RuntimeError, match="Injected"):
                publish_staged_catalog(stage, importer._get_model_map())
        finally:
            event.remove(db.engine, "before_cursor_execute", fail)
    assert db.session.get(RebrickableSets, "new") is None
    assert db.session.get(RebrickableParts, "new") is None
    assert db.session.get(RebrickableSets, "old").name == "Original"
    assert db.session.get(User_Set, identifier).parts_in_set[0].have_quantity == 3


def test_incomplete_prepared_catalog_is_rejected():
    owned()
    with staged_catalog() as stage, pytest.raises(ValueError, match="incomplete"):
        publish_staged_catalog(stage, importer._get_model_map())
    assert RebrickableSets.query.one().set_num == "old"


def test_complete_csv_pipeline_publishes_all_files_and_preserves_owned_state(
    client, monkeypatch, tmp_path
):
    identifier = owned()
    files = {
        "part_categories.csv.gz": "id,name\n1,Updated category\n",
        "colors.csv.gz": "id,name,rgb,is_trans\n1,White,FFFFFF,False\n",
        "parts.csv.gz": "part_num,name,part_cat_id,part_material\nnew,Newest part,1,ABS\n",
        "part_relationships.csv.gz": "rel_type,child_part_num,parent_part_num\nA,new,new\n",
        "elements.csv.gz": "element_id,part_num,color_id\n123,new,1\n",
        "themes.csv.gz": "id,name\n1,Updated theme\n",
        "sets.csv.gz": "set_num,name,year,theme_id,num_parts\nnew,Newest set,2026,1,4\n",
        "minifigs.csv.gz": "fig_num,name,num_parts\nfig1,Figure,1\n",
        "inventories.csv.gz": "id,version,set_num\n1,1,new\n2,1,fig1\n",
        "inventory_parts.csv.gz": "inventory_id,part_num,color_id,quantity,is_spare\n1,new,1,4,False\n2,new,1,1,True\n",
        "inventory_sets.csv.gz": "inventory_id,set_num,quantity\n1,new,1\n",
        "inventory_minifigs.csv.gz": "inventory_id,fig_num,quantity\n1,fig1,1\n",
    }

    def download(name):
        path = tmp_path / name.removesuffix(".gz")
        path.write_text(files[name], encoding="utf-8")
        return str(path)

    monkeypatch.setattr(importer, "download_and_extract_csv", download)
    response = client.post("/import_data")
    assert response.status_code == 200
    assert db.session.get(RebrickableSets, "new").name == "Newest set"
    assert db.session.get(RebrickablePartCategories, 1).name == "Updated category"
    assert db.session.get(RebrickableColors, 1).is_trans is False
    copy = db.session.get(User_Set, identifier)
    assert (copy.status, copy.label_printed, copy.storage_location) == (
        "assembled",
        True,
        "Turm 01 / Position 01 von unten",
    )
    assert [(p.part_num, p.quantity, p.have_quantity) for p in copy.parts_in_set] == [
        ("old", 4, 3)
    ]
    generation = CatalogGeneration.query.order_by(CatalogGeneration.id.desc()).first()
    assert generation.status == "completed"
    assert generation.errors == []
    assert set(generation.files) == set(importer.FILES)
    assert all(file["records"] > 0 for file in generation.files.values())


def test_executor_failure_releases_active_job_and_hides_internal_details(
    client, monkeypatch
):
    from unittest.mock import Mock

    monkeypatch.setattr(
        importer._IMPORT_EXECUTOR,
        "submit",
        Mock(side_effect=RuntimeError("private detail")),
    )
    response = client.post("/import_data/start")
    assert response.status_code == 503
    assert importer._ACTIVE_IMPORT_JOB_ID is None
    assert "private detail" not in response.text


def test_failed_download_after_staging_preserves_every_live_catalog_file(
    client, monkeypatch, tmp_path
):
    owned()

    def download(name):
        if name != importer.FILES[0]:
            raise RuntimeError("Network stopped")
        path = tmp_path / "categories.csv"
        path.write_text("id,name\n2,Staged\n")
        return str(path)

    monkeypatch.setattr(importer, "download_and_extract_csv", download)
    response = client.post("/import_data")
    assert response.status_code == 500
    assert RebrickablePartCategories.query.one().name == "Category"
    assert RebrickableSets.query.one().name == "Original"
    assert (
        CatalogGeneration.query.order_by(CatalogGeneration.id.desc()).first().status
        == "failed"
    )
    assert importer._ACTIVE_IMPORT_JOB_ID is None


def test_large_csv_failure_in_later_chunk_keeps_previous_table(tmp_path):
    db.session.add(RebrickablePartCategories(id=9, name="Kept"))
    db.session.commit()
    path = tmp_path / "part_categories.csv"
    path.write_text(
        "id,name\n" + "".join(f"{i},Category\n" for i in range(20000)) + "20000,\n"
    )
    with pytest.raises(IntegrityError):
        importer.import_csv_to_sqlite(str(path), RebrickablePartCategories)
    assert [(c.id, c.name) for c in RebrickablePartCategories.query.all()] == [
        (9, "Kept")
    ]
    assert path.exists()


def test_csv_preserves_text_identifiers_and_literal_na_names(tmp_path):
    db.session.add(RebrickablePartCategories(id=1, name="Parts"))
    db.session.commit()
    path = tmp_path / "parts.csv"
    path.write_text(
        "part_num,name,part_cat_id\n0001,NA,1\nNA,Literal identifier,1\n",
        encoding="utf-8",
    )
    assert importer.import_csv_to_sqlite(str(path), RebrickableParts) == 2
    assert db.session.get(RebrickableParts, "0001").name == "NA"
    assert db.session.get(RebrickableParts, "NA").name == "Literal identifier"


def test_csv_rejects_non_numeric_catalog_ids_without_erasing_current_data(tmp_path):
    db.session.add(RebrickablePartCategories(id=1, name="Kept"))
    db.session.commit()
    path = tmp_path / "part_categories.csv"
    path.write_text("id,name\nnot-a-number,Invalid\n")
    with pytest.raises(ValueError):
        importer.import_csv_to_sqlite(str(path), RebrickablePartCategories)
    assert RebrickablePartCategories.query.one().name == "Kept"


def test_import_lock_and_abandoned_state_are_explicit():
    stale = CatalogGeneration(import_id="old", status="running", files={}, errors=[])
    db.session.add(stale)
    db.session.commit()
    with catalog_import_lock():
        with pytest.raises(ImportAlreadyRunning), catalog_import_lock():
            pass
        mark_interrupted_catalog_runs()
    db.session.refresh(stale)
    assert stale.status == "failed" and "interrupted_import" in stale.errors
    with catalog_import_lock():
        pass


def test_wal_readers_see_previous_generation_during_publication(tmp_path):
    import sqlite3
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import closing

    path = tmp_path / "collection.db"
    app = file_app(path)
    with app.app_context():
        db.metadata.create_all(db.engine)
        with db.engine.connect() as c:
            assert c.exec_driver_sql("PRAGMA journal_mode=WAL").scalar() == "wal"
        owned()
        reads = []

        def verify(_connection, _cursor, statement, _params, _context, _many):
            if not reads and statement.startswith("DELETE FROM main."):

                def reader():
                    with closing(
                        sqlite3.connect(
                            path.as_uri() + "?mode=ro", uri=True, timeout=0.2
                        )
                    ) as c:
                        return c.execute(
                            "SELECT id FROM user_sets LIMIT 1"
                        ).fetchone(), c.execute(
                            "SELECT name FROM rebrickable_sets WHERE set_num='old'"
                        ).fetchone()

                with ThreadPoolExecutor(max_workers=1) as pool:
                    reads.append(pool.submit(reader).result(timeout=3))

        with staged_catalog() as stage:
            catalog(stage, number="new")
            event.listen(db.engine, "after_cursor_execute", verify)
            try:
                publish_staged_catalog(stage, importer._get_model_map())
            finally:
                event.remove(db.engine, "after_cursor_execute", verify)
        assert reads == [((1,), ("Original",))]
        assert db.session.get(RebrickableSets, "new") is not None
        db.session.remove()
        db.engine.dispose()


def test_validation_does_not_hold_a_writer_lock(tmp_path, monkeypatch):
    import sqlite3
    from contextlib import closing

    path = tmp_path / "collection.db"
    app = file_app(path)
    with app.app_context():
        db.metadata.create_all(db.engine)
        generation = CatalogGeneration(
            import_id="finishing", status="running", files={}, errors=[]
        )
        db.session.add(generation)
        db.session.commit()

        def validate():
            # An ORM read would autoflush a prematurely dirty generation row.
            assert CatalogGeneration.query.count() == 1
            with closing(sqlite3.connect(path, timeout=0.2)) as other:
                other.execute(
                    "INSERT INTO config_settings(key,value,encrypted) VALUES('probe','kept',0)"
                )
                other.commit()
            return []

        monkeypatch.setattr(
            "services.part_history_service.catalog_validation_errors", validate
        )
        finish_catalog_generation(generation.id)
        assert generation.status == "completed"
        with closing(sqlite3.connect(path)) as c:
            assert c.execute(
                "SELECT value FROM config_settings WHERE key='probe'"
            ).fetchone() == ("kept",)
        db.session.remove()
        db.engine.dispose()


def test_os_lock_excludes_a_second_process(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    path = tmp_path / "collection.db"
    app = file_app(path)
    root = Path(__file__).parents[2]
    code = """
import sys
from flask import Flask
from models import db
from services.catalog_import_service import catalog_import_lock
a=Flask('lock-child');a.config['SQLALCHEMY_DATABASE_URI']='sqlite:///'+sys.argv[1]
db.init_app(a)
with a.app_context():
    with catalog_import_lock():
        print('owned',flush=True)
        sys.stdin.readline()
"""
    child = subprocess.Popen(
        [sys.executable, "-c", code, str(path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={**os.environ, "PYTHONPATH": str(root / "brick_manager")},
    )
    try:
        assert child.stdout.readline().strip() == "owned"
        with (
            app.app_context(),
            pytest.raises(ImportAlreadyRunning),
            catalog_import_lock(),
        ):
            pass
        child.communicate(input="release\n", timeout=10)
        assert child.returncode == 0
        with app.app_context():
            with catalog_import_lock():
                pass
            db.engine.dispose()
    finally:
        if child.poll() is None:
            child.kill()
            child.communicate(timeout=10)
