from io import BytesIO

import pytest
from models import PartStorage, db
from pypdf import PdfReader

URL = "/warehouse/qr-labels"


def test_rack_to_printable_sheet_with_session_protection(client, app, monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    for level in ("2", "7"):
        db.session.add(
            PartStorage(location="A", level=level, box="01", part_num="3001")
        )
    db.session.commit()
    assert URL in client.get("/warehouse/locations").get_data(as_text=True)
    page = client.get(URL)
    assert page.status_code == 200 and "Regal A" in page.get_data(as_text=True)
    data = {"target": '["Regal","A"]', "start": "96"}
    assert client.post(URL, data=data).status_code == 403
    with client.session_transaction() as browser_session:
        data["csrf_token"] = browser_session["warehouse_csrf"]
    response = client.post(URL, data=data)
    assert response.status_code == 200 and response.mimetype == "application/pdf"
    pages = PdfReader(BytesIO(response.data)).pages
    assert len(pages) == 2
    assert "2" in pages[0].extract_text() and "7" in pages[1].extract_text()


@pytest.mark.parametrize("kind", ["box", "tower"])
def test_no_selection_is_explained_on_the_form(client, kind):
    response = client.post(URL, query_string={"kind": kind}, data={"start": "1"})
    assert response.status_code == 400
    assert 'role="alert"' in response.get_data(as_text=True)
    assert response.mimetype == "text/html"


def test_used_sheet_errors_and_warehouse_feature_flag(client, app, monkeypatch):
    url = URL + "?kind=tower"
    for slot in ("", "0", "1.5", "97", "x"):
        assert client.post(url, data={"target": "28", "start": slot}).status_code == 400
    assert client.get(URL + "?kind=unknown").status_code == 400
    monkeypatch.setitem(app.config, "WAREHOUSE_ENABLED", False)
    assert client.get(URL).status_code == 404
    assert client.post(url, data={"target": "28"}).status_code == 404
