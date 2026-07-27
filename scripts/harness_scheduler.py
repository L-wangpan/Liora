#!/usr/bin/env python3
"""Validate Harness manifests and produce deterministic, side-effect-free task waves."""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any


PROFILES = {"FAST", "LIGHTWEIGHT", "FULL"}
STRATEGIES = {"serial", "parallel"}
STATUSES = {"PENDING", "RUNNING", "SUCCEEDED", "FAILED", "BLOCKED", "SKIPPED"}
TERMINAL = {"SUCCEEDED", "FAILED", "BLOCKED", "SKIPPED"}
SUCCESSFUL = {"SUCCEEDED", "SKIPPED"}
KINDS = {"task", "join"}
TASK_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]{0,62}$")
FEATURE_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:[a-z0-9-]*[a-z0-9])?$")
COMMIT_PATTERN = re.compile(r"^[0-9a-fA-F]{40}$")
REQUIRED_MANIFEST_KEYS = {
    "schemaVersion",
    "featureId",
    "revision",
    "status",
    "previousStatus",
    "currentRole",
    "artifacts",
    "provenance",
    "verification",
    "blockers",
}
ROLE_DISPLAY_NAMES = {
    "workflow-coordinator": "Workflow Coordinator Agent",
    "product-planner": "Product Planner Agent",
    "architecture": "Architecture Agent",
    "change-planner": "Change Planner Agent",
    "change-executor": "Change Executor Agent",
    "standards-curator": "Standards Curator Agent",
    "test-designer": "Test Designer Agent",
    "implementation": "Implementation Agent",
    "integration": "Integration Agent",
    "harness-maintainer": "Harness Maintainer Agent",
    "harness-runner": "Harness Runner Agent",
    "review": "Review Agent",
    "knowledge-curator": "Knowledge Curator Agent",
    "plan-integrator": "Plan Integrator Agent",
}
ROLE_IDS = set(ROLE_DISPLAY_NAMES)
HARNESS_GOVERNANCE_SCOPES = (
    ".github/workflows/harness.yml",
    "AGENTS.md",
    "HARNESS.md",
    "docs/harness/**",
    "scripts/harness.sh",
    "scripts/harness_control.py",
    "scripts/harness_scheduler.py",
    "scripts/screenshot_validator.py",
    "scripts/tests/**",
)
# Feature Bundles are excluded from generic Harness governance ownership because
# their Manifest/revision controls mutable plans separately and their evidence is
# append-only. The remaining historical directories are evidence-only.
HARNESS_NON_GOVERNANCE_PREFIXES = (
    "docs/harness/features/",
    "docs/harness/runs/",
    "docs/harness/reviews/",
    "docs/harness/screenshots/",
)
ROLE_WRITE_SCOPES: dict[str, tuple[str, ...]] = {
    "workflow-coordinator": (),
    "product-planner": (),
    "architecture": (),
    "change-planner": (),
    "change-executor": (),
    "standards-curator": (
        "docs/harness/architecture/android-architecture.md",
        "docs/harness/review-checklist.md",
    ),
    "test-designer": (),
    "implementation": (
        "app/**",
        "core/**",
        "feature/**",
        "build-logic/**",
        "gradle/**",
        "build.gradle.kts",
        "settings.gradle.kts",
        "gradle.properties",
    ),
    "integration": (),
    "harness-maintainer": HARNESS_GOVERNANCE_SCOPES,
    "harness-runner": (),
    "review": (),
    "knowledge-curator": ("docs/harness/decision-log.md",),
}
RISK_LEVELS = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
EXECUTION_KEYS = {"revision", "strategy", "maxWorkers", "maxDepth", "approval", "tasks"}
TASK_KEYS = {
    "id",
    "kind",
    "role",
    "parentTask",
    "dependsOn",
    "readScopes",
    "writeScopes",
    "status",
    "attempt",
    "maxAttempts",
    "required",
    "approvalMode",
    "riskLevel",
    "externalActions",
    "destructive",
    "output",
}
PROFILE_REQUIRED_ARTIFACTS = {
    "FULL": ("request", "spec", "testPlan"),
    "LIGHTWEIGHT": ("changeSpec",),
    "FAST": ("changeRecord",),
}
SCHEMA3_ARTIFACT_KEYS = {"plan", "latestRun", "latestReview"}
PLAN_REQUIRED_HEADINGS = {
    "Intent",
    "Scope",
    "Execution Boundaries",
    "Rules",
    "Architecture And Design",
    "Risks And Compatibility",
    "Test And Verification",
    "Rollback",
    "Result",
}


class HarnessError(ValueError):
    pass


