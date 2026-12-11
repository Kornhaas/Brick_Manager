"""Linux test cleanup restores only its own container-owned backup directory."""

import importlib.util
from pathlib import Path
from unittest.mock import Mock

import pytest


def load_smoke():
    path = Path(__file__).parents[2] / "tests/integration/sqlite_volume_smoke.py"
    spec = importlib.util.spec_from_file_location("volume_smoke_cleanup", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cleanup_restores_runner_ownership_after_container_chown(tmp_path, monkeypatch):
    smoke = load_smoke()
    monkeypatch.setattr(smoke.os, "getuid", lambda: 1001, raising=False)
    monkeypatch.setattr(smoke.os, "getgid", lambda: 118, raising=False)
    command = Mock()
    monkeypatch.setattr(smoke, "docker", command)
    folder = tmp_path / "brick-volume-smoke-fixture/backups"
    folder.mkdir(parents=True)
    smoke.restore_fixture_ownership(folder)
    arguments = command.call_args.args
    assert arguments[:4] == ("run", "--rm", "--entrypoint", "chown")
    assert f"type=bind,source={folder.resolve()},target=/fixture-cleanup" in arguments
    assert arguments[-3:] == ("-R", "1001:118", "/fixture-cleanup")


def test_cleanup_rejects_non_fixture_paths(tmp_path, monkeypatch):
    smoke = load_smoke()
    monkeypatch.setattr(smoke.os, "getuid", lambda: 1001, raising=False)
    monkeypatch.setattr(smoke.os, "getgid", lambda: 118, raising=False)
    command = Mock()
    monkeypatch.setattr(smoke, "docker", command)
    with pytest.raises(ValueError, match="private test fixture"):
        smoke.restore_fixture_ownership(tmp_path / "data/backups")
    command.assert_not_called()
