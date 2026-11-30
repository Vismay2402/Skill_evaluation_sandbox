"""The aws-lambda-python-standards check scripts must pass a compliant project and fail a naive one.

Guards against checks that are too strict (fail good code) or too loose (pass anything), which would
make the with/without-skill uplift meaningless.
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CHECKS = ROOT / "skills" / "aws-lambda-python-standards" / "evals" / "checks"
FIX = Path(__file__).resolve().parent / "fixtures" / "lambda_checks"

API_RULES = ["layout", "logic_no_boto3", "powertools", "no_print", "config_dataclass",
             "module_scope_clients", "error_envelope", "sam_globals", "sam_loggroup",
             "least_privilege", "tests_moto"]


def run(check: str, outputs: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(CHECKS / f"{check}.py"), str(outputs), str(outputs.parent)],
                          capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("check", API_RULES)
def test_compliant_project_passes(check):
    r = run(check, FIX / "compliant")
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("check", API_RULES)
def test_naive_project_fails(check):
    r = run(check, FIX / "naive")
    assert r.returncode == 1, f"{check} passed a naive project: {r.stdout}"


def test_partial_batch():
    assert run("partial_batch", FIX / "sqs_compliant").returncode == 0
    assert run("partial_batch", FIX / "naive").returncode == 1


def test_negative_case():
    assert run("no_lambda_artifacts", FIX / "cli_only").returncode == 0
    assert run("no_lambda_artifacts", FIX / "compliant").returncode == 1


def test_every_script_in_evals_exists():
    import json
    evals = json.loads((CHECKS.parent / "evals.json").read_text())
    for case in evals["evals"]:
        for e in case["expectations"]:
            if e.get("script"):
                assert (CHECKS.parent.parent / e["script"]).exists(), e["script"]


def test_checks_ignore_folders_above_the_project(tmp_path):
    """Run outputs can live under a folder named 'tests'; only paths inside the project may count."""
    import shutil
    nested = tmp_path / "tests" / "run-1" / "outputs"
    shutil.copytree(FIX / "compliant", nested)
    for check in API_RULES:
        r = run(check, nested)
        assert r.returncode == 0, f"{check}: {r.stdout}"
