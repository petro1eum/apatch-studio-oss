from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tomllib
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
CANDIDATE = ROOT / "release" / "candidate.json"
PUBLICATION = ROOT / "release" / "publication.json"
_REQUIREMENTS = {
    "0.1.2": "SPEC-STUDIO-COWORK-RESULT-DELIVERY-1#R6",
    "0.1.3": "SPEC-STUDIO-INTERACTIVE-CHANGE-1#R2",
    "0.1.4": "SPEC-STUDIO-READ-INDEX-1#R1",
    "0.1.5": "SPEC-STUDIO-CONTRACT-INTAKE-1#R5",
    "0.1.6": "SPEC-STUDIO-OSS-PUBLICATION-1#R10",
    "0.1.7": "SPEC-STUDIO-OSS-PUBLICATION-1#R10",
    "0.1.8": "SPEC-STUDIO-OSS-PUBLICATION-1#R10",
    "0.1.9": "SPEC-STUDIO-OSS-PUBLICATION-1#R10",
    "0.1.10": "SPEC-STUDIO-OSS-PUBLICATION-1#R10",
}
_PACKAGE_INPUTS = (
    "apatch_studio", "frontend", "MANIFEST.in", "pyproject.toml", "README.md", "LICENSE",
    "requirements/source.txt",
)
_STABILIZATION_FILES = ('apatch_studio/__init__.py', 'apatch_studio/app.py', 'apatch_studio/document_publication_workflow.py', 'apatch_studio/envelope_tool_amendment_workflow.py', 'apatch_studio/intake_recovery_workflow.py', 'apatch_studio/ownership_handoff_workflow.py', 'apatch_studio/projection.py', 'apatch_studio/run_store.py', 'apatch_studio/sdd_workflow.py', 'pyproject.toml')
_UI_FILES = ("frontend/src/ChangeDetailView.tsx", "frontend/src/outside-in.css")
_INTAKE_FILES = (
    "apatch_studio/app.py",
    "apatch_studio/authoring_workflow.py",
    "apatch_studio/contract_intake_workflow.py",
)
_READ_MODEL_FILES = (
    "apatch_studio/adapter.py",
    "apatch_studio/app.py",
    "apatch_studio/read_index.py",
    "frontend/src/OutsideInAdmin.tsx",
    "frontend/src/OutsideInApp.tsx",
    "frontend/src/OutsideInViews.tsx",
    "frontend/src/readModelVisibility.ts",
    "frontend/src/types.ts",
)


def _version(value: str) -> tuple[int, int, int]:
    assert re.fullmatch(r"0\.[0-9]+\.[0-9]+", value)
    return tuple(int(part) for part in value.split("."))


