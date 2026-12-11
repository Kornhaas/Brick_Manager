"""Run the actual PowerShell scripts with Docker/network boundaries replaced."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
PWSH = shutil.which("pwsh")
pytestmark = pytest.mark.skipif(
    PWSH is None, reason="PowerShell runtime is required for server-script execution"
)


def run_script(tmp_path, name, mode="", initialize=False):
    log = tmp_path / "docker.jsonl"
    source = tmp_path / "collection.db"
    source.write_bytes(b"mock boundary; SQLite is tested separately")
    env = {
        **os.environ,
        "TEST_SCRIPT": str(ROOT / "scripts" / name),
        "TEST_REPO": str(ROOT),
        "TEST_LOG": str(log),
        "TEST_MODE": mode,
        "TEST_SOURCE": str(source),
    }
    invocation = "& $env:TEST_SCRIPT -RepositoryRoot $env:TEST_REPO"
    if initialize:
        invocation += " -SourceDatabase $env:TEST_SOURCE -SyncCompleted"
    code = (
        r"""
function global:docker {
    $callArgs = @($args)
    Add-Content -LiteralPath $env:TEST_LOG -Value (ConvertTo-Json -InputObject $callArgs -Compress)
    $global:LASTEXITCODE = 0
    if ($env:TEST_MODE -eq 'check-fails' -and $callArgs -contains 'check') {
        $global:LASTEXITCODE = 41
    }
    if ($env:TEST_MODE -eq 'writer-running' -and $callArgs -contains '--filter') {
        Write-Output 'container-writer'
    }
}
function global:Invoke-WebRequest {
    param($Uri, [switch]$UseBasicParsing, $TimeoutSec)
    return @{ StatusCode = 200 }
}
"""
        + invocation
    )
    result = subprocess.run(
        [PWSH, "-NoProfile", "-NonInteractive", "-Command", code],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    calls = (
        [json.loads(line) for line in log.read_text(encoding="utf-8-sig").splitlines()]
        if log.exists()
        else []
    )
    return result, calls


def test_daily_start_checks_the_volume_before_up(tmp_path):
    result, calls = run_script(tmp_path, "Start-BrickManager.ps1")
    assert result.returncode == 0, result.stderr
    check = next(i for i, c in enumerate(calls) if "check" in c)
    up = next(i for i, c in enumerate(calls) if "up" in c)
    assert check < up
    assert "--require-marker" in calls[check]
    assert "--remove-orphans" not in calls[up]
    assert all("seed" not in call for call in calls)


def test_failed_preflight_prevents_starting_an_empty_or_wrong_volume(tmp_path):
    result, calls = run_script(tmp_path, "Start-BrickManager.ps1", mode="check-fails")
    assert result.returncode != 0
    assert not any("up" in call for call in calls)


def test_initialization_refuses_a_running_production_container(tmp_path):
    result, calls = run_script(
        tmp_path,
        "Initialize-BrickManagerDatabase.ps1",
        mode="writer-running",
        initialize=True,
    )
    assert result.returncode != 0
    assert not any("seed" in call or "create" in call for call in calls)


def test_initialization_mounts_the_source_readonly_and_never_starts_app(tmp_path):
    result, calls = run_script(
        tmp_path, "Initialize-BrickManagerDatabase.ps1", initialize=True
    )
    assert result.returncode == 0, result.stderr
    seed = next(call for call in calls if "seed" in call)
    assert any("/app/legacy-instance:ro" in arg for arg in seed)
    assert not any("up" in call for call in calls)


def test_development_start_uses_separate_service_without_recreating_production(
    tmp_path,
):
    result, calls = run_script(tmp_path, "Start-BrickManagerDevelopment.ps1")
    assert result.returncode == 0, result.stderr
    up = next(call for call in calls if "up" in call)
    assert "bricks-manager-dev" in up and "--no-deps" in up
    assert "--force-recreate" in up
