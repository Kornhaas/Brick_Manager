"""Download publicly linked model files from MyBricks4U into a separate archive."""

import argparse
import hashlib
import json
import math
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

from defusedxml.ElementTree import fromstring

ROOT = "https://www.mybricks4u.com"
AGENT = "BrickManagerModelArchive/1.0"
MODEL_EXTENSIONS = {".lxf", ".io", ".ldr", ".mpd"}


def validate_url(url):
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname != "www.mybricks4u.com"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
    ):
        raise ValueError(f"Nicht unterstützte URL: {url}")
    return parsed


class SameHostRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.urls.extend(value for key, value in attrs if key == "href" and value)


class Fetcher:
    def __init__(self, delay):
        self.delay = delay
        self.last = 0.0
        self.opener = urllib.request.build_opener(SameHostRedirectHandler())

    def get(self, url, limit):
        parsed = validate_url(url)
        time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
        safe_url = urllib.parse.urlunsplit(
            parsed._replace(
                path=urllib.parse.quote(parsed.path, safe="/%:@"),
                query=urllib.parse.quote(parsed.query, safe="=&%:+"),
            )
        )
        request = urllib.request.Request(safe_url, headers={"User-Agent": AGENT})
        self.last = time.monotonic()
        with self.opener.open(request, timeout=30) as response:
            validate_url(response.geturl())
            data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError(f"Datei überschreitet Größenlimit: {url}")
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="Separates Zielverzeichnis")
    parser.add_argument(
        "--delay",
        type=float,
        default=3,
        help="Sekunden zwischen Abrufen (mindestens 3)",
    )
    parser.add_argument(
        "--catalog-only", action="store_true", help="Nur Manifest erstellen"
    )
    args = parser.parse_args()
    if not math.isfinite(args.delay) or args.delay < 3:
        parser.error("--delay muss mindestens 3 Sekunden betragen")
    fetch = Fetcher(args.delay)
    robots = urllib.robotparser.RobotFileParser()
    robots.parse(
        fetch.get(ROOT + "/robots.txt", 1_000_000).decode("utf-8").splitlines()
    )
    sitemap = fromstring(fetch.get(ROOT + "/sitemap.xml", 10_000_000), forbid_dtd=True)
    pages = [
        node.text for node in sitemap.iter() if node.tag.endswith("}loc") and node.text
    ]
    models = {}
    failures = []
    for page in pages:
        if not robots.can_fetch(AGENT, page):
            continue
        try:
            html = fetch.get(page, 20_000_000).decode("utf-8", errors="replace")
            links = Links()
            links.feed(html)
            for link in links.urls:
                url = urllib.parse.urljoin(page, link)
                parsed = urllib.parse.urlsplit(url)
                if (
                    parsed.hostname == "www.mybricks4u.com"
                    and Path(parsed.path).suffix.lower() in MODEL_EXTENSIONS
                    and robots.can_fetch(AGENT, url)
                ):
                    models.setdefault(url, []).append(page)
        except (OSError, ValueError) as exc:
            failures.append({"url": page, "error": str(exc)})
            print(f"Fehler: {page}: {exc}")
    args.destination.mkdir(parents=True, exist_ok=True)
    entries = []
    for url, sources in sorted(models.items()):
        name = Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path)).name
        name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(". ") or "model"
        name = hashlib.sha256(url.encode()).hexdigest()[:12] + "-" + name
        target = args.destination / name
        entry = {"url": url, "sources": sources, "file": name}
        if not args.catalog_only:
            try:
                if not target.exists():
                    data = fetch.get(url, 100_000_000)
                    temporary = None
                    try:
                        with tempfile.NamedTemporaryFile(
                            dir=args.destination, delete=False
                        ) as output:
                            temporary = Path(output.name)
                            output.write(data)
                        os.link(temporary, target)
                    finally:
                        if temporary is not None:
                            temporary.unlink(missing_ok=True)
                data = target.read_bytes()
                entry.update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
            except (OSError, ValueError) as exc:
                entry["error"] = str(exc)
                failures.append({"url": url, "error": str(exc)})
                print(f"Fehler: {url}: {exc}")
        entries.append(entry)
        print(f"{len(entries)}/{len(models)} {name}")
    manifest = {
        "models": entries,
        "failures": failures,
        "catalog_only": args.catalog_only,
    }
    (args.destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"{len(entries)} Modelle, {len(failures)} Fehler")
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
