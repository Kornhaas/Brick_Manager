"""Exercise the optional model archive without contacting the external site."""

import io
import json
import sys
import urllib.request
from contextlib import contextmanager

import pytest
from defusedxml.common import DTDForbidden

from scripts import download_mybricks4u as archive


@pytest.mark.parametrize(
    "url",
    [
        "http://www.mybricks4u.com/a.io",
        "https://example.com/a.io",
        "https://www.mybricks4u.com:444/a.io",
        "https://user:pass@www.mybricks4u.com/a.io",
    ],
)
def test_unsafe_redirect_is_rejected_before_following(url):
    handler = archive.SameHostRedirectHandler()
    with pytest.raises(ValueError):
        handler.redirect_request(
            urllib.request.Request(archive.ROOT), None, 302, "Found", {}, url
        )


def test_same_host_https_redirect_is_supported():
    handler = archive.SameHostRedirectHandler()
    request = handler.redirect_request(
        urllib.request.Request(archive.ROOT),
        None,
        302,
        "Found",
        {},
        archive.ROOT + "/models/a.io",
    )
    assert request.full_url == archive.ROOT + "/models/a.io"


def test_fetch_preserves_timeout_and_response_limit(monkeypatch):
    calls = []

    class Response(io.BytesIO):
        def geturl(self):
            return archive.ROOT + "/model.io"

    fetch = archive.Fetcher(0)

    def open_request(request, *, timeout):
        calls.append((request.full_url, timeout))
        return Response(b"12345")

    monkeypatch.setattr(fetch.opener, "open", open_request)
    with pytest.raises(ValueError, match="Größenlimit"):
        fetch.get(archive.ROOT + "/model.io", 4)
    assert calls == [(archive.ROOT + "/model.io", 30)]


def test_archive_requires_a_sitemap_without_document_type(tmp_path, monkeypatch):
    def fetch(self, url, limit):
        if url.endswith("/robots.txt"):
            return b"User-agent: *\nAllow: /\n"
        assert url.endswith("/sitemap.xml")
        return b"<!DOCTYPE urlset><urlset/>"

    monkeypatch.setattr(archive.Fetcher, "get", fetch)
    monkeypatch.setattr(sys, "argv", ["archive", str(tmp_path)])
    with pytest.raises(DTDForbidden):
        archive.main()


def test_archive_writes_complete_files_and_reuses_them(tmp_path, monkeypatch):
    calls = []

    def fetch(self, url, limit):
        calls.append(url)
        if url.endswith("robots.txt"):
            return b"User-agent: *\nAllow: /\n"
        if url.endswith("sitemap.xml"):
            return b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.mybricks4u.com/page.html</loc></url></urlset>'
        if url.endswith("page.html"):
            return b'<a href="/models/a.io">Model</a>'
        assert url.endswith("/models/a.io")
        return b"complete model"

    monkeypatch.setattr(archive.Fetcher, "get", fetch)
    monkeypatch.setattr(sys, "argv", ["archive", str(tmp_path)])
    assert archive.main() is False
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    model = manifest["models"][0]
    assert (tmp_path / model["file"]).read_bytes() == b"complete model"
    assert model["size"] == 14
    assert archive.main() is False
    assert calls.count(archive.ROOT + "/models/a.io") == 1
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(
        ["manifest.json", model["file"]]
    )


def test_failed_write_closes_temporary_file_before_cleanup(tmp_path, monkeypatch):
    closed = []
    original_unlink = archive.Path.unlink

    class BrokenOutput:
        def __init__(self):
            self.name = str(tmp_path / "partial.tmp")
            archive.Path(self.name).write_bytes(b"partial")

        def write(self, data):
            raise OSError("write failed")

    @contextmanager
    def temporary(**kwargs):
        try:
            yield BrokenOutput()
        finally:
            closed.append(True)

    def unlink(path, **kwargs):
        assert closed, "Temporary file must be closed before unlink on Windows"
        return original_unlink(path, **kwargs)

    def fetch(self, url, limit):
        if url.endswith("robots.txt"):
            return b"User-agent: *\nAllow: /\n"
        if url.endswith("sitemap.xml"):
            return b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.mybricks4u.com/page.html</loc></url></urlset>'
        if url.endswith("page.html"):
            return b'<a href="/models/a.io">Model</a>'
        return b"model"

    monkeypatch.setattr(archive.Fetcher, "get", fetch)
    monkeypatch.setattr(archive.tempfile, "NamedTemporaryFile", temporary)
    monkeypatch.setattr(archive.Path, "unlink", unlink)
    monkeypatch.setattr(sys, "argv", ["archive", str(tmp_path)])
    assert archive.main() is True
    assert sorted(p.name for p in tmp_path.iterdir()) == ["manifest.json"]