def _git(root: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, check=False,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")[:300]
    return result.stdout


def _assert_candidate_binding(root: Path) -> None:
    candidate = json.loads((root / "release/candidate.json").read_text(encoding="utf-8"))
    publication = json.loads((root / "release/publication.json").read_text(encoding="utf-8"))
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert set(candidate) == {
        "schema", "version", "previous_published_version", "source_commit",
        "source_file", "source_file_sha256", "requirement",
    }
    assert candidate["schema"] == "apatch.studio.oss-candidate.v1"
    assert candidate["version"] == project["version"]
    assert _version(candidate["version"]) > _version(candidate["previous_published_version"])
    assert publication["version"] in {
        candidate["previous_published_version"], candidate["version"],
    }
    assert candidate["version"] in _REQUIREMENTS
    assert candidate["requirement"] == _REQUIREMENTS[candidate["version"]]
    commit = candidate["source_commit"]
    assert re.fullmatch(r"[0-9a-f]{40}", commit)
    assert _git(root, "rev-parse", commit).decode().strip() == commit
    _git(root, "merge-base", "--is-ancestor", commit, "HEAD")
    source_file = candidate["source_file"]
    expected_file = (
        "apatch_studio/execution_intents.py" if candidate["version"] in {"0.1.8", "0.1.9"}
        else "apatch_studio/governed_work_gateway.py" if candidate["version"] == "0.1.7"
        else "apatch_studio/app.py" if candidate["version"] == "0.1.6"
        else "apatch_studio/contract_intake_workflow.py" if candidate["version"] == "0.1.5"
        else "apatch_studio/read_index.py" if candidate["version"] == "0.1.4"
        else _UI_FILES[0] if candidate["version"] == "0.1.3"
        else "apatch_studio/result_delivery.py"
    )
    assert source_file == expected_file
    source = _git(root, "show", f"{commit}:{source_file}")
    assert hashlib.sha256(source).hexdigest() == candidate["source_file_sha256"]
    assert (root / source_file).read_bytes() == source
    if candidate["version"] == "0.1.3":
        assert candidate["previous_published_version"] == "0.1.2"
        binding = json.loads((root / "release/ui-source-binding.json").read_text(encoding="utf-8"))
        assert set(binding) == {"schema", "version", "requirement", "source_commit", "files"}
        assert binding["schema"] == "apatch.studio.ui-source-binding.v1"
        for field in ("version", "requirement", "source_commit"):
            assert binding[field] == candidate[field]
        assert [entry["path"] for entry in binding["files"]] == list(_UI_FILES)
        for entry in binding["files"]:
            assert set(entry) == {"path", "sha256"}
            assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
            recorded = _git(root, "show", f"{commit}:{entry['path']}")
            assert hashlib.sha256(recorded).hexdigest() == entry["sha256"]
            assert (root / entry["path"]).read_bytes() == recorded
        assert binding["files"][0]["sha256"] == candidate["source_file_sha256"]
    if candidate["version"] == "0.1.4":
        _assert_incremental_binding(root, candidate)
    if candidate["version"] == "0.1.5":
        _assert_intake_binding(root, candidate)
    if candidate["version"] == "0.1.6":
        _assert_stabilization_binding(root, candidate)
    if candidate["version"] == "0.1.7":
        assert candidate["previous_published_version"] == "0.1.6"
        assert "apatch[mcp]>=0.8.54" in project["dependencies"]
        _git(root, "diff", "--exit-code", commit, "--", *_PACKAGE_INPUTS)
        assert not _git(root, "ls-files", "--others", "--exclude-standard", "--", *_PACKAGE_INPUTS)
    if candidate["version"] in {"0.1.8", "0.1.9"}:
        previous = {"0.1.8": "0.1.7", "0.1.9": "0.1.8"}
        assert candidate["previous_published_version"] == previous[candidate["version"]]
        if candidate["version"] == "0.1.9":
            assert "pydantic>=2.11,<3" in project["dependencies"]
        assert "apatch[mcp]>=0.8.56" in project["dependencies"]
        _git(root, "diff", "--exit-code", commit, "--", *_PACKAGE_INPUTS)
        assert not _git(root, "ls-files", "--others", "--exclude-standard", "--", *_PACKAGE_INPUTS)


    if candidate["version"] == "0.1.10":
        assert candidate["previous_published_version"] == "0.1.9"
        assert "apatch[mcp]>=0.8.58" in project["dependencies"]
        assert "pydantic>=2.11,<3" in project["dependencies"]
        _git(root, "diff", "--exit-code", commit, "--", *_PACKAGE_INPUTS)
        assert not _git(root, "ls-files", "--others", "--exclude-standard", "--", *_PACKAGE_INPUTS)


def test_019_release_records_remain_byte_exact():
    base = "f5b4672e052ae68f6b70aac6326cc10a4dae39ba"
    for name in ("candidate.json", "publication.json"):
        assert (ROOT / "release/history/0.1.9" / name).read_bytes() == _git(ROOT, "show", f"{base}:release/{name}")


def test_018_release_records_remain_byte_exact():
    base = "8983801c67f8ff8ff3f99b51f720e8e529657cbd"
    for name in ("candidate.json", "publication.json"):
        assert (ROOT / "release/history/0.1.8" / name).read_bytes() == _git(ROOT, "show", f"{base}:release/{name}")


def test_017_release_records_remain_byte_exact():
    base = "1c7d10a6cea7277dff8afc1c730f90ac72c19939"
    for name in ("candidate.json", "publication.json"):
        assert (ROOT / "release/history/0.1.7" / name).read_bytes() == _git(ROOT, "show", f"{base}:release/{name}")


def test_governed_candidate_version_is_exact_and_advances() -> None:
    _assert_candidate_binding(ROOT)


def test_016_release_records_remain_byte_exact():
    base = "9ab564e5bcf49c66f568461d49399fff4ac68f08"
    for name in ("candidate.json", "publication.json", "stabilization-source-binding.json"):
        assert (ROOT / "release/history/0.1.6" / name).read_bytes() == _git(ROOT, "show", f"{base}:release/{name}")


def _write_json(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value) + "\n", encoding="utf-8")


