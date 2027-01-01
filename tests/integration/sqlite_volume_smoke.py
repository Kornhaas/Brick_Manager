"""Exercise the Linux entrypoint with disposable data and private Docker volumes.

Uses a published runtime image plus the current source, not a production mount.
Run with Python 3 and a Docker daemon; no host Python packages are required.
"""

import hashlib
import json
import os
import shutil
import subprocess  # nosec B404
import tempfile
import time
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]

IMAGE = os.environ.get(
    "BRICK_VOLUME_TEST_IMAGE", "docker.io/kornhaas/bricks_manager:main"
)


def docker(*arguments, check=True):
    executable = shutil.which("docker")
    if executable is None:
        raise FileNotFoundError("The Docker CLI is required for the volume smoke test")
    # Resolved CLI and separate arguments, no shell.
    result = subprocess.run(  # nosec B603
        [str(Path(executable).resolve(strict=True)), *arguments],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if check and result.returncode:
        raise AssertionError(result.stderr + result.stdout)
    return result


def http(port, route, *, timeout=5, data=None):
    payload = json.dumps(data).encode() if data is not None else None
    with closing(HTTPConnection("127.0.0.1", port, timeout=timeout)) as client:
        client.request(
            "POST" if data is not None else "GET",
            route,
            body=payload,
            headers={"Content-Type": "application/json"},
        )
        with client.getresponse() as response:
            return response.status, response.read().decode("utf-8")


def restore_fixture_ownership(path):
    """Return only this test's backup directory to the non-root Linux runner."""
    getuid, getgid = getattr(os, "getuid", None), getattr(os, "getgid", None)
    if getuid is None or getgid is None:
        return
    path = path.resolve()
    if path.name != "backups" or not path.parent.name.startswith("brick-volume-smoke-"):
        raise ValueError("Refusing ownership changes outside the private test fixture")
    docker(
        "run",
        "--rm",
        "--entrypoint",
        "chown",
        "--mount",
        f"type=bind,source={path},target=/fixture-cleanup",
        IMAGE,
        "-R",
        f"{getuid()}:{getgid()}",
        "/fixture-cleanup",
    )


def main():
    prefix = "brick-volume-smoke-" + uuid4().hex[:12]
    volume = prefix + "-database"
    production, development = prefix + "-prod", prefix + "-dev"
    docker("volume", "create", volume)
    with tempfile.TemporaryDirectory(prefix="brick-volume-smoke-") as temporary:
        work = Path(temporary)
        source = work / "source"
        source.mkdir()
        backups = work / "backups"
        backups.mkdir()
        entrypoint = work / "entrypoint.sh"
        entrypoint.write_text(
            (ROOT / "docker-entrypoint.sh").read_text().replace("\r\n", "\n"),
            encoding="utf-8",
            newline="\n",
        )
        path = source / "brick_manager.db"
        fixture_code = """
from models import db
from sqlalchemy import create_engine
e=create_engine('sqlite:////fixture/brick_manager.db')
db.metadata.create_all(e)
with e.begin() as c:
    c.exec_driver_sql("INSERT INTO rebrickable_part_categories(id,name) VALUES(1,'Bricks')")
    c.exec_driver_sql("INSERT INTO rebrickable_themes(id,name) VALUES(1,'Fixture')")
    c.exec_driver_sql("INSERT INTO rebrickable_sets(set_num,name,year,theme_id,num_parts) VALUES('fixture-1','Synthetic collection',2026,1,1)")
    c.exec_driver_sql("INSERT INTO user_sets(id,set_num,status,label_printed,storage_location) VALUES(17,'fixture-1','unknown',1,'Turm 01 / Position 01 von unten')")
e.dispose()
"""
        docker(
            "run",
            "--rm",
            "--mount",
            f"type=bind,source={ROOT / 'brick_manager'},target=/app/brick_manager,readonly",
            "--mount",
            f"type=bind,source={source},target=/fixture",
            "--entrypoint",
            "python",
            "-w",
            "/app/brick_manager",
            IMAGE,
            "-c",
            fixture_code,
        )
        before = hashlib.sha256(path.read_bytes()).digest()
        common = [
            "--mount",
            f"type=bind,source={ROOT / 'brick_manager'},target=/app/brick_manager,readonly",
            "--mount",
            f"type=bind,source={entrypoint},target=/test-entrypoint.sh,readonly",
            "--entrypoint",
            "bash",
            "-e",
            "PYTHONDONTWRITEBYTECODE=1",
        ]
        database = ["--mount", f"type=volume,source={volume},target=/app/data/instance"]
        try:
            missing = docker(
                "run",
                "--rm",
                *common,
                *database,
                "-e",
                "BRICK_MANAGER_REQUIRE_EXISTING_DB=true",
                IMAGE,
                "/test-entrypoint.sh",
                "python",
                "-m",
                "flask",
                "routes",
                check=False,
            )
            assert missing.returncode != 0 and "Collection missing" in missing.stderr
            seed_mounts = [
                "--mount",
                f"type=bind,source={source},target=/legacy,readonly",
                "--mount",
                f"type=bind,source={backups},target=/app/data/backups",
                "-e",
                "BRICK_MANAGER_BACKUP_FOLDER=/app/data/backups",
            ]
            seeded = docker(
                "run",
                "--rm",
                *common,
                *database,
                *seed_mounts,
                IMAGE,
                "/test-entrypoint.sh",
                "collection-admin",
                "seed",
                "/legacy/brick_manager.db",
                "/app/data/instance/brick_manager.db",
                "/app/data/backups",
            )
            assert '"sets": 1' in seeded.stdout
            duplicate = docker(
                "run",
                "--rm",
                *common,
                *database,
                *seed_mounts,
                IMAGE,
                "/test-entrypoint.sh",
                "collection-admin",
                "seed",
                "/legacy/brick_manager.db",
                "/app/data/instance/brick_manager.db",
                "/app/data/backups",
                check=False,
            )
            assert (
                duplicate.returncode != 0
                and "nothing was overwritten" in duplicate.stderr
            )
            docker(
                "run",
                "-d",
                "--name",
                production,
                "-p",
                "127.0.0.1::5000",
                *common,
                *database,
                "-e",
                "BRICK_MANAGER_REQUIRE_EXISTING_DB=true",
                "-e",
                "BRICK_MANAGER_SQLITE_WAL=true",
                "-e",
                "REBRICKABLE_TOKEN=",
                IMAGE,
                "/test-entrypoint.sh",
                "python",
                "-m",
                "flask",
                "run",
                "--host=0.0.0.0",
                "--port=5000",
            )

            def wait(name):
                port = int(
                    docker("port", name, "5000/tcp").stdout.strip().split(":")[-1]
                )
                for _ in range(45):
                    try:
                        if http(port, "/health", timeout=3)[0] == 200:
                            return port
                    except (OSError, HTTPException):
                        pass
                    time.sleep(1)
                raise AssertionError(
                    docker("logs", name).stdout + docker("logs", name).stderr
                )

            prod_port = wait(production)
            readonly_database = [
                "--mount",
                f"type=volume,source={volume},target=/app/data/instance,readonly",
            ]
            docker(
                "run",
                "-d",
                "--name",
                development,
                "-p",
                "127.0.0.1::5000",
                *common,
                *readonly_database,
                "--tmpfs",
                "/app/data/cache",
                "--tmpfs",
                "/app/data/output",
                "--tmpfs",
                "/app/data/logs",
                "-e",
                "BRICK_MANAGER_READ_ONLY=true",
                "-e",
                "REBRICKABLE_TOKEN=",
                IMAGE,
                "/test-entrypoint.sh",
                "python",
                "-m",
                "flask",
                "run",
                "--host=0.0.0.0",
                "--port=5000",
            )
            dev_port = wait(development)
            for route in ("/dashboard", "/set_maintain", "/set_maintain/17/details"):
                status, body = http(dev_port, route, timeout=15)
                assert status == 200, (route, body[:300])
                assert "schreibgeschützt" in body
            status, _body = http(
                dev_port,
                "/set_maintain/17/details",
                data={"status": "assembled"},
                timeout=5,
            )
            assert status == 423
            check_code = "import sqlite3,json; c=sqlite3.connect('file:/app/data/instance/brick_manager.db?mode=ro',uri=True); print(json.dumps([c.execute('select status from user_sets where id=17').fetchone()[0],c.execute('select count(*) from collection_snapshots').fetchone()[0],c.execute('pragma journal_mode').fetchone()[0]]))"
            result = docker("exec", production, "python", "-c", check_code)
            assert json.loads(result.stdout) == ["unknown", 0, "wal"]
            assert http(prod_port, "/health", timeout=5)[0] == 200
            assert hashlib.sha256(path.read_bytes()).digest() == before
            print(
                "PASS: empty-volume refusal, guarded seed + backup, duplicate refusal, production WAL, concurrent read-only development, POST block, no snapshot write, unchanged source"
            )
        finally:
            docker("rm", "-f", development, production, check=False)
            assert volume.startswith("brick-volume-smoke-")
            docker("volume", "rm", volume, check=False)
            restore_fixture_ownership(backups)


if __name__ == "__main__":
    main()
