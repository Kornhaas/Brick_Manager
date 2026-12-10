"""Workflow installs must not replace the packages used by Poetry itself."""

import json
import os
import shlex
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "workflow", ["docker-image.yml", "pylint.yml", "python-app.yml"]
)
def test_workflow_uses_a_separate_project_environment(tmp_path, workflow):
    config = yaml.safe_load(
        (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
    )
    commands = [
        line.strip()
        for job in config["jobs"].values()
        for step in job.get("steps", [])
        for line in step.get("run", "").splitlines()
        if line.strip().startswith("poetry config virtualenvs.")
    ]
    assert commands
    (tmp_path / "pyproject.toml").write_text(
        '[tool.poetry]\nname="ci-isolation"\nversion="0.0.0"\npackage-mode=false\n'
        '[tool.poetry.dependencies]\npython=">=3.12"\n',
        encoding="utf-8",
    )
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("POETRY_") and key not in {"VIRTUAL_ENV", "CONDA_PREFIX"}
    }
    environment.update(
        POETRY_CONFIG_DIR=str(tmp_path / "config"),
        POETRY_CACHE_DIR=str(tmp_path / "cache"),
    )

    def run(arguments):
        return subprocess.run(
            arguments,
            cwd=tmp_path,
            env=environment,
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )

    for line in commands:
        run(shlex.split(line))
    result = run(
        [
            "poetry",
            "run",
            "python",
            "-c",
            "import json,sys; print(json.dumps([sys.prefix,sys.base_prefix]))",
        ]
    )
    prefix, base = json.loads(result.stdout.strip().splitlines()[-1])
    assert Path(prefix).resolve() == (tmp_path / ".venv").resolve()
    assert Path(prefix).resolve() != Path(base).resolve()
    assert (
        "include-system-site-packages = false"
        in (tmp_path / ".venv/pyvenv.cfg").read_text()
    )