@pytest.fixture
def ui_candidate(tmp_path: Path) -> Path:
    """Unsigned disposable Git fixture; no release, owner or attestation evidence."""
    root = tmp_path / "fixture"
    root.mkdir()
    _git(root, "init", "-q")
    for source_file in (*_UI_FILES, "apatch_studio/result_delivery.py"):
        path = root / source_file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Exact synthetic fixture bytes: " + source_file + "\n")
    (root / "pyproject.toml").write_text('[project]\nversion = "0.1.3"\n')
    _git(root, "add", "--all")
    _git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test", "-c", "commit.gpgsign=false", "commit", "--no-verify", "-qm", "Synthetic candidate binding fixture")
    commit = _git(root, "rev-parse", "HEAD").decode().strip()
    files = [{"path": p, "sha256": hashlib.sha256((root / p).read_bytes()).hexdigest()} for p in _UI_FILES]
    _write_json(root / "release/publication.json", {"version": "0.1.2"})
    _write_json(root / "release/candidate.json", {
        "schema": "apatch.studio.oss-candidate.v1", "version": "0.1.3",
        "previous_published_version": "0.1.2", "source_commit": commit,
        "source_file": _UI_FILES[0], "source_file_sha256": files[0]["sha256"],
        "requirement": _REQUIREMENTS["0.1.3"],
    })
    _write_json(root / "release/ui-source-binding.json", {
        "schema": "apatch.studio.ui-source-binding.v1", "version": "0.1.3",
        "requirement": _REQUIREMENTS["0.1.3"], "source_commit": commit, "files": files,
    })
    return root


def test_exact_readability_candidate_binds_both_ui_files(ui_candidate: Path) -> None:
    _assert_candidate_binding(ui_candidate)


@pytest.mark.parametrize("fault", ["none", "runtime_drift", "frontend_drift", "new_module", "wrong_previous"])
def test_017_candidate_binds_all_package_inputs(ui_candidate, fault):
    root = ui_candidate
    primary = "apatch_studio/governed_work_gateway.py"
    (root / primary).write_text("fixture = 1\n")
    (root / "pyproject.toml").write_text('[project]\nversion="0.1.7"\ndependencies=["apatch[mcp]>=0.8.54"]\n')
    _git(root, "add", "--all")
    _git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test", "-c",
         "commit.gpgsign=false", "commit", "--no-verify", "-qm", "Synthetic maintenance package")
    _write_json(root / "release/publication.json", {"version": "0.1.6"})
    _write_json(root / "release/candidate.json", {
        "schema": "apatch.studio.oss-candidate.v1", "version": "0.1.7",
        "previous_published_version": "0.1.5" if fault == "wrong_previous" else "0.1.6",
        "source_commit": _git(root, "rev-parse", "HEAD").decode().strip(), "source_file": primary,
        "source_file_sha256": hashlib.sha256((root / primary).read_bytes()).hexdigest(),
        "requirement": _REQUIREMENTS["0.1.7"],
    })
    if fault == "none":
        _assert_candidate_binding(root)
        return
    if fault in {"runtime_drift", "frontend_drift", "new_module"}:
        changed = {"runtime_drift": primary, "frontend_drift": _UI_FILES[0],
                   "new_module": "apatch_studio/unreviewed.py"}[fault]
        (root / changed).write_text("unreviewed\n")
    with pytest.raises(AssertionError):
        _assert_candidate_binding(root)


