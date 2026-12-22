"""The GitHub Actions workflows can be read: GitHub runs no checks at all, and says little, when one is not valid YAML."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

WORKFLOWS = sorted((Path(__file__).parents[2] / ".github" / "workflows").glob("*.y*ml"))


@pytest.mark.parametrize("file", WORKFLOWS, ids=lambda f: f.name)
def test_workflow_is_valid_yaml_with_jobs(file: Path) -> None:
    jobs = yaml.safe_load(file.read_text(encoding="utf-8"))["jobs"]
    assert jobs and all(job.get("steps") or job.get("uses") for job in jobs.values())
