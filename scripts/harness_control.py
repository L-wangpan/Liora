"""Strict control-plane validation for Harness Feature Manifests."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import fcntl
import json
import os
import re
import secrets
import stat
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
from typing import Any
from xml.etree import ElementTree

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.harness_scheduler import (
    FEATURE_ID_PATTERN,
    PROFILES,
    ROLE_DISPLAY_NAMES,
    ROLE_IDS,
    HarnessError,
    find_manifest_path,
    is_harness_governance_path,
    load_manifest,
    manifest_paths,
    scope_is_allowed,
    validate_manifest,
    validate_plan_document,
    validate_scope_value,
)
from scripts.screenshot_validator import (
    ScreenshotValidationError,
    validate_manifest_declaration,
)


FEATURE_STATUSES = {
    "INTENT",
    "REQUEST_READY",
    "SPEC_READY",
    "TEST_READY",
    "RED_CONFIRMED",
    "CHANGE_READY",
    "IMPLEMENTED",
    "VERIFIED",
    "APPROVED",
    "CHANGES_REQUIRED",
    "BLOCKED",
    "DONE",
}
CONTROL_KEYS = {
    "contractVersion",
    "writeScopes",
    "reviewRequired",
    "implementers",
    "evidence",
}
COLLABORATION_MODES = {"SOLO", "TEAM"}
COLLABORATION_POLICY_KEYS = {"schemaVersion", "collaborationMode"}
PROVENANCE_KEYS = {"baseCommit", "implementationCommit"}
VERIFICATION_KEYS = {
    "uiChange",
    "screenshotPlan",
    "screenshotRunId",
    "requiredHarnessTasks",
    "requiredTestClasses",
}
EVIDENCE_KEYS = {"red", "verify", "review"}
COMMIT_PATTERN = re.compile(r"^[0-9a-fA-F]{40}$")
RUN_METADATA_KEYS_V1 = {
    "schemaVersion",
    "kind",
    "featureId",
    "revision",
    "gate",
    "runId",
    "status",
    "sourceCommit",
    "reportPath",
    "commands",
    "requiredTestClasses",
}
RUN_METADATA_KEYS_V2 = RUN_METADATA_KEYS_V1 | {"executionTree"}
EXECUTION_TREE_KEYS = {"sourceCommit", "sourceTree", "checkedScopes"}
VERIFY_COMMAND_KEYS = {
    "argv",
    "startedAt",
    "finishedAt",
    "exitCode",
    "stdout",
    "stderr",
}
REVIEW_METADATA_KEYS_V1 = {
    "schemaVersion",
    "kind",
    "featureId",
    "revision",
    "reviewId",
    "verdict",
    "reviewerId",
    "reviewedCommit",
    "implementationParticipants",
    "reportPath",
}
REVIEW_METADATA_KEYS_V2 = REVIEW_METADATA_KEYS_V1 | {
    "collaborationMode",
    "reviewContextId",
    "implementationContexts",
}
TRANSITIONS = {
    "FULL": {
        "INTENT": {"REQUEST_READY", "BLOCKED"},
        "REQUEST_READY": {"SPEC_READY", "BLOCKED"},
        "SPEC_READY": {"TEST_READY", "BLOCKED"},
        "TEST_READY": {"RED_CONFIRMED", "BLOCKED"},
        "RED_CONFIRMED": {"IMPLEMENTED", "BLOCKED"},
        "IMPLEMENTED": {"IMPLEMENTED", "VERIFIED", "BLOCKED"},
        "VERIFIED": {"APPROVED", "CHANGES_REQUIRED", "BLOCKED"},
        "APPROVED": {"DONE", "BLOCKED"},
        "CHANGES_REQUIRED": {
            "IMPLEMENTED",
            "SPEC_READY",
            "TEST_READY",
            "BLOCKED",
        },
    },
    "LIGHTWEIGHT": {
        "INTENT": {"CHANGE_READY", "BLOCKED"},
        "CHANGE_READY": {"IMPLEMENTED", "BLOCKED"},
        "IMPLEMENTED": {"IMPLEMENTED", "VERIFIED", "BLOCKED"},
        "VERIFIED": {"APPROVED", "CHANGES_REQUIRED", "BLOCKED"},
        "APPROVED": {"DONE", "BLOCKED"},
        "CHANGES_REQUIRED": {"IMPLEMENTED", "CHANGE_READY", "BLOCKED"},
    },
}
STATE_ROLES = {
    "INTENT": {
        "plan-integrator",
        "product-planner",
        "change-planner",
        "change-executor",
    },
    "REQUEST_READY": {"architecture", "plan-integrator"},
    "SPEC_READY": {"test-designer", "plan-integrator"},
    "CHANGE_READY": {"implementation", "harness-maintainer", "change-executor"},
    "TEST_READY": {"implementation", "harness-maintainer"},
    "RED_CONFIRMED": {"implementation", "harness-maintainer"},
    "IMPLEMENTED": {"harness-runner"},
    "VERIFIED": {"review"},
    "APPROVED": {"workflow-coordinator"},
    "DONE": {"workflow-coordinator"},
    "CHANGES_REQUIRED": {
        "implementation",
        "harness-maintainer",
        "change-executor",
        "plan-integrator",
    },
}
PHASES = {"protocol", "verify", "review", "complete", "transition"}
VERIFY_TASKS = {
    "protocol",
    "unit",
    "android",
    "build",
    "all",
    "scheduler-test",
    "screenshot-validator-test",
    "control-test",
    "screenshot-test",
}
OUTPUT_SUMMARY_LIMIT = 4000


class ControlError(ValueError):
    pass


class EnforcementMode(str, Enum):
    STRICT = "STRICT"
    LEGACY_COMPATIBLE = "LEGACY_COMPATIBLE"
    LEGACY_FROZEN = "LEGACY_FROZEN"


@dataclass(frozen=True)
class VerifyResult:
    status: str
    report: Path | None
    metadata: Path | None
    commands: list[dict[str, Any]]


@dataclass(frozen=True)
class GitDiffEntry:
    status: str
    old_path: str | None
    new_path: str | None


@dataclass(frozen=True)
class GitObjectEntry:
    mode: str
    kind: str
    object_id: str
    path: str


@dataclass(frozen=True)
class BundleAnchor:
    descriptors: tuple[int, ...]
    child_names: tuple[str, ...]
    child_identities: tuple[tuple[int, int], ...]

    @property
    def parent_descriptor(self) -> int:
        return self.descriptors[-2]

    @property
    def bundle_descriptor(self) -> int:
        return self.descriptors[-1]

    @property
    def bundle_name(self) -> str:
        return self.child_names[-1]


def enforcement_mode(manifest: dict[str, Any]) -> EnforcementMode:
    schema_version = manifest.get("schemaVersion")
    if type(schema_version) is not int or schema_version not in {1, 2, 3}:
        raise ControlError("schemaVersion must be integer 1, 2, or 3")
    if schema_version in {1, 2}:
        if manifest.get("control") is None and manifest.get("status") == "DONE":
            return EnforcementMode.LEGACY_FROZEN
        return EnforcementMode.LEGACY_COMPATIBLE

    control = manifest.get("control")
    if (
        isinstance(control, dict)
        and type(control.get("contractVersion")) is int
        and control["contractVersion"] in {1, 2}
    ):
        return EnforcementMode.STRICT
    if control is None and manifest.get("status") == "DONE":
        return EnforcementMode.LEGACY_FROZEN
    raise ControlError("active Feature requires control contractVersion 1 or 2")


def _validate_exact_keys(value: Any, expected: set[str], label: str) -> None:
    if not isinstance(value, dict):
        raise ControlError(f"{label} must be an object")
    unknown = sorted(set(value).difference(expected))
    if unknown:
        raise ControlError(f"{label} has unknown field '{unknown[0]}'")
    missing = sorted(expected.difference(value))
    if missing:
        raise ControlError(f"{label} is missing field '{missing[0]}'")


def validate_collaboration_policy(policy: Any) -> str:
    _validate_exact_keys(policy, COLLABORATION_POLICY_KEYS, "collaboration policy")
    if policy["schemaVersion"] != 1:
        raise ControlError("collaboration policy schemaVersion must be 1")
    mode = policy["collaborationMode"]
    if not isinstance(mode, str) or mode not in COLLABORATION_MODES:
        raise ControlError("collaborationMode must be SOLO or TEAM")
    return mode


def load_collaboration_policy(root: Path) -> str:
    path = root.resolve() / "docs" / "harness" / "policy.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ControlError("missing docs/harness/policy.json") from error
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ControlError("invalid docs/harness/policy.json") from error
    return validate_collaboration_policy(payload)


def _validate_positive_revision(revision: Any) -> None:
    if isinstance(revision, bool) or not isinstance(revision, int) or revision <= 0:
        raise ControlError("revision must be a positive integer")


def _validate_feature_status(status: Any, previous_status: Any) -> None:
    if not isinstance(status, str) or status not in FEATURE_STATUSES:
        raise ControlError(f"invalid Feature status {status!r}")
    if previous_status is not None and (
        not isinstance(previous_status, str) or previous_status not in FEATURE_STATUSES
    ):
        raise ControlError(f"invalid previousStatus {previous_status!r}")


def _validate_role(role: Any, status: str) -> None:
    del status
    if not isinstance(role, str) or role not in ROLE_IDS:
        raise ControlError(f"invalid currentRole {role!r}")


def _validate_role_display(manifest: dict[str, Any]) -> None:
    if "currentRoleDisplayName" not in manifest:
        return
    role = manifest["currentRole"]
    expected = ROLE_DISPLAY_NAMES[role]
    if manifest["currentRoleDisplayName"] != expected:
        raise ControlError(
            "currentRoleDisplayName does not match currentRole "
            f"{role!r}; expected {expected!r}"
        )


def _validate_commit(value: Any, label: str) -> None:
    if value is not None and (
        not isinstance(value, str) or COMMIT_PATTERN.fullmatch(value) is None
    ):
        raise ControlError(f"{label} must be a full 40-character Git commit")


def _validate_required_commit(value: Any, label: str) -> None:
    if not isinstance(value, str) or COMMIT_PATTERN.fullmatch(value) is None:
        raise ControlError(f"{label} must be a full 40-character Git commit")


def _canonical_required_commit(value: Any, label: str) -> str:
    _validate_required_commit(value, label)
    return value.lower()


def _same_commit_id(left: Any, right: Any) -> bool:
    if left is None or right is None:
        return left is right
    return (
        isinstance(left, str)
        and isinstance(right, str)
        and left.lower() == right.lower()
    )


def _validate_provenance_shape(provenance: Any, status: str) -> None:
    del status
    _validate_exact_keys(provenance, PROVENANCE_KEYS, "provenance")
    _validate_commit(provenance["baseCommit"], "provenance.baseCommit")
    _validate_commit(
        provenance["implementationCommit"], "provenance.implementationCommit"
    )


def _validate_string_list(value: Any, label: str) -> None:
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item for item in value
    ):
        raise ControlError(f"{label} must contain strings")


def _validate_verification_shape(verification: Any) -> None:
    _validate_exact_keys(verification, VERIFICATION_KEYS, "verification")
    if not isinstance(verification["uiChange"], bool):
        raise ControlError("verification.uiChange must be boolean")
    for field in ("screenshotPlan", "screenshotRunId"):
        if verification[field] is not None and not isinstance(verification[field], str):
            raise ControlError(f"verification.{field} must be a string or null")
    _validate_string_list(
        verification["requiredHarnessTasks"],
        "verification.requiredHarnessTasks",
    )
    _validate_string_list(
        verification["requiredTestClasses"],
        "verification.requiredTestClasses",
    )


def _validate_control_shape(control: dict[str, Any], path: Path | None) -> None:
    write_scopes = control["writeScopes"]
    if not isinstance(write_scopes, list):
        raise ControlError("control.writeScopes must be a list")
    normalized_scopes: list[str] = []
    for scope in write_scopes:
        try:
            normalized_scopes.append(validate_scope_value(scope))
        except HarnessError as error:
            location = f" in {path}" if path is not None else ""
            raise ControlError(
                f"control.writeScopes has unsafe scope {scope!r}{location}"
            ) from error
    if len(set(normalized_scopes)) != len(normalized_scopes):
        raise ControlError("control.writeScopes must not contain duplicates")

    implementers = control["implementers"]
    if not isinstance(implementers, list) or not implementers or not all(
        isinstance(implementer, str) and implementer.strip()
        for implementer in implementers
    ):
        raise ControlError("control.implementers must contain non-empty IDs")
    if not isinstance(control["reviewRequired"], bool):
        raise ControlError("control.reviewRequired must be boolean")

    if control.get("contractVersion") == 2:
        collaboration_mode = control.get("collaborationMode")
        if collaboration_mode not in COLLABORATION_MODES:
            raise ControlError("control.collaborationMode must be SOLO or TEAM")
        implementation_contexts = control.get("implementationContexts")
        if (
            not isinstance(implementation_contexts, list)
            or not implementation_contexts
            or not all(
                isinstance(context, str) and context.strip()
                for context in implementation_contexts
            )
            or len(set(implementation_contexts)) != len(implementation_contexts)
        ):
            raise ControlError(
                "control.implementationContexts must contain unique non-empty IDs"
            )

    evidence = control["evidence"]
    _validate_exact_keys(evidence, EVIDENCE_KEYS, "control.evidence")
    for field in sorted(EVIDENCE_KEYS):
        if evidence[field] is not None and not isinstance(evidence[field], str):
            raise ControlError(f"control.evidence.{field} must be a string or null")

    self_review = control.get("allowSelfReview")
    if self_review is not None:
        if control.get("contractVersion") != 2:
            raise ControlError(
                "control.allowSelfReview requires contractVersion 2"
            )
        if (
            not isinstance(self_review, dict)
            or set(self_review) != {"reason"}
            or not isinstance(self_review.get("reason"), str)
            or not self_review["reason"].strip()
        ):
            raise ControlError(
                "control.allowSelfReview must be an object with a non-empty reason"
            )


def validate_manifest_shape(
    manifest: dict[str, Any], path: Path | None = None
) -> None:
    validate_manifest(manifest, path)
    mode = enforcement_mode(manifest)
    if mode is not EnforcementMode.STRICT:
        return
    control = manifest["control"]
    if not isinstance(control, dict):
        raise ControlError("control must be an object")
    allowed_control_keys = CONTROL_KEYS
    if control.get("contractVersion") == 2:
        allowed_control_keys = CONTROL_KEYS | {
            "allowSelfReview",
            "collaborationMode",
            "implementationContexts",
        }
    unknown_control = sorted(set(control).difference(allowed_control_keys))
    if unknown_control:
        raise ControlError(f"control has unknown field '{unknown_control[0]}'")
    missing_control = sorted(CONTROL_KEYS.difference(control))
    if missing_control:
        raise ControlError(f"control is missing field '{missing_control[0]}'")
    _validate_positive_revision(manifest["revision"])
    profile = manifest.get("workflowProfile", "FULL")
    if profile not in PROFILES:
        raise ControlError(f"invalid workflowProfile {profile!r}")
    _validate_feature_status(manifest["status"], manifest.get("previousStatus"))
    _validate_role(manifest["currentRole"], manifest["status"])
    _validate_role_display(manifest)
    if not isinstance(manifest["blockers"], list):
        raise ControlError("blockers must be a list")
    _validate_provenance_shape(manifest["provenance"], manifest["status"])
    _validate_verification_shape(manifest["verification"])
    _validate_control_shape(manifest["control"], path)


def _run_git(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        text=True,
        capture_output=True,
    )


def git_commit_exists(root: Path, commit: str) -> bool:
    result = _run_git(root, "cat-file", "-e", "--", f"{commit}^{{commit}}")
    return result.returncode == 0


def _git_repository_available(root: Path) -> bool:
    result = _run_git(root, "rev-parse", "--is-inside-work-tree")
    return result.returncode == 0 and result.stdout.strip() == "true"


def git_is_ancestor(root: Path, base: str, head: str) -> bool:
    result = _run_git(root, "merge-base", "--is-ancestor", base, head)
    if result.returncode not in {0, 1}:
        raise ControlError(
            f"Git ancestry check failed for {base}..{head}: {result.stderr.strip()}"
        )
    return result.returncode == 0


def _normalize_git_path(value: str) -> str:
    path = PurePosixPath(value)
    if not value or path.is_absolute() or value == "." or ".." in path.parts:
        raise ControlError(f"Git diff returned unsafe path {value!r}")
    normalized = path.as_posix()
    if not normalized or normalized == ".":
        raise ControlError(f"Git diff returned unsafe path {value!r}")
    return normalized


def _nul_fields(output: str, label: str) -> list[str]:
    if not output:
        return []
    fields = output.split("\0")
    if fields[-1] != "":
        raise ControlError(f"Git {label} output was not NUL-terminated")
    fields.pop()
    if any(field == "" for field in fields):
        raise ControlError(f"Git {label} output contained an empty field")
    return fields


def git_changed_paths(root: Path, base: str, head: str) -> list[str]:
    result = _run_git(
        root,
        "diff",
        "--name-only",
        "--find-renames",
        "--diff-filter=ACDMRTUXB",
        "-z",
        f"{base}..{head}",
        "--",
    )
    if result.returncode != 0:
        raise ControlError(
            f"Git diff failed for {base}..{head}: {result.stderr.strip()}"
        )
    return [_normalize_git_path(value) for value in _nul_fields(result.stdout, "diff")]


def _git_diff_entries(root: Path, base: str, head: str) -> list[GitDiffEntry]:
    result = _run_git(
        root,
        "diff",
        "--name-status",
        "--find-renames",
        "--diff-filter=ACDMRTUXB",
        "-z",
        f"{base}..{head}",
        "--",
    )
    if result.returncode != 0:
        raise ControlError(
            f"Git diff failed for {base}..{head}: {result.stderr.strip()}"
        )
    fields = _nul_fields(result.stdout, "name-status diff")
    entries: list[GitDiffEntry] = []
    index = 0
    while index < len(fields):
        status = fields[index]
        index += 1
        if not status or status[0] not in "ACDMRTUXB":
            raise ControlError(f"Git diff returned invalid status {status!r}")
        path_count = 2 if status[0] in {"R", "C"} else 1
        if index + path_count > len(fields):
            raise ControlError("Git name-status diff output was truncated")
        entry_paths = [
            _normalize_git_path(value)
            for value in fields[index : index + path_count]
        ]
        index += path_count
        if path_count == 2:
            entries.append(GitDiffEntry(status, entry_paths[0], entry_paths[1]))
        elif status[0] == "D":
            entries.append(GitDiffEntry(status, entry_paths[0], None))
        elif status[0] == "A":
            entries.append(GitDiffEntry(status, None, entry_paths[0]))
        else:
            entries.append(GitDiffEntry(status, entry_paths[0], entry_paths[0]))
    return entries


def _git_scope_paths(root: Path, base: str, head: str) -> list[str]:
    paths: list[str] = []
    for entry in _git_diff_entries(root, base, head):
        if entry.status[0] == "C":
            if entry.new_path is not None:
                paths.append(entry.new_path)
            continue
        if entry.old_path is not None:
            paths.append(entry.old_path)
        if entry.new_path is not None:
            paths.append(entry.new_path)
    return list(dict.fromkeys(paths))


def _git_worktree_diff_entries(root: Path, commit: str) -> list[GitDiffEntry]:
    result = _run_git(
        root,
        "diff",
        "--name-status",
        "--find-renames",
        "--diff-filter=ACDMRTUXB",
        "-z",
        commit,
        "--",
    )
    if result.returncode != 0:
        raise ControlError(
            f"Git working-tree diff failed for {commit}: {result.stderr.strip()}"
        )
    fields = _nul_fields(result.stdout, "working-tree name-status diff")
    entries: list[GitDiffEntry] = []
    index = 0
    while index < len(fields):
        status = fields[index]
        index += 1
        if not status or status[0] not in "ACDMRTUXB":
            raise ControlError(
                f"Git working-tree diff returned invalid status {status!r}"
            )
        path_count = 2 if status[0] in {"R", "C"} else 1
        if index + path_count > len(fields):
            raise ControlError("Git working-tree name-status output was truncated")
        paths = [
            _normalize_git_path(value)
            for value in fields[index : index + path_count]
        ]
        index += path_count
        if path_count == 2:
            entries.append(GitDiffEntry(status, paths[0], paths[1]))
        elif status[0] == "D":
            entries.append(GitDiffEntry(status, paths[0], None))
        elif status[0] == "A":
            entries.append(GitDiffEntry(status, None, paths[0]))
        else:
            entries.append(GitDiffEntry(status, paths[0], paths[0]))
    return entries


def _target_control_paths(manifest: dict[str, Any]) -> tuple[str, str]:
    bundle = f"docs/harness/features/{manifest['featureId']}"
    return f"{bundle}/manifest.json", f"{bundle}/evidence/"


def _git_index_entries(root: Path) -> dict[str, GitObjectEntry]:
    result = _run_git(root, "ls-files", "--stage", "-z")
    if result.returncode != 0:
        raise ControlError(f"Git index lookup failed: {result.stderr.strip()}")
    entries: dict[str, GitObjectEntry] = {}
    for record in _nul_fields(result.stdout, "index"):
        if "\t" not in record:
            raise ControlError("Git index returned invalid data")
        metadata, raw_path = record.split("\t", 1)
        fields = metadata.split()
        path = _normalize_git_path(raw_path)
        if (
            len(fields) != 3
            or re.fullmatch(r"[0-7]{6}", fields[0]) is None
            or COMMIT_PATTERN.fullmatch(fields[1]) is None
            or fields[2] != "0"
            or path in entries
        ):
            raise ControlError(f"Git index returned invalid entry for {path}")
        entries[path] = GitObjectEntry(fields[0], "blob", fields[1], path)
    return entries


def _git_commit_file_entries(root: Path, commit: str) -> dict[str, GitObjectEntry]:
    result = _run_git(root, "ls-tree", "-r", "--full-tree", "-z", commit)
    if result.returncode != 0:
        raise ControlError(
            f"Git tree lookup failed for {commit}: {result.stderr.strip()}"
        )
    entries: dict[str, GitObjectEntry] = {}
    for record in _nul_fields(result.stdout, "tree"):
        if "\t" not in record:
            raise ControlError("Git tree returned invalid data")
        metadata, raw_path = record.split("\t", 1)
        fields = metadata.split()
        path = _normalize_git_path(raw_path)
        if (
            len(fields) != 3
            or re.fullmatch(r"[0-7]{6}", fields[0]) is None
            or COMMIT_PATTERN.fullmatch(fields[2]) is None
            or path in entries
        ):
            raise ControlError(f"Git tree returned invalid entry for {path}")
        entries[path] = GitObjectEntry(fields[0], fields[1], fields[2], path)
    return entries


def _scoped_worktree_entries(root: Path, scopes: list[str]) -> dict[str, os.stat_result]:
    """Enumerate scoped filesystem leaves without consulting Git ignore config."""
    entries: dict[str, os.stat_result] = {}

    def visit(path: Path, relative: str) -> None:
        try:
            metadata = path.lstat()
        except FileNotFoundError:
            return
        if stat.S_ISDIR(metadata.st_mode) and not stat.S_ISLNK(metadata.st_mode):
            try:
                with os.scandir(path) as iterator:
                    children = sorted(iterator, key=lambda child: child.name)
            except OSError as error:
                raise ControlError(f"cannot traverse scoped path {relative}: {error}") from error
            for child in children:
                child_relative = f"{relative}/{child.name}"
                visit(Path(child.path), child_relative)
            return
        entries[relative] = metadata

    for scope in scopes:
        base = scope[:-3] if scope.endswith("/**") else scope
        base_path = _safe_repository_path(Path(base), root, "declared scope")
        visit(base_path, PurePosixPath(base).as_posix())
    return entries


def _validate_scoped_tracked_identity(
    root: Path, implementation: str, scopes: list[str], manifest_path: str
) -> tuple[
    dict[str, GitObjectEntry],
    dict[str, os.stat_result],
]:
    index_entries = _git_index_entries(root)
    commit_entries = _git_commit_file_entries(root, implementation)
    worktree_entries = _scoped_worktree_entries(root, scopes)
    for path, committed in commit_entries.items():
        if not scope_is_allowed(path, scopes):
            continue
        indexed = index_entries.get(path)
        index_mismatch = indexed is None or (
            indexed.mode != committed.mode
            or not _same_commit_id(indexed.object_id, committed.object_id)
        )
        if index_mismatch:
            if (
                path == manifest_path
                and indexed is not None
                and indexed.mode == committed.mode
            ):
                pass
            else:
                raise ControlError(
                    "Git index differs from implementationCommit at scoped path "
                    f"{path}"
                )
        actual = worktree_entries.get(path)
        if actual is None:
            raise ControlError(
                "working tree differs from implementationCommit at scoped path "
                f"{path}"
            )
        if committed.mode in {"100644", "100755"}:
            if not stat.S_ISREG(actual.st_mode):
                raise ControlError(f"scoped path must be a regular file: {path}")
            expected_executable = committed.mode == "100755"
            actual_executable = bool(actual.st_mode & 0o111)
            if actual_executable != expected_executable:
                raise ControlError(
                    "working-tree mode differs from implementationCommit at "
                    f"scoped path {path}"
                )
        elif committed.mode == "120000":
            if not stat.S_ISLNK(actual.st_mode):
                raise ControlError(
                    "working-tree mode differs from implementationCommit at "
                    f"scoped path {path}"
                )
        else:
            raise ControlError(
                f"unsupported Git mode {committed.mode} in declared scope: {path}"
            )
    return commit_entries, worktree_entries


def _validate_new_verify_entry(
    root: Path,
    path: str,
    manifest_path: str,
    evidence_prefix: str,
) -> bool:
    bundle = manifest_path.rsplit("/", 1)[0]
    if path == f"{bundle}/.harness-transition.lock":
        candidate = _safe_repository_path(Path(path), root, "transition lock")
        if not stat.S_ISREG(candidate.lstat().st_mode):
            raise ControlError("transition lock must be a regular file")
        return True
    if path.startswith(evidence_prefix) and _is_append_only_evidence_path(path):
        candidate = _safe_repository_path(Path(path), root, "Evidence")
        if not stat.S_ISREG(candidate.lstat().st_mode):
            raise ControlError(f"new Evidence must be a regular file: {path}")
        return True
    return False


def _validate_verify_manifest_delta(
    root: Path, manifest: dict[str, Any], implementation: str
) -> None:
    manifest_path, _ = _target_control_paths(manifest)
    before = _git_json_object(
        root, implementation, manifest_path, "implementation Feature Manifest"
    )
    directory, before_root = _manifest_snapshot(
        root, implementation, manifest_path, before
    )
    try:
        # State-level transition legality only; the caller
        # (_validate_verify_execution_tree) performs its own Git identity and
        # scope validation for the implementation commit, so skip the redundant
        # (and here fixture-hostile) Git binding checks by omitting verify_git_root.
        validate_transition(
            before,
            manifest,
            root,
            before_root=before_root,
            after_root=root,
        )
    except (ControlError, HarnessError, OSError, ValueError) as error:
        raise ControlError(
            "working-tree Feature Manifest is not a legal control-plane "
            f"transition from implementationCommit: {error}"
        ) from error
    finally:
        directory.cleanup()


def _validate_verify_execution_tree(
    root: Path, manifest: dict[str, Any]
) -> dict[str, Any]:
    root = root.resolve()
    implementation = manifest["provenance"]["implementationCommit"]
    _require_git_commit(root, implementation, "provenance.implementationCommit")
    manifest_path, evidence_prefix = _target_control_paths(manifest)
    scopes = manifest["control"]["writeScopes"]
    manifest_changed = False
    commit_entries, worktree_entries = _validate_scoped_tracked_identity(
        root, implementation, scopes, manifest_path
    )

    for entry in _git_worktree_diff_entries(root, implementation):
        paths = [
            path
            for path in (entry.old_path, entry.new_path)
            if path is not None
        ]
        relevant = [path for path in paths if scope_is_allowed(path, scopes)]
        if not relevant:
            continue
        if paths == [manifest_path, manifest_path] and entry.status[0] == "M":
            manifest_changed = True
            continue
        if (
            entry.status[0] == "A"
            and entry.old_path is None
            and entry.new_path is not None
            and entry.new_path.startswith(evidence_prefix)
        ):
            continue
        raise ControlError(
            "working tree differs from implementationCommit at scoped path "
            f"{relevant[0]}"
        )

    for path in sorted(worktree_entries):
        if path in commit_entries:
            if path == evidence_prefix.rstrip("/") or path.startswith(evidence_prefix):
                candidate = _safe_repository_path(Path(path), root, "Evidence")
                if not stat.S_ISREG(candidate.lstat().st_mode):
                    raise ControlError(f"Evidence must be a regular file: {path}")
            continue
        if _validate_new_verify_entry(root, path, manifest_path, evidence_prefix):
            continue
        raise ControlError(
            f"working tree has untracked content in declared scope: {path}"
        )

    if manifest_changed:
        _validate_verify_manifest_delta(root, manifest, implementation)

    tree = _run_git(root, "rev-parse", "--verify", f"{implementation}^{{tree}}")
    source_tree = tree.stdout.strip().lower()
    if tree.returncode != 0 or COMMIT_PATTERN.fullmatch(source_tree) is None:
        raise ControlError(
            f"cannot resolve implementation tree for {implementation}: "
            f"{tree.stderr.strip()}"
        )
    return {
        "sourceCommit": implementation,
        "sourceTree": source_tree,
        "checkedScopes": list(scopes),
    }


def _git_object_entry(root: Path, commit: str, path: str) -> GitObjectEntry | None:
    normalized = _normalize_git_path(path)
    result = _run_git(
        root,
        "ls-tree",
        "--full-tree",
        "-z",
        commit,
        "--",
        normalized,
    )
    if result.returncode != 0:
        raise ControlError(
            f"Git object lookup failed for {commit}:{normalized}: "
            f"{result.stderr.strip()}"
        )
    records = _nul_fields(result.stdout, "ls-tree")
    if not records:
        return None
    if len(records) != 1 or "\t" not in records[0]:
        raise ControlError(f"Git object lookup was ambiguous for {commit}:{normalized}")
    metadata, returned_path = records[0].split("\t", 1)
    fields = metadata.split()
    if len(fields) != 3 or returned_path != normalized:
        raise ControlError(f"Git object lookup returned invalid data for {commit}:{normalized}")
    mode, kind, object_id = fields
    if re.fullmatch(r"[0-7]{6}", mode) is None or COMMIT_PATTERN.fullmatch(
        object_id
    ) is None:
        raise ControlError(f"Git object lookup returned invalid data for {commit}:{normalized}")
    return GitObjectEntry(mode, kind, object_id, returned_path)


def _require_git_commit(root: Path, commit: str, label: str) -> None:
    _validate_required_commit(commit, label)
    if not git_commit_exists(root, commit):
        raise ControlError(f"{label} does not exist: {commit}")


def _git_commit_is_merge(root: Path, commit: str) -> bool:
    result = _run_git(root, "rev-list", "--parents", "-n", "1", commit)
    if result.returncode != 0:
        raise ControlError(
            f"Git parent lookup failed for {commit}: {result.stderr.strip()}"
        )
    fields = result.stdout.strip().split()
    if not fields or not _same_commit_id(fields[0], commit):
        raise ControlError(f"Git parent lookup returned invalid output for {commit}")
    return len(fields) > 2


def _require_paths_in_scopes(
    paths: list[str], scopes: list[str], outside_label: str
) -> None:
    for path in paths:
        if not scope_is_allowed(path, scopes):
            raise ControlError(f"{path!r} is {outside_label}")


def validate_feature_diff(manifest: dict[str, Any], root: Path) -> None:
    implementation = manifest["provenance"]["implementationCommit"]
    if implementation is None:
        return
    base = manifest["provenance"]["baseCommit"]
    _require_git_commit(root, base, "provenance.baseCommit")
    _require_git_commit(root, implementation, "provenance.implementationCommit")
    if not git_is_ancestor(root, base, implementation):
        raise ControlError("provenance.baseCommit is not an ancestor of implementationCommit")
    _require_paths_in_scopes(
        _git_scope_paths(root, base, implementation),
        manifest["control"]["writeScopes"],
        "outside control.writeScopes",
    )


def validate_task_diffs(manifest: dict[str, Any], root: Path) -> None:
    execution = manifest.get("execution")
    implementation = manifest["provenance"]["implementationCommit"]
    if execution is None or implementation is None:
        return
    _require_git_commit(root, implementation, "provenance.implementationCommit")

    successful_diff_paths: list[str] = []
    for task in execution["tasks"]:
        output = task.get("output")
        if not isinstance(output, dict):
            continue
        claimed_paths = output["changedPaths"]
        task_base = output.get("baseCommit")
        task_commit = output.get("commit")
        if not claimed_paths and task_base is None and task_commit is None:
            continue
        _require_git_commit(root, task_base, f"task '{task['id']}' output.baseCommit")
        _require_git_commit(root, task_commit, f"task '{task['id']}' output.commit")
        if not git_is_ancestor(root, task_base, task_commit):
            raise ControlError(f"task '{task['id']}' baseCommit is not an ancestor of commit")
        if _git_commit_is_merge(root, task_commit):
            raise ControlError(f"task '{task['id']}' commit must not be a Merge Commit")
        if not git_is_ancestor(root, task_commit, implementation):
            raise ControlError(
                f"task '{task['id']}' commit is not reachable from Integration Commit"
            )
        actual_paths = git_changed_paths(root, task_base, task_commit)
        if claimed_paths != actual_paths:
            raise ControlError(f"task '{task['id']}' changedPaths does not match Git diff")
        task_scope_paths = _git_scope_paths(root, task_base, task_commit)
        _require_paths_in_scopes(
            task_scope_paths,
            task["writeScopes"],
            f"outside task writeScopes for '{task['id']}'",
        )
        if task["status"] == "SUCCEEDED":
            successful_diff_paths.extend(task_scope_paths)

    successful_paths = set(successful_diff_paths)
    integration_paths = set(
        _git_scope_paths(
            root,
            manifest["provenance"]["baseCommit"],
            implementation,
        )
    )
    uncovered_paths = sorted(integration_paths.difference(successful_paths))
    if uncovered_paths:
        raise ControlError(
            f"{uncovered_paths[0]!r} is not covered by successful task scopes "
            "backed by exact validated task diff paths"
        )


def validate_all(directory: Path, root: Path) -> list[dict[str, str]]:
    load_collaboration_policy(root)
    paths = manifest_paths(directory)
    if not paths:
        raise ControlError(f"No Feature Manifest found in {directory}")
    results: list[dict[str, str]] = []
    for path in paths:
        manifest = load_manifest(path)
        validate_manifest_shape(manifest, path)
        try:
            relative_path = path.relative_to(root).as_posix()
        except ValueError as error:
            raise ControlError(f"Feature Manifest is outside repository root: {path}") from error
        results.append(
            {
                "featureId": manifest["featureId"],
                "mode": enforcement_mode(manifest).value,
                "path": relative_path,
            }
        )
    return results


def _repository_files(root: Path) -> list[Path]:
    root = root.resolve()
    files: list[Path] = []

    def walk_error(error: OSError) -> None:
        raise ControlError(f"cannot traverse repository: {error.filename}") from error

    for directory, child_names, file_names in os.walk(
        root,
        topdown=True,
        onerror=walk_error,
        followlinks=False,
    ):
        current = Path(directory)
        if current != root and (current / ".git").exists():
            child_names[:] = []
            continue
        retained: list[str] = []
        for name in sorted(child_names):
            child = current / name
            if name in {".git", ".worktrees"}:
                continue
            if child.is_symlink() or (child / ".git").exists():
                continue
            retained.append(name)
        child_names[:] = retained
        for name in sorted(file_names):
            path = current / name
            if not path.is_symlink():
                files.append(path)
    return files


def _test_result_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    for path in _repository_files(root):
        if not path.name.startswith("TEST-") or path.suffix != ".xml":
            continue
        relative = path.relative_to(root.resolve())
        parts = relative.parts
        if any(
            parts[index : index + 2] == ("build", "test-results")
            for index in range(len(parts) - 1)
        ):
            paths.append(path)
    return paths


def snapshot_test_results(root: Path) -> dict[str, tuple[int, int]]:
    root = root.resolve()
    snapshot: dict[str, tuple[int, int]] = {}
    for path in _test_result_paths(root):
        try:
            result = path.stat()
        except OSError as error:
            raise ControlError(f"cannot inspect test result {path}") from error
        snapshot[path.relative_to(root).as_posix()] = (
            result.st_mtime_ns,
            result.st_size,
        )
    return snapshot


def _suite_count(suite: ElementTree.Element, field: str, report: str) -> int:
    value = suite.get(field)
    if value is None or not value.isdecimal():
        raise ControlError(
            f"test suite in {report} has invalid numeric {field} count"
        )
    return int(value)


def _optional_suite_count(
    suite: ElementTree.Element, field: str, report: str
) -> int:
    value = suite.get(field)
    if value is None:
        return 0
    if not value.isdecimal():
        raise ControlError(
            f"test suite in {report} has invalid numeric {field} count"
        )
    return int(value)


def _is_skipped_testcase(testcase: ElementTree.Element) -> bool:
    return any(
        child.tag.rsplit("}", 1)[-1] == "skipped"
        for child in testcase
    )


def validate_fresh_test_results(
    root: Path,
    before: dict[str, tuple[int, int]],
    required_classes: list[str],
) -> list[str]:
    current = snapshot_test_results(root)
    fresh = sorted(
        path for path, fingerprint in current.items() if before.get(path) != fingerprint
    )
    if not fresh:
        raise ControlError("no fresh execution evidence in test XML")

    observed_classes: set[str] = set()
    for relative in fresh:
        report = root / relative
        try:
            document = ElementTree.parse(report)
        except (OSError, ElementTree.ParseError) as error:
            raise ControlError(f"invalid fresh test XML: {relative}") from error
        suites = [
            element
            for element in document.getroot().iter()
            if element.tag.rsplit("}", 1)[-1] == "testsuite"
        ]
        if not suites:
            raise ControlError(f"fresh test XML has no test suite: {relative}")
        for suite in suites:
            tests = _suite_count(suite, "tests", relative)
            failures = _suite_count(suite, "failures", relative)
            errors = _suite_count(suite, "errors", relative)
            _optional_suite_count(suite, "skipped", relative)
            if tests <= 0:
                raise ControlError(f"fresh test XML contains zero tests: {relative}")
            if failures != 0 or errors != 0:
                raise ControlError(f"failed test suite in fresh XML: {relative}")
            for testcase in suite.iter():
                if testcase.tag.rsplit("}", 1)[-1] != "testcase":
                    continue
                classname = testcase.get("classname")
                if classname and not _is_skipped_testcase(testcase):
                    observed_classes.add(classname)

    for required_class in required_classes:
        if required_class not in observed_classes:
            raise ControlError(
                "required test class has no fresh execution evidence: "
                f"{required_class}"
            )
    return fresh


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _validate_run_id(run_id: str) -> None:
    if (
        not run_id
        or "/" in run_id
        or "\\" in run_id
        or run_id in {".", ".."}
        or "\0" in run_id
    ):
        raise ControlError("Verify Run ID must be a safe non-empty string")


def _summarize_output(value: str | None) -> str:
    summary = (value or "").strip()
    if len(summary) <= OUTPUT_SUMMARY_LIMIT:
        return summary
    omitted = len(summary) - OUTPUT_SUMMARY_LIMIT
    return f"{summary[:OUTPUT_SUMMARY_LIMIT]}\n...[{omitted} characters omitted]"


def _run_verify_command(
    argv: list[str], root: Path, *, fresh_tests: bool = False,
    test_filter: list[str] | None = None,
) -> dict[str, Any]:
    environment = os.environ.copy()
    environment.pop("HARNESS_FRESH_TESTS", None)
    environment.pop("HARNESS_TEST_FILTER", None)
    if fresh_tests:
        environment["HARNESS_FRESH_TESTS"] = "1"
    if test_filter:
        environment["HARNESS_TEST_FILTER"] = " ".join(test_filter)
    started_at = _utc_timestamp()
    try:
        result = subprocess.run(
            argv,
            cwd=root,
            env=environment,
            text=True,
            capture_output=True,
        )
        exit_code = result.returncode
        stdout = result.stdout
        stderr = result.stderr
    except OSError as error:
        exit_code = 127
        stdout = ""
        stderr = str(error)
    return {
        "argv": list(argv),
        "exitCode": exit_code,
        "stdout": _summarize_output(stdout),
        "stderr": _summarize_output(stderr),
        "startedAt": started_at,
        "finishedAt": _utc_timestamp(),
    }


def _required_test_task_mapping(
    root: Path, required_classes: list[str], required_tasks: list[str]
) -> dict[str, str]:
    mapping: dict[str, str] = {}
    layouts = (("test", "unit"), ("androidTest", "android"))
    repository_files = _repository_files(root)
    for classname in required_classes:
        matches: list[tuple[Path, str]] = []
        class_parts = classname.split(".")
        for source_set, task in layouts:
            for language in ("java", "kotlin"):
                for extension in ("kt", "java"):
                    expected = (
                        "src",
                        source_set,
                        language,
                        *class_parts[:-1],
                        f"{class_parts[-1]}.{extension}",
                    )
                    for candidate in repository_files:
                        relative = candidate.relative_to(root)
                        if relative.parts[-len(expected) :] == expected:
                            matches.append((candidate, task))
        if not matches:
            raise ControlError(f"required test class source not found: {classname}")
        if len(matches) != 1:
            paths = ", ".join(
                path.relative_to(root).as_posix() for path, _ in matches
            )
            raise ControlError(
                f"required test class has ambiguous source: {classname}: {paths}"
            )
        task = matches[0][1]
        if task not in required_tasks:
            raise ControlError(
                f"Manifest omits required Harness task '{task}' for {classname}"
            )
        mapping[classname] = task
    return mapping


def _verify_task_argv(task: str, feature_id: str) -> list[str]:
    if task not in VERIFY_TASKS:
        raise ControlError(f"Unsupported required Harness task: {task}")
    argv = ["scripts/harness.sh", task]
    if task == "screenshot-test":
        argv.append(feature_id)
    return argv


def _verify_report(
    manifest: dict[str, Any],
    run_id: str,
    status: str,
    commands: list[dict[str, Any]],
    fresh_reports: list[str],
    failure: str | None,
) -> str:
    lines = [
        f"# Verify Run {run_id}",
        "",
        f"- Feature: `{manifest['featureId']}`",
        f"- Revision: `{manifest['revision']}`",
        f"- Status: `{status}`",
        f"- Source Commit: `{manifest['provenance']['implementationCommit']}`",
        "",
        "## Commands",
        "",
    ]
    for index, command in enumerate(commands, start=1):
        lines.extend(
            [
                f"### Command {index}",
                "",
                f"- argv: `{json.dumps(command['argv'], ensure_ascii=False)}`",
                f"- exitCode: `{command['exitCode']}`",
                f"- startedAt: `{command['startedAt']}`",
                f"- finishedAt: `{command['finishedAt']}`",
                f"- stdout: `{json.dumps(command['stdout'], ensure_ascii=False)}`",
                f"- stderr: `{json.dumps(command['stderr'], ensure_ascii=False)}`",
                "",
            ]
        )
    lines.extend(["## Fresh Test Reports", ""])
    if fresh_reports:
        lines.extend(f"- `{path}`" for path in fresh_reports)
    else:
        lines.append("- None")
    if failure is not None:
        lines.extend(["", "## Failure", "", failure])
    return "\n".join(lines) + "\n"


def _write_verify_evidence(
    root: Path,
    manifest: dict[str, Any],
    run_id: str,
    status: str,
    commands: list[dict[str, Any]],
    fresh_reports: list[str],
    failure: str | None,
    execution_tree: dict[str, Any] | None = None,
) -> tuple[Path, Path]:
    evidence_directory = (
        Path("docs")
        / "harness"
        / "features"
        / manifest["featureId"]
        / "evidence"
        / "runs"
    )
    report_path = evidence_directory / f"{run_id}.md"
    metadata_path = evidence_directory / f"{run_id}.meta.json"
    report_absolute = _safe_repository_path(report_path, root, "Verify Evidence")
    metadata_absolute = _safe_repository_path(
        metadata_path, root, "Verify Evidence"
    )
    report_absolute.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "schemaVersion": 2 if execution_tree is not None else 1,
        "kind": "run",
        "featureId": manifest["featureId"],
        "revision": manifest["revision"],
        "gate": "VERIFY",
        "runId": run_id,
        "status": status,
        "sourceCommit": manifest["provenance"]["implementationCommit"],
        "reportPath": report_path.as_posix(),
        "commands": commands,
        "requiredTestClasses": manifest["verification"]["requiredTestClasses"],
    }
    if execution_tree is not None:
        metadata["executionTree"] = execution_tree
    payloads = (
        (
            report_absolute,
            _verify_report(
                manifest, run_id, status, commands, fresh_reports, failure
            ).encode("utf-8"),
        ),
        (
            metadata_absolute,
            (json.dumps(metadata, indent=2, ensure_ascii=False) + "\n").encode(
                "utf-8"
            ),
        ),
    )
    descriptors: list[int] = []
    created: list[Path] = []
    succeeded = False
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    try:
        for path, _ in payloads:
            descriptor = os.open(path, flags, 0o600)
            descriptors.append(descriptor)
            created.append(path)
            os.fchmod(descriptor, 0o600)
        for index, (descriptor, (_, payload)) in enumerate(
            zip(descriptors, payloads)
        ):
            with os.fdopen(descriptor, "wb") as stream:
                descriptors[index] = -1
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
        succeeded = True
    except FileExistsError as error:
        raise ControlError(f"Verify Evidence already exists for Run ID {run_id}") from error
    finally:
        for descriptor in descriptors:
            if descriptor >= 0:
                os.close(descriptor)
        if not succeeded:
            for path in created:
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
    return report_path, metadata_path


def _failed_verify_result(
    root: Path,
    manifest: dict[str, Any],
    run_id: str,
    commands: list[dict[str, Any]],
    failure: str,
    execution_tree: dict[str, Any] | None = None,
) -> VerifyResult:
    report, metadata = _write_verify_evidence(
        root,
        manifest,
        run_id,
        "FAILED",
        commands,
        [],
        failure,
        execution_tree,
    )
    return VerifyResult("FAILED", report, metadata, commands)


def _validated_android_sdk_locator(coordinator_root: Path) -> str | None:
    local_properties = coordinator_root / "local.properties"
    try:
        initial = local_properties.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(initial.st_mode):
        raise ControlError(
            "local.properties must be a regular non-symbolic-link file"
        )
    try:
        descriptor = os.open(
            local_properties,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
        )
    except OSError as error:
        raise ControlError(
            "local.properties must be a regular non-symbolic-link file"
        ) from error
    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or (opened.st_dev, opened.st_ino) != (initial.st_dev, initial.st_ino)
        ):
            raise ControlError("local.properties changed while being validated")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = -1
            payload = stream.read(1024 * 1024 + 1)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    if len(payload) > 1024 * 1024:
        raise ControlError("local.properties is too large to validate safely")
    if b"\0" in payload:
        raise ControlError("local.properties contains an unsafe NUL byte")
    try:
        content = payload.decode("utf-8")
    except UnicodeError as error:
        raise ControlError("local.properties must be valid UTF-8") from error

    values: list[str] = []
    for line in content.splitlines():
        stripped = line.lstrip()
        if not stripped or stripped.startswith(("#", "!")):
            continue
        if re.match(r"^sdk\.dir(?:\s|=|:|$)", stripped) is None:
            continue
        match = re.fullmatch(r"sdk\.dir\s*=\s*(.*?)\s*", stripped)
        if match is None or not match.group(1):
            raise ControlError(
                "local.properties sdk.dir must use sdk.dir=<absolute-path>"
            )
        values.append(match.group(1))
    if len(values) != 1:
        raise ControlError(
            "local.properties must contain exactly one sdk.dir entry"
        )
    value = values[0]
    candidate = Path(value)
    if not candidate.is_absolute() or ".." in candidate.parts:
        raise ControlError("local.properties sdk.dir must be an absolute safe path")
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise ControlError("local.properties sdk.dir does not exist") from error
    if not resolved.is_dir():
        raise ControlError("local.properties sdk.dir must name an existing directory")
    return str(resolved)


def _write_snapshot_sdk_locator(snapshot_root: Path, sdk_locator: str | None) -> None:
    destination = snapshot_root / "local.properties"
    if destination.exists() or destination.is_symlink():
        if destination.is_symlink() or not destination.is_file():
            raise ControlError(
                "snapshot local.properties must be a regular non-symbolic-link file"
            )
        destination.unlink()
    if sdk_locator is None:
        return
    descriptor = os.open(
        destination,
        os.O_CREAT
        | os.O_EXCL
        | os.O_WRONLY
        | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
    try:
        payload = f"sdk.dir={sdk_locator}\n".encode("utf-8")
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        if descriptor >= 0:
            os.close(descriptor)


@contextmanager
def _verify_execution_snapshot(
    coordinator_root: Path,
    manifest_relative: str,
    implementation_commit: str,
    manifest: dict[str, Any],
    overwrite_manifest: bool = True,
):
    sdk_locator = _validated_android_sdk_locator(coordinator_root)
    with tempfile.TemporaryDirectory(prefix="harness-verify-snapshot-") as directory:
        snapshot_root = Path(directory) / "repository"
        clone = subprocess.run(
            [
                "git",
                "clone",
                "-q",
                "--shared",
                "--no-checkout",
                "--",
                str(coordinator_root),
                str(snapshot_root),
            ],
            text=True,
            capture_output=True,
        )
        if clone.returncode != 0:
            raise ControlError(
                f"cannot create Verify execution snapshot: {clone.stderr.strip()}"
            )
        checkout = _run_git(
            snapshot_root, "checkout", "-q", "--detach", "--force", implementation_commit
        )
        if checkout.returncode != 0:
            raise ControlError(
                "cannot checkout Verify execution snapshot at "
                f"{implementation_commit}: {checkout.stderr.strip()}"
            )
        relative = Path(manifest_relative)
        destination = _safe_repository_path(
            relative, snapshot_root, "snapshot Feature Manifest"
        )
        if not destination.exists() or not destination.is_file():
            raise ControlError("implementation snapshot has no regular target Manifest")
        if overwrite_manifest:
            destination.write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        _write_snapshot_sdk_locator(snapshot_root, sdk_locator)
        yield snapshot_root


def _run_verify_gates(
    execution_root: Path,
    evidence_root: Path,
    manifest: dict[str, Any],
    manifest_relative: str,
    feature_id: str,
    actual_run_id: str,
    execution_tree: dict[str, Any],
) -> VerifyResult:
    execution_root = execution_root.resolve()
    evidence_root = evidence_root.resolve()
    commands: list[dict[str, Any]] = []
    validate_command = [
        sys.executable,
        "scripts/harness_control.py",
        "validate-feature",
        manifest_relative,
        "--phase",
        "verify",
    ]
    commands.append(_run_verify_command(validate_command, execution_root))
    if commands[-1]["exitCode"] != 0:
        return VerifyResult("FAILED", None, None, commands)

    preflight_commands = (
        ["scripts/harness.sh", "protocol"],
        [
            sys.executable,
            "scripts/screenshot_validator.py",
            "validate-manifest",
            manifest_relative,
        ],
    )
    for argv in preflight_commands:
        commands.append(_run_verify_command(argv, execution_root))
        if commands[-1]["exitCode"] != 0:
            failure = f"Preflight command failed with exit {commands[-1]['exitCode']}"
            return _failed_verify_result(
                evidence_root,
                manifest,
                actual_run_id,
                commands,
                failure,
                execution_tree,
            )

    try:
        required_tasks = manifest["verification"]["requiredHarnessTasks"]
        required_classes = manifest["verification"]["requiredTestClasses"]
        mapping = _required_test_task_mapping(
            execution_root, required_classes, required_tasks
        )
        task_classes: dict[str, list[str]] = {}
        for classname, task in mapping.items():
            task_classes.setdefault(task, []).append(classname)
        # Incremental verify: when a task has declared test classes, run only those
        # via a Gradle --tests filter instead of the whole suite.
        task_commands = [
            (
                _verify_task_argv(task, feature_id),
                task in {"unit", "android"},
                sorted(task_classes.get(task, [])) if task in {"unit", "android"} else None,
            )
            for task in required_tasks
        ]
        needs_fresh_results = bool(required_classes) or any(
            fresh for _, fresh, _ in task_commands
        )
        before = (
            snapshot_test_results(execution_root) if needs_fresh_results else {}
        )
    except (ControlError, HarnessError, OSError) as error:
        return _failed_verify_result(
            evidence_root,
            manifest,
            actual_run_id,
            commands,
            str(error),
            execution_tree,
        )
    for argv, fresh_tests, test_filter in task_commands:
        commands.append(
            _run_verify_command(
                argv, execution_root, fresh_tests=fresh_tests, test_filter=test_filter
            )
        )
        if commands[-1]["exitCode"] != 0:
            failure = f"Harness task failed with exit {commands[-1]['exitCode']}"
            return _failed_verify_result(
                evidence_root,
                manifest,
                actual_run_id,
                commands,
                failure,
                execution_tree,
            )

    fresh_reports: list[str] = []
    if needs_fresh_results:
        try:
            fresh_reports = validate_fresh_test_results(
                execution_root, before, required_classes
            )
        except ControlError as error:
            return _failed_verify_result(
                evidence_root,
                manifest,
                actual_run_id,
                commands,
                str(error),
                execution_tree,
            )
    report, metadata = _write_verify_evidence(
        evidence_root,
        manifest,
        actual_run_id,
        "PASSED",
        commands,
        fresh_reports,
        None,
        execution_tree,
    )
    return VerifyResult("PASSED", report, metadata, commands)


def _is_no_runtime_verify(manifest: dict[str, Any]) -> bool:
    verification = manifest["verification"]
    return (
        manifest["workflowProfile"] == "FAST"
        and not verification["requiredHarnessTasks"]
        and not verification["requiredTestClasses"]
        and not verification.get("uiChange", False)
    )


def _run_verify_lite(
    root: Path,
    manifest: dict[str, Any],
    manifest_relative: str,
    run_id: str,
) -> VerifyResult:
    commands: list[dict[str, Any]] = []
    preflight = (
        [
            sys.executable,
            "scripts/harness_control.py",
            "validate-feature",
            manifest_relative,
            "--phase",
            "verify",
        ],
        ["scripts/harness.sh", "protocol"],
    )
    for argv in preflight:
        commands.append(_run_verify_command(argv, root))
        if commands[-1]["exitCode"] != 0:
            report, metadata = _write_verify_evidence(
                root,
                manifest,
                run_id,
                "FAILED",
                commands,
                [],
                "no-runtime lite verify preflight failed",
            )
            return VerifyResult("FAILED", report, metadata, commands)
    implementation = manifest["provenance"]["implementationCommit"]
    tree = _run_git(root, "rev-parse", "--verify", f"{implementation}^{{tree}}")
    source_tree = tree.stdout.strip().lower()
    if tree.returncode != 0 or COMMIT_PATTERN.fullmatch(source_tree) is None:
        raise ControlError(
            f"cannot resolve Git tree for implementationCommit {implementation}"
        )
    execution_tree = {
        "sourceCommit": implementation,
        "sourceTree": source_tree,
        "checkedScopes": manifest["control"]["writeScopes"],
    }
    report, metadata = _write_verify_evidence(
        root, manifest, run_id, "PASSED", commands, [], None, execution_tree
    )
    return VerifyResult("PASSED", report, metadata, commands)


def run_verify(
    feature_id: str, root: Path, run_id: str | None = None
) -> VerifyResult:
    if not isinstance(feature_id, str) or FEATURE_ID_PATTERN.fullmatch(feature_id) is None:
        raise ControlError(f"Invalid Feature ID: {feature_id}")
    root = root.resolve()
    actual_run_id = _new_run_id() if run_id is None else run_id
    _validate_run_id(actual_run_id)
    features = root / "docs" / "harness" / "features"
    manifest_path = find_manifest_path(features, feature_id)
    manifest = load_manifest(manifest_path)
    manifest_relative = manifest_path.relative_to(root).as_posix()
    commands: list[dict[str, Any]] = []

    try:
        validate_manifest_shape(manifest, manifest_path)
        if manifest["featureId"] != feature_id:
            raise ControlError(
                f"Feature ID mismatch: expected {feature_id}, "
                f"found {manifest['featureId']}"
            )
    except (ControlError, HarnessError, OSError):
        validate_command = [
            sys.executable,
            "scripts/harness_control.py",
            "validate-feature",
            manifest_relative,
            "--phase",
            "verify",
        ]
        commands.append(_run_verify_command(validate_command, root))
        return VerifyResult("FAILED", None, None, commands)

    mode = enforcement_mode(manifest)
    if mode is not EnforcementMode.STRICT:
        raise ControlError(
            f"{mode.value} Feature {feature_id} cannot be verified by the strict "
            "Verify controller"
        )

    # No-runtime FAST change (no Harness tasks, no test classes, no UI): skip the
    # expensive execution snapshot and re-run; a lightweight in-place validation of
    # manifest, scope diff and protocol is sufficient and much faster.
    if _is_no_runtime_verify(manifest):
        return _run_verify_lite(root, manifest, manifest_relative, actual_run_id)

    try:
        execution_tree = _validate_verify_execution_tree(root, manifest)
    except (ControlError, HarnessError, OSError) as error:
        return _failed_verify_result(
            root, manifest, actual_run_id, commands, str(error)
        )

    try:
        with _verify_execution_snapshot(
            root,
            manifest_relative,
            execution_tree["sourceCommit"],
            manifest,
        ) as execution_root:
            return _run_verify_gates(
                execution_root,
                root,
                manifest,
                manifest_relative,
                feature_id,
                actual_run_id,
                execution_tree,
            )
    except (ControlError, HarnessError, OSError) as error:
        return _failed_verify_result(
            root,
            manifest,
            actual_run_id,
            commands,
            str(error),
            execution_tree,
        )


IMPLEMENTED_OR_LATER = {"IMPLEMENTED", "VERIFIED", "APPROVED", "DONE"}


def changed_strict_features(root: Path, base: str, head: str) -> list[str]:
    root = root.resolve()
    changed = set(_git_scope_paths(root, base, head))
    features_directory = root / "docs" / "harness" / "features"
    result: set[str] = set()
    for path in manifest_paths(features_directory):
        try:
            manifest = load_manifest(path)
            if enforcement_mode(manifest) is not EnforcementMode.STRICT:
                continue
        except (ControlError, HarnessError, OSError, ValueError):
            continue
        if manifest.get("status") not in IMPLEMENTED_OR_LATER:
            continue
        if not manifest.get("provenance", {}).get("implementationCommit"):
            continue
        feature_id = manifest["featureId"]
        # Only re-verify a Feature whose own bundle changed in the range (i.e. it
        # was actively worked on in this PR). A DONE Feature whose declared file
        # scopes merely overlap a later Feature's change must not be re-verified:
        # its recorded implementationCommit no longer matches the working tree.
        bundle_prefix = f"docs/harness/features/{feature_id}/"
        if any(item.startswith(bundle_prefix) for item in changed):
            result.add(feature_id)
    return sorted(result)


def reverify_feature(feature_id: str, root: Path) -> str:
    """Re-execute a Feature's verification gates in an isolated snapshot checked
    out at its recorded implementationCommit, without trusting committed
    evidence. Returns "PASSED" or "FAILED"."""
    root = root.resolve()
    features = root / "docs" / "harness" / "features"
    manifest_path = find_manifest_path(features, feature_id)
    manifest = load_manifest(manifest_path)
    validate_manifest_shape(manifest, manifest_path)
    if enforcement_mode(manifest) is not EnforcementMode.STRICT:
        raise ControlError(f"{feature_id} is not a strict Feature")
    implementation = manifest["provenance"]["implementationCommit"]
    if implementation is None:
        raise ControlError(f"{feature_id} has no implementationCommit to re-verify")
    manifest_relative = manifest_path.relative_to(root).as_posix()
    required_tasks = manifest["verification"]["requiredHarnessTasks"]
    required_classes = manifest["verification"]["requiredTestClasses"]
    with _verify_execution_snapshot(
        root,
        manifest_relative,
        implementation,
        manifest,
        overwrite_manifest=False,
    ) as execution_root:
        task_commands = [
            (_verify_task_argv(task, feature_id), task in {"unit", "android"})
            for task in required_tasks
        ]
        try:
            mapping = _required_test_task_mapping(
                execution_root, required_classes, required_tasks
            )
        except (ControlError, HarnessError, OSError):
            return "FAILED"
        task_classes: dict[str, list[str]] = {}
        for classname, task in mapping.items():
            task_classes.setdefault(task, []).append(classname)
        needs_fresh = bool(required_classes) or any(fresh for _, fresh in task_commands)
        before = snapshot_test_results(execution_root) if needs_fresh else {}
        for argv, fresh in task_commands:
            task = argv[1] if len(argv) > 1 else ""
            test_filter = (
                sorted(task_classes.get(task, [])) if task in {"unit", "android"} else None
            )
            command = _run_verify_command(
                argv, execution_root, fresh_tests=fresh, test_filter=test_filter
            )
            if command["exitCode"] != 0:
                return "FAILED"
        if needs_fresh:
            try:
                validate_fresh_test_results(execution_root, before, required_classes)
            except ControlError:
                return "FAILED"
    return "PASSED"


def verify_changed(root: Path, base: str, head: str) -> int:
    root = root.resolve()
    features = changed_strict_features(root, base, head)
    results: list[dict[str, Any]] = []
    exit_code = 0
    for feature_id in features:
        status = reverify_feature(feature_id, root)
        results.append({"featureId": feature_id, "status": status})
        if status != "PASSED":
            exit_code = 1
    print(json.dumps({"features": results}, ensure_ascii=False, indent=2))
    return exit_code


def _safe_repository_path(path: Path, root: Path, label: str) -> Path:
    if path.is_absolute() or not path.parts or ".." in path.parts:
        raise ControlError(f"unsafe {label} path {path!s}")
    root = root.resolve()
    candidate = root.joinpath(path)
    current = root
    for part in path.parts:
        current = current / part
        if current.is_symlink():
            raise ControlError(f"{label} path contains a symbolic link: {path!s}")
    try:
        candidate.resolve(strict=False).relative_to(root)
    except ValueError as error:
        raise ControlError(f"unsafe {label} path {path!s}") from error
    return candidate


def _require_existing_file(path: Path, root: Path, label: str) -> Path:
    candidate = _safe_repository_path(path, root, label)
    if not candidate.exists() or not candidate.is_file():
        raise ControlError(f"{label} does not exist: {path!s}")
    return candidate


def _validate_metadata_common(
    metadata: dict[str, Any], path: Path, feature_id: str
) -> None:
    schema_version = metadata["schemaVersion"]
    allowed_versions = {1, 2}
    if type(schema_version) is not int or schema_version not in allowed_versions:
        raise ControlError(
            "Evidence metadata schemaVersion must be integer 1 or 2"
        )
    if metadata["featureId"] != feature_id:
        raise ControlError("Evidence Feature ID mismatch")
    _validate_positive_revision(metadata["revision"])
    if not isinstance(metadata["reportPath"], str) or not metadata["reportPath"]:
        raise ControlError("Evidence metadata reportPath must be a non-empty string")

    if metadata["kind"] == "run":
        identity = metadata["runId"]
    else:
        identity = metadata["reviewId"]
    if (
        not isinstance(identity, str)
        or not identity
        or "/" in identity
        or "\\" in identity
        or identity in {".", ".."}
    ):
        raise ControlError("Evidence ID must be a safe non-empty string")
    if path.name != f"{identity}.meta.json":
        raise ControlError("Evidence ID does not match Sidecar filename")
    expected_report = path.with_name(f"{identity}.md").as_posix()
    if metadata["reportPath"] != expected_report:
        raise ControlError("Evidence Report path does not match Sidecar stem")


def _validate_run_metadata(metadata: dict[str, Any]) -> None:
    if metadata["kind"] != "run":
        raise ControlError("Run Evidence kind must be 'run'")
    if not isinstance(metadata["gate"], str) or metadata["gate"] not in {
        "RED",
        "VERIFY",
    }:
        raise ControlError("Run Evidence gate must be RED or VERIFY")
    if not isinstance(metadata["status"], str) or metadata["status"] not in {
        "PASSED",
        "FAILED",
        "BLOCKED",
    }:
        raise ControlError("Run Evidence status is invalid")
    _validate_required_commit(
        metadata["sourceCommit"], "Run Evidence sourceCommit"
    )
    commands = metadata["commands"]
    if not isinstance(commands, list):
        raise ControlError("Run Evidence commands must be a list")
    if metadata["gate"] == "VERIFY":
        if metadata["status"] == "PASSED" and not commands:
            raise ControlError("PASSED Verify Evidence requires commands")
        for index, command in enumerate(commands):
            label = f"Verify command[{index}]"
            _validate_exact_keys(command, VERIFY_COMMAND_KEYS, label)
            argv = command["argv"]
            if not isinstance(argv, list) or not argv or not all(
                isinstance(argument, str) and argument for argument in argv
            ):
                raise ControlError(f"{label}.argv must contain strings")
            parsed_timestamps: dict[str, datetime] = {}
            for field in ("startedAt", "finishedAt"):
                timestamp = command[field]
                if not isinstance(timestamp, str) or not timestamp:
                    raise ControlError(f"{label}.{field} must be a timestamp string")
                try:
                    parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                except ValueError as error:
                    raise ControlError(
                        f"{label}.{field} must be an ISO-8601 timestamp"
                    ) from error
                if parsed.tzinfo is None:
                    raise ControlError(f"{label}.{field} must include a timezone")
                parsed_timestamps[field] = parsed
            if parsed_timestamps["finishedAt"] < parsed_timestamps["startedAt"]:
                raise ControlError(
                    f"{label}.finishedAt must not precede startedAt"
                )
            if type(command["exitCode"]) is not int:
                raise ControlError(f"{label}.exitCode must be an integer")
            for field in ("stdout", "stderr"):
                if not isinstance(command[field], str):
                    raise ControlError(f"{label}.{field} must be a string")
            if metadata["status"] == "PASSED" and command["exitCode"] != 0:
                raise ControlError(
                    f"PASSED Verify Evidence requires zero exitCode for {label}"
                )
    elif not all(isinstance(command, (str, dict)) for command in commands):
        raise ControlError("Run Evidence commands must be a list")
    _validate_string_list(
        metadata["requiredTestClasses"], "Run Evidence requiredTestClasses"
    )
    if metadata["schemaVersion"] == 2:
        execution_tree = metadata["executionTree"]
        _validate_exact_keys(
            execution_tree, EXECUTION_TREE_KEYS, "Run Evidence executionTree"
        )
        _validate_required_commit(
            execution_tree["sourceCommit"],
            "Run Evidence executionTree.sourceCommit",
        )
        _validate_required_commit(
            execution_tree["sourceTree"],
            "Run Evidence executionTree.sourceTree",
        )
        _validate_string_list(
            execution_tree["checkedScopes"],
            "Run Evidence executionTree.checkedScopes",
        )
        if not _same_commit_id(
            execution_tree["sourceCommit"], metadata["sourceCommit"]
        ):
            raise ControlError("Run Evidence executionTree sourceCommit mismatch")


def _validate_review_metadata(metadata: dict[str, Any]) -> None:
    if metadata["kind"] != "review":
        raise ControlError("Review Evidence kind must be 'review'")
    if not isinstance(metadata["verdict"], str) or metadata["verdict"] not in {
        "APPROVED",
        "CHANGES_REQUIRED",
    }:
        raise ControlError("Review Evidence verdict is invalid")
    _validate_required_commit(
        metadata["reviewedCommit"], "Review Evidence reviewedCommit"
    )
    if not isinstance(metadata["reviewerId"], str) or not metadata[
        "reviewerId"
    ].strip():
        raise ControlError("Review Evidence reviewerId must be non-empty")
    participants = metadata["implementationParticipants"]
    if not isinstance(participants, list) or not all(
        isinstance(participant, str) and participant.strip()
        for participant in participants
    ):
        raise ControlError(
            "Review Evidence implementationParticipants must contain non-empty IDs"
        )
    if len(set(participants)) != len(participants):
        raise ControlError(
            "Review Evidence implementationParticipants must not contain duplicates"
        )
    if metadata["schemaVersion"] == 2:
        if metadata["collaborationMode"] not in COLLABORATION_MODES:
            raise ControlError(
                "Review Evidence collaborationMode must be SOLO or TEAM"
            )
        if (
            not isinstance(metadata.get("reviewContextId"), str)
            or not metadata["reviewContextId"].strip()
        ):
            raise ControlError("Review Evidence reviewContextId must be non-empty")
        contexts = metadata.get("implementationContexts")
        if (
            not isinstance(contexts, list)
            or not contexts
            or not all(
                isinstance(context, str) and context.strip() for context in contexts
            )
            or len(set(contexts)) != len(contexts)
        ):
            raise ControlError(
                "Review Evidence implementationContexts must contain unique non-empty IDs"
            )


def load_evidence_metadata(
    path: Path, root: Path, feature_id: str
) -> dict[str, Any]:
    expected_parent = Path("docs") / "harness" / "features" / feature_id / "evidence"
    if path.is_absolute() or path.suffix != ".json" or not path.name.endswith(
        ".meta.json"
    ):
        raise ControlError(f"unsafe Evidence path {path!s}")
    if len(path.parts) != len(expected_parent.parts) + 2 or Path(
        *path.parts[: len(expected_parent.parts)]
    ) != expected_parent:
        raise ControlError(f"unsafe Evidence path {path!s}")
    if path.parts[len(expected_parent.parts)] not in {"runs", "reviews"}:
        raise ControlError(f"unsafe Evidence path {path!s}")

    sidecar = _require_existing_file(path, root, "Evidence Sidecar")
    try:
        metadata = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ControlError(f"invalid Evidence Sidecar JSON: {path!s}") from error
    if not isinstance(metadata, dict):
        raise ControlError("Evidence metadata must be an object")
    kind = metadata.get("kind")
    if kind == "run":
        schema_version = metadata.get("schemaVersion")
        expected_keys = (
            RUN_METADATA_KEYS_V2 if schema_version == 2 else RUN_METADATA_KEYS_V1
        )
        _validate_exact_keys(metadata, expected_keys, "Run Evidence metadata")
    elif kind == "review":
        expected_keys = (
            REVIEW_METADATA_KEYS_V2
            if metadata.get("schemaVersion") == 2
            else REVIEW_METADATA_KEYS_V1
        )
        _validate_exact_keys(metadata, expected_keys, "Review Evidence metadata")
    else:
        raise ControlError("Evidence metadata kind must be run or review")
    evidence_directory = path.parts[len(expected_parent.parts)]
    expected_directory = "runs" if kind == "run" else "reviews"
    if evidence_directory != expected_directory:
        raise ControlError(
            f"Evidence kind {kind!r} must use the {expected_directory} directory"
        )
    _validate_metadata_common(metadata, path, feature_id)
    if kind == "run":
        _validate_run_metadata(metadata)
    else:
        _validate_review_metadata(metadata)

    report_path = Path(metadata["reportPath"])
    _require_existing_file(report_path, root, "Evidence Report")
    return metadata


def _manifest_path(root: Path, feature_id: str) -> Path:
    return (
        root
        / "docs"
        / "harness"
        / "features"
        / feature_id
        / "manifest.json"
    )


def _state_manifest_path(root: Path, manifest: dict[str, Any]) -> Path:
    if manifest["schemaVersion"] == 3:
        return _manifest_path(root, manifest["featureId"])
    return root / "docs" / "harness" / "features" / f"{manifest['featureId']}.json"


def _validate_manifest_location(
    path: Path,
    root: Path,
    feature_id: str,
    schema_version: int = 3,
) -> None:
    root = root.absolute()
    if path.is_absolute():
        try:
            relative = path.relative_to(root)
        except ValueError as error:
            raise ControlError(f"unsafe Feature Manifest path {path!s}") from error
    else:
        relative = path
    _safe_repository_path(relative, root, "Feature Manifest")
    expected = (
        _manifest_path(Path(), feature_id)
        if schema_version == 3
        else Path("docs") / "harness" / "features" / f"{feature_id}.json"
    )
    if relative != expected:
        raise ControlError(
            f"Feature Manifest path does not match Feature ID {feature_id}"
        )


def _required_review(manifest: dict[str, Any]) -> bool:
    return (
        manifest.get("workflowProfile", "FULL") in {"FULL", "LIGHTWEIGHT"}
        or manifest["control"]["reviewRequired"]
    )


def _profile_states(manifest: dict[str, Any]) -> set[str]:
    profile = manifest["workflowProfile"]
    table = TRANSITIONS["LIGHTWEIGHT" if profile == "FAST" else profile]
    states = set(table)
    for targets in table.values():
        states.update(targets)
    states.update({"BLOCKED", "DONE"})
    if profile == "FAST" and not manifest["control"]["reviewRequired"]:
        states.discard("APPROVED")
    return states


def _validate_previous_status(
    manifest: dict[str, Any], valid_states: set[str]
) -> None:
    status = manifest["status"]
    previous_status = manifest.get("previousStatus")
    if status == "BLOCKED":
        if (
            not isinstance(previous_status, str)
            or previous_status not in valid_states.difference({"BLOCKED", "DONE"})
        ):
            raise ControlError("BLOCKED requires a restorable previousStatus")
        return
    if status == "DONE":
        expected = "APPROVED" if _required_review(manifest) else "VERIFIED"
        if previous_status != expected:
            raise ControlError(f"DONE requires previousStatus {expected}")
        return
    if status == "INTENT":
        if previous_status not in {None, "BLOCKED"}:
            raise ControlError("invalid previousStatus for INTENT")
        return

    allowed_previous = {"BLOCKED"}
    for source in valid_states.difference({"BLOCKED", "DONE"}):
        if status in _transition_targets(manifest, source):
            allowed_previous.add(source)
    if previous_status not in allowed_previous:
        raise ControlError(f"invalid previousStatus for {status}")


def _evidence_metadata(
    manifest: dict[str, Any], root: Path
) -> dict[str, dict[str, Any]]:
    loaded: dict[str, dict[str, Any]] = {}
    for slot in ("red", "verify", "review"):
        value = manifest["control"]["evidence"][slot]
        if value is None:
            continue
        metadata = load_evidence_metadata(
            Path(value), root, manifest["featureId"]
        )
        if metadata["revision"] != manifest["revision"]:
            raise ControlError(f"Evidence Revision mismatch for {slot}")
        expected_kind = "review" if slot == "review" else "run"
        if metadata["kind"] != expected_kind:
            raise ControlError(f"Evidence kind mismatch for {slot}")
        if slot == "red" and metadata["gate"] != "RED":
            raise ControlError("Evidence Gate mismatch for red")
        if slot == "verify" and metadata["gate"] != "VERIFY":
            raise ControlError("Evidence Gate mismatch for verify")
        loaded[slot] = metadata
    return loaded


def _validate_verify_git_identity(
    root: Path,
    manifest: dict[str, Any],
    metadata: dict[str, Any],
) -> None:
    execution_tree = metadata.get("executionTree")
    if not isinstance(execution_tree, dict):
        raise ControlError("Verify Evidence requires execution tree identity")
    if execution_tree["checkedScopes"] != manifest["control"]["writeScopes"]:
        raise ControlError(
            "Verify Evidence executionTree.checkedScopes mismatch"
        )
    commit = metadata["sourceCommit"]
    _require_git_commit(root, commit, "provenance.implementationCommit")
    result = _run_git(root, "rev-parse", "--verify", f"{commit}^{{tree}}")
    expected_tree = result.stdout.strip().lower()
    if result.returncode != 0 or COMMIT_PATTERN.fullmatch(expected_tree) is None:
        raise ControlError(
            f"cannot resolve Git tree for Verify sourceCommit {commit}: "
            f"{result.stderr.strip()}"
        )
    if not _same_commit_id(execution_tree["sourceTree"], expected_tree):
        raise ControlError(
            "Verify Evidence executionTree.sourceTree does not match Git tree"
        )


def _validate_red_git_identity(
    root: Path,
    manifest: dict[str, Any],
    metadata: dict[str, Any],
) -> None:
    source_commit = metadata["sourceCommit"]
    base_commit = manifest["provenance"]["baseCommit"]
    _require_git_commit(root, base_commit, "provenance.baseCommit")
    _require_git_commit(root, source_commit, "RED Evidence sourceCommit")
    if not git_is_ancestor(root, base_commit, source_commit):
        raise ControlError(
            "RED Evidence sourceCommit is not reachable from provenance.baseCommit"
        )
    implementation_commit = manifest["provenance"]["implementationCommit"]
    if implementation_commit is None:
        return
    _require_git_commit(
        root, implementation_commit, "provenance.implementationCommit"
    )
    if not git_is_ancestor(root, source_commit, implementation_commit):
        raise ControlError(
            "RED Evidence sourceCommit is not an ancestor of implementationCommit"
        )


def _normalize_identity(value: str) -> str:
    return value.strip().lower()


def _git_commit_authors(root: Path, base: str, head: str) -> set[str]:
    result = _run_git(root, "log", "--format=%ae", f"{base}..{head}")
    if result.returncode != 0:
        raise ControlError(
            f"cannot list commit authors for {base}..{head}: {result.stderr.strip()}"
        )
    return {
        _normalize_identity(line)
        for line in result.stdout.splitlines()
        if line.strip()
    }


def _review_evidence_author(root: Path, report_path: str) -> str:
    result = _run_git(
        root, "log", "--diff-filter=A", "--format=%ae", "-1", "--", report_path
    )
    author = result.stdout.strip() if result.returncode == 0 else ""
    if not author:
        raise ControlError(
            f"cannot resolve Git author for review evidence {report_path}"
        )
    return _normalize_identity(author)


def _validate_review_git_identity(
    root: Path, manifest: dict[str, Any], review: dict[str, Any]
) -> None:
    # Git-authorship binding is opt-in via contractVersion 2; contractVersion 1
    # keeps the historical self-declared consistency check untouched.
    if manifest["control"].get("contractVersion") != 2:
        return
    implementation = manifest["provenance"]["implementationCommit"]
    if implementation is None:
        return
    base = manifest["provenance"]["baseCommit"]
    _require_git_commit(root, base, "provenance.baseCommit")
    _require_git_commit(root, implementation, "provenance.implementationCommit")
    implementation_authors = _git_commit_authors(root, base, implementation)
    declared = {_normalize_identity(item) for item in manifest["control"]["implementers"]}
    missing = sorted(implementation_authors.difference(declared))
    if missing:
        raise ControlError(
            f"control.implementers must cover Git implementation author {missing[0]}"
        )
    reviewer = _normalize_identity(review["reviewerId"])
    review_author = _review_evidence_author(root, review["reportPath"])
    if reviewer != review_author:
        raise ControlError(
            "reviewerId must match the Git author of the review evidence"
        )
    if review.get("schemaVersion") != 2:
        raise ControlError("contractVersion 2 requires Review Evidence schemaVersion 2")
    collaboration_mode = manifest["control"]["collaborationMode"]
    if review["collaborationMode"] != collaboration_mode:
        raise ControlError("Review Evidence collaborationMode mismatch")
    implementation_contexts = manifest["control"]["implementationContexts"]
    if review["implementationContexts"] != implementation_contexts:
        raise ControlError("Review Evidence implementationContexts mismatch")
    if review["reviewContextId"] in set(implementation_contexts):
        raise ControlError("review context participated in implementation")
    if (
        collaboration_mode == "TEAM"
        and reviewer in implementation_authors
    ):
        raise ControlError("reviewer participated in implementation")


def _validate_collaboration_policy_change(
    before_mode: str | None,
    after_mode: str,
    governance_owners: list[dict[str, Any]],
) -> None:
    if before_mode is None or before_mode == after_mode:
        return
    if before_mode == "TEAM" and after_mode == "SOLO":
        team_bound = any(
            owner["control"].get("contractVersion") == 2
            and owner["control"].get("collaborationMode") == "TEAM"
            and _has_completed_governance_bindings(owner)
            for owner in governance_owners
        )
        if not team_bound:
            raise ControlError(
                "TEAM to SOLO downgrade requires a completed TEAM-bound "
                "governance owner"
            )


def _validate_execution_completion(manifest: dict[str, Any]) -> None:
    execution = manifest.get("execution")
    if execution is None:
        return
    for task in execution["tasks"]:
        if task["required"] and task["status"] not in {"SUCCEEDED", "SKIPPED"}:
            raise ControlError("DONE requires successful required tasks")


def validate_state_invariants(
    manifest: dict[str, Any],
    path: Path,
    root: Path,
    phase: str,
    *,
    verify_git_root: Path | None = None,
) -> None:
    if phase not in PHASES:
        raise ControlError(f"invalid validation phase {phase!r}")
    validate_manifest_shape(manifest)
    if enforcement_mode(manifest) is not EnforcementMode.STRICT:
        return
    _validate_manifest_location(
        path, root, manifest["featureId"], manifest["schemaVersion"]
    )
    if (
        manifest["control"]["contractVersion"] == 2
        and manifest["status"] == "INTENT"
        and manifest["control"]["collaborationMode"]
        != load_collaboration_policy(root)
    ):
        raise ControlError(
            "new contractVersion 2 Feature collaborationMode must match "
            "docs/harness/policy.json"
        )

    status = manifest["status"]
    profile = manifest["workflowProfile"]
    valid_states = _profile_states(manifest)
    if status not in valid_states:
        raise ControlError(f"{status} state is not valid for {profile}")
    _validate_previous_status(manifest, valid_states)
    evidence = _evidence_metadata(manifest, root)
    implementation_commit = manifest["provenance"]["implementationCommit"]

    red = evidence.get("red")
    if (
        red is not None
        and verify_git_root is not None
        and _git_repository_available(verify_git_root)
    ):
        _validate_red_git_identity(verify_git_root, manifest, red)

    review = evidence.get("review")
    if review is not None:
        contract_version = manifest["control"]["contractVersion"]
        if contract_version == 2 and review["schemaVersion"] != 2:
            raise ControlError(
                "contractVersion 2 requires Review Evidence schemaVersion 2"
            )
        if contract_version == 1 and review["reviewerId"] in set(
            manifest["control"]["implementers"]
        ).union(review["implementationParticipants"]):
            raise ControlError("reviewer participated in implementation")
        if set(review["implementationParticipants"]) != set(
            manifest["control"]["implementers"]
        ):
            raise ControlError("Review implementation participants mismatch")
        if not _same_commit_id(review["reviewedCommit"], implementation_commit):
            raise ControlError("Review Evidence Commit mismatch")
        if (
            verify_git_root is not None
            and _git_repository_available(verify_git_root)
        ):
            _validate_review_git_identity(verify_git_root, manifest, review)

    verify = evidence.get("verify")
    if verify is not None and not _same_commit_id(
        verify["sourceCommit"], implementation_commit
    ):
        raise ControlError("Verify Evidence Commit mismatch")
    if verify is not None and verify["schemaVersion"] == 2:
        if verify["executionTree"]["checkedScopes"] != manifest["control"][
            "writeScopes"
        ]:
            raise ControlError(
                "Verify Evidence executionTree.checkedScopes mismatch"
            )
        if (
            verify_git_root is not None
            and status
            in {"VERIFIED", "APPROVED", "CHANGES_REQUIRED", "DONE"}
        ):
            _validate_verify_git_identity(verify_git_root, manifest, verify)
    if (
        status in {"VERIFIED", "APPROVED", "DONE"}
        and verify is not None
        and verify["schemaVersion"] != 2
    ):
        raise ControlError(
            f"{status} requires Verify Evidence schemaVersion 2 execution tree"
        )
    for slot in ("red", "verify"):
        run = evidence.get(slot)
        if run is not None and run["requiredTestClasses"] != manifest[
            "verification"
        ]["requiredTestClasses"]:
            raise ControlError(f"{slot} Required Test Classes mismatch")

    expected_latest_run = None
    if verify is not None:
        expected_latest_run = verify["reportPath"]
    elif "red" in evidence:
        expected_latest_run = evidence["red"]["reportPath"]
    if manifest["artifacts"]["latestRun"] != expected_latest_run:
        raise ControlError("artifacts.latestRun mismatch with Evidence Sidecar")
    expected_latest_review = review["reportPath"] if review is not None else None
    if manifest["artifacts"]["latestReview"] != expected_latest_review:
        raise ControlError("artifacts.latestReview mismatch with Evidence Sidecar")

    if status == "DONE":
        if manifest["blockers"]:
            raise ControlError("DONE requires no blockers")
        if _required_review(manifest) and (
            review is None or review["verdict"] != "APPROVED"
        ):
            raise ControlError("DONE requires approved review evidence")
        if verify is None or verify["status"] != "PASSED":
            raise ControlError("DONE requires passed verify evidence")
        if implementation_commit is None:
            raise ControlError("DONE requires implementationCommit")
        _validate_execution_completion(manifest)

    if status == "APPROVED" and (
        review is None or review["verdict"] != "APPROVED"
    ):
        raise ControlError("APPROVED requires approved review evidence")
    if status == "CHANGES_REQUIRED" and (
        review is None or review["verdict"] != "CHANGES_REQUIRED"
    ):
        raise ControlError("CHANGES_REQUIRED requires changes-required review evidence")
    if status in {"VERIFIED", "APPROVED", "CHANGES_REQUIRED", "DONE"} and (
        verify is None or verify["status"] != "PASSED"
    ):
        raise ControlError(f"{status} requires passed verify evidence")
    if status in {
        "IMPLEMENTED",
        "VERIFIED",
        "APPROVED",
        "CHANGES_REQUIRED",
        "DONE",
    } and implementation_commit is None:
        raise ControlError(f"{status} requires implementationCommit")
    if (
        manifest.get("workflowProfile", "FULL") == "FULL"
        and status
        in {
            "RED_CONFIRMED",
            "IMPLEMENTED",
            "VERIFIED",
            "APPROVED",
            "CHANGES_REQUIRED",
            "DONE",
        }
        and ("red" not in evidence or evidence["red"]["status"] != "PASSED")
    ):
        raise ControlError(f"{status} requires passed RED evidence")

    if status != "BLOCKED" and manifest["currentRole"] not in STATE_ROLES[status]:
        raise ControlError(
            f"current role is not allowed for state {status}: "
            f"{manifest['currentRole']}"
        )


def validate_feature(
    path: Path, root: Path, phase: str
) -> list[dict[str, str]]:
    manifest = load_manifest(path)
    validate_state_invariants(
        manifest, path, root, phase, verify_git_root=root
    )
    if enforcement_mode(manifest) is not EnforcementMode.STRICT:
        return []
    validate_feature_diff(manifest, root)
    validate_task_diffs(manifest, root)
    if phase == "verify" and manifest["status"] != "IMPLEMENTED":
        raise ControlError("verify phase requires IMPLEMENTED status")
    if phase == "review" and manifest["status"] != "VERIFIED":
        raise ControlError("review phase requires VERIFIED status")
    if phase == "complete":
        allowed = {"APPROVED"}
        if (
            manifest["workflowProfile"] == "FAST"
            and not _required_review(manifest)
        ):
            allowed.add("VERIFIED")
        if manifest["status"] not in allowed:
            raise ControlError("complete phase requires a completion-ready status")
    results: list[dict[str, str]] = []
    for slot in ("red", "verify", "review"):
        value = manifest["control"]["evidence"][slot]
        if value is None:
            continue
        metadata = load_evidence_metadata(Path(value), root, manifest["featureId"])
        results.append(
            {
                "kind": metadata["kind"],
                "path": value,
                "report": metadata["reportPath"],
            }
        )
    return results


def _transition_targets(manifest: dict[str, Any], source: str) -> set[str]:
    profile = manifest["workflowProfile"]
    if profile != "FAST":
        return set(TRANSITIONS[profile].get(source, set()))
    targets = set(TRANSITIONS["LIGHTWEIGHT"].get(source, set()))
    if source == "VERIFIED" and not manifest["control"]["reviewRequired"]:
        targets.discard("APPROVED")
        targets.add("DONE")
    return targets


def _validate_revision_invalidation(after: dict[str, Any]) -> None:
    values = {
        "control.evidence.red": after["control"]["evidence"]["red"],
        "control.evidence.verify": after["control"]["evidence"]["verify"],
        "control.evidence.review": after["control"]["evidence"]["review"],
        "provenance.implementationCommit": after["provenance"][
            "implementationCommit"
        ],
        "artifacts.latestRun": after["artifacts"]["latestRun"],
        "artifacts.latestReview": after["artifacts"]["latestReview"],
    }
    stale = next((label for label, value in values.items() if value is not None), None)
    if stale is not None:
        raise ControlError(f"Revision change must clear {stale}")


def _is_implementation_binding_edge(source: str, target: str) -> bool:
    return target == "IMPLEMENTED" and source in {
        "RED_CONFIRMED",
        "IMPLEMENTED",
        "CHANGES_REQUIRED",
        "CHANGE_READY",
    }


def _is_planning_rework_edge(source: str, target: str) -> bool:
    return source == "CHANGES_REQUIRED" and target in {
        "SPEC_READY",
        "TEST_READY",
        "CHANGE_READY",
    }


def _validate_implementation_identity_transition(
    before: dict[str, Any],
    after: dict[str, Any],
    revision_changed: bool,
) -> bool:
    if revision_changed:
        return False

    source = before["status"]
    target = after["status"]
    before_commit = before["provenance"]["implementationCommit"]
    after_commit = after["provenance"]["implementationCommit"]

    if target == "IMPLEMENTED" and source in {"RED_CONFIRMED", "CHANGE_READY"}:
        if before_commit is not None or after_commit is None:
            raise ControlError(
                f"{source} -> IMPLEMENTED must bind implementationCommit "
                "from null to a Git object"
            )
        return True

    if source == "CHANGES_REQUIRED" and target == "IMPLEMENTED":
        if before_commit is None or after_commit is None:
            raise ControlError(
                "CHANGES_REQUIRED -> IMPLEMENTED must replace implementationCommit"
            )
        if _same_commit_id(before_commit, after_commit):
            raise ControlError(
                "CHANGES_REQUIRED rework must bind a new implementationCommit"
            )
        return True

    if source == "IMPLEMENTED" and target == "IMPLEMENTED":
        if before_commit is None or after_commit is None:
            raise ControlError(
                "IMPLEMENTED retry must bind implementationCommit"
            )
        if _same_commit_id(before_commit, after_commit):
            raise ControlError(
                "IMPLEMENTED retry must bind a new implementationCommit"
            )
        return True

    if _is_planning_rework_edge(source, target):
        if after_commit is not None:
            raise ControlError(
                "CHANGES_REQUIRED planning rework must clear implementationCommit"
            )
        return False

    if not _same_commit_id(before_commit, after_commit):
        raise ControlError(
            "non-binding transition cannot change implementationCommit"
        )
    return False


def _validate_transition_implementation_binding(
    manifest: dict[str, Any], root: Path, transition_head: str | None
) -> None:
    implementation = manifest["provenance"]["implementationCommit"]
    base = manifest["provenance"]["baseCommit"]
    _require_git_commit(root, base, "provenance.baseCommit")
    _require_git_commit(root, implementation, "provenance.implementationCommit")
    if not git_is_ancestor(root, base, implementation):
        raise ControlError(
            "provenance.baseCommit is not an ancestor of implementationCommit"
        )
    if transition_head is not None:
        _require_git_commit(root, transition_head, "transition Head")
        if not git_is_ancestor(root, implementation, transition_head):
            raise ControlError(
                "bound implementationCommit is not reachable from transition Head"
            )
    validate_feature_diff(manifest, root)
    validate_task_diffs(manifest, root)


def _validate_rework_invalidation(
    before: dict[str, Any], after: dict[str, Any], root: Path
) -> None:
    target = after["status"]
    source = before["status"]
    if source != "CHANGES_REQUIRED" or not (
        _is_implementation_binding_edge(source, target)
        or _is_planning_rework_edge(source, target)
    ):
        return

    evidence = after["control"]["evidence"]
    if evidence["verify"] is not None or evidence["review"] is not None:
        raise ControlError("CHANGES_REQUIRED rework must clear Verify/Review Evidence")
    if after["artifacts"]["latestReview"] is not None:
        raise ControlError("CHANGES_REQUIRED rework must clear latest Review")

    if target == "IMPLEMENTED":
        red_path = evidence["red"]
        expected_latest_run = None
        if red_path is not None:
            red = load_evidence_metadata(
                Path(red_path), root, after["featureId"]
            )
            expected_latest_run = red["reportPath"]
        if after["artifacts"]["latestRun"] != expected_latest_run:
            raise ControlError("CHANGES_REQUIRED rework must clear stale latest Run")
        return

    if (
        evidence["red"] is not None
        or after["artifacts"]["latestRun"] is not None
    ):
        raise ControlError("CHANGES_REQUIRED planning rework must clear downstream state")


def _is_lower_profile_to_full_upgrade(
    before: dict[str, Any], after: dict[str, Any], revision_changed: bool
) -> bool:
    return (
        revision_changed
        and before["workflowProfile"] in {"FAST", "LIGHTWEIGHT"}
        and after["workflowProfile"] == "FULL"
    )


def validate_transition(
    before: dict[str, Any],
    after: dict[str, Any],
    root: Path,
    *,
    before_root: Path | None = None,
    after_root: Path | None = None,
    verify_git_root: Path | None = None,
    transition_head: str | None = None,
) -> None:
    validate_manifest_shape(before)
    validate_manifest_shape(after)
    if (
        enforcement_mode(before) is EnforcementMode.LEGACY_FROZEN
        or enforcement_mode(after) is EnforcementMode.LEGACY_FROZEN
    ):
        raise ControlError("legacy-frozen Feature cannot transition")
    if before["featureId"] != after["featureId"]:
        raise ControlError("transition cannot change featureId")
    if before["schemaVersion"] != after["schemaVersion"]:
        raise ControlError("transition cannot change schemaVersion")
    if after["revision"] < before["revision"] or after["revision"] > before[
        "revision"
    ] + 1:
        raise ControlError("transition Revision must stay current or increment by one")

    before_state_root = root if before_root is None else before_root
    after_state_root = root if after_root is None else after_root
    before_path = _state_manifest_path(before_state_root, before)
    after_path = _state_manifest_path(after_state_root, after)
    validate_state_invariants(
        before,
        before_path,
        before_state_root,
        "transition",
        verify_git_root=verify_git_root,
    )
    revision_changed = after["revision"] == before["revision"] + 1
    profile_changed = before["workflowProfile"] != after["workflowProfile"]
    profile_upgrade = _is_lower_profile_to_full_upgrade(
        before, after, revision_changed
    )
    if profile_changed and not profile_upgrade:
        raise ControlError(
            "Profile change requires an explicit lower-profile to FULL upgrade"
        )
    if revision_changed:
        _validate_revision_invalidation(after)
        if (
            after["control"]["contractVersion"] == 2
            and after["control"]["collaborationMode"]
            != load_collaboration_policy(after_state_root)
        ):
            raise ControlError(
                "new contractVersion 2 Revision collaborationMode must match "
                "docs/harness/policy.json"
            )
    else:
        semantic_fields = (
            "schemaVersion",
            "featureId",
            "workflowProfile",
            "verification",
            "execution",
        )
        for field in semantic_fields:
            if before.get(field) != after.get(field):
                raise ControlError(
                    f"transition changed {field} without Revision increment"
                )
        for field in (
            "contractVersion",
            "writeScopes",
            "reviewRequired",
            "implementers",
            "collaborationMode",
            "implementationContexts",
        ):
            if before["control"].get(field) != after["control"].get(field):
                raise ControlError(
                    f"transition changed control.{field} without Revision increment"
                )
        if before["control"].get("allowSelfReview") != after["control"].get(
            "allowSelfReview"
        ):
            raise ControlError(
                "transition changed control.allowSelfReview without Revision increment"
            )
        if not _same_commit_id(
            before["provenance"]["baseCommit"],
            after["provenance"]["baseCommit"],
        ):
            raise ControlError("transition changed baseCommit without Revision increment")
        if before["artifacts"]["plan"] != after["artifacts"]["plan"]:
            raise ControlError("transition changed plan without Revision increment")

    source = before["status"]
    target = after["status"]
    if profile_upgrade:
        if source != "CHANGES_REQUIRED" or target not in {
            "SPEC_READY",
            "TEST_READY",
        }:
            raise ControlError(
                "Profile upgrade must return to SPEC_READY or TEST_READY"
            )
    elif source == "BLOCKED":
        if target != before["previousStatus"]:
            raise ControlError("BLOCKED can only restore previousStatus")
    elif target not in _transition_targets(before, source):
        raise ControlError(
            f"illegal {before['workflowProfile']} transition {source} -> {target}"
        )
    if after.get("previousStatus") != source:
        raise ControlError("transition previousStatus must equal source status")
    _validate_rework_invalidation(before, after, after_state_root)
    binding_edge = _validate_implementation_identity_transition(
        before, after, revision_changed
    )
    validate_state_invariants(
        after,
        after_path,
        after_state_root,
        "transition",
        verify_git_root=verify_git_root,
    )
    if binding_edge and verify_git_root is not None:
        _validate_transition_implementation_binding(
            after, verify_git_root, transition_head
        )


def _is_pre_control_active_v3(manifest: dict[str, Any]) -> bool:
    return (
        manifest.get("schemaVersion") == 3
        and "control" not in manifest
        and manifest.get("status") != "DONE"
    )


def _validate_pre_control_active_v3_shape(
    manifest: dict[str, Any], path: Path
) -> None:
    if not _is_pre_control_active_v3(manifest):
        raise ControlError("Base is not a pre-control active schema-v3 Feature")
    validate_manifest(manifest, path)
    _validate_positive_revision(manifest.get("revision"))
    profile = manifest.get("workflowProfile", "FULL")
    if profile not in PROFILES:
        raise ControlError(f"invalid workflowProfile {profile!r}")
    _validate_feature_status(manifest.get("status"), manifest.get("previousStatus"))
    _validate_role(manifest.get("currentRole"), manifest["status"])
    if not isinstance(manifest.get("blockers"), list):
        raise ControlError("blockers must be a list")
    provenance = manifest.get("provenance")
    _validate_exact_keys(provenance, PROVENANCE_KEYS, "provenance")
    for field in PROVENANCE_KEYS:
        value = provenance[field]
        if value is not None and (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-fA-F]{7,40}", value) is None
        ):
            raise ControlError(
                f"pre-control provenance.{field} must be a Git commit prefix or null"
            )
    verification = manifest.get("verification")
    if not isinstance(verification, dict):
        raise ControlError("verification must be an object")
    _validate_string_list(
        verification.get("requiredHarnessTasks"),
        "verification.requiredHarnessTasks",
    )
    _validate_string_list(
        verification.get("requiredTestClasses"),
        "verification.requiredTestClasses",
    )


def _resolve_pre_control_commit(root: Path, value: str, label: str) -> str:
    result = _run_git(root, "rev-parse", "--verify", f"{value}^{{commit}}")
    resolved = result.stdout.strip().lower()
    if result.returncode != 0 or COMMIT_PATTERN.fullmatch(resolved) is None:
        raise ControlError(f"{label} does not resolve to a Git commit: {value}")
    return resolved


def _validate_pre_control_active_v3_migration(
    before: dict[str, Any],
    after: dict[str, Any],
    root: Path,
    *,
    before_root: Path,
    after_root: Path,
) -> None:
    before_path = _state_manifest_path(before_root, before)
    after_path = _state_manifest_path(after_root, after)
    _validate_pre_control_active_v3_shape(before, before_path)
    validate_state_invariants(
        after,
        after_path,
        after_root,
        "transition",
        verify_git_root=root,
    )

    mutable_top_level = {
        "control",
        "status",
        "previousStatus",
        "currentRole",
        "currentRoleDisplayName",
        "artifacts",
        "provenance",
        "verification",
        "blockers",
    }
    for field in sorted(set(before).union(after).difference(mutable_top_level)):
        if before.get(field) != after.get(field):
            raise ControlError(f"pre-control migration changed {field}")

    for field in (
        "schemaVersion",
        "featureId",
        "displayName",
        "revision",
        "workflowProfile",
        "execution",
    ):
        if before.get(field) != after.get(field):
            raise ControlError(f"pre-control migration changed {field}")
    if before["artifacts"].get("plan") != after["artifacts"].get("plan"):
        raise ControlError("pre-control migration changed artifacts.plan")
    if after["artifacts"].get("latestRun") is not None:
        raise ControlError("pre-control migration must clear artifacts.latestRun")
    if after["artifacts"].get("latestReview") is not None:
        raise ControlError("pre-control migration must clear artifacts.latestReview")
    if any(after["control"]["evidence"].values()):
        raise ControlError("pre-control migration must clear all strict Evidence")

    for field in ("requiredHarnessTasks", "requiredTestClasses"):
        if before["verification"].get(field) != after["verification"].get(field):
            raise ControlError(
                f"pre-control migration changed verification.{field}"
            )

    before_verification = before["verification"]
    after_verification = after["verification"]
    ui_exception = (
        after["status"] == "BLOCKED"
        and after_verification["uiChange"] is True
        and after_verification["screenshotPlan"] is None
        and after_verification["screenshotRunId"] is None
        and any(
            isinstance(blocker, str)
            and blocker.startswith("MISSING_SCREENSHOT_BINDING:")
            for blocker in after.get("blockers", [])
        )
    )
    optional_fields = ("uiChange", "screenshotPlan", "screenshotRunId")
    if any(field in before_verification for field in optional_fields):
        if before_verification.get("uiChange") is True and ui_exception:
            if after_verification["uiChange"] is not True:
                raise ControlError(
                    "pre-control migration cannot clear verification.uiChange"
                )
        else:
            for field in optional_fields:
                if before_verification.get(field) != after_verification[field]:
                    raise ControlError(
                        f"pre-control migration changed verification.{field}"
                    )
    elif after_verification["uiChange"] is True and not ui_exception:
        raise ControlError(
            "pre-control migration may infer UI only for the exact BLOCKED "
            "MISSING_SCREENSHOT_BINDING exception"
        )

    source_status = before["status"]
    target_status = after["status"]
    if target_status == source_status:
        if after.get("previousStatus") != before.get("previousStatus"):
            raise ControlError(
                "same-state pre-control migration changed previousStatus"
            )
        if after.get("currentRole") != before.get("currentRole"):
            raise ControlError("same-state pre-control migration changed currentRole")
    elif target_status == "BLOCKED":
        if after.get("previousStatus") != source_status:
            raise ControlError(
                "BLOCKED pre-control migration must preserve source status"
            )
        if after.get("currentRole") != "workflow-coordinator":
            raise ControlError(
                "BLOCKED pre-control migration requires workflow-coordinator"
            )
        blockers = after.get("blockers")
        if not blockers or not all(
            isinstance(blocker, str) and blocker.strip() for blocker in blockers
        ):
            raise ControlError(
                "BLOCKED pre-control migration requires explicit blockers"
            )
    else:
        raise ControlError(
            f"pre-control migration cannot advance {source_status} to {target_status}"
        )

    after_provenance = after["provenance"]
    _require_git_commit(
        root, after_provenance["baseCommit"], "pre-control migration baseCommit"
    )
    for field in PROVENANCE_KEYS:
        before_value = before["provenance"][field]
        after_value = after_provenance[field]
        if before_value is not None:
            resolved = _resolve_pre_control_commit(
                root, before_value, f"pre-control provenance.{field}"
            )
            if not _same_commit_id(after_value, resolved):
                raise ControlError(
                    f"pre-control migration changed provenance.{field} identity"
                )
    if (
        before["provenance"]["implementationCommit"] is None
        and after_provenance["implementationCommit"] is not None
        and target_status != "BLOCKED"
    ):
        raise ControlError(
            "pre-control migration may add implementationCommit only when BLOCKED"
        )
    if after_provenance["implementationCommit"] is not None:
        _require_git_commit(
            root,
            after_provenance["implementationCommit"],
            "pre-control migration implementationCommit",
        )
        if not git_is_ancestor(
            root,
            after_provenance["baseCommit"],
            after_provenance["implementationCommit"],
        ):
            raise ControlError(
                "pre-control migration baseCommit is not an ancestor of implementationCommit"
            )
        validate_feature_diff(after, root)

    try:
        validate_manifest_declaration(
            after,
            after_path,
            after_root,
            structure_only=True,
        )
    except ScreenshotValidationError as error:
        raise ControlError(
            f"invalid pre-control migration screenshot declaration: {error}"
        ) from error


def _manifest_reference(path: str) -> tuple[str, str] | None:
    parts = PurePosixPath(path).parts
    if parts[:3] != ("docs", "harness", "features"):
        return None
    layout: str
    if len(parts) == 5 and parts[4] == "manifest.json":
        feature_id = parts[3]
        layout = "bundle"
    elif len(parts) == 4 and parts[3].endswith(".json"):
        feature_id = parts[3].removesuffix(".json")
        layout = "flat"
    else:
        return None
    if FEATURE_ID_PATTERN.fullmatch(feature_id) is None:
        raise ControlError(f"invalid changed Feature Manifest path {path!r}")
    return feature_id, layout


def _is_canonical_bundle_evidence_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    if (
        len(parts) < 7
        or parts[:3] != ("docs", "harness", "features")
        or parts[4] != "evidence"
    ):
        return False
    if parts[5] in {"runs", "reviews"}:
        return len(parts) == 7
    if parts[5] == "screenshots":
        return len(parts) >= 8
    return False


def _is_append_only_evidence_path(path: str) -> bool:
    if _is_canonical_bundle_evidence_path(path):
        return True
    parts = PurePosixPath(path).parts
    return len(parts) >= 4 and parts[:3] in {
        ("docs", "harness", "runs"),
        ("docs", "harness", "reviews"),
        ("docs", "harness", "screenshots"),
    }


def _revision_bound_bundle_artifact(path: str) -> str | None:
    parts = PurePosixPath(path).parts
    if len(parts) < 5 or parts[:3] != ("docs", "harness", "features"):
        return None
    feature_id = parts[3]
    if FEATURE_ID_PATTERN.fullmatch(feature_id) is None:
        raise ControlError(f"invalid Feature Bundle path {path!r}")
    if _is_canonical_bundle_evidence_path(path) or (
        len(parts) == 5 and parts[4] == "manifest.json"
    ):
        return None
    return feature_id


def _validate_bundle_artifact_structure(
    manifest: dict[str, Any], snapshot_root: Path
) -> None:
    plan_path = snapshot_root / manifest["artifacts"]["plan"]
    try:
        validate_plan_document(plan_path, snapshot_root)
    except HarnessError as error:
        raise ControlError(f"invalid Feature Plan: {error}") from error
    try:
        validate_manifest_declaration(
            manifest,
            _state_manifest_path(snapshot_root, manifest),
            snapshot_root,
            structure_only=True,
        )
    except ScreenshotValidationError as error:
        raise ControlError(
            f"invalid Feature screenshot plan declaration: {error}"
        ) from error


def _validate_canonical_new_manifest(
    manifest: dict[str, Any], root: Path, base: str, head: str
) -> None:
    evidence = manifest["control"]["evidence"]
    if manifest["status"] == "INTENT":
        if manifest["revision"] != 1:
            raise ControlError("canonical new Feature INTENT requires revision 1")
        if manifest.get("previousStatus") is not None:
            raise ControlError(
                "canonical new Feature INTENT requires previousStatus null"
            )
        if not _same_commit_id(manifest["provenance"]["baseCommit"], base):
            raise ControlError(
                "canonical new Feature INTENT baseCommit must equal CI base"
            )
        if manifest["provenance"]["implementationCommit"] is not None:
            raise ControlError(
                "canonical new Feature INTENT requires implementationCommit null"
            )
        if (
            any(evidence[slot] is not None for slot in ("red", "verify", "review"))
            or manifest["artifacts"]["latestRun"] is not None
            or manifest["artifacts"]["latestReview"] is not None
        ):
            raise ControlError(
                "canonical new Feature INTENT requires all Evidence and latest "
                "artifact bindings to be null"
            )
        if manifest["verification"]["screenshotRunId"] is not None:
            raise ControlError(
                "canonical new Feature INTENT requires screenshotRunId null"
            )
        if manifest["blockers"]:
            raise ControlError("canonical new Feature INTENT requires no blockers")
        return

    if manifest["status"] != "DONE":
        raise ControlError(
            "new Feature Manifest must be canonical revision 1 INTENT or a "
            "completed strict import in DONE"
        )
    if not _same_commit_id(manifest["provenance"]["baseCommit"], base):
        raise ControlError("completed strict import Feature base must equal CI base")
    implementation = manifest["provenance"]["implementationCommit"]
    if implementation is None:
        raise ControlError("completed strict import requires implementationCommit")
    _require_git_commit(
        root, implementation, "completed import implementationCommit"
    )
    if not git_is_ancestor(root, implementation, head):
        raise ControlError(
            "completed import implementationCommit must be an ancestor of CI head"
        )
    if not all(evidence[slot] is not None for slot in ("red", "verify", "review")):
        raise ControlError(
            "completed strict import requires current RED, Verify and Review Evidence"
        )
    validate_feature_diff(manifest, root)
    validate_task_diffs(manifest, root)


def _validate_revision_bound_bundle_changes(
    artifacts_by_feature: dict[str, list[str]],
    manifest_versions: dict[
        str, tuple[dict[str, Any] | None, dict[str, Any], Path]
    ],
) -> None:
    planning_states = {
        "INTENT",
        "REQUEST_READY",
        "SPEC_READY",
        "TEST_READY",
        "CHANGE_READY",
    }
    for feature_id, paths in sorted(artifacts_by_feature.items()):
        version = manifest_versions.get(feature_id)
        if version is None:
            raise ControlError(
                f"revision-bound bundle artifact {paths[0]!r} changed without "
                "its Feature Manifest"
            )
        before, after, after_root = version
        if before is not None and (
            after["revision"] != before["revision"] + 1
            or after["status"] not in planning_states
        ):
            raise ControlError(
                f"revision-bound bundle artifact {paths[0]!r} requires a "
                "revisioned planning or rework transition"
            )
        _validate_bundle_artifact_structure(after, after_root)


def _git_range_commit_parents(
    root: Path, base: str, head: str
) -> list[tuple[str, list[str]]]:
    result = _run_git(
        root,
        "rev-list",
        "--reverse",
        "--topo-order",
        "--parents",
        f"{base}..{head}",
    )
    if result.returncode != 0:
        raise ControlError(
            f"Git history lookup failed for {base}..{head}: {result.stderr.strip()}"
        )
    history: list[tuple[str, list[str]]] = []
    for line in result.stdout.splitlines():
        fields = line.split()
        if not fields or any(COMMIT_PATTERN.fullmatch(field) is None for field in fields):
            raise ControlError(f"Git history lookup returned invalid data for {base}..{head}")
        history.append((fields[0], fields[1:]))
    return history


def _validate_append_only_history(root: Path, base: str, head: str) -> None:
    for commit, parents in _git_range_commit_parents(root, base, head):
        for parent in parents:
            for entry in _git_diff_entries(root, parent, commit):
                if (
                    entry.status[0] not in {"A", "C"}
                    and entry.old_path is not None
                    and _is_append_only_evidence_path(entry.old_path)
                ):
                    raise ControlError(
                        "append-only Harness Evidence was changed in Git history "
                        f"at {commit}: {entry.old_path}"
                    )


def _git_snapshot_file(
    root: Path, commit: str, path: str
) -> tuple[str, GitObjectEntry]:
    normalized = _normalize_git_path(path)
    entry = _git_object_entry(root, commit, normalized)
    if entry is None:
        raise ControlError(
            f"Git snapshot file does not exist at {commit}:{normalized}"
        )
    if entry.mode == "120000":
        raise ControlError(
            f"Git snapshot artifact must not be a symbolic link: {normalized}"
        )
    if entry.kind != "blob" or entry.mode not in {"100644", "100755"}:
        raise ControlError(
            f"Git snapshot artifact must be a regular file: {normalized}"
        )
    result = _run_git(root, "show", f"{commit}:{normalized}")
    if result.returncode != 0:
        raise ControlError(
            f"Git snapshot file does not exist at {commit}:{normalized}: "
            f"{result.stderr.strip()}"
        )
    return result.stdout, entry


def _git_file_text(root: Path, commit: str, path: str) -> str:
    return _git_snapshot_file(root, commit, path)[0]


def _git_json_object(root: Path, commit: str, path: str, label: str) -> dict[str, Any]:
    try:
        value = json.loads(_git_file_text(root, commit, path))
    except json.JSONDecodeError as error:
        raise ControlError(f"invalid {label} JSON at {commit}:{path}") from error
    if not isinstance(value, dict):
        raise ControlError(f"{label} at {commit}:{path} must be an object")
    return value


def _write_snapshot_file(
    snapshot_root: Path, path: str, content: str, mode: str
) -> None:
    normalized = _normalize_git_path(path)
    destination = snapshot_root.joinpath(*PurePosixPath(normalized).parts)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    destination.chmod(0o755 if mode == "100755" else 0o644)


def _manifest_snapshot(
    root: Path,
    commit: str,
    manifest_path: str,
    manifest: dict[str, Any],
    *,
    allow_pre_control_active: bool = False,
) -> tuple[tempfile.TemporaryDirectory, Path]:
    if allow_pre_control_active and _is_pre_control_active_v3(manifest):
        _validate_pre_control_active_v3_shape(manifest, Path(manifest_path))
    else:
        validate_manifest_shape(manifest, Path(manifest_path))
    temporary_directory = tempfile.TemporaryDirectory()
    snapshot_root = Path(temporary_directory.name)
    try:
        manifest_text, manifest_entry = _git_snapshot_file(
            root, commit, manifest_path
        )
        _write_snapshot_file(
            snapshot_root,
            manifest_path,
            manifest_text,
            manifest_entry.mode,
        )
        if (
            not _is_pre_control_active_v3(manifest)
            and enforcement_mode(manifest) is EnforcementMode.STRICT
        ):
            if manifest["control"]["contractVersion"] == 2:
                policy_path = "docs/harness/policy.json"
                policy_text, policy_entry = _git_snapshot_file(
                    root, commit, policy_path
                )
                _write_snapshot_file(
                    snapshot_root,
                    policy_path,
                    policy_text,
                    policy_entry.mode,
                )
            referenced_artifacts = [manifest["artifacts"]["plan"]]
            screenshot_plan = manifest["verification"]["screenshotPlan"]
            if screenshot_plan is not None:
                referenced_artifacts.append(screenshot_plan)
            for artifact_path in referenced_artifacts:
                artifact_text, artifact_entry = _git_snapshot_file(
                    root, commit, artifact_path
                )
                _write_snapshot_file(
                    snapshot_root,
                    artifact_path,
                    artifact_text,
                    artifact_entry.mode,
                )
            for evidence_path in manifest["control"]["evidence"].values():
                if evidence_path is None:
                    continue
                sidecar_text, sidecar_entry = _git_snapshot_file(
                    root, commit, evidence_path
                )
                _write_snapshot_file(
                    snapshot_root,
                    evidence_path,
                    sidecar_text,
                    sidecar_entry.mode,
                )
                try:
                    metadata = json.loads(sidecar_text)
                except json.JSONDecodeError:
                    continue
                if not isinstance(metadata, dict):
                    continue
                report_path = metadata.get("reportPath")
                if isinstance(report_path, str):
                    report_text, report_entry = _git_snapshot_file(
                        root, commit, report_path
                    )
                    _write_snapshot_file(
                        snapshot_root,
                        report_path,
                        report_text,
                        report_entry.mode,
                    )
        return temporary_directory, snapshot_root
    except Exception:
        temporary_directory.cleanup()
        raise


def _has_completed_governance_bindings(manifest: dict[str, Any]) -> bool:
    if (
        enforcement_mode(manifest) is not EnforcementMode.STRICT
        or manifest["workflowProfile"] != "FULL"
        or manifest["status"] != "DONE"
    ):
        return False
    evidence = manifest["control"]["evidence"]
    return all(evidence[slot] is not None for slot in ("red", "verify", "review"))


def _validate_governance_owner(
    root: Path,
    manifest: dict[str, Any],
    governance_paths: list[str],
    head: str,
) -> None:
    implementation = manifest["provenance"]["implementationCommit"]
    validate_feature_diff(manifest, root)
    validate_task_diffs(manifest, root)
    if not git_is_ancestor(root, implementation, head):
        raise ControlError(
            "governance owner implementationCommit is not an ancestor of CI head"
        )

    feature_paths = set(
        _git_scope_paths(
            root,
            manifest["provenance"]["baseCommit"],
            implementation,
        )
    )
    for path in governance_paths:
        if path not in feature_paths:
            raise ControlError(
                f"governance path {path!r} is not present in Feature implementation diff"
            )
        implementation_entry = _git_object_entry(root, implementation, path)
        head_entry = _git_object_entry(root, head, path)
        same_identity = implementation_entry is None and head_entry is None
        if implementation_entry is not None and head_entry is not None:
            same_identity = (
                implementation_entry.mode == head_entry.mode
                and _same_commit_id(
                    implementation_entry.object_id, head_entry.object_id
                )
            )
        if not same_identity:
            raise ControlError(
                f"governance path {path!r} at CI head differs from implementationCommit"
            )


def _validate_transition_chain(
    root: Path,
    manifest_path: str,
    base: str,
    head: str,
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    before_root: Path,
    after_root: Path,
) -> None:
    # A single PR may legally advance a Feature through several adjacent status
    # edges. Validate every per-commit transition instead of only base -> head,
    # so multi-edge branches pass while any illegal edge is still rejected.
    result = _run_git(
        root, "rev-list", "--reverse", f"{base}..{head}", "--", manifest_path
    )
    if result.returncode != 0:
        raise ControlError(
            f"Git history lookup failed for {manifest_path}: {result.stderr.strip()}"
        )
    commits = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    steps: list[tuple[dict[str, Any], Path]] = [(before, before_root)]
    snapshots: list[tempfile.TemporaryDirectory] = []
    try:
        for commit in commits:
            if commit == head:
                version, version_root = after, after_root
            else:
                version = _git_json_object(
                    root, commit, manifest_path, "Feature Manifest"
                )
                directory, version_root = _manifest_snapshot(
                    root, commit, manifest_path, version
                )
                snapshots.append(directory)
            steps.append((version, version_root))
        for (previous, previous_root), (following, following_root) in zip(
            steps, steps[1:]
        ):
            validate_transition(
                previous,
                following,
                root,
                before_root=previous_root,
                after_root=following_root,
                verify_git_root=root,
                transition_head=head,
            )
    finally:
        for directory in reversed(snapshots):
            directory.cleanup()


def validate_ci_range(root: Path, base: str, head: str) -> dict[str, Any]:
    root = root.resolve()
    base = _canonical_required_commit(base, "CI base commit")
    head = _canonical_required_commit(head, "CI head commit")
    _require_git_commit(root, base, "CI base commit")
    _require_git_commit(root, head, "CI head commit")
    if not git_is_ancestor(root, base, head):
        raise ControlError("CI base commit is not an ancestor of head commit")

    policy_path = "docs/harness/policy.json"
    head_policy_mode = validate_collaboration_policy(
        _git_json_object(root, head, policy_path, "collaboration policy")
    )
    base_policy_entry = _git_object_entry(root, base, policy_path)
    base_policy_mode = (
        None
        if base_policy_entry is None
        else validate_collaboration_policy(
            _git_json_object(root, base, policy_path, "collaboration policy")
        )
    )

    _validate_append_only_history(root, base, head)
    entries = _git_diff_entries(root, base, head)
    for entry in entries:
        if entry.status[0] in {"U", "X", "B"}:
            raise ControlError(f"unsupported Git diff status {entry.status!r}")
        if (
            entry.status[0] not in {"A", "C"}
            and entry.old_path is not None
            and _is_append_only_evidence_path(entry.old_path)
        ):
            raise ControlError(
                f"append-only Harness Evidence was changed: {entry.old_path}"
            )

    changed_paths = _git_scope_paths(root, base, head)
    artifacts_by_feature: dict[str, list[str]] = {}
    for changed_path in changed_paths:
        feature_id = _revision_bound_bundle_artifact(changed_path)
        if feature_id is not None:
            artifacts_by_feature.setdefault(feature_id, []).append(changed_path)
    governance_paths = sorted(
        path for path in changed_paths if is_harness_governance_path(path)
    )
    changed_manifest_paths: list[str] = []
    head_manifests: list[dict[str, Any]] = []
    manifest_versions: dict[
        str, tuple[dict[str, Any] | None, dict[str, Any], Path]
    ] = {}
    snapshot_directories: list[tempfile.TemporaryDirectory] = []
    try:
        for entry in entries:
            old_reference = (
                _manifest_reference(entry.old_path)
                if entry.old_path is not None
                else None
            )
            new_reference = (
                _manifest_reference(entry.new_path)
                if entry.new_path is not None
                else None
            )
            if old_reference is None and new_reference is None:
                continue
            if entry.status[0] == "R":
                raise ControlError(
                    f"Feature Manifest was renamed from {entry.old_path!r} "
                    f"to {entry.new_path!r}"
                )
            if entry.status[0] == "D" or (
                old_reference is not None and entry.new_path is None
            ):
                raise ControlError(f"Feature Manifest was deleted: {entry.old_path}")

            manifest_path = entry.new_path
            if manifest_path is None or new_reference is None:
                raise ControlError("changed Feature Manifest has no Head path")
            if entry.status[0] in {"A", "C"} and new_reference[1] == "flat":
                raise ControlError(
                    f"new flat Feature Manifest is not allowed: {manifest_path}"
                )
            changed_manifest_paths.append(manifest_path)
            after = _git_json_object(
                root, head, manifest_path, "Feature Manifest"
            )
            before: dict[str, Any] | None = None
            if old_reference is not None and entry.status[0] not in {"A", "C"}:
                before = _git_json_object(
                    root, base, manifest_path, "Feature Manifest"
                )
                if new_reference[1] == "flat" and (
                    enforcement_mode(before) is EnforcementMode.LEGACY_FROZEN
                    or enforcement_mode(after) is EnforcementMode.LEGACY_FROZEN
                ):
                    raise ControlError(
                        f"legacy-frozen flat Feature Manifest cannot change: {manifest_path}"
                    )
            after_directory, after_root = _manifest_snapshot(
                root, head, manifest_path, after
            )
            snapshot_directories.append(after_directory)

            if entry.status[0] in {"A", "C"} or old_reference is None:
                if enforcement_mode(after) is not EnforcementMode.STRICT:
                    raise ControlError(
                        f"new Feature Manifest must be strict: {manifest_path}"
                    )
                validate_state_invariants(
                    after,
                    _state_manifest_path(after_root, after),
                    after_root,
                    "transition",
                    verify_git_root=root,
                )
                if (
                    after["control"].get("contractVersion") == 2
                    and after["control"]["collaborationMode"]
                    != head_policy_mode
                ):
                    raise ControlError(
                        "new contractVersion 2 Feature collaborationMode must match "
                        "the CI Head collaboration policy"
                    )
                _validate_canonical_new_manifest(after, root, base, head)
                manifest_versions[after["featureId"]] = (
                    None,
                    after,
                    after_root,
                )
                head_manifests.append(after)
                continue

            if before is None:
                raise ControlError("changed Feature Manifest has no Base version")
            before_directory, before_root = _manifest_snapshot(
                root,
                base,
                manifest_path,
                before,
                allow_pre_control_active=True,
            )
            snapshot_directories.append(before_directory)
            try:
                if _is_pre_control_active_v3(before):
                    _validate_pre_control_active_v3_migration(
                        before,
                        after,
                        root,
                        before_root=before_root,
                        after_root=after_root,
                    )
                else:
                    _validate_transition_chain(
                        root,
                        manifest_path,
                        base,
                        head,
                        before,
                        after,
                        before_root=before_root,
                        after_root=after_root,
                    )
            except (ControlError, HarnessError, OSError, ValueError) as error:
                raise ControlError(
                    f"illegal Git transition for {manifest_path}: {error}"
                ) from error
            manifest_versions[after["featureId"]] = (
                before,
                after,
                after_root,
            )
            head_manifests.append(after)

        _validate_revision_bound_bundle_changes(
            artifacts_by_feature, manifest_versions
        )

        governance_owners: list[str] = []
        governance_owner_manifests: list[dict[str, Any]] = []
        governance_owner_errors: list[ControlError] = []
        if governance_paths:
            for manifest in head_manifests:
                if not _has_completed_governance_bindings(manifest):
                    continue
                if all(
                    scope_is_allowed(path, manifest["control"]["writeScopes"])
                    for path in governance_paths
                ):
                    try:
                        _validate_governance_owner(
                            root, manifest, governance_paths, head
                        )
                    except ControlError as error:
                        governance_owner_errors.append(error)
                    else:
                        governance_owners.append(manifest["featureId"])
                        governance_owner_manifests.append(manifest)
            if not governance_owners:
                if governance_owner_errors:
                    raise governance_owner_errors[0]
                completed_full = any(
                    _has_completed_governance_bindings(manifest)
                    for manifest in head_manifests
                )
                if completed_full:
                    raise ControlError(
                        "Harness governance paths are outside the changed strict "
                        "FULL Feature control.writeScopes"
                    )
                if head_manifests:
                    raise ControlError(
                        "Harness governance changes require a completed strict FULL "
                        "Feature with current RED, Verify and Review bindings"
                    )
                raise ControlError(
                    "Harness governance changes require a changed completed strict "
                    "FULL Feature"
                )

        _validate_collaboration_policy_change(
            base_policy_mode,
            head_policy_mode,
            governance_owner_manifests,
        )

        return {
            "base": base,
            "head": head,
            "changedManifests": sorted(changed_manifest_paths),
            "governancePaths": governance_paths,
            "governanceOwners": sorted(governance_owners),
        }
    finally:
        for directory in reversed(snapshot_directories):
            directory.cleanup()


def _repository_root_from_manifest(path: Path) -> Path:
    path = path.absolute()
    if path.name != "manifest.json" or len(path.parents) < 5:
        raise ControlError(f"invalid Feature Manifest path: {path}")
    root = path.parents[4]
    _validate_manifest_location(path, root, path.parent.name)
    expected = _manifest_path(root, path.parent.name).absolute()
    if expected != path:
        raise ControlError(f"invalid Feature Manifest path: {path}")
    return root


def _relative_evidence_path(path: Path, root: Path) -> Path:
    if not path.is_absolute():
        return path
    try:
        return path.resolve().relative_to(root.resolve())
    except ValueError as error:
        raise ControlError(f"unsafe Evidence path {path!s}") from error


def _attach_transition_evidence(
    candidate: dict[str, Any], target: str, evidence: Path | None, root: Path
) -> None:
    required: tuple[str, str, str] | None = None
    if target == "RED_CONFIRMED":
        required = ("red", "run", "RED")
    elif target == "VERIFIED":
        required = ("verify", "run", "VERIFY")
    elif target == "APPROVED":
        required = ("review", "review", "APPROVED")
    elif target == "CHANGES_REQUIRED":
        required = ("review", "review", "CHANGES_REQUIRED")

    if required is None:
        if evidence is not None:
            raise ControlError(f"transition to {target} does not accept Evidence")
        return
    if evidence is None:
        raise ControlError(f"transition to {target} requires Evidence")
    relative = _relative_evidence_path(evidence, root)
    metadata = load_evidence_metadata(relative, root, candidate["featureId"])
    slot, kind, gate_or_verdict = required
    if metadata["kind"] != kind:
        raise ControlError(f"transition to {target} received wrong Evidence kind")
    actual = metadata["gate"] if kind == "run" else metadata["verdict"]
    if actual != gate_or_verdict:
        raise ControlError(f"transition to {target} received mismatched Evidence")
    if kind == "run" and metadata["status"] != "PASSED":
        raise ControlError(f"transition to {target} requires passed Evidence")
    if target == "VERIFIED":
        if metadata["schemaVersion"] != 2:
            raise ControlError(
                "transition to VERIFIED requires Verify Evidence schemaVersion 2"
            )
        _validate_verify_git_identity(root, candidate, metadata)
    candidate["control"]["evidence"][slot] = relative.as_posix()
    if slot in {"red", "verify"}:
        candidate["artifacts"]["latestRun"] = metadata["reportPath"]
    else:
        candidate["artifacts"]["latestReview"] = metadata["reportPath"]


def _clear_rework_evidence(candidate: dict[str, Any], root: Path) -> None:
    candidate["control"]["evidence"]["verify"] = None
    candidate["control"]["evidence"]["review"] = None
    candidate["artifacts"]["latestReview"] = None
    red_path = candidate["control"]["evidence"]["red"]
    if red_path is None:
        candidate["artifacts"]["latestRun"] = None
    else:
        red = load_evidence_metadata(Path(red_path), root, candidate["featureId"])
        candidate["artifacts"]["latestRun"] = red["reportPath"]


def _read_manifest_at(
    bundle_descriptor: int,
) -> tuple[dict[str, Any], bytes, tuple[int, int]]:
    try:
        descriptor = os.open(
            "manifest.json",
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=bundle_descriptor,
        )
    except OSError as error:
        raise ControlError(
            "Feature Manifest is missing, invalid, or a symbolic link"
        ) from error
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise ControlError("Feature Manifest must be a regular file")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = -1
            payload = stream.read()
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    try:
        manifest = json.loads(payload.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ControlError("invalid Feature Manifest JSON") from error
    if not isinstance(manifest, dict):
        raise ControlError("Feature Manifest must be a JSON object")
    return manifest, payload, (metadata.st_dev, metadata.st_ino)


def _open_bundle_anchor(path: Path, root: Path) -> BundleAnchor:
    root_lexical = root.absolute()
    try:
        relative_bundle = path.parent.absolute().relative_to(root_lexical)
        physical_root = root_lexical.resolve(strict=True)
    except (ValueError, OSError, RuntimeError) as error:
        raise ControlError(
            "canonical Feature Bundle escapes or has no valid repository root"
        ) from error
    child_names = physical_root.parts[1:] + relative_bundle.parts
    directory_flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptors: list[int] = []
    identities: list[tuple[int, int]] = []
    try:
        descriptors.append(os.open(physical_root.anchor, directory_flags))
        for child_name in child_names:
            child_descriptor = os.open(
                child_name,
                directory_flags,
                dir_fd=descriptors[-1],
            )
            descriptors.append(child_descriptor)
            metadata = os.fstat(child_descriptor)
            identities.append((metadata.st_dev, metadata.st_ino))
        anchor = BundleAnchor(
            tuple(descriptors),
            tuple(child_names),
            tuple(identities),
        )
        _validate_canonical_bundle_entry(anchor)
    except BaseException as error:
        for descriptor in reversed(descriptors):
            try:
                os.close(descriptor)
            except OSError:
                pass
        if isinstance(error, ControlError):
            raise
        raise ControlError(
            "canonical Feature path chain is missing, invalid, or uses a symbolic link"
        ) from error
    return anchor


def _close_bundle_anchor(anchor: BundleAnchor) -> None:
    for descriptor in reversed(anchor.descriptors):
        try:
            os.close(descriptor)
        except OSError:
            pass


def _validate_canonical_bundle_entry(anchor: BundleAnchor) -> None:
    if (
        len(anchor.descriptors) != len(anchor.child_names) + 1
        or len(anchor.child_names) != len(anchor.child_identities)
    ):
        raise ControlError("canonical Feature path chain is invalid")
    for index, (child_name, expected_identity) in enumerate(
        zip(anchor.child_names, anchor.child_identities)
    ):
        try:
            current = os.stat(
                child_name,
                dir_fd=anchor.descriptors[index],
                follow_symlinks=False,
            )
            held = os.fstat(anchor.descriptors[index + 1])
        except OSError as error:
            raise ControlError("canonical Feature path chain changed") from error
        current_identity = (current.st_dev, current.st_ino)
        held_identity = (held.st_dev, held.st_ino)
        if (
            not stat.S_ISDIR(current.st_mode)
            or not stat.S_ISDIR(held.st_mode)
            or current_identity != expected_identity
            or held_identity != expected_identity
        ):
            raise ControlError("canonical Feature path chain changed")
def _atomic_write_manifest_at(
    anchor: BundleAnchor,
    manifest: dict[str, Any],
    expected_payload: bytes,
    expected_identity: tuple[int, int],
) -> None:
    bundle_descriptor = anchor.bundle_descriptor
    payload = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode(
        "utf-8"
    )
    descriptor = -1
    temporary_name = ""
    try:
        for _ in range(100):
            temporary_name = f".manifest.json.{secrets.token_hex(12)}.tmp"
            try:
                descriptor = os.open(
                    temporary_name,
                    os.O_CREAT
                    | os.O_EXCL
                    | os.O_WRONLY
                    | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                    dir_fd=bundle_descriptor,
                )
                break
            except FileExistsError:
                continue
        if descriptor < 0:
            raise ControlError("cannot allocate atomic Feature Manifest temp file")
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        _, current_payload, current_identity = _read_manifest_at(bundle_descriptor)
        if (
            current_payload != expected_payload
            or current_identity != expected_identity
        ):
            raise ControlError(
                "Feature Manifest changed concurrently before atomic replace"
            )
        _validate_canonical_bundle_entry(anchor)
        os.replace(
            temporary_name,
            "manifest.json",
            src_dir_fd=bundle_descriptor,
            dst_dir_fd=bundle_descriptor,
        )
        temporary_name = ""
        os.fsync(bundle_descriptor)
        _validate_canonical_bundle_entry(anchor)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        if temporary_name:
            try:
                os.unlink(temporary_name, dir_fd=bundle_descriptor)
            except FileNotFoundError:
                pass


def _atomic_write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    root = _repository_root_from_manifest(path)
    anchor = _open_bundle_anchor(path, root)
    try:
        _, expected_payload, expected_identity = _read_manifest_at(
            anchor.bundle_descriptor
        )
        _atomic_write_manifest_at(
            anchor, manifest, expected_payload, expected_identity
        )
    finally:
        _close_bundle_anchor(anchor)


@contextmanager
def _manifest_transition_lock(path: Path):
    root = _repository_root_from_manifest(path)
    anchor = _open_bundle_anchor(path, root)
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(
            ".harness-transition.lock",
            flags,
            0o600,
            dir_fd=anchor.bundle_descriptor,
        )
    except OSError as error:
        _close_bundle_anchor(anchor)
        raise ControlError("transition lock is invalid or a symbolic link") from error
    try:
        lock_metadata = os.fstat(descriptor)
        if not stat.S_ISREG(lock_metadata.st_mode):
            raise ControlError("transition lock must be a regular file")
        if stat.S_IMODE(lock_metadata.st_mode) != 0o600:
            raise ControlError("existing transition lock must have mode 0600")
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        current_lock = os.stat(
            ".harness-transition.lock",
            dir_fd=anchor.bundle_descriptor,
            follow_symlinks=False,
        )
        if (
            current_lock.st_dev != lock_metadata.st_dev
            or current_lock.st_ino != lock_metadata.st_ino
        ):
            raise ControlError("transition lock changed during acquisition")
        _validate_canonical_bundle_entry(anchor)
        yield root, anchor
    finally:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)
            _close_bundle_anchor(anchor)


def _transition_manifest_locked(
    path: Path,
    root: Path,
    anchor: BundleAnchor,
    target: str,
    expected_status: str,
    expected_revision: int,
    evidence: Path | None,
    role: str | None,
    dry_run: bool,
    implementation_commit: str | None,
) -> dict[str, Any]:
    before, before_payload, before_identity = _read_manifest_at(
        anchor.bundle_descriptor
    )
    validate_manifest_shape(before, path)
    if before["status"] != expected_status:
        raise ControlError(
            f"expected status {expected_status}, found {before['status']}"
        )
    if before["revision"] != expected_revision:
        raise ControlError(
            f"expected revision {expected_revision}, found {before['revision']}"
        )
    if not isinstance(target, str) or target not in FEATURE_STATUSES:
        raise ControlError(f"invalid Feature status {target!r}")
    if role is None:
        raise ControlError("transition requires target role")
    _validate_role(role, target)

    source_status = before["status"]
    rework_edge = source_status == "CHANGES_REQUIRED" and target == "IMPLEMENTED"
    initial_binding_edge = (
        source_status == "RED_CONFIRMED" and target == "IMPLEMENTED"
    )
    binding_edge = _is_implementation_binding_edge(source_status, target)
    if implementation_commit is not None and not binding_edge:
        raise ControlError(
            "--implementation-commit is accepted only for IMPLEMENTED "
            "binding edges"
        )
    if binding_edge:
        if implementation_commit is None:
            source = before["status"]
            raise ControlError(
                f"{source} -> IMPLEMENTED requires an implementation commit"
            )
        implementation_commit = _canonical_required_commit(
            implementation_commit, "implementation commit"
        )
        if (
            rework_edge
            and _same_commit_id(
                implementation_commit,
                before["provenance"]["implementationCommit"],
            )
        ):
            raise ControlError(
                "replacement implementation commit must differ from rejected commit"
            )
        _require_git_commit(
            root, implementation_commit, "implementation commit"
        )
        base_commit = before["provenance"]["baseCommit"]
        _require_git_commit(root, base_commit, "provenance.baseCommit")
        if not git_is_ancestor(root, base_commit, implementation_commit):
            raise ControlError(
                "provenance.baseCommit is not an ancestor of implementation commit"
            )
        head = _run_git(root, "rev-parse", "--verify", "HEAD")
        current_head = head.stdout.strip().lower()
        if head.returncode != 0 or COMMIT_PATTERN.fullmatch(current_head) is None:
            raise ControlError(f"cannot resolve current Git HEAD: {head.stderr.strip()}")
        if not _same_commit_id(current_head, implementation_commit):
            raise ControlError(
                "implementation commit must equal current Git HEAD"
            )

    candidate = deepcopy(before)
    candidate["status"] = target
    candidate["previousStatus"] = before["status"]
    candidate["currentRole"] = role
    candidate["currentRoleDisplayName"] = ROLE_DISPLAY_NAMES[role]
    if binding_edge:
        candidate["provenance"]["implementationCommit"] = implementation_commit
    if before["status"] == "BLOCKED" and target != "BLOCKED":
        candidate["blockers"] = []
    if before["status"] == "CHANGES_REQUIRED" and target in {
        "IMPLEMENTED",
        "SPEC_READY",
        "TEST_READY",
        "CHANGE_READY",
    }:
        _clear_rework_evidence(candidate, root)
        if target != "IMPLEMENTED":
            candidate["control"]["evidence"]["red"] = None
            candidate["provenance"]["implementationCommit"] = None
            candidate["artifacts"]["latestRun"] = None
    _attach_transition_evidence(candidate, target, evidence, root)
    validate_transition(
        before,
        candidate,
        root,
        verify_git_root=root,
        transition_head=implementation_commit if binding_edge else None,
    )
    if not dry_run:
        _atomic_write_manifest_at(
            anchor, candidate, before_payload, before_identity
        )
    _validate_canonical_bundle_entry(anchor)
    return candidate


def transition_manifest(
    path: Path,
    target: str,
    expected_status: str,
    expected_revision: int,
    evidence: Path | None,
    role: str | None,
    dry_run: bool,
    implementation_commit: str | None = None,
) -> dict[str, Any]:
    path = path.absolute()
    with _manifest_transition_lock(path) as (root, anchor):
        return _transition_manifest_locked(
            path,
            root,
            anchor,
            target,
            expected_status,
            expected_revision,
            evidence,
            role,
            dry_run,
            implementation_commit,
        )


def complete_manifest(
    path: Path,
    expected_status: str,
    expected_revision: int,
    dry_run: bool,
) -> dict[str, Any]:
    return transition_manifest(
        path,
        "DONE",
        expected_status,
        expected_revision,
        None,
        "workflow-coordinator",
        dry_run,
        None,
    )


def _resolve_manifest_argument(value: str, root: Path) -> Path:
    root = root.resolve()
    candidate = Path(value)
    if candidate.suffix == ".json" or len(candidate.parts) > 1:
        explicit = candidate if candidate.is_absolute() else root / candidate
        try:
            relative = explicit.resolve(strict=False).relative_to(root)
        except ValueError as error:
            raise ControlError(
                f"unsafe Feature Manifest path outside --root: {candidate!s}"
            ) from error
        return _safe_repository_path(relative, root, "Feature Manifest")
    return find_manifest_path(root / "docs/harness/features", value)


def _doctor_results(root: Path) -> list[dict[str, str]]:
    load_collaboration_policy(root)
    directory = root / "docs/harness/features"
    paths = manifest_paths(directory)
    if not paths:
        raise ControlError(f"No Feature Manifest found in {directory}")

    results: list[dict[str, str]] = []
    for path in paths:
        relative = path.relative_to(root).as_posix()
        try:
            manifest = load_manifest(path)
            mode = enforcement_mode(manifest)
            validate_feature(path, root, "protocol")
            severity = "INFO" if mode is EnforcementMode.STRICT else "WARNING"
            message = mode.value
            feature_id = manifest.get("featureId", path.parent.name)
        except (ControlError, HarnessError, OSError, ValueError) as error:
            severity = "ERROR"
            message = str(error)
            feature_id = path.parent.name if path.name == "manifest.json" else path.stem
        results.append(
            {
                "featureId": feature_id,
                "severity": severity,
                "message": message,
                "path": relative,
            }
        )
    return results


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate-feature")
    validate_parser.add_argument("feature")
    validate_parser.add_argument(
        "--phase", choices=sorted(PHASES), default="protocol"
    )
    validate_parser.add_argument("--root", type=Path, default=Path.cwd())

    verify_parser = subparsers.add_parser("verify")
    verify_parser.add_argument("feature_id")
    verify_parser.add_argument("--root", type=Path, default=Path.cwd())
    verify_parser.add_argument("--run-id")

    transition_parser = subparsers.add_parser("transition")
    transition_parser.add_argument("feature")
    transition_parser.add_argument("target")
    transition_parser.add_argument("--expected-status", required=True)
    transition_parser.add_argument("--expected-revision", required=True, type=int)
    transition_parser.add_argument("--evidence", type=Path)
    transition_parser.add_argument("--role", required=True)
    transition_parser.add_argument("--implementation-commit")
    transition_parser.add_argument("--dry-run", action="store_true")
    transition_parser.add_argument("--root", type=Path, default=Path.cwd())

    complete_parser = subparsers.add_parser("complete")
    complete_parser.add_argument("feature")
    complete_parser.add_argument("--expected-status", required=True)
    complete_parser.add_argument("--expected-revision", required=True, type=int)
    complete_parser.add_argument("--dry-run", action="store_true")
    complete_parser.add_argument("--root", type=Path, default=Path.cwd())

    doctor_parser = subparsers.add_parser("doctor")
    doctor_parser.add_argument("--root", type=Path, default=Path.cwd())

    policy_parser = subparsers.add_parser("validate-policy")
    policy_parser.add_argument("--root", type=Path, default=Path.cwd())

    ci_parser = subparsers.add_parser("ci-validate")
    ci_parser.add_argument("--base", required=True)
    ci_parser.add_argument("--head", required=True)
    ci_parser.add_argument("--root", type=Path, default=Path.cwd())

    verify_changed_parser = subparsers.add_parser("verify-changed")
    verify_changed_parser.add_argument("--base", required=True)
    verify_changed_parser.add_argument("--head", required=True)
    verify_changed_parser.add_argument("--root", type=Path, default=Path.cwd())
    return parser


def _verify_result_payload(result: VerifyResult) -> dict[str, Any]:
    return {
        "report": result.report.as_posix() if result.report is not None else None,
        "metadata": (
            result.metadata.as_posix() if result.metadata is not None else None
        ),
        "status": result.status,
        "commands": result.commands,
    }


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        root = arguments.root.resolve()
        if arguments.command == "validate-feature":
            manifest = _resolve_manifest_argument(arguments.feature, root)
            result = validate_feature(manifest, root, arguments.phase)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if arguments.command == "verify":
            result = run_verify(
                arguments.feature_id,
                root,
                arguments.run_id,
            )
            print(
                json.dumps(
                    _verify_result_payload(result),
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0 if result.status == "PASSED" else 1
        if arguments.command == "transition":
            manifest = _resolve_manifest_argument(arguments.feature, root)
            result = transition_manifest(
                manifest,
                arguments.target,
                arguments.expected_status,
                arguments.expected_revision,
                arguments.evidence,
                arguments.role,
                arguments.dry_run,
                arguments.implementation_commit,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if arguments.command == "complete":
            manifest = _resolve_manifest_argument(arguments.feature, root)
            result = complete_manifest(
                manifest,
                arguments.expected_status,
                arguments.expected_revision,
                arguments.dry_run,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if arguments.command == "doctor":
            print(json.dumps(_doctor_results(root), ensure_ascii=False, indent=2))
            return 0
        if arguments.command == "validate-policy":
            print(
                json.dumps(
                    {"collaborationMode": load_collaboration_policy(root)},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        if arguments.command == "verify-changed":
            return verify_changed(root, arguments.base, arguments.head)

        validator = globals().get("validate_ci_range")
        if validator is None:
            raise ControlError("ci-validate enforcement is not available")
        result = validator(root, arguments.base, arguments.head)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ControlError, HarnessError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