def test_historical_published_candidate_retains_its_exact_binding(ui_candidate: Path) -> None:
    (ui_candidate / "pyproject.toml").write_text('[project]\nversion = "0.1.2"\n')
    path = ui_candidate / "release/candidate.json"
    candidate = json.loads(path.read_text())
    candidate.update({
        "version": "0.1.2", "previous_published_version": "0.1.1",
        "source_file": "apatch_studio/result_delivery.py",
        "source_file_sha256": hashlib.sha256((ui_candidate / "apatch_studio/result_delivery.py").read_bytes()).hexdigest(),
        "requirement": _REQUIREMENTS["0.1.2"],
    })
    _write_json(path, candidate)
    (ui_candidate / "release/ui-source-binding.json").unlink()
    _assert_candidate_binding(ui_candidate)


@pytest.mark.parametrize("failure", [
    "stale_requirement", "wrong_primary_file", "wrong_primary_hash",
    "primary_drift", "css_drift", "malformed_commit", "nonexistent_commit",
    "version_mismatch", "wrong_previous_version", "unrelated_publication",
    "extra_candidate_field", "binding_requirement", "binding_commit",
    "binding_version", "extra_binding_field", "missing_css", "reversed_files",
    "forged_css_hash", "extra_file_field", "missing_binding",
])
def test_candidate_rejects_inexact_ui_binding(ui_candidate: Path, failure: str) -> None:
    path = ui_candidate / "release/candidate.json"
    candidate = json.loads(path.read_text())
    binding_path = ui_candidate / "release/ui-source-binding.json"
    binding = json.loads(binding_path.read_text())
    fields = {
        "wrong_primary_file": ("source_file", _UI_FILES[1]),
        "wrong_primary_hash": ("source_file_sha256", "0" * 64),
        "malformed_commit": ("source_commit", "HEAD"),
        "nonexistent_commit": ("source_commit", "0" * 40),
        "version_mismatch": ("version", "0.1.4"),
        "wrong_previous_version": ("previous_published_version", "0.1.1"),
        "extra_candidate_field": ("caller_identity", "not-accepted"),
    }
    if failure in fields:
        key, value = fields[failure]
        candidate[key] = value
    elif failure == "stale_requirement":
        candidate.update({
            "requirement": _REQUIREMENTS["0.1.2"],
            "source_file": "apatch_studio/result_delivery.py",
            "source_file_sha256": hashlib.sha256((ui_candidate / "apatch_studio/result_delivery.py").read_bytes()).hexdigest(),
        })
    elif failure in {"primary_drift", "css_drift"}:
        (ui_candidate / _UI_FILES[failure == "css_drift"]).write_text("Changed after the exact source commit\n")
    elif failure == "unrelated_publication":
        _write_json(ui_candidate / "release/publication.json", {"version": "0.1.1"})
    elif failure in {"binding_requirement", "binding_commit", "binding_version"}:
        key = {"binding_requirement": "requirement", "binding_commit": "source_commit", "binding_version": "version"}[failure]
        binding[key] = "0" * 40 if key == "source_commit" else "inexact"
    elif failure == "extra_binding_field":
        binding["owner_identity"] = "not-accepted"
    elif failure == "missing_css":
        binding["files"].pop()
    elif failure == "reversed_files":
        binding["files"].reverse()
    elif failure == "forged_css_hash":
        binding["files"][1]["sha256"] = "0" * 64
    elif failure == "extra_file_field":
        binding["files"][0]["unexpected"] = True
    elif failure == "missing_binding":
        binding_path.unlink()
    _write_json(path, candidate)
    if failure != "missing_binding":
        _write_json(binding_path, binding)
    with pytest.raises((AssertionError, FileNotFoundError)):
        _assert_candidate_binding(ui_candidate)


def _assert_incremental_binding(root: Path, candidate: dict[str, object]) -> None:
    assert candidate["previous_published_version"] == "0.1.3"
    binding = json.loads(
        (root / "release/read-model-source-binding.json").read_text(encoding="utf-8")
    )
    assert set(binding) == {"schema", "version", "requirement", "source_commit", "files"}
    assert binding["schema"] == "apatch.studio.read-model-source-binding.v1"
    for field in ("version", "requirement", "source_commit"):
        assert binding[field] == candidate[field]
    assert [entry["path"] for entry in binding["files"]] == list(_READ_MODEL_FILES)
    for entry in binding["files"]:
        assert set(entry) == {"path", "sha256"}
        assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
        recorded = _git(root, "show", f"{candidate['source_commit']}:{entry['path']}")
        assert hashlib.sha256(recorded).hexdigest() == entry["sha256"]
        assert (root / entry["path"]).read_bytes() == recorded
    primary = next(entry for entry in binding["files"] if entry["path"] == candidate["source_file"])
    assert primary["sha256"] == candidate["source_file_sha256"]