def required_artifacts_for_profile(profile: str) -> tuple[str, ...]:
    try:
        return PROFILE_REQUIRED_ARTIFACTS[profile]
    except KeyError as error:
        raise HarnessError(f"Invalid workflowProfile: {profile}") from error


def required_artifacts_for_manifest(manifest: dict[str, Any]) -> tuple[str, ...]:
    if manifest.get("schemaVersion") == 3:
        return ("plan",)
    return required_artifacts_for_profile(manifest.get("workflowProfile", "FULL"))


def _validate_safe_file(path: Path, root: Path, label: str) -> None:
    root_lexical = root.absolute()
    path_lexical = path.absolute()
    try:
        relative = path_lexical.relative_to(root_lexical)
    except ValueError as error:
        raise HarnessError(f"{label} escapes allowed directory: {path}") from error
    current = root_lexical
    for part in relative.parts:
        current /= part
        if current.is_symlink():
            raise HarnessError(f"{label} must not use symlinks: {path}")
    try:
        path_lexical.resolve().relative_to(root_lexical.resolve())
    except ValueError as error:
        raise HarnessError(f"{label} escapes allowed directory: {path}") from error
    if not path.is_file():
        raise HarnessError(f"{label} not found: {path}")


def manifest_paths(directory: Path) -> list[Path]:
    paths = sorted(directory.glob("*.json")) + sorted(directory.glob("*/manifest.json"))
    by_feature: dict[str, Path] = {}
    for path in paths:
        _validate_safe_file(path, directory, "Feature Manifest")
        feature_id = path.stem if path.name != "manifest.json" else path.parent.name
        if feature_id in by_feature:
            raise HarnessError(
                f"Duplicate Feature Manifest for {feature_id}: {by_feature[feature_id]} and {path}"
            )
        by_feature[feature_id] = path
    return paths


def find_manifest_path(directory: Path, feature_id: str) -> Path:
    candidates = [directory / f"{feature_id}.json", directory / feature_id / "manifest.json"]
    existing = [path for path in candidates if path.is_file()]
    if len(existing) > 1:
        raise HarnessError(f"Duplicate Feature Manifest for {feature_id}")
    if not existing:
        raise HarnessError(f"Feature Manifest not found for {feature_id}")
    _validate_safe_file(existing[0], directory, "Feature Manifest")
    return existing[0]


def validate_plan_document(path: Path, allowed_root: Path | None = None) -> None:
    if allowed_root is not None:
        _validate_safe_file(path, allowed_root, "Feature Plan")
    elif not path.is_file():
        raise HarnessError(f"Feature Plan not found: {path}")
    headings = set(re.findall(r"^## (.+?)\s*$", path.read_text(encoding="utf-8"), re.MULTILINE))
    missing = sorted(PLAN_REQUIRED_HEADINGS.difference(headings))
    if missing:
        raise HarnessError(f"Feature Plan {path} is missing section: {missing[0]}")


def _error(path: Path | None, message: str) -> HarnessError:
    prefix = f"Invalid execution DAG in {path}: " if path else "Invalid execution DAG: "
    return HarnessError(prefix + message)


