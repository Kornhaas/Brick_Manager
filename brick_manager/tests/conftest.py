import os
import sys
import tempfile

import pytest
from flask import Flask

"""Pytest configuration and fixtures for the Bricks Manager test suite."""


# The production code uses top-level imports (for example ``models``), while a
# few tests use the package form (``brick_manager.services``). Keep both roots
# available regardless of how Poetry invokes pytest on Windows.
_package_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_project_root = os.path.dirname(_package_root)
sys.path.insert(0, _project_root)
sys.path.insert(0, _package_root)

from models import db  # noqa: E402 - import requires the project path above

# A few legacy tests import ``app`` while pytest is collecting modules.  The
# production app initializes its configured database at import time, so point
# those imports at an isolated temporary database before any test module can
# load the application.  Keep the historical path suffix for app-config
# assertions and retain the TemporaryDirectory object for the test session.
_runtime_database_directory = tempfile.TemporaryDirectory(
    prefix="brick-manager-pytest-"
)
_runtime_instance_directory = os.path.join(_runtime_database_directory.name, "instance")
os.makedirs(_runtime_instance_directory, exist_ok=True)
os.environ["SQLALCHEMY_DATABASE_URI"] = (
    f"sqlite:///{_runtime_instance_directory}/brick_manager.db"
)


def _dispose_all_database_engines() -> None:
    """Close every Flask-SQLAlchemy engine created while collecting tests.

    Some legacy tests import the production app, which creates an additional
    Flask application bound to the temporary SQLite file above. Disposing only
    the fixture app's in-memory engine leaves that file locked on Windows.
    """

    for application, engines in list(db._app_engines.items()):
        with application.app_context():
            db.session.remove()
        for engine in engines.values():
            engine.dispose()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Release SQLite handles before ``TemporaryDirectory`` removes its files."""

    del session, exitstatus
    _dispose_all_database_engines()
    _runtime_database_directory.cleanup()


def create_test_app():
    """Create and configure a new app instance for testing."""

    # Set template and static folders relative to the main app
    basedir = os.path.abspath(os.path.dirname(__file__))
    template_folder = os.path.join(basedir, "..", "templates")
    static_folder = os.path.join(basedir, "..", "static")
    app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)
    from services.ui_text_service import register_ui_language

    app.config.update(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-secret-key",
            "BRICK_MANAGER_CLIENT_API_KEY": "test-client-api-key",
        }
    )

    register_ui_language(app)
    db.init_app(app)
    from services.storage_service import guard_legacy_request

    app.before_request(guard_legacy_request)

    # Register blueprints for testing
    try:
        from routes.admin_sync import admin_sync_bp
        from routes.box_maintenance import box_maintenance_bp
        from routes.building_instructions import building_instructions_bp
        from routes.client_api import client_api_bp
        from routes.dashboard import dashboard_bp
        from routes.import_rebrickable_data import import_rebrickable_data_bp
        from routes.main import main_bp
        from routes.manual_entry import manual_entry_bp
        from routes.missing_parts import missing_parts_bp
        from routes.part_location import part_location_bp
        from routes.part_lookup import part_lookup_bp
        from routes.rebrickable_sync import rebrickable_sync_bp
        from routes.set_location_api import set_location_api_bp
        from routes.set_maintain import set_maintain_bp
        from routes.set_search import set_search_bp
        from routes.storage import storage_bp
        from routes.token_management import token_management_bp
        from routes.upload import upload_bp
        from routes.warehouse import warehouse_bp

        app.register_blueprint(warehouse_bp)
        app.register_blueprint(upload_bp)
        app.register_blueprint(main_bp)
        app.register_blueprint(storage_bp)
        app.register_blueprint(manual_entry_bp)
        app.register_blueprint(part_lookup_bp)
        app.register_blueprint(set_search_bp)
        app.register_blueprint(import_rebrickable_data_bp)
        app.register_blueprint(set_maintain_bp)
        app.register_blueprint(missing_parts_bp)
        app.register_blueprint(dashboard_bp)
        app.register_blueprint(part_location_bp)
        app.register_blueprint(box_maintenance_bp)
        app.register_blueprint(token_management_bp)
        app.register_blueprint(client_api_bp)
        app.register_blueprint(set_location_api_bp)
        app.register_blueprint(rebrickable_sync_bp)
        app.register_blueprint(admin_sync_bp)
        app.register_blueprint(building_instructions_bp)
    except ImportError:
        # If blueprints can't be imported, continue without them
        pass

    return app


@pytest.fixture(scope="session")
def app():
    """Create and configure a new app instance for testing."""

    test_app = create_test_app()

    with test_app.app_context():
        db.create_all()
        yield test_app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    """Create a test client for the app."""

    return app.test_client()


@pytest.fixture
def runner(app):
    """Create a test runner for the app's Click commands."""

    return app.test_cli_runner()


@pytest.fixture(autouse=True)
def setup_database(app):
    """Set up and tear down database for each test."""
    with app.app_context():
        db.create_all()
        yield
        db.session.remove()
        db.drop_all()