@pytest.fixture
def incremental_candidate(ui_candidate: Path) -> Path:
    """Synthetic version fixture, not owner consent or release qualification."""
    root = ui_candidate
    for source_file in _READ_MODEL_FILES:
        path = root / source_file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Exact synthetic read model bytes: " + source_file + "\n")
    _git(root, "add", "--all")
    _git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
         "-c", "commit.gpgsign=false", "commit", "--no-verify", "-qm",
         "Synthetic incremental source binding fixture")
    commit = _git(root, "rev-parse", "HEAD").decode().strip()
    files = [
        {"path": path, "sha256": hashlib.sha256((root / path).read_bytes()).hexdigest()}
        for path in _READ_MODEL_FILES
    ]
    primary = next(entry for entry in files if entry["path"] == "apatch_studio/read_index.py")
    _write_json(root / "release/candidate.json", {
        "schema": "apatch.studio.oss-candidate.v1", "version": "0.1.4",
        "previous_published_version": "0.1.3", "source_commit": commit,
        "source_file": primary["path"], "source_file_sha256": primary["sha256"],
        "requirement": _REQUIREMENTS["0.1.4"],
    })
    _write_json(root / "release/read-model-source-binding.json", {
        "schema": "apatch.studio.read-model-source-binding.v1", "version": "0.1.4",
        "requirement": _REQUIREMENTS["0.1.4"], "source_commit": commit, "files": files,
    })
    _write_json(root / "release/publication.json", {"version": "0.1.3"})
    (root / "pyproject.toml").write_text('[project]\nversion = "0.1.4"\n')
    return root


def test_exact_incremental_candidate_binds_every_runtime_and_ui_file(
    incremental_candidate: Path,
) -> None:
    _assert_candidate_binding(incremental_candidate)


@pytest.mark.parametrize("source_file", _READ_MODEL_FILES)
def test_incremental_candidate_rejects_each_source_file_drift(
    incremental_candidate: Path, source_file: str,
) -> None:
    (incremental_candidate / source_file).write_text("Changed after source binding\n")
    with pytest.raises(AssertionError):
        _assert_candidate_binding(incremental_candidate)


@pytest.mark.parametrize("failure", [
    "schema", "version", "requirement", "commit", "extra_binding_field",
    "missing_file", "extra_file", "duplicate_file", "reversed_files",
    "bad_hash", "forged_hash", "extra_file_field", "missing_binding",
    "wrong_previous_version", "wrong_primary_file", "wrong_primary_hash",
    "candidate_extra_field", "publication_mismatch",
])
def test_incremental_candidate_rejects_inexact_binding(
    incremental_candidate: Path, failure: str,
) -> None:
    root = incremental_candidate
    candidate_path = root / "release/candidate.json"
    candidate = json.loads(candidate_path.read_text())
    binding_path = root / "release/read-model-source-binding.json"
    binding = json.loads(binding_path.read_text())
    if failure in {"schema", "version", "requirement", "commit"}:
        key = "source_commit" if failure == "commit" else failure
        binding[key] = "0" * 40 if failure == "commit" else "inexact"
    elif failure == "extra_binding_field":
        binding["extra"] = True
    elif failure == "missing_file":
        binding["files"].pop()
    elif failure == "extra_file":
        binding["files"].append({"path": "unexpected.py", "sha256": "0" * 64})
    elif failure == "duplicate_file":
        binding["files"][1] = dict(binding["files"][0])
    elif failure == "reversed_files":
        binding["files"].reverse()
    elif failure in {"bad_hash", "forged_hash"}:
        binding["files"][0]["sha256"] = "not-a-hash" if failure == "bad_hash" else "0" * 64
    elif failure == "extra_file_field":
        binding["files"][0]["extra"] = True
    elif failure == "missing_binding":
        binding_path.unlink()
    elif failure == "wrong_previous_version":
        candidate["previous_published_version"] = "0.1.1"
    elif failure == "wrong_primary_file":
        candidate["source_file"] = _UI_FILES[0]
    elif failure == "wrong_primary_hash":
        candidate["source_file_sha256"] = "0" * 64
    elif failure == "candidate_extra_field":
        candidate["extra"] = True
    elif failure == "publication_mismatch":
        _write_json(root / "release/publication.json", {"version": "0.1.1"})
    _write_json(candidate_path, candidate)
    if failure != "missing_binding":
        _write_json(binding_path, binding)
    with pytest.raises((AssertionError, FileNotFoundError)):
        _assert_candidate_binding(root)