def _as_int(value: Any, name: str, path: Path | None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise _error(path, f"{name} must be an integer")
    return value


def validate_scope_value(
    scope: Any, task_id: str | None = None, path: Path | None = None
) -> str:
    def unsafe_scope() -> HarnessError:
        if task_id is None:
            return HarnessError(f"unsafe scope {scope!r}")
        if not isinstance(scope, str) or not scope:
            return _error(path, f"task '{task_id}' has unsafe scope {scope!r}")
        return _error(path, f"task '{task_id}' has unsafe scope '{scope}'")

    if not isinstance(scope, str) or not scope:
        raise unsafe_scope()
    if "\\" in scope or scope.startswith("/") or "\0" in scope:
        raise unsafe_scope()
    if any(char in scope for char in "?["):
        raise unsafe_scope()
    if "*" in scope and (not scope.endswith("/**") or "*" in scope[:-3]):
        raise unsafe_scope()
    base = scope[:-3] if scope.endswith("/**") else scope
    parts = base.split("/")
    if not base or any(part in {"", ".", ".."} for part in parts):
        raise unsafe_scope()
    return scope


def _scope_parts(scope: str) -> tuple[tuple[str, ...], bool]:
    directory = scope.endswith("/**")
    raw = scope[:-3] if directory else scope
    return PurePosixPath(raw).parts, directory


def scopes_overlap(left: str, right: str) -> bool:
    left_parts, left_dir = _scope_parts(left)
    right_parts, right_dir = _scope_parts(right)
    if not left_dir and not right_dir:
        return left_parts == right_parts
    if left_dir and right_dir:
        return (
            left_parts[: len(right_parts)] == right_parts
            or right_parts[: len(left_parts)] == left_parts
        )
    directory_parts, file_parts = (left_parts, right_parts) if left_dir else (right_parts, left_parts)
    return file_parts[: len(directory_parts)] == directory_parts


def _scope_is_subset(child: str, parent: str) -> bool:
    child_parts, child_dir = _scope_parts(child)
    parent_parts, parent_dir = _scope_parts(parent)
    if parent_dir:
        return child_parts[: len(parent_parts)] == parent_parts
    return not child_dir and child_parts == parent_parts


def scope_is_allowed(scope: str, allowed_scopes: list[str] | tuple[str, ...]) -> bool:
    return any(_scope_is_subset(scope, allowed) for allowed in allowed_scopes)


def is_harness_governance_path(path: str) -> bool:
    """Return whether a repository path is Harness Maintainer governance."""
    if (
        not isinstance(path, str)
        or not path
        or "\\" in path
        or "\0" in path
        or PurePosixPath(path).is_absolute()
        or ".." in PurePosixPath(path).parts
    ):
        raise HarnessError(f"unsafe repository path {path!r}")
    normalized = PurePosixPath(path).as_posix()
    return not normalized.startswith(
        HARNESS_NON_GOVERNANCE_PREFIXES
    ) and scope_is_allowed(normalized, HARNESS_GOVERNANCE_SCOPES)


def _feature_role_scope_allowed(
    role: str, scope: str, feature_id: str, schema_version: int
) -> bool:
    if schema_version == 3:
        bundle = f"docs/harness/features/{feature_id}"
        schema3_exact = {
            "workflow-coordinator": {f"{bundle}/manifest.json"},
            "plan-integrator": {f"{bundle}/plan.md"},
            "test-designer": {f"{bundle}/screenshot-plan.json"},
        }
        if role in schema3_exact:
            return scope in schema3_exact[role]
        if role == "harness-runner":
            run_prefix = f"{bundle}/evidence/runs/"
            screenshot_prefix = f"{bundle}/evidence/screenshots/"
            if scope.startswith(run_prefix):
                remainder = PurePosixPath(scope.removeprefix(run_prefix))
                return (
                    not scope.endswith("/**")
                    and len(remainder.parts) == 1
                    and (
                        remainder.name.endswith(".md")
                        or remainder.name.endswith(".meta.json")
                    )
                )
            if scope.startswith(screenshot_prefix) and scope.endswith("/**"):
                run_id = scope.removeprefix(screenshot_prefix).removesuffix("/**")
                return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", run_id))
            return False
        if role == "review":
            review_prefix = f"{bundle}/evidence/reviews/"
            remainder = PurePosixPath(scope.removeprefix(review_prefix))
            return (
                scope.startswith(review_prefix)
                and not scope.endswith("/**")
                and len(remainder.parts) == 1
                and (
                    remainder.name.endswith(".md")
                    or remainder.name.endswith(".meta.json")
                )
            )
        if role == "harness-maintainer" and scope.startswith(f"{bundle}/"):
            return False
    if role == "plan-integrator":
        return False
    exact_paths = {
        "workflow-coordinator": {f"docs/harness/features/{feature_id}.json"},
        "product-planner": {f"docs/harness/requests/{feature_id}.md"},
        "architecture": {
            f"docs/harness/specs/{feature_id}.spec.md",
            f"docs/harness/architecture/{feature_id}.arch.md",
        },
        "change-planner": {f"docs/harness/changes/{feature_id}.change-spec.md"},
        "test-designer": {
            f"docs/harness/test-plans/{feature_id}.test.md",
            f"docs/harness/screenshot-plans/{feature_id}.json",
        },
    }
    if role in exact_paths:
        return scope in exact_paths[role]
    if role == "harness-runner":
        run_report = (
            not scope.endswith("/**")
            and scope.startswith(f"docs/harness/runs/{feature_id}.")
            and scope.endswith(".run.md")
        )
        screenshot_evidence = scope.startswith(
            f"docs/harness/screenshots/{feature_id}/"
        )
        return run_report or screenshot_evidence
    if role == "review":
        return (
            not scope.endswith("/**")
            and scope.startswith(f"docs/harness/reviews/{feature_id}.")
            and scope.endswith(".review.md")
        )
    if role == "change-executor":
        if scope == f"docs/harness/changes/{feature_id}.change-record.md":
            return True
        protected_harness_paths = {
            ".github/workflows/harness.yml",
            "AGENTS.md",
            "HARNESS.md",
            "scripts/harness.sh",
            "scripts/harness_control.py",
            "scripts/harness_scheduler.py",
            "scripts/screenshot_validator.py",
        }
        protected_names = {
            "AndroidManifest.xml",
            "build.gradle",
            "build.gradle.kts",
            "gradle.properties",
            "libs.versions.toml",
            "settings.gradle",
            "settings.gradle.kts",
        }
        return (
            not scope.endswith("/**")
            and scope not in protected_harness_paths
            and not scope.startswith("docs/harness/")
            and not scope.startswith("scripts/tests/")
            and not scope.startswith("build-logic/")
            and not scope.startswith("gradle/")
            and PurePosixPath(scope).name not in protected_names
        )
    if role == "harness-maintainer" and scope.startswith(
        HARNESS_NON_GOVERNANCE_PREFIXES
    ):
        return False
    return scope_is_allowed(scope, ROLE_WRITE_SCOPES[role])


def _find_cycle(nodes: list[str], edges: dict[str, list[str]]) -> list[str] | None:
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        state[node] = 1
        stack.append(node)
        for neighbor in sorted(edges[node]):
            if state.get(neighbor, 0) == 0:
                found = visit(neighbor)
                if found:
                    return found
            elif state.get(neighbor) == 1:
                index = stack.index(neighbor)
                return stack[index:] + [neighbor]
        stack.pop()
        state[node] = 2
        return None

    for node in sorted(nodes):
        if state.get(node, 0) == 0:
            found = visit(node)
            if found:
                return found
    return None


def _reachable(start: str, target: str, dependencies: dict[str, list[str]]) -> bool:
    pending = list(dependencies[start])
    seen: set[str] = set()
    while pending:
        node = pending.pop()
        if node == target:
            return True
        if node not in seen:
            seen.add(node)
            pending.extend(dependencies[node])
    return False


def _tasks_conflict(left: dict[str, Any], right: dict[str, Any]) -> tuple[str, str] | None:
    comparisons = [
        (left["writeScopes"], right["writeScopes"]),
        (left["writeScopes"], right["readScopes"]),
        (left["readScopes"], right["writeScopes"]),
    ]
    for left_scopes, right_scopes in comparisons:
        for left_scope in left_scopes:
            for right_scope in right_scopes:
                if scopes_overlap(left_scope, right_scope):
                    return left_scope, right_scope
    return None


def validate_manifest(manifest: dict[str, Any], path: Path | None = None) -> dict[str, Any]:
    missing = sorted(REQUIRED_MANIFEST_KEYS.difference(manifest))
    if missing:
        raise HarnessError(
            f"Feature Manifest {path or '<memory>'} is missing required keys: {', '.join(missing)}"
        )
    schema_version = manifest.get("schemaVersion")
    if schema_version == 1:
        if "workflowProfile" in manifest or "execution" in manifest:
            raise _error(path, "schemaVersion 1 cannot declare workflowProfile or execution")
        normalized = copy.deepcopy(manifest)
        normalized["workflowProfile"] = "FULL"
        normalized["execution"] = None
        return normalized
    if schema_version not in {2, 3}:
        raise _error(path, f"unsupported schemaVersion {schema_version!r}")

    normalized = copy.deepcopy(manifest)
    profile = normalized.setdefault("workflowProfile", "FULL")
    if not isinstance(profile, str) or profile not in PROFILES:
        raise _error(path, f"invalid workflowProfile '{profile}'")
    if schema_version == 3:
        feature_id = normalized.get("featureId")
        if path is not None and (
            path.name != "manifest.json" or path.parent.name != feature_id
        ):
            raise _error(path, "schemaVersion 3 path must end with <featureId>/manifest.json")
        artifacts = normalized.get("artifacts")
        if not isinstance(artifacts, dict):
            raise _error(path, "artifacts must be an object")
        artifact_keys = set(artifacts)
        if artifact_keys != SCHEMA3_ARTIFACT_KEYS:
            unknown_artifacts = sorted(artifact_keys.difference(SCHEMA3_ARTIFACT_KEYS))
            missing_artifacts = sorted(SCHEMA3_ARTIFACT_KEYS.difference(artifact_keys))
            detail = (
                f"unknown field '{unknown_artifacts[0]}'"
                if unknown_artifacts
                else f"missing field '{missing_artifacts[0]}'"
            )
            raise _error(path, f"schemaVersion 3 artifacts has {detail}")
        expected_plan = f"docs/harness/features/{feature_id}/plan.md"
        if artifacts.get("plan") != expected_plan:
            raise _error(path, f"artifacts.plan must be {expected_plan}")
        for key, directory in (("latestRun", "runs"), ("latestReview", "reviews")):
            value = artifacts.get(key)
            if value is not None:
                expected_prefix = f"docs/harness/features/{feature_id}/evidence/{directory}/"
                pure = PurePosixPath(value) if isinstance(value, str) else None
                if (
                    pure is None
                    or pure.is_absolute()
                    or ".." in pure.parts
                    or "\\" in value
                    or not value.startswith(expected_prefix)
                    or not value.endswith(".md")
                ):
                    raise _error(path, f"artifacts.{key} must be inside {expected_prefix}")
    execution = normalized.get("execution")
    if execution is None:
        return normalized
    if not isinstance(execution, dict):
        raise _error(path, "execution must be an object")
    unknown_execution = sorted(set(execution).difference(EXECUTION_KEYS))
    if unknown_execution:
        raise _error(path, f"execution has unknown field '{unknown_execution[0]}'")

    strategy = execution.get("strategy", "parallel")
    if strategy not in STRATEGIES:
        raise _error(path, f"invalid strategy '{strategy}'")
    max_workers = _as_int(execution.get("maxWorkers", 3), "maxWorkers", path)
    if not 1 <= max_workers <= 3:
        raise _error(path, f"maxWorkers {max_workers} is outside 1..3")
    max_depth = _as_int(execution.get("maxDepth", 2), "maxDepth", path)
    if not 0 <= max_depth <= 2:
        raise _error(path, f"maxDepth {max_depth} is outside 0..2")
    execution.setdefault("revision", 1)
    execution["strategy"] = strategy
    execution["maxWorkers"] = max_workers
    execution["maxDepth"] = max_depth

    # Historical schema v2 manifests may contain `approval`. It is intentionally
    # ignored: confirmation no longer has validation or scheduling semantics.

    tasks = execution.get("tasks")
    if not isinstance(tasks, list):
        raise _error(path, "execution.tasks must be an array")
    by_id: dict[str, dict[str, Any]] = {}
    for raw_task in tasks:
        if not isinstance(raw_task, dict):
            raise _error(path, "each task must be an object")
        unknown_task = sorted(set(raw_task).difference(TASK_KEYS))
        if unknown_task:
            raise _error(path, f"task has unknown field '{unknown_task[0]}'")
        task_id = raw_task.get("id")
        if not isinstance(task_id, str) or not TASK_ID_PATTERN.fullmatch(task_id):
            raise _error(path, f"invalid task id {task_id!r}")
        if task_id in by_id:
            raise _error(path, f"duplicate task id '{task_id}'")
        task_value = raw_task
        if task_value.get("kind", "task") not in KINDS:
            raise _error(path, f"task '{task_id}' has invalid kind")
        if task_value.get("role") not in ROLE_IDS:
            raise _error(path, f"task '{task_id}' has unknown role '{task_value.get('role')}'")
        status = task_value.get("status")
        if status not in STATUSES:
            raise _error(path, f"task '{task_id}' has invalid status '{status}'; READY is derived")
        attempt = _as_int(task_value.get("attempt"), f"task '{task_id}' attempt", path)
        max_attempts = _as_int(
            task_value.get("maxAttempts"), f"task '{task_id}' maxAttempts", path
        )
        if max_attempts < 1 or not 0 <= attempt <= max_attempts:
            raise _error(path, f"task '{task_id}' has invalid attempt range")
        if not isinstance(task_value.get("required"), bool):
            raise _error(path, f"task '{task_id}' required must be boolean")
        for key in ("dependsOn", "readScopes", "writeScopes"):
            if not isinstance(task_value.get(key), list):
                raise _error(path, f"task '{task_id}' {key} must be an array")
        task_value["readScopes"] = [
            validate_scope_value(scope, task_id, path)
            for scope in task_value["readScopes"]
        ]
        task_value["writeScopes"] = [
            validate_scope_value(scope, task_id, path)
            for scope in task_value["writeScopes"]
        ]
        risk_level = task_value.get("riskLevel")
        if risk_level not in RISK_LEVELS:
            raise _error(path, f"task '{task_id}' riskLevel must be LOW, MEDIUM or HIGH")
        external_actions = task_value.setdefault("externalActions", [])
        if not isinstance(external_actions, list) or not all(
            isinstance(action, str) and action for action in external_actions
        ):
            raise _error(path, f"task '{task_id}' externalActions must contain strings")
        destructive = task_value.setdefault("destructive", False)
        if not isinstance(destructive, bool):
            raise _error(path, f"task '{task_id}' destructive must be boolean")
        if status in TERMINAL:
            output = task_value.get("output")
            if not isinstance(output, dict) or not output:
                raise _error(path, f"completed task '{task_id}' has no output")
            required_output = {
                "summary": str,
                "changedPaths": list,
                "evidence": list,
                "blockers": list,
            }
            for output_key, expected_type in required_output.items():
                if not isinstance(output.get(output_key), expected_type):
                    raise _error(
                        path,
                        f"task '{task_id}' output.{output_key} must be "
                        f"{expected_type.__name__}",
                    )
            if not output["summary"]:
                raise _error(path, f"task '{task_id}' output.summary must not be empty")
            if not all(isinstance(item, str) for item in output["changedPaths"]):
                raise _error(path, f"task '{task_id}' output.changedPaths must contain strings")
            for commit_field in ("baseCommit", "commit"):
                commit = output.get(commit_field)
                if commit_field in output and (
                    not isinstance(commit, str)
                    or COMMIT_PATTERN.fullmatch(commit) is None
                ):
                    raise _error(
                        path,
                        f"task '{task_id}' output.{commit_field} must be a full "
                        "40-character Git commit",
                    )
            if output["changedPaths"]:
                for commit_field in ("baseCommit", "commit"):
                    if output.get(commit_field) is None:
                        raise _error(
                            path,
                            f"task '{task_id}' output.{commit_field} must be a full "
                            "40-character Git commit when changedPaths is non-empty",
                        )
                if not task_value["writeScopes"]:
                    raise _error(
                        path,
                        f"read-only task '{task_id}' output.changedPaths must be empty",
                    )
            if not all(isinstance(item, str) for item in output["evidence"]):
                raise _error(path, f"task '{task_id}' output.evidence must contain strings")
            if not all(isinstance(item, str) for item in output["blockers"]):
                raise _error(path, f"task '{task_id}' output.blockers must contain strings")
            if status == "SKIPPED" and not output.get("reason"):
                raise _error(path, f"task '{task_id}' has no skip reason")
        by_id[task_id] = task_value

    dependencies: dict[str, list[str]] = {}
    parents: dict[str, list[str]] = {}
    for task_id, task_value in by_id.items():
        dependency_ids = task_value["dependsOn"]
        if len(set(dependency_ids)) != len(dependency_ids):
            raise _error(path, f"task '{task_id}' repeats a dependency")
        for dependency in dependency_ids:
            if dependency == task_id:
                raise _error(path, f"task '{task_id}' cannot depend on itself")
            if dependency not in by_id:
                raise _error(path, f"task '{task_id}' depends on unknown task '{dependency}'")
        dependencies[task_id] = dependency_ids
        parent = task_value.get("parentTask")
        if parent == task_id:
            raise _error(path, f"task '{task_id}' cannot be its own parent")
        if parent is not None and parent not in by_id:
            raise _error(path, f"task '{task_id}' has unknown parent '{parent}'")
        parents[task_id] = [parent] if parent is not None else []

    dependency_cycle = _find_cycle(list(by_id), dependencies)
    if dependency_cycle:
        raise _error(path, f"dependency cycle: {' -> '.join(dependency_cycle)}")
    parent_cycle = _find_cycle(list(by_id), parents)
    if parent_cycle:
        raise _error(path, f"parent cycle: {' -> '.join(parent_cycle)}")

    for task_id, task_value in by_id.items():
        if task_value["role"] == "integration":
            dependency_ids = {
                candidate_id
                for candidate_id in by_id
                if _reachable(task_id, candidate_id, dependencies)
            }
            allowed_write_scopes = [
                scope
                for dependency_id in dependency_ids
                for scope in by_id[dependency_id]["writeScopes"]
            ]
            for scope in task_value["writeScopes"]:
                if not scope_is_allowed(scope, allowed_write_scopes):
                    raise _error(
                        path,
                        f"task '{task_id}' writeScopes scope '{scope}' is outside "
                        "integration dependency scopes",
                    )
        else:
            for scope in task_value["writeScopes"]:
                if not _feature_role_scope_allowed(
                    task_value["role"], scope, manifest["featureId"], schema_version
                ):
                    raise _error(
                        path,
                        f"task '{task_id}' writeScopes scope '{scope}' is outside role permission",
                    )

    depths: dict[str, int] = {}

    def task_depth(task_id: str) -> int:
        if task_id not in depths:
            parent = by_id[task_id].get("parentTask")
            depths[task_id] = 1 if parent is None else task_depth(parent) + 1
        return depths[task_id]

    for task_id, task_value in by_id.items():
        depth = task_depth(task_id)
        if depth > max_depth:
            raise _error(path, f"task '{task_id}' depth {depth} exceeds maxDepth {max_depth}")
        parent_id = task_value.get("parentTask")
        if parent_id is not None:
            parent = by_id[parent_id]
            for scope_type in ("readScopes", "writeScopes"):
                for child_scope in task_value[scope_type]:
                    if not any(
                        _scope_is_subset(child_scope, parent_scope)
                        for parent_scope in parent[scope_type]
                    ):
                        raise _error(
                            path,
                            f"task '{task_id}' {scope_type} scope '{child_scope}' is outside parent",
                        )

    for task_id, task_value in by_id.items():
        if task_value.get("kind", "task") == "join":
            children = sorted(
                child_id
                for child_id, child in by_id.items()
                if child.get("parentTask") == task_id
            )
            missing_children = sorted(set(children).difference(task_value["dependsOn"]))
            if missing_children:
                raise _error(
                    path,
                    f"join '{task_id}' does not depend on child '{missing_children[0]}'",
                )
        if task_value["status"] in TERMINAL and task_value["dependsOn"]:
            dependency_tasks = [by_id[dependency] for dependency in task_value["dependsOn"]]
            if not all(dependency["status"] in TERMINAL for dependency in dependency_tasks):
                raise _error(
                    path,
                    f"terminal task '{task_id}' has non-terminal dependency",
                )
            if task_value["status"] == "SUCCEEDED" and any(
                dependency["required"] and dependency["status"] not in SUCCESSFUL
                for dependency in dependency_tasks
            ):
                raise _error(
                    path,
                    f"succeeded task '{task_id}' has failed required dependency",
                )

    task_ids = sorted(by_id)
    for index, left_id in enumerate(task_ids):
        for right_id in task_ids[index + 1 :]:
            if _reachable(left_id, right_id, dependencies) or _reachable(
                right_id, left_id, dependencies
            ):
                continue
            conflict = _tasks_conflict(by_id[left_id], by_id[right_id])
            if conflict:
                raise _error(
                    path,
                    f"unordered tasks '{left_id}' and '{right_id}' have conflicting scopes "
                    f"'{conflict[0]}' and '{conflict[1]}'",
                )

    running_count = sum(task["status"] == "RUNNING" for task in by_id.values())
    if running_count > max_workers:
        raise _error(path, f"RUNNING task count {running_count} exceeds maxWorkers {max_workers}")
    return normalized


def _critical_paths(tasks: dict[str, dict[str, Any]]) -> dict[str, int]:
    downstream: dict[str, list[str]] = {task_id: [] for task_id in tasks}
    for task_id, task_value in tasks.items():
        for dependency in task_value["dependsOn"]:
            downstream[dependency].append(task_id)
    memo: dict[str, int] = {}

    def length(task_id: str) -> int:
        if task_id not in memo:
            memo[task_id] = 1 + max(
                (length(child) for child in downstream[task_id]),
                default=0,
            )
        return memo[task_id]

    return {task_id: length(task_id) for task_id in tasks}


def schedule_manifest(
    manifest: dict[str, Any], path: Path | None = None, runtime_workers: int = 3
) -> dict[str, Any]:
    normalized = validate_manifest(manifest, path)
    base = {
        "featureId": normalized["featureId"],
        "workflowProfile": normalized["workflowProfile"],
    }
    execution = normalized.get("execution")
    if execution is None:
        return {
            **base,
            "strategy": "legacy-sequential",
            "outcome": "NO_EXECUTION_PLAN",
            "wave": [],
            "waiting": [],
            "complete": False,
        }

    tasks = {task["id"]: task for task in execution["tasks"]}
    effective_workers = min(execution["maxWorkers"], max(1, runtime_workers))
    if execution["strategy"] == "serial":
        effective_workers = 1
    running = [task for task in tasks.values() if task["status"] == "RUNNING"]
    available_slots = max(0, effective_workers - len(running))
    critical_paths = _critical_paths(tasks)
    candidates: list[tuple[dict[str, Any], str, str]] = []
    waiting: list[dict[str, str]] = []

    for task_id in sorted(tasks):
        task_value = tasks[task_id]
        status = task_value["status"]
        if status in {"RUNNING", "SUCCEEDED", "SKIPPED"}:
            continue
        if status == "FAILED":
            if task_value["attempt"] < task_value["maxAttempts"]:
                candidates.append((task_value, "RETRY", "RUN"))
            else:
                waiting.append({"taskId": task_id, "reason": "RETRIES_EXHAUSTED"})
            continue
        if status == "BLOCKED":
            waiting.append({"taskId": task_id, "reason": "BLOCKED"})
            continue

        dependencies = [tasks[dependency] for dependency in task_value["dependsOn"]]
        if task_value.get("kind", "task") == "join":
            if all(dependency["status"] in TERMINAL for dependency in dependencies):
                blocked_hint = any(
                    dependency["required"] and dependency["status"] not in SUCCESSFUL
                    for dependency in dependencies
                )
                candidates.append(
                    (task_value, "START", "BLOCKED" if blocked_hint else "RUN")
                )
            else:
                waiting.append({"taskId": task_id, "reason": "WAITING_FOR_TERMINAL_CHILDREN"})
        elif all(
            dependency["status"] in SUCCESSFUL
            if dependency["required"]
            else dependency["status"] in TERMINAL
            for dependency in dependencies
        ):
            candidates.append((task_value, "START", "RUN"))
        else:
            waiting.append({"taskId": task_id, "reason": "WAITING_FOR_DEPENDENCIES"})

    candidates.sort(key=lambda item: (-critical_paths[item[0]["id"]], item[0]["id"]))
    selected: list[tuple[dict[str, Any], str, str]] = []
    for candidate in candidates:
        task_value = candidate[0]
        conflicts_running = any(_tasks_conflict(task_value, active) for active in running)
        conflicts_wave = any(_tasks_conflict(task_value, chosen[0]) for chosen in selected)
        if conflicts_running or conflicts_wave:
            waiting.append({"taskId": task_value["id"], "reason": "SCOPE_CONFLICT"})
            continue
        if len(selected) >= available_slots:
            waiting.append({"taskId": task_value["id"], "reason": "NO_AVAILABLE_SLOT"})
            continue
        selected.append(candidate)

    wave = [
        {
            "taskId": task_value["id"],
            "action": action,
            "role": task_value["role"],
            "depth": _delegation_depth(task_value["id"], tasks),
            "criticalPath": critical_paths[task_value["id"]],
            "outcomeHint": outcome_hint,
        }
        for task_value, action, outcome_hint in selected
    ]
    complete = bool(tasks) and all(
        task_value["status"] in TERMINAL for task_value in tasks.values()
    ) and all(
        not task_value["required"] or task_value["status"] in SUCCESSFUL
        for task_value in tasks.values()
    )
    if complete:
        outcome = "COMPLETE"
    elif wave:
        outcome = "READY"
    elif running:
        outcome = "RUNNING"
    else:
        outcome = "BLOCKED"
    return {
        **base,
        "strategy": execution["strategy"],
        "maxWorkers": effective_workers,
        "activeWorkers": len(running),
        "availableSlots": available_slots,
        "outcome": outcome,
        "wave": wave,
        "waiting": sorted(waiting, key=lambda item: item["taskId"]),
        "complete": complete,
    }


def _delegation_depth(task_id: str, tasks: dict[str, dict[str, Any]]) -> int:
    depth = 1
    parent = tasks[task_id].get("parentTask")
    while parent is not None:
        depth += 1
        parent = tasks[parent].get("parentTask")
    return depth


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise HarnessError(f"Invalid Feature Manifest {path}: {error}") from error
    if not isinstance(value, dict):
        raise HarnessError(f"Invalid Feature Manifest {path}: root must be an object")
    return value


def validate_all(directory: Path) -> None:
    paths = manifest_paths(directory)
    if not paths:
        raise HarnessError(f"No Feature Manifest found in {directory}")
    for path in paths:
        normalized = validate_manifest(load_manifest(path), path)
        if normalized.get("schemaVersion") == 3:
            validate_plan_document(Path(normalized["artifacts"]["plan"]), directory)
    roles_path = directory.parent / "roles.md"
    if roles_path.is_file():
        role_ids = set(
            re.findall(
                r"^Stable Role ID: `([a-z][a-z0-9-]*)`$",
                roles_path.read_text(encoding="utf-8"),
                flags=re.MULTILINE,
            )
        )
        if role_ids != ROLE_IDS:
            missing = sorted(ROLE_IDS.difference(role_ids))
            unknown = sorted(role_ids.difference(ROLE_IDS))
            details = []
            if missing:
                details.append(f"missing documented roles: {', '.join(missing)}")
            if unknown:
                details.append(f"unknown documented roles: {', '.join(unknown)}")
            raise HarnessError(f"Role catalog mismatch in {roles_path}: {'; '.join(details)}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate-all")
    validate_parser.add_argument("directory", type=Path)
    schedule_parser = subparsers.add_parser("schedule")
    schedule_parser.add_argument("manifest", type=Path)
    schedule_parser.add_argument("--runtime-workers", type=int, default=3)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        if arguments.command == "validate-all":
            validate_all(arguments.directory)
            return 0
        result = schedule_manifest(
            load_manifest(arguments.manifest),
            arguments.manifest,
            arguments.runtime_workers,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=False))
        return 0
    except HarnessError as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
