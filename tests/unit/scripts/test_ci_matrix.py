"""Watch must enforce coverage exactly once and still check clean installs."""

from collections import Counter
from pathlib import Path

import yaml

_CI = Path(__file__).resolve().parents[3] / ".github/workflows/ci.yml"


def test_coverage_is_part_of_the_required_test_matrix() -> None:
    jobs = yaml.safe_load(_CI.read_text(encoding="utf-8"))["jobs"]
    assert set(jobs["gate"]["needs"]) == set(jobs) - {"gate"}
    assert "coverage" not in jobs
    assert "test" in jobs["gate"]["needs"] and "base-install" in jobs["gate"]["needs"]
    # Keep multiplicity: two steps with the same condition still run twice.
    runs = Counter(
        (step.get("if"), step["run"])
        for step in jobs["test"]["steps"]
        if "pytest" in step.get("run", "")
    )
    assert runs == {
        ("matrix.python-version == '3.12'", "uv run pytest -ra --cov --cov-report=term-missing"): 1,
        ("matrix.python-version != '3.12'", "uv run pytest -ra"): 1,
    }


def test_clean_install_and_tests_share_supported_versions() -> None:
    jobs = yaml.safe_load(_CI.read_text(encoding="utf-8"))["jobs"]
    matrix = jobs["test"]["strategy"]["matrix"]
    assert matrix == jobs["base-install"]["strategy"]["matrix"]
    expected = """${{ fromJSON((github.event_name == 'push' ||
        startsWith(github.head_ref, 'release/')) && '["3.12","3.13"]' || '["3.12"]') }}"""
    assert matrix["python-version"] == " ".join(expected.split())