def _assert_intake_binding(root: Path, candidate: dict[str, object]) -> None:
    """Preparation-only release binding; no owner consent or HOST admission."""
    assert candidate["previous_published_version"] == "0.1.4"
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    assert "apatch[mcp]>=0.8.50" in project.get("dependencies", [])
    binding = json.loads(
        (root / "release/intake-source-binding.json").read_text(encoding="utf-8")
    )
    assert set(binding) == {"schema", "version", "requirement", "source_commit", "files"}
    assert binding["schema"] == "apatch.studio.intake-source-binding.v1"
    for field in ("version", "requirement", "source_commit"):
        assert binding[field] == candidate[field]
    assert [entry["path"] for entry in binding["files"]] == list(_INTAKE_FILES)
    for entry in binding["files"]:
        assert set(entry) == {"path", "sha256"}
        assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
        recorded = _git(root, "show", f"{candidate['source_commit']}:{entry['path']}")
        assert hashlib.sha256(recorded).hexdigest() == entry["sha256"]
        assert (root / entry["path"]).read_bytes() == recorded
    primary = next(
        entry for entry in binding["files"] if entry["path"] == candidate["source_file"]
    )
    assert primary["sha256"] == candidate["source_file_sha256"]


@pytest.fixture
def intake_candidate(ui_candidate: Path) -> Path:
    """Disposable Git bytes, never actual runtime or release acceptance."""
    root = ui_candidate
    for source_file in _INTAKE_FILES:
        path = root / source_file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Exact synthetic intake bytes: " + source_file + "\n")
    _git(root, "add", "--all")
    _git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
         "-c", "commit.gpgsign=false", "commit", "--no-verify", "-qm",
         "Synthetic intake source binding fixture")
    commit = _git(root, "rev-parse", "HEAD").decode().strip()
    files = [
        {"path": path, "sha256": hashlib.sha256((root / path).read_bytes()).hexdigest()}
        for path in _INTAKE_FILES
    ]
    primary = files[-1]
    _write_json(root / "release/candidate.json", {
        "schema": "apatch.studio.oss-candidate.v1", "version": "0.1.5",
        "previous_published_version": "0.1.4", "source_commit": commit,
        "source_file": primary["path"], "source_file_sha256": primary["sha256"],
        "requirement": _REQUIREMENTS["0.1.5"],
    })
    _write_json(root / "release/intake-source-binding.json", {
        "schema": "apatch.studio.intake-source-binding.v1", "version": "0.1.5",
        "requirement": _REQUIREMENTS["0.1.5"], "source_commit": commit, "files": files,
    })
    _write_json(root / "release/publication.json", {"version": "0.1.4"})
    (root / "pyproject.toml").write_text(
        '[project]\nversion = "0.1.5"\ndependencies = ["apatch[mcp]>=0.8.50"]\n'
    )
    return root


def test_exact_intake_candidate_binds_the_three_runtime_files(intake_candidate: Path) -> None:
    _assert_candidate_binding(intake_candidate)


def test_intake_binding_remains_exact_after_the_same_version_is_published(
    intake_candidate: Path,
) -> None:
    _write_json(intake_candidate / "release/publication.json", {"version": "0.1.5"})
    _assert_candidate_binding(intake_candidate)


