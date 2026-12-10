"""A healthy connection must be able to read an actual collection table."""

from models import db
from sqlalchemy.exc import OperationalError


def test_health_reads_collection_even_when_select_one_succeeds(client, monkeypatch):
    original = db.session.execute

    def execute(statement, *args, **kwargs):
        if "user_sets" in str(statement):
            raise OperationalError(str(statement), {}, Exception("disk I/O error"))
        return original(statement, *args, **kwargs)

    monkeypatch.setattr(db.session, "execute", execute)
    response = client.get("/health")
    assert response.status_code == 500
    assert response.json["database"] == "disconnected"
    assert "disk I/O" not in response.text


def test_empty_collection_is_healthy_when_table_is_readable(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["database"] == "connected"