@pytest.mark.parametrize("source_file", _INTAKE_FILES)
def test_intake_candidate_rejects_each_source_file_drift(
    intake_candidate: Path, source_file: str,
) -> None:
    (intake_candidate / source_file).write_text("Changed after exact source binding\n")
    with pytest.raises(AssertionError):
        _assert_candidate_binding(intake_candidate)


@pytest.mark.parametrize("failure", [
    "schema", "version", "requirement", "commit", "extra_binding_field",
    "missing_file", "extra_file", "duplicate_file", "reversed_files",
    "bad_hash", "forged_hash", "extra_file_field", "missing_binding",
    "wrong_previous_version", "wrong_primary_file", "wrong_primary_hash",
    "candidate_extra_field", "publication_mismatch", "unapproved_version",
    "sdk_missing", "sdk_old", "sdk_direct_url",
])
def test_intake_candidate_rejects_inexact_binding(
    intake_candidate: Path, failure: str,
) -> None:
    root = intake_candidate
    candidate_path = root / "release/candidate.json"
    candidate = json.loads(candidate_path.read_text())
    binding_path = root / "release/intake-source-binding.json"
    binding = json.loads(binding_path.read_text())
    if failure in {"schema", "version", "requirement", "commit"}:
        key = "source_commit" if failure == "commit" else failure
        binding[key] = "0" * 40 if failure == "commit" else "inexact"
    elif failure == "extra_binding_field":
        binding["extra"] = True
    elif failure == "missing_file":
        binding["files"].pop()
    elif failure == "extra_file":
        binding["files"].append({"path": "unexpected.py", "sha256": "0" * 64})
    elif failure == "duplicate_file":
        binding["files"][1] = dict(binding["files"][0])
    elif failure == "reversed_files":
        binding["files"].reverse()
    elif failure in {"bad_hash", "forged_hash"}:
        binding["files"][0]["sha256"] = "not-a-hash" if failure == "bad_hash" else "0" * 64
    elif failure == "extra_file_field":
        binding["files"][0]["extra"] = True
    elif failure == "missing_binding":
        binding_path.unlink()
    elif failure == "wrong_previous_version":
        candidate["previous_published_version"] = "0.1.3"
    elif failure == "wrong_primary_file":
        candidate["source_file"] = _INTAKE_FILES[0]
    elif failure == "wrong_primary_hash":
        candidate["source_file_sha256"] = "0" * 64
    elif failure == "candidate_extra_field":
        candidate["extra"] = True
    elif failure == "publication_mismatch":
        _write_json(root / "release/publication.json", {"version": "0.1.3"})
    elif failure == "unapproved_version":
        candidate["version"] = "0.1.6"
        binding["version"] = "0.1.6"
        (root / "pyproject.toml").write_text(
            '[project]\nversion = "0.1.6"\ndependencies = ["apatch[mcp]>=0.8.50"]\n'
        )
    elif failure in {"sdk_missing", "sdk_old", "sdk_direct_url"}:
        requirements = {
            "sdk_missing": [],
            "sdk_old": ["apatch[mcp]>=0.8.45"],
            "sdk_direct_url": ["apatch[mcp] @ https://example.test/private.whl"],
        }
        (root / "pyproject.toml").write_text(
            '[project]\nversion = "0.1.5"\ndependencies = '
            + json.dumps(requirements[failure]) + "\n"
        )
    _write_json(candidate_path, candidate)
    if failure != "missing_binding":
        _write_json(binding_path, binding)
    with pytest.raises((AssertionError, FileNotFoundError)):
        _assert_candidate_binding(root)


def _assert_stabilization_binding(root: Path, candidate: dict[str, object]) -> None:
    """Preparation-only release binding; no owner consent or HOST admission."""
    assert candidate["previous_published_version"] == "0.1.5"
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    assert "apatch[mcp]>=0.8.51" in project.get("dependencies", [])
    binding = json.loads(
        (root / "release/stabilization-source-binding.json").read_text(encoding="utf-8")
    )
    assert set(binding) == {"schema", "version", "requirement", "source_commit", "files"}
    assert binding["schema"] == "apatch.studio.stabilization-source-binding.v1"
    for field in ("version", "requirement", "source_commit"):
        assert binding[field] == candidate[field]
    assert [entry["path"] for entry in binding["files"]] == list(_STABILIZATION_FILES)
    for entry in binding["files"]:
        assert set(entry) == {"path", "sha256"}
        assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
        recorded = _git(root, "show", f"{candidate['source_commit']}:{entry['path']}")
        assert hashlib.sha256(recorded).hexdigest() == entry["sha256"]
        assert (root / entry["path"]).read_bytes() == recorded
    primary = next(
        entry for entry in binding["files"] if entry["path"] == candidate["source_file"]
    )
    assert primary["sha256"] == candidate["source_file_sha256"]


@pytest.fixture
def stabilization_candidate(ui_candidate: Path) -> Path:
    root = ui_candidate
    for rel in _STABILIZATION_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Synthetic stabilization bytes: " + rel + "\n")
    (root / "pyproject.toml").write_text('[project]\nversion = "0.1.6"\ndependencies = ["apatch[mcp]>=0.8.51"]\n')
    _git(root, "add", "--all")
    _git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test", "-c", "commit.gpgsign=false", "commit", "--no-verify", "-qm", "Synthetic stabilization binding")
    commit = _git(root, "rev-parse", "HEAD").decode().strip()
    files = [{"path": rel, "sha256": hashlib.sha256((root / rel).read_bytes()).hexdigest()} for rel in _STABILIZATION_FILES]
    primary = next(row for row in files if row["path"] == "apatch_studio/app.py")
    candidate = {"schema": "apatch.studio.oss-candidate.v1", "version": "0.1.6", "previous_published_version": "0.1.5", "source_commit": commit, "source_file": primary["path"], "source_file_sha256": primary["sha256"], "requirement": _REQUIREMENTS["0.1.6"]}
    _write_json(root / "release/candidate.json", candidate)
    _write_json(root / "release/publication.json", {"version": "0.1.5"})
    _write_json(root / "release/stabilization-source-binding.json", {"schema": "apatch.studio.stabilization-source-binding.v1", "version": "0.1.6", "requirement": candidate["requirement"], "source_commit": commit, "files": files})
    return root

def test_stabilization_candidate_binds_exact_nine_paths(stabilization_candidate: Path) -> None:
    _assert_candidate_binding(stabilization_candidate)

@pytest.mark.parametrize("relative", _STABILIZATION_FILES)
def test_stabilization_candidate_rejects_each_drift(stabilization_candidate: Path, relative: str) -> None:
    (stabilization_candidate / relative).write_text("Drift after binding\n")
    with pytest.raises((AssertionError, tomllib.TOMLDecodeError)):
        _assert_candidate_binding(stabilization_candidate)

@pytest.mark.parametrize("failure", ["schema", "version", "requirement", "commit", "missing_file", "extra_file", "duplicate", "reverse", "hash", "extra_field", "previous", "sdk"])
def test_stabilization_candidate_rejects_inexact_binding(stabilization_candidate: Path, failure: str) -> None:
    root = stabilization_candidate
    path = root / "release/stabilization-source-binding.json"
    binding = json.loads(path.read_text())
    if failure in {"schema", "version", "requirement", "commit"}:
        binding["source_commit" if failure == "commit" else failure] = "inexact"
    elif failure == "missing_file": binding["files"].pop()
    elif failure == "extra_file": binding["files"].append({"path": "unexpected.py", "sha256": "0" * 64})
    elif failure == "duplicate": binding["files"][1] = dict(binding["files"][0])
    elif failure == "reverse": binding["files"].reverse()
    elif failure == "hash": binding["files"][0]["sha256"] = "0" * 64
    elif failure == "extra_field": binding["files"][0]["unexpected"] = True
    elif failure == "previous":
        candidate = json.loads((root / "release/candidate.json").read_text())
        candidate["previous_published_version"] = "0.1.4"
        _write_json(root / "release/candidate.json", candidate)
    elif failure == "sdk":
        (root / "pyproject.toml").write_text('[project]\nversion = "0.1.6"\ndependencies = ["apatch[mcp]>=0.8.50"]\n')
    _write_json(path, binding)
    with pytest.raises(AssertionError):
        _assert_candidate_binding(root)
