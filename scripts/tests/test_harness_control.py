from __future__ import annotations

from contextlib import contextmanager, redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
import os
import fcntl
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from scripts import harness_control, harness_scheduler


class ShellCommandTest(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parents[2]
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.temp_dir = Path(self.temporary_directory.name)

    def run_harness(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(self.repo_root / "scripts/harness.sh"), *arguments],
            cwd=self.temp_dir,
            text=True,
            capture_output=True,
        )

    def test_harness_commands_work_outside_repository_root(self):
        result = self.run_harness("doctor")

        self.assertEqual(0, result.returncode, result.stderr)

    def test_unknown_control_command_fails(self):
        result = self.run_harness("validate-feature", "missing-feature-v1")

        self.assertNotEqual(0, result.returncode)
        self.assertIn("Feature Manifest not found", result.stderr)


def strict_manifest() -> dict:
    return {
        "schemaVersion": 3,
        "featureId": "sample-control-v1",
        "displayName": "Sample Control",
        "revision": 1,
        "workflowProfile": "FULL",
        "status": "TEST_READY",
        "previousStatus": "SPEC_READY",
        "currentRole": "implementation",
        "artifacts": {
            "plan": "docs/harness/features/sample-control-v1/plan.md",
            "latestRun": None,
            "latestReview": None,
        },
        "provenance": {"baseCommit": "1" * 40, "implementationCommit": None},
        "verification": {
            "uiChange": False,
            "screenshotPlan": None,
            "screenshotRunId": None,
            "requiredHarnessTasks": ["unit"],
            "requiredTestClasses": [],
        },
        "control": {
            "contractVersion": 1,
            "writeScopes": ["app/**"],
            "reviewRequired": True,
            "implementers": ["implementer-a"],
            "evidence": {"red": None, "verify": None, "review": None},
        },
        "execution": None,
        "blockers": [],
    }


def legacy_active_manifest(schema_version: int) -> dict:
    feature_id = f"legacy-active-v{schema_version}"
    value = {
        "schemaVersion": schema_version,
        "featureId": feature_id,
        "displayName": "Legacy Active",
        "revision": 1,
        "status": "TEST_READY",
        "previousStatus": "SPEC_READY",
        "currentRole": "implementation",
        "artifacts": {
            "request": f"docs/harness/requests/{feature_id}.md",
            "spec": f"docs/harness/specs/{feature_id}.spec.md",
            "testPlan": f"docs/harness/tests/{feature_id}.test-plan.md",
        },
        "provenance": {
            "baseCommit": None,
            "implementationCommit": None,
        },
        "verification": {
            "requiredHarnessTasks": [],
            "requiredTestClasses": [],
        },
        "blockers": [],
    }
    if schema_version == 2:
        value["workflowProfile"] = "FULL"
        value["execution"] = None
    return value


def minimal_screenshot_plan(feature_id: str) -> dict:
    profiles = (
        ("compact", 1.0, ["compact"]),
        ("large-font", 1.5, ["large-font"]),
    )
    return {
        "schemaVersion": 1,
        "featureId": feature_id,
        "deviceProfiles": [
            {
                "id": profile_id,
                "widthPx": 320,
                "heightPx": 480,
                "densityDpi": 320,
                "fontScale": font_scale,
                "locale": "zh-CN",
                "coverageTags": coverage_tags,
            }
            for profile_id, font_scale, coverage_tags in profiles
        ],
        "scenarios": [
            {
                "id": profile_id,
                "description": profile_id,
                "deviceProfile": profile_id,
                "screenshot": f"{profile_id}.png",
                "hierarchy": f"{profile_id}.xml",
                "checks": [
                    {"type": "withinViewport", "viewIds": ["root"]}
                ],
            }
            for profile_id, _font_scale, _coverage_tags in profiles
        ],
    }


def valid_plan_text(marker: str = "Plan") -> str:
    headings = (
        "Intent",
        "Scope",
        "Execution Boundaries",
        "Rules",
        "Architecture And Design",
        "Risks And Compatibility",
        "Test And Verification",
        "Rollback",
        "Result",
    )
    return f"# {marker}\n\n" + "\n\n".join(
        f"## {heading}\n\n{marker}" for heading in headings
    ) + "\n"


class TemporaryGitRepository:
    def __init__(self, path: Path):
        self.path = path
        self.run("init", "-q")
        self.run("config", "user.name", "Harness Test")
        self.run("config", "user.email", "harness-test@example.com")
        policy = self.path / "docs/harness/policy.json"
        policy.parent.mkdir(parents=True, exist_ok=True)
        policy.write_text(
            json.dumps({"schemaVersion": 1, "collaborationMode": "SOLO"}) + "\n",
            encoding="utf-8",
        )

    def run(self, *arguments: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(self.path), *arguments],
            text=True,
            capture_output=True,
        )
        if result.returncode != 0:
            raise AssertionError(result.stderr)
        return result.stdout.strip()

    def commit(self, changes: dict[str, str | None], message: str = "fixture") -> str:
        for relative, content in changes.items():
            path = self.path / relative
            if content is None:
                path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        self.run("add", "-A")
        self.run("commit", "-qm", message)
        return self.run("rev-parse", "HEAD")

    def checkout(self, revision: str, *, branch: str | None = None) -> None:
        if branch is None:
            self.run("checkout", "-q", revision)
        else:
            self.run("checkout", "-qb", branch, revision)


class GitScopeTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.repo = TemporaryGitRepository(Path(self.temporary_directory.name))

    def feature_manifest(self, base: str, implementation: str) -> dict:
        value = strict_manifest()
        value["provenance"] = {
            "baseCommit": base,
            "implementationCommit": implementation,
        }
        return value

    def task_manifest(
        self,
        *,
        feature_base: str,
        implementation: str,
        task_base: str,
        task_commit: str,
        actual_scope: str = "app/**",
        claimed_paths: list[str] | None = None,
    ) -> dict:
        value = self.feature_manifest(feature_base, implementation)
        value["execution"] = {
            "revision": 1,
            "strategy": "serial",
            "maxWorkers": 1,
            "maxDepth": 1,
            "tasks": [
                {
                    "id": "implementation",
                    "kind": "task",
                    "role": "implementation",
                    "parentTask": None,
                    "dependsOn": [],
                    "readScopes": [],
                    "writeScopes": [actual_scope],
                    "status": "SUCCEEDED",
                    "attempt": 1,
                    "maxAttempts": 1,
                    "required": True,
                    "riskLevel": "LOW",
                    "output": {
                        "summary": "implemented",
                        "changedPaths": (
                            harness_control.git_changed_paths(
                                self.repo.path, task_base, task_commit
                            )
                            if claimed_paths is None
                            else claimed_paths
                        ),
                        "baseCommit": task_base,
                        "commit": task_commit,
                        "evidence": [],
                        "blockers": [],
                    },
                }
            ],
        }
        return value

    def test_git_helpers_handle_existence_ancestry_empty_diff_and_unusual_paths(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        unusual = "app/space and line\nbreak.kt"
        implementation = self.repo.commit({unusual: "two"}, "unusual path")

        self.assertTrue(harness_control.git_commit_exists(self.repo.path, base))
        self.assertFalse(harness_control.git_commit_exists(self.repo.path, "f" * 40))
        self.assertTrue(
            harness_control.git_is_ancestor(self.repo.path, base, implementation)
        )
        self.assertFalse(
            harness_control.git_is_ancestor(self.repo.path, implementation, base)
        )
        self.assertEqual([], harness_control.git_changed_paths(self.repo.path, base, base))
        self.assertEqual(
            [unusual],
            harness_control.git_changed_paths(self.repo.path, base, implementation),
        )

    def test_feature_diff_outside_control_scope_fails(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        implementation = self.repo.commit({"HARNESS.md": "unauthorized"}, "outside")
        value = self.feature_manifest(base, implementation)

        with self.assertRaisesRegex(
            harness_control.ControlError, "outside control.writeScopes"
        ):
            harness_control.validate_feature_diff(value, self.repo.path)

    def test_feature_deletion_outside_control_scope_fails(self):
        base = self.repo.commit({"HARNESS.md": "protected"}, "base")
        implementation = self.repo.commit({"HARNESS.md": None}, "delete outside")
        value = self.feature_manifest(base, implementation)

        with self.assertRaisesRegex(
            harness_control.ControlError, "outside control.writeScopes"
        ):
            harness_control.validate_feature_diff(value, self.repo.path)

    def test_feature_diff_requires_existing_ancestral_commits(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        implementation = self.repo.commit({"app/allowed.kt": "two"}, "head")

        missing = self.feature_manifest(base, "f" * 40)
        with self.assertRaisesRegex(harness_control.ControlError, "does not exist"):
            harness_control.validate_feature_diff(missing, self.repo.path)

        self.repo.checkout(base, branch="sibling")
        sibling = self.repo.commit({"app/sibling.kt": "one"}, "sibling")
        non_ancestral = self.feature_manifest(implementation, sibling)
        with self.assertRaisesRegex(harness_control.ControlError, "not an ancestor"):
            harness_control.validate_feature_diff(non_ancestral, self.repo.path)

    def test_feature_diff_allows_empty_diff_and_integration_merge(self):
        base = self.repo.commit({"app/base.kt": "one"}, "base")
        harness_control.validate_feature_diff(
            self.feature_manifest(base, base), self.repo.path
        )

        self.repo.checkout(base, branch="worker")
        worker = self.repo.commit({"app/worker.kt": "one"}, "worker")
        self.repo.checkout(base, branch="integration")
        self.repo.commit({"app/integration.kt": "one"}, "integration")
        self.repo.run("merge", "--no-ff", "-qm", "merge worker", worker)
        merge_commit = self.repo.run("rev-parse", "HEAD")
        harness_control.validate_feature_diff(
            self.feature_manifest(base, merge_commit), self.repo.path
        )

    def test_feature_rename_checks_both_source_and_destination_scopes(self):
        base = self.repo.commit({"outside/secret.kt": "one"}, "base")
        (self.repo.path / "app").mkdir()
        self.repo.run("mv", "outside/secret.kt", "app/allowed.kt")
        self.repo.run("commit", "-qm", "rename into scope")
        implementation = self.repo.run("rev-parse", "HEAD")
        self.repo.run("config", "diff.renames", "false")

        with self.assertRaisesRegex(
            harness_control.ControlError, "outside control.writeScopes"
        ):
            harness_control.validate_feature_diff(
                self.feature_manifest(base, implementation), self.repo.path
            )

    def test_task_diff_accepts_uppercase_full_commit_id(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        task_commit = self.repo.commit({"app/allowed.kt": "two"}, "task")
        value = self.task_manifest(
            feature_base=base,
            implementation=task_commit,
            task_base=base,
            task_commit=task_commit.upper(),
            claimed_paths=["app/allowed.kt"],
        )

        harness_control.validate_task_diffs(value, self.repo.path)

    def test_task_rename_changed_paths_ignore_repository_rename_config(self):
        base = self.repo.commit({"app/old.kt": "one"}, "base")
        self.repo.run("mv", "app/old.kt", "app/new.kt")
        self.repo.run("commit", "-qm", "rename task path")
        task_commit = self.repo.run("rev-parse", "HEAD")
        expected_paths = ["app/new.kt"]

        for rename_config in ("true", "false"):
            with self.subTest(diff_renames=rename_config):
                self.repo.run("config", "diff.renames", rename_config)
                self.assertEqual(
                    expected_paths,
                    harness_control.git_changed_paths(
                        self.repo.path, base, task_commit
                    ),
                )
                value = self.task_manifest(
                    feature_base=base,
                    implementation=task_commit,
                    task_base=base,
                    task_commit=task_commit,
                    claimed_paths=expected_paths,
                )
                harness_control.validate_task_diffs(value, self.repo.path)

    def test_task_changed_paths_must_equal_commit_diff(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        task_commit = self.repo.commit({"app/allowed.kt": "two"}, "task")
        value = self.task_manifest(
            feature_base=base,
            implementation=task_commit,
            task_base=base,
            task_commit=task_commit,
            claimed_paths=["HARNESS.md"],
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "changedPaths does not match"
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_task_deletion_changed_paths_must_equal_commit_diff(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        task_commit = self.repo.commit({"app/allowed.kt": None}, "delete task path")
        value = self.task_manifest(
            feature_base=base,
            implementation=task_commit,
            task_base=base,
            task_commit=task_commit,
            claimed_paths=[],
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "changedPaths does not match"
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_task_deletion_must_fit_task_write_scope(self):
        base = self.repo.commit({"outside/secret.kt": "one"}, "base")
        task_commit = self.repo.commit({"outside/secret.kt": None}, "delete outside")
        value = self.task_manifest(
            feature_base=base,
            implementation=task_commit,
            task_base=base,
            task_commit=task_commit,
            actual_scope="app/**",
            claimed_paths=["outside/secret.kt"],
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "outside task writeScopes"
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_read_only_task_deletion_cannot_claim_empty_changed_paths(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        task_commit = self.repo.commit({"app/allowed.kt": None}, "delete read-only")
        value = self.task_manifest(
            feature_base=base,
            implementation=task_commit,
            task_base=base,
            task_commit=task_commit,
            claimed_paths=[],
        )
        value["execution"]["tasks"][0]["writeScopes"] = []

        with self.assertRaisesRegex(
            harness_control.ControlError, "changedPaths does not match"
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_task_diff_must_fit_task_scope_and_reach_integration(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        task_commit = self.repo.commit({"app/allowed.kt": "two"}, "task")
        outside_scope = self.task_manifest(
            feature_base=base,
            implementation=task_commit,
            task_base=base,
            task_commit=task_commit,
            actual_scope="scripts/tests/**",
        )
        with self.assertRaisesRegex(
            harness_control.ControlError, "outside task writeScopes"
        ):
            harness_control.validate_task_diffs(outside_scope, self.repo.path)

        self.repo.checkout(base, branch="integration")
        integration = self.repo.commit({"app/integration.kt": "one"}, "integration")
        unreachable = self.task_manifest(
            feature_base=base,
            implementation=integration,
            task_base=base,
            task_commit=task_commit,
        )
        with self.assertRaisesRegex(
            harness_control.ControlError, "not reachable from Integration Commit"
        ):
            harness_control.validate_task_diffs(unreachable, self.repo.path)

    def test_task_commit_must_not_be_merge(self):
        base = self.repo.commit({"app/base.kt": "one"}, "base")
        self.repo.checkout(base, branch="left")
        left = self.repo.commit({"app/left.kt": "one"}, "left")
        self.repo.checkout(base, branch="right")
        self.repo.commit({"app/right.kt": "one"}, "right")
        self.repo.run("merge", "--no-ff", "-qm", "merge left", left)
        merge_commit = self.repo.run("rev-parse", "HEAD")
        value = self.task_manifest(
            feature_base=base,
            implementation=merge_commit,
            task_base=base,
            task_commit=merge_commit,
        )

        with self.assertRaisesRegex(harness_control.ControlError, "must not be a Merge"):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_integration_diff_must_be_covered_by_successful_task_scope(self):
        base = self.repo.commit({"app/worker.kt": "one"}, "base")
        task_commit = self.repo.commit({"app/worker.kt": "two"}, "task")
        integration = self.repo.commit({"app/unclaimed.kt": "one"}, "integration")
        value = self.task_manifest(
            feature_base=base,
            implementation=integration,
            task_base=base,
            task_commit=task_commit,
            actual_scope="app/worker.kt",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "not covered by successful task scopes"
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_unbound_empty_write_task_cannot_cover_integration_diff(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        implementation = self.repo.commit(
            {"app/allowed.kt": "two"}, "integration"
        )
        value = self.task_manifest(
            feature_base=base,
            implementation=implementation,
            task_base=base,
            task_commit=implementation,
            claimed_paths=[],
        )
        output = value["execution"]["tasks"][0]["output"]
        output.pop("baseCommit")
        output.pop("commit")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "provenance|validated task|not covered",
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_real_empty_task_diff_cannot_cover_later_integration_path(self):
        base = self.repo.commit({"app/allowed.kt": "one"}, "base")
        implementation = self.repo.commit(
            {"app/allowed.kt": "two"}, "integration"
        )
        value = self.task_manifest(
            feature_base=base,
            implementation=implementation,
            task_base=base,
            task_commit=base,
            claimed_paths=[],
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "validated task|not covered",
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_nonempty_task_diff_scope_cannot_cover_unclaimed_integration_path(self):
        base = self.repo.commit({"app/base.kt": "one"}, "base")
        task_commit = self.repo.commit(
            {"app/task.kt": "one"}, "validated task"
        )
        implementation = self.repo.commit(
            {"app/integration.kt": "one"}, "extra integration path"
        )
        value = self.task_manifest(
            feature_base=base,
            implementation=implementation,
            task_base=base,
            task_commit=task_commit,
            actual_scope="app/**",
            claimed_paths=["app/task.kt"],
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "validated task|not covered",
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_literal_glob_filename_covers_only_itself_in_task_diff_union(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        task_commit = self.repo.commit(
            {"app/**": "literal glob-looking filename\n"}, "validated task"
        )
        implementation = self.repo.commit(
            {"app/uncovered.py": "UNCOVERED = True\n"},
            "extra integration path",
        )
        value = self.task_manifest(
            feature_base=base,
            implementation=implementation,
            task_base=base,
            task_commit=task_commit,
            actual_scope="app/**",
            claimed_paths=["app/**"],
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "validated task|not covered",
        ):
            harness_control.validate_task_diffs(value, self.repo.path)

    def test_union_of_validated_task_diffs_covers_integration_paths(self):
        base = self.repo.commit({"app/base.kt": "one"}, "base")
        first = self.repo.commit({"app/first.kt": "one"}, "first task")
        implementation = self.repo.commit(
            {"app/second.kt": "one"}, "second task"
        )
        value = self.task_manifest(
            feature_base=base,
            implementation=implementation,
            task_base=base,
            task_commit=first,
            actual_scope="app/first.kt",
            claimed_paths=["app/first.kt"],
        )
        second = deepcopy(value["execution"]["tasks"][0])
        second["id"] = "second-task"
        second["writeScopes"] = ["app/second.kt"]
        second["output"] = {
            **second["output"],
            "changedPaths": ["app/second.kt"],
            "baseCommit": first,
            "commit": implementation,
        }
        value["execution"]["tasks"].append(second)

        harness_control.validate_task_diffs(value, self.repo.path)


class ControlManifestTest(unittest.TestCase):
    def test_active_feature_without_control_is_rejected(self):
        value = strict_manifest()
        value.pop("control")
        with self.assertRaisesRegex(
            harness_control.ControlError, "active Feature requires control"
        ):
            harness_control.enforcement_mode(value)

    def test_done_feature_without_control_is_legacy_frozen(self):
        value = strict_manifest()
        value["status"] = "DONE"
        value.pop("control")
        self.assertEqual("LEGACY_FROZEN", harness_control.enforcement_mode(value))

    def test_active_schema_two_uses_legacy_compatibility_not_strict_control(self):
        value = legacy_active_manifest(2)

        normalized = harness_scheduler.validate_manifest(value)
        try:
            mode = harness_control.enforcement_mode(value)
        except harness_control.ControlError as error:
            self.fail(f"active schema-v2 compatibility was rejected: {error}")

        self.assertEqual(2, normalized["schemaVersion"])
        self.assertIsNot(mode, harness_control.EnforcementMode.STRICT)
        self.assertIsNot(mode, harness_control.EnforcementMode.LEGACY_FROZEN)
        harness_control.validate_manifest_shape(value)

    def test_active_schema_one_uses_legacy_compatibility_not_strict_control(self):
        value = legacy_active_manifest(1)

        normalized = harness_scheduler.validate_manifest(value)
        try:
            mode = harness_control.enforcement_mode(value)
        except harness_control.ControlError as error:
            self.fail(f"active schema-v1 compatibility was rejected: {error}")

        self.assertEqual(1, value["schemaVersion"])
        self.assertEqual("FULL", normalized["workflowProfile"])
        self.assertIsNot(mode, harness_control.EnforcementMode.STRICT)
        self.assertIsNot(mode, harness_control.EnforcementMode.LEGACY_FROZEN)
        harness_control.validate_manifest_shape(value)

    def test_legacy_schema_is_classified_before_extra_control_object(self):
        for schema_version in (1, 2):
            with self.subTest(schema_version=schema_version):
                value = legacy_active_manifest(schema_version)
                value["control"] = {"contractVersion": 1}

                self.assertEqual(
                    harness_control.EnforcementMode.LEGACY_COMPATIBLE,
                    harness_control.enforcement_mode(value),
                )

    def test_missing_malformed_and_unknown_schema_versions_fail_closed(self):
        for schema_version in (None, True, "3", 4):
            with self.subTest(schema_version=schema_version):
                value = strict_manifest()
                if schema_version is None:
                    value.pop("schemaVersion")
                else:
                    value["schemaVersion"] = schema_version

                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "schemaVersion.*integer 1, 2, or 3",
                ):
                    harness_control.enforcement_mode(value)

    def test_contract_version_must_be_integer_one_or_two(self):
        for contract_version in (True, 1.0, "1", 0, 3):
            with self.subTest(contract_version=contract_version):
                value = strict_manifest()
                value["control"]["contractVersion"] = contract_version
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "active Feature requires control contractVersion 1 or 2",
                ):
                    harness_control.enforcement_mode(value)

    def test_invalid_feature_status_is_rejected(self):
        value = strict_manifest()
        value["status"] = "BANANA"
        with self.assertRaisesRegex(
            harness_control.ControlError, "invalid Feature status"
        ):
            harness_control.validate_manifest_shape(value)

    def test_strict_control_rejects_missing_fields(self):
        for field in ("writeScopes", "reviewRequired", "implementers", "evidence"):
            with self.subTest(field=field):
                value = strict_manifest()
                value["control"].pop(field)
                with self.assertRaisesRegex(
                    harness_control.ControlError, "control is missing field"
                ):
                    harness_control.validate_manifest_shape(value)

    def test_strict_control_rejects_unknown_field(self):
        value = strict_manifest()
        value["control"]["unknown"] = True
        with self.assertRaisesRegex(
            harness_control.ControlError, "control has unknown field"
        ):
            harness_control.validate_manifest_shape(value)

    def test_revision_must_be_positive_integer(self):
        for revision in (0, -1, "1", True):
            with self.subTest(revision=revision):
                value = strict_manifest()
                value["revision"] = revision
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "revision must be a positive integer",
                ):
                    harness_control.validate_manifest_shape(value)

    def test_invalid_profile_status_and_role_are_rejected(self):
        cases = (
            ("workflowProfile", "BANANA", "invalid workflowProfile"),
            ("status", "BANANA", "invalid Feature status"),
            ("previousStatus", "BANANA", "invalid previousStatus"),
            ("currentRole", "banana-role", "invalid currentRole"),
        )
        for field, invalid, message in cases:
            with self.subTest(field=field):
                value = strict_manifest()
                value[field] = invalid
                with self.assertRaisesRegex(ValueError, message):
                    harness_control.validate_manifest_shape(value)

    def test_strict_role_display_must_match_canonical_role_catalog_when_present(self):
        value = strict_manifest()
        harness_control.validate_manifest_shape(value)

        value["currentRoleDisplayName"] = "Review Agent"
        with self.assertRaisesRegex(
            harness_control.ControlError, "currentRoleDisplayName.*implementation"
        ):
            harness_control.validate_manifest_shape(value)

        value["currentRoleDisplayName"] = "Implementation Agent"
        harness_control.validate_manifest_shape(value)

    def test_enum_fields_reject_non_string_values_as_validation_errors(self):
        cases = (
            (
                "workflowProfile",
                ([], {}, 1, None),
                "invalid workflowProfile",
            ),
            ("status", ([], {}, 1, None), "invalid Feature status"),
            ("previousStatus", ([], {}, 1), "invalid previousStatus"),
            ("currentRole", ([], {}, 1, None), "invalid currentRole"),
        )
        for field, invalid_values, message in cases:
            for invalid in invalid_values:
                with self.subTest(field=field, invalid=invalid):
                    value = strict_manifest()
                    value[field] = invalid
                    try:
                        harness_control.validate_manifest_shape(value)
                    except Exception as error:
                        self.assertIsInstance(error, ValueError)
                        self.assertRegex(str(error), message)
                    else:
                        self.fail(f"{field} accepted non-string value {invalid!r}")

    def test_blockers_must_be_a_list(self):
        for blockers in (None, "blocked", {}):
            with self.subTest(blockers=blockers):
                value = strict_manifest()
                value["blockers"] = blockers
                with self.assertRaisesRegex(
                    harness_control.ControlError, "blockers must be a list"
                ):
                    harness_control.validate_manifest_shape(value)

    def test_commit_ids_must_not_be_abbreviated(self):
        for field in ("baseCommit", "implementationCommit"):
            with self.subTest(field=field):
                value = strict_manifest()
                value["provenance"][field] = "abc123"
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    f"provenance.{field} must be a full 40-character Git commit",
                ):
                    harness_control.validate_manifest_shape(value)

    def test_write_scopes_must_be_unique_and_safe(self):
        value = strict_manifest()
        value["control"]["writeScopes"] = ["app/**", "app/**"]
        with self.assertRaisesRegex(
            harness_control.ControlError,
            "control.writeScopes must not contain duplicates",
        ):
            harness_control.validate_manifest_shape(value)

        for scope in (
            "",
            "/app/**",
            "../app/**",
            "app/*",
            "app/../secret",
            "scripts//harness_control.py",
            "scripts/./harness_control.py",
        ):
            with self.subTest(scope=scope):
                value = strict_manifest()
                value["control"]["writeScopes"] = [scope]
                with self.assertRaisesRegex(
                    harness_control.ControlError, "control.writeScopes has unsafe scope"
                ):
                    harness_control.validate_manifest_shape(value)

    def test_implementer_ids_must_be_non_empty(self):
        for implementers in ([], [""], ["  "], [1]):
            with self.subTest(implementers=implementers):
                value = strict_manifest()
                value["control"]["implementers"] = implementers
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "control.implementers must contain non-empty IDs",
                ):
                    harness_control.validate_manifest_shape(value)

    def test_review_required_must_be_boolean(self):
        for review_required in (None, 0, 1, "true"):
            with self.subTest(review_required=review_required):
                value = strict_manifest()
                value["control"]["reviewRequired"] = review_required
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "control.reviewRequired must be boolean",
                ):
                    harness_control.validate_manifest_shape(value)

    def test_strict_manifest_shape_is_accepted(self):
        harness_control.validate_manifest_shape(strict_manifest())

    def test_validate_all_reports_strict_and_legacy_modes(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            directory = root / "docs" / "harness" / "features"
            policy = root / "docs/harness/policy.json"
            policy.parent.mkdir(parents=True, exist_ok=True)
            policy.write_text(
                json.dumps({"schemaVersion": 1, "collaborationMode": "SOLO"}),
                encoding="utf-8",
            )
            strict_value = strict_manifest()
            strict_path = directory / strict_value["featureId"] / "manifest.json"
            strict_path.parent.mkdir(parents=True)
            strict_path.write_text(json.dumps(strict_value), encoding="utf-8")

            legacy_value = deepcopy(strict_value)
            legacy_value["featureId"] = "legacy-done-v1"
            legacy_value["status"] = "DONE"
            legacy_value["artifacts"]["plan"] = (
                "docs/harness/features/legacy-done-v1/plan.md"
            )
            legacy_value.pop("control")
            legacy_path = directory / legacy_value["featureId"] / "manifest.json"
            legacy_path.parent.mkdir(parents=True)
            legacy_path.write_text(json.dumps(legacy_value), encoding="utf-8")

            self.assertEqual(
                [
                    {
                        "featureId": "legacy-done-v1",
                        "mode": "LEGACY_FROZEN",
                        "path": "docs/harness/features/legacy-done-v1/manifest.json",
                    },
                    {
                        "featureId": "sample-control-v1",
                        "mode": "STRICT",
                        "path": "docs/harness/features/sample-control-v1/manifest.json",
                    },
                ],
                harness_control.validate_all(directory, root),
            )


class LegacyValidationEntryPointTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        policy = self.root / "docs/harness/policy.json"
        policy.parent.mkdir(parents=True, exist_ok=True)
        policy.write_text(
            json.dumps({"schemaVersion": 1, "collaborationMode": "SOLO"}),
            encoding="utf-8",
        )
        self.manifest = legacy_active_manifest(1)
        self.manifest_path = (
            self.root
            / "docs"
            / "harness"
            / "features"
            / f"{self.manifest['featureId']}.json"
        )
        self.manifest_path.parent.mkdir(parents=True)
        self.manifest_path.write_text(
            json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8"
        )
        for artifact in self.manifest["artifacts"].values():
            path = self.root / artifact
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# Legacy Artifact\n", encoding="utf-8")
        self.control_script = Path(__file__).resolve().parents[1] / "harness_control.py"

    def run_control(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(self.control_script),
                *arguments,
                "--root",
                str(self.root),
            ],
            text=True,
            capture_output=True,
        )

    def test_validate_feature_entry_point_accepts_active_schema_one(self):
        result = self.run_control(
            "validate-feature", self.manifest["featureId"]
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([], json.loads(result.stdout))

    def test_doctor_entry_point_does_not_report_active_schema_one_as_error(self):
        result = self.run_control("doctor")

        self.assertEqual(0, result.returncode, result.stderr)
        diagnostics = json.loads(result.stdout)
        self.assertEqual(1, len(diagnostics))
        self.assertNotEqual("ERROR", diagnostics[0]["severity"])
        self.assertEqual(self.manifest["featureId"], diagnostics[0]["featureId"])


class RepositoryMigrationTest(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parents[2]

    def test_all_active_repository_features_are_strict(self):
        diagnostics = harness_control._doctor_results(self.repo_root)
        errors = [item for item in diagnostics if item["severity"] == "ERROR"]
        self.assertEqual([], errors)
        harness_control.validate_all(
            self.repo_root / "docs/harness/features", self.repo_root
        )

    def test_control_plane_feature_scope_covers_current_repository_diff(self):
        manifest_path = (
            self.repo_root
            / "docs"
            / "harness"
            / "features"
            / "harness-control-plane-closure-v1"
            / "manifest.json"
        )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        # Bind to the Feature's own recorded implementationCommit rather than the
        # live HEAD, so later unrelated work on other Features cannot make this
        # historical-scope assertion fail.
        implementation = manifest["provenance"]["implementationCommit"]
        self.assertRegex(implementation, r"^[0-9a-f]{40}$")

        harness_control.validate_feature_diff(manifest, self.repo_root)

    def test_pre_policy_historical_ci_head_is_rejected(self):
        base = "6999153aec63bc3dcf641621451fe892142151cd"
        # This historical Head predates the now-mandatory collaboration policy.
        # The current CI contract intentionally rejects replaying it as a Head.
        head = "f09ce774bdc79fa6b1a7caa86b3194254d0d1ca2"
        self.assertRegex(head, r"^[0-9a-f]{40}$")
        with self.assertRaisesRegex(
            harness_control.ControlError, "policy.json"
        ):
            harness_control.validate_ci_range(self.repo_root, base, head)


class FreshTestEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        self.results = (
            self.root
            / "app"
            / "build"
            / "test-results"
            / "testDebugUnitTest"
        )
        self.results.mkdir(parents=True)

    def write_suite(
        self,
        *,
        classname: str = "sample.RequiredTest",
        tests: int = 1,
        failures: int = 0,
        errors: int = 0,
        filename: str = "TEST-sample.RequiredTest.xml",
    ) -> Path:
        path = self.results / filename
        path.write_text(
            (
                f'<testsuite name="{classname}" tests="{tests}" '
                f'failures="{failures}" errors="{errors}">'
                f'<testcase classname="{classname}" name="runs"/>'
                "</testsuite>"
            ),
            encoding="utf-8",
        )
        return path

    def write_xml(self, content: str, filename: str = "TEST-custom.xml") -> Path:
        path = self.results / filename
        path.write_text(content, encoding="utf-8")
        return path

    def test_new_passing_nonzero_suite_satisfies_exact_required_class(self):
        before = harness_control.snapshot_test_results(self.root)
        report = self.write_suite()

        self.assertEqual(
            [report.relative_to(self.root).as_posix()],
            harness_control.validate_fresh_test_results(
                self.root, before, ["sample.RequiredTest"]
            ),
        )

    def test_stale_test_xml_does_not_satisfy_required_class(self):
        self.write_suite()
        unchanged = harness_control.snapshot_test_results(self.root)

        with self.assertRaisesRegex(
            harness_control.ControlError, "no fresh execution evidence"
        ):
            harness_control.validate_fresh_test_results(
                self.root, unchanged, ["sample.RequiredTest"]
            )

    def test_failed_suite_is_rejected_even_when_classname_matches(self):
        self.write_suite(failures=1)

        with self.assertRaisesRegex(
            harness_control.ControlError, "failed test suite"
        ):
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            )

    def test_error_suite_is_rejected_even_when_classname_matches(self):
        self.write_suite(errors=1)

        with self.assertRaisesRegex(
            harness_control.ControlError, "failed test suite"
        ):
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            )

    def test_zero_test_suite_is_rejected(self):
        self.write_suite(tests=0)

        with self.assertRaisesRegex(
            harness_control.ControlError, "zero tests"
        ):
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            )

    def test_similar_classname_does_not_satisfy_exact_required_class(self):
        self.write_suite(classname="sample.RequiredTestExtra")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "required test class has no fresh execution evidence",
        ):
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            )

    def test_required_class_with_only_skipped_testcase_is_rejected(self):
        self.write_xml(
            '<testsuite tests="1" failures="0" errors="0" skipped="1">'
            '<testcase classname="sample.RequiredTest" name="skipped">'
            '<skipped/></testcase></testsuite>'
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "required test class has no fresh execution evidence",
        ):
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            )

    def test_skipped_testcase_child_is_rejected_without_suite_count(self):
        self.write_xml(
            '<testsuite tests="1" failures="0" errors="0">'
            '<testcase classname="sample.RequiredTest" name="skipped">'
            '<skipped/></testcase></testsuite>'
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "required test class has no fresh execution evidence",
        ):
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            )

    def test_unrelated_skipped_test_does_not_hide_required_passing_test(self):
        report = self.write_xml(
            '<testsuite tests="2" failures="0" errors="0" skipped="1">'
            '<testcase classname="sample.OptionalTest" name="skipped">'
            '<skipped/></testcase>'
            '<testcase classname="sample.RequiredTest" name="runs"/>'
            '</testsuite>'
        )

        self.assertEqual(
            [report.relative_to(self.root).as_posix()],
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            ),
        )

    def test_same_required_class_passes_when_one_case_runs_and_one_is_skipped(self):
        report = self.write_xml(
            '<testsuite tests="2" failures="0" errors="0" skipped="1">'
            '<testcase classname="sample.RequiredTest" name="skipped">'
            '<skipped/></testcase>'
            '<testcase classname="sample.RequiredTest" name="runs"/>'
            '</testsuite>'
        )

        self.assertEqual(
            [report.relative_to(self.root).as_posix()],
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            ),
        )

    def test_namespaced_nested_skipped_required_class_is_rejected(self):
        self.write_xml(
            '<testsuites xmlns="urn:junit">'
            '<testsuite tests="1" failures="0" errors="0" skipped="1">'
            '<testcase classname="sample.RequiredTest" name="skipped">'
            '<skipped/></testcase></testsuite></testsuites>'
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "required test class has no fresh execution evidence",
        ):
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            )

    def test_malformed_skipped_count_fails_closed(self):
        self.write_xml(
            '<testsuite tests="1" failures="0" errors="0" skipped="many">'
            '<testcase classname="sample.RequiredTest" name="runs"/>'
            '</testsuite>'
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "invalid numeric skipped count"
        ):
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            )

    def test_nested_worktree_and_git_checkout_xml_do_not_contaminate_results(self):
        report = self.write_suite()
        contaminants = (
            self.root
            / ".worktrees"
            / "other"
            / "app"
            / "build"
            / "test-results"
            / "testDebugUnitTest"
            / "TEST-contaminant.xml",
            self.root
            / "vendor"
            / "checkout"
            / "app"
            / "build"
            / "test-results"
            / "testDebugUnitTest"
            / "TEST-contaminant.xml",
        )
        for contaminant in contaminants:
            contaminant.parent.mkdir(parents=True)
            contaminant.write_text(
                '<testsuite tests="1" failures="1" errors="0">'
                '<testcase classname="sample.RequiredTest" name="fails"/>'
                "</testsuite>",
                encoding="utf-8",
            )
        nested_git = self.root / "vendor" / "checkout" / ".git"
        nested_git.write_text("gitdir: elsewhere\n", encoding="utf-8")

        self.assertEqual(
            [report.relative_to(self.root).as_posix()],
            harness_control.validate_fresh_test_results(
                self.root, {}, ["sample.RequiredTest"]
            ),
        )


class VerifyCommandTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        self.manifest = strict_manifest()
        self.manifest["status"] = "IMPLEMENTED"
        self.manifest["previousStatus"] = "RED_CONFIRMED"
        self.manifest["currentRole"] = "harness-runner"
        self.manifest["provenance"]["implementationCommit"] = "2" * 40
        self.manifest["verification"]["requiredHarnessTasks"] = ["unit", "build"]
        self.manifest["verification"]["requiredTestClasses"] = [
            "sample.RequiredTest"
        ]
        self.bundle = (
            self.root
            / "docs"
            / "harness"
            / "features"
            / self.manifest["featureId"]
        )
        self.bundle.mkdir(parents=True)
        (self.bundle / "plan.md").write_text("# Plan\n", encoding="utf-8")
        self.write_manifest()
        self.write_source("test")
        self.calls: list[tuple[list[str], dict]] = []

    def harness_fixture(self, root: Path) -> Path:
        source = Path(__file__).resolve().parents[1] / "harness.sh"
        harness = root / "scripts" / "harness.sh"
        harness.parent.mkdir(parents=True, exist_ok=True)
        harness.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        harness.chmod(0o700)
        return harness

    def write_manifest(self) -> None:
        (self.bundle / "manifest.json").write_text(
            json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8"
        )

    def write_source(self, source_set: str) -> Path:
        path = (
            self.root
            / "app"
            / "src"
            / source_set
            / "kotlin"
            / "sample"
            / "RequiredTest.kt"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("package sample\nclass RequiredTest\n", encoding="utf-8")
        return path

    def write_suite(self) -> Path:
        path = (
            self.root
            / "app"
            / "build"
            / "test-results"
            / "testDebugUnitTest"
            / "TEST-sample.RequiredTest.xml"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            '<testsuite tests="1" failures="0" errors="0">'
            '<testcase classname="sample.RequiredTest" name="runs"/>'
            "</testsuite>",
            encoding="utf-8",
        )
        return path

    def mock_commands(self, returncodes=None, *, emit_xml=True):
        returncodes = {} if returncodes is None else returncodes

        def run(argv, **kwargs):
            command = list(argv)
            self.calls.append((command, dict(kwargs)))
            returncode = returncodes.get(tuple(command), 0)
            if (
                emit_xml
                and returncode == 0
                and command in (
                    ["scripts/harness.sh", "unit"],
                    ["scripts/harness.sh", "android"],
                )
            ):
                self.write_suite()
            return subprocess.CompletedProcess(
                command,
                returncode,
                stdout=f"stdout for {' '.join(command)}\n",
                stderr=("" if returncode == 0 else f"failed with {returncode}\n"),
            )

        @contextmanager
        def execution_snapshot(*_):
            yield self.root

        @contextmanager
        def command_context():
            execution_tree = {
                "sourceCommit": self.manifest["provenance"][
                    "implementationCommit"
                ],
                "sourceTree": "3" * 40,
                "checkedScopes": self.manifest["control"]["writeScopes"],
            }
            with mock.patch.object(
                harness_control.subprocess, "run", side_effect=run
            ), mock.patch.object(
                harness_control,
                "_validate_verify_execution_tree",
                return_value=execution_tree,
            ), mock.patch.object(
                harness_control,
                "_verify_execution_snapshot",
                side_effect=execution_snapshot,
            ):
                yield

        return command_context()

    def assert_failed_evidence(self, result, failure_text: str) -> None:
        self.assertEqual("FAILED", result.status)
        self.assertIsNotNone(result.report)
        self.assertIsNotNone(result.metadata)
        report = (self.root / result.report).read_text(encoding="utf-8")
        metadata = json.loads(
            (self.root / result.metadata).read_text(encoding="utf-8")
        )
        self.assertIn(failure_text, report)
        self.assertEqual("FAILED", metadata["status"])

    def test_verify_runs_preflight_then_tasks_and_writes_passed_evidence(self):
        with self.mock_commands():
            result = harness_control.run_verify(
                self.manifest["featureId"], self.root, "verify-pass"
            )

        self.assertEqual("PASSED", result.status)
        self.assertEqual(
            Path(
                "docs/harness/features/sample-control-v1/evidence/runs/"
                "verify-pass.md"
            ),
            result.report,
        )
        self.assertEqual(
            Path(
                "docs/harness/features/sample-control-v1/evidence/runs/"
                "verify-pass.meta.json"
            ),
            result.metadata,
        )
        report = self.root / result.report
        metadata_path = self.root / result.metadata
        self.assertEqual(0o600, os.stat(report).st_mode & 0o777)
        self.assertEqual(0o600, os.stat(metadata_path).st_mode & 0o777)
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertEqual("PASSED", metadata["status"])
        self.assertEqual("VERIFY", metadata["gate"])
        self.assertEqual("2" * 40, metadata["sourceCommit"])
        self.assertEqual(2, metadata["schemaVersion"])
        self.assertEqual(
            {
                "sourceCommit": "2" * 40,
                "sourceTree": "3" * 40,
                "checkedScopes": ["app/**"],
            },
            metadata["executionTree"],
        )
        self.assertEqual(5, len(metadata["commands"]))
        self.assertEqual("validate-feature", metadata["commands"][0]["argv"][2])
        self.assertEqual(
            ["scripts/harness.sh", "protocol"],
            metadata["commands"][1]["argv"],
        )
        self.assertEqual(
            "validate-manifest", metadata["commands"][2]["argv"][2]
        )
        self.assertEqual(
            ["scripts/harness.sh", "unit"], metadata["commands"][3]["argv"]
        )
        self.assertEqual(
            ["scripts/harness.sh", "build"], metadata["commands"][4]["argv"]
        )
        for command in metadata["commands"]:
            self.assertIn("startedAt", command)
            self.assertIn("finishedAt", command)
            self.assertIn("stdout", command)
            self.assertIn("stderr", command)
        unit_environment = self.calls[3][1]["env"]
        self.assertEqual("1", unit_environment["HARNESS_FRESH_TESTS"])
        self.assertNotIn("HARNESS_FRESH_TESTS", self.calls[4][1]["env"])

    def test_verify_rejects_execution_tree_mismatch_before_commands(self):
        with mock.patch.object(
            harness_control,
            "_validate_verify_execution_tree",
            side_effect=harness_control.ControlError(
                "working tree differs from implementationCommit"
            ),
        ):
            result = harness_control.run_verify(
                self.manifest["featureId"], self.root, "tree-mismatch"
            )

        self.assert_failed_evidence(
            result, "working tree differs from implementationCommit"
        )
        self.assertEqual([], result.commands)
        self.assertEqual([], self.calls)

    def test_trusted_task_failure_writes_failed_evidence_and_cli_is_nonzero(self):
        failing = {("scripts/harness.sh", "unit"): 7}
        stdout = io.StringIO()
        stderr = io.StringIO()
        with self.mock_commands(failing, emit_xml=False):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = harness_control.main(
                    [
                        "verify",
                        self.manifest["featureId"],
                        "--root",
                        str(self.root),
                        "--run-id",
                        "verify-failed",
                    ]
                )

        self.assertEqual(1, exit_code)
        payload = json.loads(stdout.getvalue())
        self.assertEqual("FAILED", payload["status"])
        self.assertEqual(7, payload["commands"][-1]["exitCode"])
        self.assertEqual(4, len(payload["commands"]))
        self.assertEqual("", stderr.getvalue())
        metadata_path = self.root / payload["metadata"]
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertEqual("FAILED", metadata["status"])
        self.assertEqual(4, len(metadata["commands"]))
        self.assertNotIn(
            ["scripts/harness.sh", "build"],
            [command for command, _ in self.calls],
        )

    def test_structurally_invalid_first_preflight_emits_no_evidence(self):
        def invalid_preflight(argv, **kwargs):
            command = list(argv)
            self.calls.append((command, dict(kwargs)))
            return subprocess.CompletedProcess(command, 3, "", "invalid manifest\n")

        @contextmanager
        def execution_snapshot(*_):
            yield self.root

        with mock.patch.object(
            harness_control.subprocess, "run", side_effect=invalid_preflight
        ), mock.patch.object(
            harness_control,
            "_validate_verify_execution_tree",
            return_value={
                "sourceCommit": "2" * 40,
                "sourceTree": "3" * 40,
                "checkedScopes": ["app/**"],
            },
        ), mock.patch.object(
            harness_control,
            "_verify_execution_snapshot",
            side_effect=execution_snapshot,
        ):
            result = harness_control.run_verify(
                self.manifest["featureId"], self.root, "invalid-preflight"
            )

        self.assertEqual("FAILED", result.status)
        self.assertIsNone(result.report)
        self.assertIsNone(result.metadata)
        self.assertEqual(1, len(result.commands))
        self.assertFalse((self.bundle / "evidence").exists())

    def test_existing_run_id_is_append_only_and_never_overwritten(self):
        with self.mock_commands():
            first = harness_control.run_verify(
                self.manifest["featureId"], self.root, "same-run"
            )
            report_before = (self.root / first.report).read_bytes()
            metadata_before = (self.root / first.metadata).read_bytes()
            with self.assertRaisesRegex(harness_control.ControlError, "already exists"):
                harness_control.run_verify(
                    self.manifest["featureId"], self.root, "same-run"
                )

        self.assertEqual(report_before, (self.root / first.report).read_bytes())
        self.assertEqual(metadata_before, (self.root / first.metadata).read_bytes())

    def test_fchmod_failure_closes_and_removes_new_exclusive_file(self):
        report = self.bundle / "evidence" / "runs" / "chmod-failed.md"
        metadata = report.with_name("chmod-failed.meta.json")
        real_close = os.close

        with mock.patch.object(
            harness_control.os,
            "fchmod",
            side_effect=OSError("chmod failed"),
        ), mock.patch.object(
            harness_control.os, "close", wraps=real_close
        ) as close_descriptor:
            with self.assertRaisesRegex(OSError, "chmod failed"):
                harness_control._write_verify_evidence(
                    self.root,
                    self.manifest,
                    "chmod-failed",
                    "FAILED",
                    [],
                    [],
                    "forced failure",
                )

        close_descriptor.assert_called_once()
        self.assertFalse(report.exists())
        self.assertFalse(metadata.exists())

    def test_second_exclusive_open_failure_preserves_existing_sidecar(self):
        report = self.bundle / "evidence" / "runs" / "second-open.md"
        metadata = report.with_name("second-open.meta.json")
        metadata.parent.mkdir(parents=True)
        original = b"pre-existing sidecar\n"
        metadata.write_bytes(original)

        with self.assertRaisesRegex(harness_control.ControlError, "already exists"):
            harness_control._write_verify_evidence(
                self.root,
                self.manifest,
                "second-open",
                "FAILED",
                [],
                [],
                "forced failure",
            )

        self.assertFalse(report.exists())
        self.assertEqual(original, metadata.read_bytes())

    def test_unit_source_requires_declared_unit_task(self):
        self.manifest["verification"]["requiredHarnessTasks"] = ["build"]
        self.write_manifest()

        stdout = io.StringIO()
        stderr = io.StringIO()
        with self.mock_commands(emit_xml=False):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = harness_control.main(
                    [
                        "verify",
                        self.manifest["featureId"],
                        "--root",
                        str(self.root),
                        "--run-id",
                        "missing-unit-task",
                    ]
                )

        self.assertEqual(1, exit_code)
        self.assertEqual("", stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertEqual("FAILED", payload["status"])
        self.assertIsNotNone(payload["report"])
        self.assertIsNotNone(payload["metadata"])
        self.assertIn(
            "omits required Harness task 'unit'",
            (self.root / payload["report"]).read_text(encoding="utf-8"),
        )

    def test_missing_and_ambiguous_required_test_sources_are_rejected(self):
        source = (
            self.root
            / "app"
            / "src"
            / "test"
            / "kotlin"
            / "sample"
            / "RequiredTest.kt"
        )
        source.unlink()
        with self.mock_commands(emit_xml=False):
            missing = harness_control.run_verify(
                self.manifest["featureId"], self.root, "missing-source"
            )
        self.assert_failed_evidence(missing, "source not found")

        self.write_source("test")
        self.write_source("androidTest")
        self.manifest["verification"]["requiredHarnessTasks"].append("android")
        self.write_manifest()
        with self.mock_commands(emit_xml=False):
            ambiguous = harness_control.run_verify(
                self.manifest["featureId"], self.root, "ambiguous-source"
            )
        self.assert_failed_evidence(ambiguous, "ambiguous source")

    def test_unsupported_trusted_task_writes_failed_evidence(self):
        self.manifest["verification"]["requiredHarnessTasks"] = ["unknown-task"]
        self.manifest["verification"]["requiredTestClasses"] = []
        self.write_manifest()

        with self.mock_commands(emit_xml=False):
            result = harness_control.run_verify(
                self.manifest["featureId"], self.root, "unsupported-task"
            )

        self.assert_failed_evidence(result, "Unsupported required Harness task")

    def test_snapshot_failure_after_trust_writes_failed_evidence(self):
        with self.mock_commands(emit_xml=False):
            with mock.patch.object(
                harness_control,
                "snapshot_test_results",
                side_effect=harness_control.ControlError("snapshot failed"),
            ):
                result = harness_control.run_verify(
                    self.manifest["featureId"], self.root, "snapshot-failed"
                )

        self.assert_failed_evidence(result, "snapshot failed")

    def test_android_source_maps_to_android_task_with_fresh_environment(self):
        source = (
            self.root
            / "app"
            / "src"
            / "test"
            / "kotlin"
            / "sample"
            / "RequiredTest.kt"
        )
        source.unlink()
        self.write_source("androidTest")
        self.manifest["verification"]["requiredHarnessTasks"] = ["android"]
        self.write_manifest()

        with self.mock_commands():
            result = harness_control.run_verify(
                self.manifest["featureId"], self.root, "android-pass"
            )

        self.assertEqual("PASSED", result.status)
        android_call = next(
            kwargs
            for command, kwargs in self.calls
            if command == ["scripts/harness.sh", "android"]
        )
        self.assertEqual("1", android_call["env"]["HARNESS_FRESH_TESTS"])

    def test_java_unit_source_maps_to_unit_task(self):
        (
            self.root
            / "app"
            / "src"
            / "test"
            / "kotlin"
            / "sample"
            / "RequiredTest.kt"
        ).unlink()
        source = (
            self.root
            / "app"
            / "src"
            / "test"
            / "java"
            / "sample"
            / "RequiredTest.java"
        )
        source.parent.mkdir(parents=True)
        source.write_text(
            "package sample; class RequiredTest {}\n", encoding="utf-8"
        )

        with self.mock_commands():
            result = harness_control.run_verify(
                self.manifest["featureId"], self.root, "java-unit"
            )

        self.assertEqual("PASSED", result.status)

    def test_java_android_source_maps_to_android_task(self):
        (
            self.root
            / "app"
            / "src"
            / "test"
            / "kotlin"
            / "sample"
            / "RequiredTest.kt"
        ).unlink()
        source = (
            self.root
            / "app"
            / "src"
            / "androidTest"
            / "java"
            / "sample"
            / "RequiredTest.java"
        )
        source.parent.mkdir(parents=True)
        source.write_text(
            "package sample; class RequiredTest {}\n", encoding="utf-8"
        )
        self.manifest["verification"]["requiredHarnessTasks"] = ["android"]
        self.write_manifest()

        with self.mock_commands():
            result = harness_control.run_verify(
                self.manifest["featureId"], self.root, "java-android"
            )

        self.assertEqual("PASSED", result.status)

    def test_nested_worktree_and_git_checkout_sources_are_ignored(self):
        nested_sources = (
            self.root
            / ".worktrees"
            / "other"
            / "app"
            / "src"
            / "androidTest"
            / "kotlin"
            / "sample"
            / "RequiredTest.kt",
            self.root
            / "vendor"
            / "checkout"
            / "app"
            / "src"
            / "androidTest"
            / "kotlin"
            / "sample"
            / "RequiredTest.kt",
        )
        for source in nested_sources:
            source.parent.mkdir(parents=True)
            source.write_text(
                "package sample\nclass RequiredTest\n", encoding="utf-8"
            )
        (self.root / "vendor" / "checkout" / ".git").write_text(
            "gitdir: elsewhere\n", encoding="utf-8"
        )

        with self.mock_commands():
            result = harness_control.run_verify(
                self.manifest["featureId"], self.root, "nested-sources"
            )

        self.assertEqual("PASSED", result.status)

    def test_shell_fresh_flag_reruns_only_unit_and_android_gradle_tasks(self):
        shell_root = self.root / "shell-fixture"
        shell_root.mkdir()
        gradlew = shell_root / "gradlew"
        gradlew.write_text(
            "#!/usr/bin/env bash\nprintf '%s\\n' \"$@\" > gradle-args.txt\n",
            encoding="utf-8",
        )
        gradlew.chmod(0o700)
        harness = self.harness_fixture(shell_root)
        expected = {
            "unit": ["testDebugUnitTest", "--rerun-tasks"],
            "android": ["connectedDebugAndroidTest", "--rerun-tasks"],
            "build": ["assembleDebug"],
        }
        for task, arguments in expected.items():
            with self.subTest(task=task):
                result = subprocess.run(
                    ["bash", str(harness), task],
                    cwd=shell_root,
                    env={**os.environ, "HARNESS_FRESH_TESTS": "1"},
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(
                    arguments,
                    (shell_root / "gradle-args.txt")
                    .read_text(encoding="utf-8")
                    .splitlines(),
                )


    def test_shell_verify_delegates_to_control_cli_when_available(self):
        shell_root = self.root / "verify-shell-fixture"
        control = shell_root / "scripts" / "harness_control.py"
        control.parent.mkdir(parents=True)
        control.write_text(
            "from pathlib import Path\n"
            "import json\n"
            "import sys\n"
            "Path('control-args.json').write_text(json.dumps(sys.argv[1:]))\n"
            "print(json.dumps({'status': 'PASSED'}))\n",
            encoding="utf-8",
        )
        harness = self.harness_fixture(shell_root)
        bundle = (
            shell_root
            / "docs"
            / "harness"
            / "features"
            / self.manifest["featureId"]
        )
        bundle.mkdir(parents=True)
        (bundle / "manifest.json").write_text(
            json.dumps(self.manifest) + "\n", encoding="utf-8"
        )

        result = subprocess.run(
            ["bash", str(harness), "verify", self.manifest["featureId"]],
            cwd=shell_root,
            text=True,
            capture_output=True,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(
            ["verify", self.manifest["featureId"]],
            json.loads(
                (shell_root / "control-args.json").read_text(encoding="utf-8")
            ),
        )

    def legacy_shell_fixture(
        self,
        name: str,
        *,
        schema_version: object,
        include_schema: bool = True,
    ) -> tuple[Path, Path, str]:
        shell_root = self.root / name
        shell_root.mkdir()
        harness = self.harness_fixture(shell_root)
        control = shell_root / "scripts" / "harness_control.py"
        control.write_text(
            "from pathlib import Path\n"
            "Path('strict-control-called').write_text('called')\n"
            "raise SystemExit(86)\n",
            encoding="utf-8",
        )
        scheduler = shell_root / "scripts" / "harness_scheduler.py"
        scheduler.write_text(
            "from pathlib import Path\n"
            "class HarnessError(ValueError):\n    pass\n"
            "def find_manifest_path(directory, feature_id):\n"
            "    flat = directory / f'{feature_id}.json'\n"
            "    bundle = directory / feature_id / 'manifest.json'\n"
            "    path = bundle if bundle.is_file() else flat\n"
            "    if not path.is_file():\n        raise HarnessError('missing')\n"
            "    return path\n"
            "def required_artifacts_for_manifest(manifest):\n"
            "    return ('changeSpec',)\n"
            "def validate_plan_document(path, root):\n    return None\n",
            encoding="utf-8",
        )
        screenshot = shell_root / "scripts" / "screenshot_validator.py"
        screenshot.write_text(
            "from pathlib import Path\n"
            "Path('legacy-screenshot-called').write_text('called')\n",
            encoding="utf-8",
        )
        change_spec = shell_root / "docs" / "harness" / "changes" / "legacy.md"
        change_spec.parent.mkdir(parents=True)
        change_spec.write_text("# Legacy Change\n", encoding="utf-8")
        repository = TemporaryGitRepository(shell_root)
        implementation = repository.commit(
            {
                str(harness.relative_to(shell_root)): harness.read_text(
                    encoding="utf-8"
                ),
                str(control.relative_to(shell_root)): control.read_text(
                    encoding="utf-8"
                ),
                str(scheduler.relative_to(shell_root)): scheduler.read_text(
                    encoding="utf-8"
                ),
                str(screenshot.relative_to(shell_root)): screenshot.read_text(
                    encoding="utf-8"
                ),
                str(change_spec.relative_to(shell_root)): change_spec.read_text(
                    encoding="utf-8"
                ),
            },
            "legacy verify fixture",
        )
        feature_id = f"{name}-feature"
        manifest = {
            "featureId": feature_id,
            "displayName": "Legacy Active",
            "revision": 1,
            "workflowProfile": "LIGHTWEIGHT",
            "status": "IMPLEMENTED",
            "previousStatus": "CHANGE_READY",
            "currentRole": "harness-runner",
            "artifacts": {
                "changeSpec": change_spec.relative_to(shell_root).as_posix()
            },
            "provenance": {
                "baseCommit": implementation,
                "implementationCommit": implementation,
            },
            "verification": {
                "requiredHarnessTasks": [],
                "requiredTestClasses": [],
            },
            "control": {"contractVersion": 1},
            "execution": None,
            "blockers": [],
        }
        if include_schema:
            manifest["schemaVersion"] = schema_version
        manifest_path = (
            shell_root
            / "docs"
            / "harness"
            / "features"
            / feature_id
            / "manifest.json"
        )
        manifest_path.parent.mkdir(parents=True)
        manifest_path.write_text(json.dumps(manifest) + "\n", encoding="utf-8")
        return shell_root, harness, feature_id

    def test_shell_verify_routes_schema_one_and_two_with_control_through_legacy(self):
        for schema_version in (1, 2):
            with self.subTest(schema_version=schema_version):
                shell_root, harness, feature_id = self.legacy_shell_fixture(
                    f"legacy-schema-{schema_version}", schema_version=schema_version
                )
                result = subprocess.run(
                    ["bash", str(harness), "verify", feature_id],
                    cwd=shell_root,
                    text=True,
                    capture_output=True,
                )

                self.assertEqual(0, result.returncode, result.stderr)
                self.assertFalse((shell_root / "strict-control-called").exists())
                self.assertTrue((shell_root / "legacy-screenshot-called").is_file())
                self.assertIn("Feature verification passed", result.stdout)

    def test_shell_verify_rejects_missing_malformed_and_unknown_schema(self):
        fixtures = (
            ("missing", None, False),
            ("boolean", True, True),
            ("string", "3", True),
            ("unknown", 4, True),
        )
        for name, schema_version, include_schema in fixtures:
            with self.subTest(name=name):
                shell_root, harness, feature_id = self.legacy_shell_fixture(
                    f"invalid-schema-{name}",
                    schema_version=schema_version,
                    include_schema=include_schema,
                )
                result = subprocess.run(
                    ["bash", str(harness), "verify", feature_id],
                    cwd=shell_root,
                    text=True,
                    capture_output=True,
                )

                self.assertNotEqual(0, result.returncode)
                self.assertIn(
                    "schemaVersion must be integer 1, 2, or 3",
                    result.stderr,
                )
                self.assertFalse((shell_root / "strict-control-called").exists())

    def test_shell_verify_rejects_schema_three_frozen_feature_without_traceback(self):
        shell_root = self.root / "frozen-schema-three"
        scripts_root = Path(__file__).resolve().parents[1]
        harness = self.harness_fixture(shell_root)
        for filename in (
            "harness_control.py",
            "harness_scheduler.py",
            "screenshot_validator.py",
        ):
            target = shell_root / "scripts" / filename
            target.write_text(
                (scripts_root / filename).read_text(encoding="utf-8"),
                encoding="utf-8",
            )

        repository = TemporaryGitRepository(shell_root)
        implementation = repository.commit(
            {
                str(harness.relative_to(shell_root)): harness.read_text(
                    encoding="utf-8"
                ),
                "scripts/harness_control.py": (
                    shell_root / "scripts" / "harness_control.py"
                ).read_text(encoding="utf-8"),
                "scripts/harness_scheduler.py": (
                    shell_root / "scripts" / "harness_scheduler.py"
                ).read_text(encoding="utf-8"),
                "scripts/screenshot_validator.py": (
                    shell_root / "scripts" / "screenshot_validator.py"
                ).read_text(encoding="utf-8"),
            },
            "production controller fixture",
        )
        feature_id = "frozen-schema-three-v1"
        bundle = (
            shell_root / "docs" / "harness" / "features" / feature_id
        )
        bundle.mkdir(parents=True)
        plan = f"docs/harness/features/{feature_id}/plan.md"
        (shell_root / plan).write_text("# Frozen Plan\n", encoding="utf-8")
        frozen = strict_manifest()
        frozen.update(
            {
                "featureId": feature_id,
                "status": "DONE",
                "previousStatus": "APPROVED",
                "currentRole": "workflow-coordinator",
                "currentRoleDisplayName": "Workflow Coordinator Agent",
            }
        )
        frozen["artifacts"] = {
            "plan": plan,
            "latestRun": None,
            "latestReview": None,
        }
        frozen["provenance"] = {
            "baseCommit": implementation,
            "implementationCommit": implementation,
        }
        frozen["verification"] = {
            "requiredHarnessTasks": [],
            "requiredTestClasses": [],
        }
        frozen.pop("control")
        (bundle / "manifest.json").write_text(
            json.dumps(frozen) + "\n", encoding="utf-8"
        )

        result = subprocess.run(
            ["bash", str(harness), "verify", feature_id],
            cwd=shell_root,
            text=True,
            capture_output=True,
        )

        self.assertNotEqual(0, result.returncode)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("KeyError", result.stderr)
        self.assertRegex(
            result.stderr,
            "LEGACY_FROZEN.*cannot be verified|cannot verify.*LEGACY_FROZEN",
        )

    def test_shell_verify_forwards_deterministic_run_id_from_arbitrary_cwd(self):
        shell_root = self.root / "verify-run-id-shell-fixture"
        control = shell_root / "scripts" / "harness_control.py"
        control.parent.mkdir(parents=True)
        control.write_text(
            "from pathlib import Path\n"
            "import json\n"
            "import sys\n"
            "Path('control-args.json').write_text(json.dumps(sys.argv[1:]))\n"
            "print(json.dumps({'status': 'PASSED'}))\n",
            encoding="utf-8",
        )
        harness = self.harness_fixture(shell_root)
        outside = self.root / "outside-shell-cwd"
        outside.mkdir()

        result = subprocess.run(
            [
                "bash",
                str(harness),
                "verify",
                self.manifest["featureId"],
                "--run-id",
                "deterministic-run-id",
            ],
            cwd=outside,
            text=True,
            capture_output=True,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(
            [
                "verify",
                self.manifest["featureId"],
                "--run-id",
                "deterministic-run-id",
            ],
            json.loads(
                (shell_root / "control-args.json").read_text(encoding="utf-8")
            ),
        )

    def test_shell_control_test_uses_python_unittest_command(self):
        shell_root = self.root / "control-test-shell-fixture"
        binary = shell_root / "bin" / "python3"
        binary.parent.mkdir(parents=True)
        binary.write_text(
            "#!/usr/bin/env bash\nprintf '%s\\n' \"$@\" > python-args.txt\n",
            encoding="utf-8",
        )
        binary.chmod(0o700)
        harness = self.harness_fixture(shell_root)

        result = subprocess.run(
            ["bash", str(harness), "control-test"],
            cwd=shell_root,
            env={**os.environ, "PATH": f"{binary.parent}:{os.environ['PATH']}"},
            text=True,
            capture_output=True,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(
            ["-m", "unittest", "scripts.tests.test_harness_control"],
            (shell_root / "python-args.txt")
            .read_text(encoding="utf-8")
            .splitlines(),
        )

    def test_control_cli_can_start_from_direct_script_path(self):
        script = Path(harness_control.__file__).resolve()

        result = subprocess.run(
            [sys.executable, str(script), "--help"],
            cwd=self.root,
            text=True,
            capture_output=True,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        for command in (
            "validate-feature",
            "verify",
            "transition",
            "complete",
            "doctor",
            "ci-validate",
        ):
            with self.subTest(command=command):
                self.assertIn(command, result.stdout)


class VerifyExecutionTreeTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.repo = TemporaryGitRepository(Path(self.temporary_directory.name))
        base_commit = self.repo.commit({"seed.txt": "seed\n"}, "seed")
        before = strict_manifest()
        before["featureId"] = "execution-tree-v1"
        before["artifacts"]["plan"] = (
            "docs/harness/features/execution-tree-v1/plan.md"
        )
        before["workflowProfile"] = "FAST"
        before["status"] = "CHANGE_READY"
        before["previousStatus"] = "INTENT"
        before["currentRole"] = "change-executor"
        before["control"]["reviewRequired"] = False
        before["control"]["writeScopes"] = [
            "scripts/**",
            "docs/harness/features/execution-tree-v1/**",
        ]
        before["provenance"]["baseCommit"] = base_commit
        manifest_path = "docs/harness/features/execution-tree-v1/manifest.json"
        self.repo.commit(
            {
                "scripts/runner.py": "VERSION = 1\n",
                "outside/user-note.txt": "unrelated\n",
                before["artifacts"]["plan"]: "# Plan\n",
                manifest_path: json.dumps(before) + "\n",
            },
            "base",
        )
        self.implementation = self.repo.commit(
            {"scripts/runner.py": "VERSION = 2\n"},
            "implementation",
        )
        self.manifest = deepcopy(before)
        self.manifest["status"] = "IMPLEMENTED"
        self.manifest["previousStatus"] = "CHANGE_READY"
        self.manifest["currentRole"] = "harness-runner"
        self.manifest["provenance"] = {
            "baseCommit": before["provenance"]["baseCommit"],
            "implementationCommit": self.implementation,
        }
        (self.repo.path / manifest_path).write_text(
            json.dumps(self.manifest) + "\n", encoding="utf-8"
        )

    def test_execution_tree_identity_matches_bound_implementation(self):
        identity = harness_control._validate_verify_execution_tree(
            self.repo.path, self.manifest
        )

        self.assertEqual(self.implementation, identity["sourceCommit"])
        self.assertRegex(identity["sourceTree"], r"^[0-9a-f]{40}$")
        self.assertEqual(
            self.manifest["control"]["writeScopes"],
            identity["checkedScopes"],
        )

    def test_execution_tree_rejects_dirty_and_later_tracked_scope_content(self):
        (self.repo.path / "scripts/runner.py").write_text(
            "VERSION = 3\n", encoding="utf-8"
        )
        with self.assertRaisesRegex(
            harness_control.ControlError,
            "differs from implementationCommit.*scripts/runner.py",
        ):
            harness_control._validate_verify_execution_tree(
                self.repo.path, self.manifest
            )

        self.repo.run("restore", "scripts/runner.py")
        self.repo.commit(
            {"scripts/runner.py": "VERSION = 4\n"},
            "later tracked change",
        )
        with self.assertRaisesRegex(
            harness_control.ControlError,
            "differs from implementationCommit.*scripts/runner.py",
        ):
            harness_control._validate_verify_execution_tree(
                self.repo.path, self.manifest
            )

    def test_execution_tree_rejects_related_untracked_content(self):
        untracked = self.repo.path / "scripts/new_runner.py"
        untracked.write_text("VERSION = 1\n", encoding="utf-8")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "untracked.*scripts/new_runner.py",
        ):
            harness_control._validate_verify_execution_tree(
                self.repo.path, self.manifest
            )

    def test_execution_tree_rejects_scoped_file_hidden_by_info_exclude(self):
        excluded = self.repo.path / "scripts/hidden-by-info.py"
        info_exclude = self.repo.path / ".git/info/exclude"
        info_exclude.write_text("scripts/hidden-by-info.py\n", encoding="utf-8")
        excluded.write_text("VERSION = 99\n", encoding="utf-8")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "untracked.*scripts/hidden-by-info.py",
        ):
            harness_control._validate_verify_execution_tree(
                self.repo.path, self.manifest
            )

    def test_execution_tree_rejects_scoped_file_hidden_by_global_exclude(self):
        exclude_file = self.repo.path.parent / "harness-global-excludes"
        exclude_file.write_text("scripts/hidden-global.py\n", encoding="utf-8")
        self.repo.run("config", "core.excludesFile", str(exclude_file))
        excluded = self.repo.path / "scripts/hidden-global.py"
        excluded.write_text("VERSION = 99\n", encoding="utf-8")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "untracked.*scripts/hidden-global.py",
        ):
            harness_control._validate_verify_execution_tree(
                self.repo.path, self.manifest
            )

    def test_execution_tree_rejects_mode_drift_when_core_filemode_is_false(self):
        self.repo.run("config", "core.filemode", "false")
        script = self.repo.path / "scripts/runner.py"
        script.chmod(0o755)

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "mode.*scripts/runner.py|scripts/runner.py.*mode",
        ):
            harness_control._validate_verify_execution_tree(
                self.repo.path, self.manifest
            )

    def test_execution_tree_rejects_untracked_evidence_symlink(self):
        evidence = (
            self.repo.path
            / "docs/harness/features/execution-tree-v1/evidence/runs/linked.md"
        )
        evidence.parent.mkdir(parents=True)
        evidence.symlink_to(self.repo.path / "outside/user-note.txt")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "Evidence|symbolic link|regular file",
        ):
            harness_control._validate_verify_execution_tree(
                self.repo.path, self.manifest
            )

    def test_execution_tree_rejects_later_tracked_evidence_symlink(self):
        evidence = (
            self.repo.path
            / "docs/harness/features/execution-tree-v1/evidence/runs/tracked.md"
        )
        evidence.parent.mkdir(parents=True)
        evidence.symlink_to(self.repo.path / "outside/user-note.txt")
        self.repo.run("add", "-A")
        self.repo.run("commit", "-qm", "later tracked Evidence symlink")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "Evidence|symbolic link|regular file",
        ):
            harness_control._validate_verify_execution_tree(
                self.repo.path, self.manifest
            )

    def test_execution_tree_allows_unrelated_changes_and_new_target_evidence(self):
        (self.repo.path / "outside/user-note.txt").write_text(
            "user work\n", encoding="utf-8"
        )
        evidence = (
            self.repo.path
            / "docs/harness/features/execution-tree-v1/evidence/runs/prior.md"
        )
        evidence.parent.mkdir(parents=True)
        evidence.write_text("# Prior append-only run\n", encoding="utf-8")

        identity = harness_control._validate_verify_execution_tree(
            self.repo.path, self.manifest
        )

        self.assertEqual(self.implementation, identity["sourceCommit"])

    def test_recorded_execution_tree_must_match_git_commit_tree(self):
        metadata = {
            "sourceCommit": self.implementation,
            "executionTree": {
                "sourceCommit": self.implementation,
                "sourceTree": "f" * 40,
                "checkedScopes": self.manifest["control"]["writeScopes"],
            },
        }

        with self.assertRaisesRegex(
            harness_control.ControlError, "sourceTree.*Git tree"
        ):
            harness_control._validate_verify_git_identity(
                self.repo.path, self.manifest, metadata
            )

    def test_verify_commands_run_from_bound_snapshot_during_coordinator_race(self):
        observed_roots: list[Path] = []
        observed_sources: list[str] = []
        observed_statuses: list[str] = []

        def run_command(argv, command_root, *, fresh_tests=False, test_filter=None):
            command_root = Path(command_root)
            if not observed_roots:
                (self.repo.path / "scripts/runner.py").write_text(
                    "VERSION = 999\n", encoding="utf-8"
                )
                coordinator_manifest = (
                    self.repo.path
                    / "docs/harness/features/execution-tree-v1/manifest.json"
                )
                coordinator_manifest.write_text("{}\n", encoding="utf-8")
            observed_roots.append(command_root)
            observed_sources.append(
                (command_root / "scripts/runner.py").read_text(encoding="utf-8")
            )
            observed_statuses.append(
                json.loads(
                    (
                        command_root
                        / "docs/harness/features/execution-tree-v1/manifest.json"
                    ).read_text(encoding="utf-8")
                )["status"]
            )
            if list(argv) == ["scripts/harness.sh", "unit"]:
                report = (
                    command_root
                    / "app/build/test-results/test/TEST-snapshot.xml"
                )
                report.parent.mkdir(parents=True, exist_ok=True)
                report.write_text(
                    '<testsuite tests="1" failures="0" errors="0">'
                    '<testcase classname="snapshot.Test" name="runs"/>'
                    "</testsuite>",
                    encoding="utf-8",
                )
            return {
                "argv": list(argv),
                "exitCode": 0,
                "stdout": "ok",
                "stderr": "",
                "startedAt": "2026-07-27T01:00:00Z",
                "finishedAt": "2026-07-27T01:00:01Z",
            }

        with mock.patch.object(
            harness_control, "_run_verify_command", side_effect=run_command
        ):
            result = harness_control.run_verify(
                self.manifest["featureId"], self.repo.path, "snapshot-race"
            )

        self.assertEqual("PASSED", result.status)
        self.assertTrue(observed_roots)
        self.assertTrue(all(root != self.repo.path for root in observed_roots))
        self.assertEqual(
            ["VERSION = 2\n"] * len(observed_sources), observed_sources
        )
        self.assertEqual(
            ["IMPLEMENTED"] * len(observed_statuses), observed_statuses
        )
        sidecar = json.loads(
            (self.repo.path / result.metadata).read_text(encoding="utf-8")
        )
        self.assertEqual(self.implementation, sidecar["executionTree"]["sourceCommit"])

    def test_verify_snapshot_bridges_only_validated_android_sdk_locator(self):
        sdk_directory = tempfile.TemporaryDirectory()
        self.addCleanup(sdk_directory.cleanup)
        sdk_root = Path(sdk_directory.name).resolve()
        secret = "super-secret-local-property"
        (self.repo.path / "local.properties").write_text(
            f"sdk.dir={sdk_root}\nAPI_TOKEN={secret}\nKEEP_ME=private\n",
            encoding="utf-8",
        )
        observed_configs: list[str | None] = []

        def fake_gradle(argv, command_root, *, fresh_tests=False, test_filter=None):
            command_root = Path(command_root)
            local_properties = command_root / "local.properties"
            observed_configs.append(
                local_properties.read_text(encoding="utf-8")
                if local_properties.exists()
                else None
            )
            if list(argv) == ["scripts/harness.sh", "unit"]:
                report = (
                    command_root
                    / "app/build/test-results/test/TEST-sdk-bridge.xml"
                )
                report.parent.mkdir(parents=True, exist_ok=True)
                report.write_text(
                    '<testsuite tests="1" failures="0" errors="0">'
                    '<testcase classname="sdk.BridgeTest" name="runs"/>'
                    "</testsuite>",
                    encoding="utf-8",
                )
            return {
                "argv": list(argv),
                "exitCode": 0,
                "stdout": "fake Gradle ok",
                "stderr": "",
                "startedAt": "2026-07-27T01:00:00Z",
                "finishedAt": "2026-07-27T01:00:01Z",
            }

        with mock.patch.dict(
            os.environ,
            {"ANDROID_HOME": "", "ANDROID_SDK_ROOT": ""},
        ), mock.patch.object(
            harness_control, "_run_verify_command", side_effect=fake_gradle
        ):
            result = harness_control.run_verify(
                self.manifest["featureId"], self.repo.path, "sdk-bridge"
            )

        self.assertEqual("PASSED", result.status)
        self.assertTrue(observed_configs)
        self.assertEqual(
            [f"sdk.dir={sdk_root}\n"] * len(observed_configs),
            observed_configs,
        )
        sidecar = (self.repo.path / result.metadata).read_text(encoding="utf-8")
        self.assertNotIn(secret, sidecar)
        self.assertNotIn("KEEP_ME", sidecar)

    def test_verify_snapshot_rejects_unsafe_android_sdk_configuration(self):
        sdk_directory = tempfile.TemporaryDirectory()
        self.addCleanup(sdk_directory.cleanup)
        sdk_root = Path(sdk_directory.name).resolve()
        local_properties = self.repo.path / "local.properties"
        outside_properties = self.repo.path.parent / "outside-local.properties"
        outside_properties.write_text(
            f"sdk.dir={sdk_root}\n", encoding="utf-8"
        )
        invalid_cases = {
            "duplicate": f"sdk.dir={sdk_root}\nsdk.dir={sdk_root}\n",
            "relative": "sdk.dir=relative/android-sdk\n",
            "nul": f"sdk.dir={sdk_root}\x00suffix\n",
            "missing": f"sdk.dir={self.repo.path.parent / 'missing-sdk'}\n",
            "symlink": None,
        }

        for label, content in invalid_cases.items():
            with self.subTest(label=label):
                if local_properties.exists() or local_properties.is_symlink():
                    local_properties.unlink()
                if content is None:
                    local_properties.symlink_to(outside_properties)
                else:
                    local_properties.write_text(content, encoding="utf-8")
                with mock.patch.dict(
                    os.environ,
                    {"ANDROID_HOME": "", "ANDROID_SDK_ROOT": ""},
                ), self.assertRaisesRegex(
                    harness_control.ControlError,
                    "local.properties|sdk.dir|Android SDK|symbolic link",
                ):
                    with harness_control._verify_execution_snapshot(
                        self.repo.path,
                        "docs/harness/features/execution-tree-v1/manifest.json",
                        self.implementation,
                        self.manifest,
                    ):
                        pass

    def test_verify_snapshot_preserves_explicit_sdk_environment_without_file(self):
        local_properties = self.repo.path / "local.properties"
        if local_properties.exists() or local_properties.is_symlink():
            local_properties.unlink()
        sdk_directory = tempfile.TemporaryDirectory()
        self.addCleanup(sdk_directory.cleanup)
        sdk_root = str(Path(sdk_directory.name).resolve())

        with mock.patch.dict(
            os.environ,
            {"ANDROID_HOME": sdk_root, "ANDROID_SDK_ROOT": sdk_root},
        ), harness_control._verify_execution_snapshot(
            self.repo.path,
            "docs/harness/features/execution-tree-v1/manifest.json",
            self.implementation,
            self.manifest,
        ) as snapshot_root:
            self.assertFalse((snapshot_root / "local.properties").exists())
            command = harness_control._run_verify_command(
                [
                    sys.executable,
                    "-c",
                    (
                        "import os; print(os.environ['ANDROID_HOME']); "
                        "print(os.environ['ANDROID_SDK_ROOT'])"
                    ),
                ],
                snapshot_root,
            )

        self.assertEqual(0, command["exitCode"], command["stderr"])
        self.assertEqual(f"{sdk_root}\n{sdk_root}", command["stdout"])


class EvidenceAndTransitionTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        self.manifest = strict_manifest()
        self.bundle = (
            self.root
            / "docs"
            / "harness"
            / "features"
            / self.manifest["featureId"]
        )
        self.manifest_path = self.bundle / "manifest.json"
        self.bundle.mkdir(parents=True)
        (self.bundle / "plan.md").write_text("# Plan\n", encoding="utf-8")
        self.write_manifest()

    def write_manifest(self, value=None):
        if value is not None:
            self.manifest = value
        self.manifest_path.write_text(
            json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8"
        )

    def run_metadata(
        self,
        *,
        gate="RED",
        status="PASSED",
        revision=1,
        source_commit="3" * 40,
        run_id="run-1",
    ):
        metadata = {
            "schemaVersion": 2 if gate == "VERIFY" else 1,
            "kind": "run",
            "featureId": self.manifest["featureId"],
            "revision": revision,
            "gate": gate,
            "runId": run_id,
            "status": status,
            "sourceCommit": source_commit,
            "reportPath": (
                f"docs/harness/features/{self.manifest['featureId']}"
                f"/evidence/runs/{run_id}.md"
            ),
            "commands": (
                [
                    {
                        "argv": ["python3", "-m", "unittest", "sample"],
                        "startedAt": "2026-07-27T01:00:00Z",
                        "finishedAt": "2026-07-27T01:00:01Z",
                        "exitCode": 0,
                        "stdout": "ok",
                        "stderr": "",
                    }
                ]
                if gate == "VERIFY"
                else ["python3 -m unittest sample"]
            ),
            "requiredTestClasses": [],
        }
        if gate == "VERIFY":
            metadata["executionTree"] = {
                "sourceCommit": source_commit,
                "sourceTree": "4" * 40,
                "checkedScopes": list(
                    self.manifest["control"]["writeScopes"]
                ),
            }
        return metadata

    def review_metadata(
        self,
        *,
        verdict="APPROVED",
        reviewer_id="reviewer-a",
        revision=1,
        reviewed_commit="2" * 40,
        review_id="review-1",
        implementation_participants=None,
    ):
        return {
            "schemaVersion": 1,
            "kind": "review",
            "featureId": self.manifest["featureId"],
            "revision": revision,
            "reviewId": review_id,
            "verdict": verdict,
            "reviewerId": reviewer_id,
            "reviewedCommit": reviewed_commit,
            "implementationParticipants": (
                ["implementer-a"]
                if implementation_participants is None
                else implementation_participants
            ),
            "reportPath": (
                f"docs/harness/features/{self.manifest['featureId']}"
                f"/evidence/reviews/{review_id}.md"
            ),
        }

    def _write_metadata(self, metadata, *, write_report=True):
        directory = "runs" if metadata["kind"] == "run" else "reviews"
        identity = metadata["runId"] if metadata["kind"] == "run" else metadata["reviewId"]
        relative = (
            f"docs/harness/features/{self.manifest['featureId']}"
            f"/evidence/{directory}/{identity}.meta.json"
        )
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if write_report:
            report = self.root / metadata["reportPath"]
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text("# Evidence\n", encoding="utf-8")
        path.write_text(json.dumps(metadata), encoding="utf-8")
        return relative

    def write_run(self, metadata, *, slot=None, write_report=True):
        relative = self._write_metadata(metadata, write_report=write_report)
        if slot is not None:
            self.manifest["control"]["evidence"][slot] = relative
            if slot in {"red", "verify"}:
                self.manifest["artifacts"]["latestRun"] = metadata["reportPath"]
        return relative

    def write_review(self, metadata, *, write_report=True):
        relative = self._write_metadata(metadata, write_report=write_report)
        self.manifest["provenance"]["implementationCommit"] = metadata[
            "reviewedCommit"
        ]
        self.manifest["control"]["evidence"]["review"] = relative
        self.manifest["artifacts"]["latestReview"] = metadata["reportPath"]
        return relative

    def make_verified(self, *, profile="FULL", review_required=True):
        self.manifest["workflowProfile"] = profile
        self.manifest["control"]["reviewRequired"] = review_required
        self.manifest["status"] = "VERIFIED"
        self.manifest["previousStatus"] = "IMPLEMENTED"
        self.manifest["currentRole"] = "review"
        self.manifest["provenance"]["implementationCommit"] = "2" * 40
        if profile == "FULL":
            red = self.run_metadata(run_id="red-1")
            self.write_run(red, slot="red")
        metadata = self.run_metadata(
            gate="VERIFY", source_commit="2" * 40, run_id="verify-1"
        )
        self.write_run(metadata, slot="verify")
        return metadata

    def make_approved(self, *, profile="FULL"):
        self.make_verified(profile=profile)
        self.manifest["status"] = "APPROVED"
        self.manifest["previousStatus"] = "VERIFIED"
        self.manifest["currentRole"] = "workflow-coordinator"
        self.write_review(self.review_metadata())

    def make_changes_required(self, *, profile="LIGHTWEIGHT"):
        self.manifest = strict_manifest()
        self.make_verified(profile=profile)
        self.write_review(self.review_metadata(verdict="CHANGES_REQUIRED"))
        self.manifest["status"] = "CHANGES_REQUIRED"
        self.manifest["previousStatus"] = "VERIFIED"
        self.manifest["currentRole"] = "implementation"
        return deepcopy(self.manifest)

    def full_upgrade_candidate(self, before, *, target, role):
        after = deepcopy(before)
        after["revision"] += 1
        after["workflowProfile"] = "FULL"
        after["control"]["reviewRequired"] = True
        after["status"] = target
        after["previousStatus"] = "CHANGES_REQUIRED"
        after["currentRole"] = role
        after["control"]["evidence"] = {
            "red": None,
            "verify": None,
            "review": None,
        }
        after["provenance"]["implementationCommit"] = None
        after["artifacts"]["latestRun"] = None
        after["artifacts"]["latestReview"] = None
        return after

    def prepare_red_confirmed_repository(
        self,
        implementation_changes: dict[str, str],
    ) -> tuple[TemporaryGitRepository, str]:
        repository = TemporaryGitRepository(self.root)
        self.manifest["control"]["writeScopes"] = [
            "scripts/**",
            f"docs/harness/features/{self.manifest['featureId']}/**",
        ]
        base = repository.commit({"README.md": "base\n"}, "feature base")
        self.manifest["provenance"]["baseCommit"] = base
        red_commit = repository.commit(
            {"scripts/tests/red_test.py": "raise AssertionError('RED')\n"},
            "red test",
        )
        red = self.run_metadata(source_commit=red_commit, run_id="red-gate")
        red_sidecar = self.write_run(red, slot="red")
        evidence_commit = repository.commit({}, "record red evidence")
        self.manifest["status"] = "RED_CONFIRMED"
        self.manifest["previousStatus"] = "TEST_READY"
        self.manifest["currentRole"] = "harness-maintainer"
        self.write_manifest()
        manifest_commit = repository.commit({}, "record red gate")
        implementation = repository.commit(
            implementation_changes, "implementation"
        )
        bundle = f"docs/harness/features/{self.manifest['featureId']}"
        self.initial_task_specs = [
            (
                "red-test",
                "harness-maintainer",
                ["scripts/tests/**"],
                base,
                red_commit,
            ),
            (
                "red-evidence",
                "harness-runner",
                [red["reportPath"], red_sidecar],
                red_commit,
                evidence_commit,
            ),
            (
                "red-transition",
                "workflow-coordinator",
                [f"{bundle}/manifest.json"],
                evidence_commit,
                manifest_commit,
            ),
            (
                "implementation",
                "harness-maintainer",
                list(implementation_changes),
                manifest_commit,
                implementation,
            ),
        ]
        return repository, implementation

    def attach_successful_execution_tasks(
        self,
        repository: TemporaryGitRepository,
        final_task_commit: str,
    ) -> None:
        tasks = []
        previous_task = None
        for task_id, role, scopes, task_base, task_commit in self.initial_task_specs:
            if not harness_control.git_is_ancestor(
                repository.path, task_commit, final_task_commit
            ):
                continue
            tasks.append(
                {
                    "id": task_id,
                    "kind": "task",
                    "role": role,
                    "parentTask": None,
                    "dependsOn": [] if previous_task is None else [previous_task],
                    "readScopes": [],
                    "writeScopes": scopes,
                    "status": "SUCCEEDED",
                    "attempt": 1,
                    "maxAttempts": 1,
                    "required": True,
                    "riskLevel": "LOW",
                    "output": {
                        "summary": f"completed {task_id}",
                        "changedPaths": harness_control.git_changed_paths(
                            repository.path, task_base, task_commit
                        ),
                        "baseCommit": task_base,
                        "commit": task_commit,
                        "evidence": [],
                        "blockers": [],
                    },
                }
            )
            previous_task = task_id
        self.manifest["execution"] = {
            "revision": 1,
            "strategy": "serial",
            "maxWorkers": 1,
            "maxDepth": 1,
            "tasks": tasks,
        }
        self.write_manifest()

    def assert_valid_execution_provenance(
        self,
        repository: TemporaryGitRepository,
        implementation: str,
    ) -> None:
        candidate = deepcopy(self.manifest)
        candidate["provenance"]["implementationCommit"] = implementation
        harness_control.validate_manifest_shape(candidate, self.manifest_path)
        harness_control.validate_feature_diff(candidate, repository.path)
        harness_control.validate_task_diffs(candidate, repository.path)

    def test_task_one_red_sidecar_schema_is_accepted(self):
        repository_root = Path(__file__).resolve().parents[2]
        relative = Path(
            "docs/harness/features/harness-control-plane-closure-v1/evidence/runs/"
            "20260727T-control-red.meta.json"
        )
        metadata = harness_control.load_evidence_metadata(
            relative, repository_root, "harness-control-plane-closure-v1"
        )
        self.assertEqual("20260727T-control-red", metadata["runId"])

    def test_missing_sidecar_and_report_are_rejected(self):
        missing = Path(
            f"docs/harness/features/{self.manifest['featureId']}"
            "/evidence/runs/missing.meta.json"
        )
        with self.assertRaisesRegex(
            harness_control.ControlError, "Evidence Sidecar does not exist"
        ):
            harness_control.load_evidence_metadata(
                missing, self.root, self.manifest["featureId"]
            )

        metadata = self.run_metadata()
        relative = self._write_metadata(metadata, write_report=False)
        with self.assertRaisesRegex(
            harness_control.ControlError, "Evidence Report does not exist"
        ):
            harness_control.load_evidence_metadata(
                Path(relative), self.root, self.manifest["featureId"]
            )

    def test_unknown_run_and_review_metadata_fields_are_rejected(self):
        for metadata in (self.run_metadata(), self.review_metadata()):
            with self.subTest(kind=metadata["kind"]):
                metadata["unknown"] = True
                relative = self._write_metadata(metadata)
                with self.assertRaisesRegex(
                    harness_control.ControlError, "has unknown field 'unknown'"
                ):
                    harness_control.load_evidence_metadata(
                        Path(relative), self.root, self.manifest["featureId"]
                    )

    def test_verify_command_entries_require_exact_schema_and_types(self):
        base = self.run_metadata(gate="VERIFY", run_id="command-base")
        invalid_cases = {
            "missing": lambda command: command.pop("stderr"),
            "unknown": lambda command: command.__setitem__("duration", 1),
            "argv": lambda command: command.__setitem__("argv", "false"),
            "startedAt": lambda command: command.__setitem__("startedAt", 1),
            "finishedAt": lambda command: command.__setitem__("finishedAt", None),
            "exitCode": lambda command: command.__setitem__("exitCode", True),
            "stdout": lambda command: command.__setitem__("stdout", []),
            "stderr": lambda command: command.__setitem__("stderr", {}),
        }
        for index, (label, mutate) in enumerate(invalid_cases.items()):
            with self.subTest(label=label):
                metadata = deepcopy(base)
                metadata["runId"] = f"bad-command-{index}"
                metadata["reportPath"] = metadata["reportPath"].replace(
                    "command-base.md", f"bad-command-{index}.md"
                )
                mutate(metadata["commands"][0])
                relative = self._write_metadata(metadata)
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "command|argv|startedAt|finishedAt|exitCode|stdout|stderr",
                ):
                    harness_control.load_evidence_metadata(
                        Path(relative), self.root, self.manifest["featureId"]
                    )

    def test_passed_verify_rejects_nonzero_command_exit(self):
        metadata = self.run_metadata(gate="VERIFY", run_id="nonzero-pass")
        metadata["commands"][0]["exitCode"] = 99
        relative = self._write_metadata(metadata)

        with self.assertRaisesRegex(
            harness_control.ControlError, "PASSED.*exitCode|exitCode.*zero"
        ):
            harness_control.load_evidence_metadata(
                Path(relative), self.root, self.manifest["featureId"]
            )

        metadata["status"] = "FAILED"
        (self.root / relative).write_text(json.dumps(metadata), encoding="utf-8")
        harness_control.load_evidence_metadata(
            Path(relative), self.root, self.manifest["featureId"]
        )

    def test_verify_command_rejects_finished_before_started(self):
        metadata = self.run_metadata(gate="VERIFY", run_id="reversed-time")
        metadata["commands"][0]["startedAt"] = "2026-07-27T02:00:00+00:00"
        metadata["commands"][0]["finishedAt"] = "2026-07-27T01:00:00Z"
        relative = self._write_metadata(metadata)

        with self.assertRaisesRegex(
            harness_control.ControlError, "finishedAt.*startedAt|negative"
        ):
            harness_control.load_evidence_metadata(
                Path(relative), self.root, self.manifest["featureId"]
            )

    def test_transition_and_completion_consumers_reject_bad_verify_commands(self):
        self.make_approved(profile="FULL")
        verify_path = self.root / self.manifest["control"]["evidence"]["verify"]
        verify = json.loads(verify_path.read_text(encoding="utf-8"))
        verify["commands"][0]["exitCode"] = 7
        verify_path.write_text(json.dumps(verify), encoding="utf-8")

        with self.assertRaisesRegex(harness_control.ControlError, "exitCode"):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "transition"
            )

        self.manifest["status"] = "DONE"
        self.manifest["previousStatus"] = "APPROVED"
        with self.assertRaisesRegex(harness_control.ControlError, "exitCode"):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "complete"
            )

    def test_approved_transition_revalidates_verify_git_identity(self):
        self.make_verified(profile="FULL")
        review = self.review_metadata(verdict="APPROVED")
        review_path = self._write_metadata(review)
        self.write_manifest()

        with self.assertRaisesRegex(
            harness_control.ControlError, "does not exist|Git|repository"
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "APPROVED",
                "VERIFIED",
                1,
                Path(review_path),
                "workflow-coordinator",
                True,
            )

    def test_changes_required_transition_revalidates_verify_git_identity(self):
        self.make_verified(profile="LIGHTWEIGHT")
        review = self.review_metadata(verdict="CHANGES_REQUIRED")
        review_path = self._write_metadata(review)
        self.write_manifest()

        with self.assertRaisesRegex(
            harness_control.ControlError, "does not exist|Git|repository"
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "CHANGES_REQUIRED",
                "VERIFIED",
                1,
                Path(review_path),
                "implementation",
                True,
            )

    def test_complete_revalidates_verify_git_identity(self):
        self.make_approved(profile="FULL")
        self.write_manifest()

        with self.assertRaisesRegex(
            harness_control.ControlError, "does not exist|Git|repository"
        ):
            harness_control.complete_manifest(
                self.manifest_path, "APPROVED", 1, True
            )

    def test_unknown_transition_role_is_stable_cli_error(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            exit_code = harness_control.main(
                [
                    "transition",
                    str(self.manifest_path),
                    "BLOCKED",
                    "--expected-status",
                    "TEST_READY",
                    "--expected-revision",
                    "1",
                    "--role",
                    "bogus-role",
                    "--dry-run",
                    "--root",
                    str(self.root),
                ]
            )

        self.assertEqual(1, exit_code)
        self.assertIn("invalid currentrole", stderr.getvalue().lower())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_metadata_enum_fields_reject_non_string_values_as_control_errors(self):
        cases = (
            (self.run_metadata(run_id="bad-gate"), "gate", []),
            (self.run_metadata(run_id="bad-status"), "status", {}),
            (self.review_metadata(review_id="bad-verdict"), "verdict", []),
        )
        for metadata, field, invalid in cases:
            with self.subTest(field=field):
                metadata[field] = invalid
                relative = self._write_metadata(metadata)
                with self.assertRaises(harness_control.ControlError):
                    harness_control.load_evidence_metadata(
                        Path(relative), self.root, self.manifest["featureId"]
                    )

    def test_gate_evidence_commits_must_be_non_null_full_hashes(self):
        cases = (
            (self.run_metadata(run_id="missing-source"), "sourceCommit"),
            (self.review_metadata(review_id="missing-review"), "reviewedCommit"),
        )
        for metadata, field in cases:
            with self.subTest(field=field):
                metadata[field] = None
                relative = self._write_metadata(metadata)
                with self.assertRaisesRegex(
                    harness_control.ControlError, "must be a full 40-character"
                ):
                    harness_control.load_evidence_metadata(
                        Path(relative), self.root, self.manifest["featureId"]
                    )

    def test_evidence_path_escape_and_symlink_are_rejected(self):
        outside = self.root.parent / "outside.meta.json"
        with self.assertRaisesRegex(harness_control.ControlError, "unsafe Evidence path"):
            harness_control.load_evidence_metadata(
                Path("../outside.meta.json"), self.root, self.manifest["featureId"]
            )

        metadata = self.run_metadata()
        relative = self._write_metadata(metadata)
        real_path = self.root / relative
        link_path = real_path.with_name("linked.meta.json")
        link_path.symlink_to(real_path)
        with self.assertRaisesRegex(harness_control.ControlError, "symbolic link"):
            harness_control.load_evidence_metadata(
                link_path.relative_to(self.root), self.root, self.manifest["featureId"]
            )

        nested = self.run_metadata(run_id="nested")
        nested["reportPath"] = (
            f"docs/harness/features/{self.manifest['featureId']}"
            "/evidence/runs/subdirectory/nested.md"
        )
        nested_relative = (
            f"docs/harness/features/{self.manifest['featureId']}"
            "/evidence/runs/subdirectory/nested.meta.json"
        )
        nested_path = self.root / nested_relative
        nested_path.parent.mkdir(parents=True)
        (self.root / nested["reportPath"]).write_text("# Nested\n", encoding="utf-8")
        nested_path.write_text(json.dumps(nested), encoding="utf-8")
        with self.assertRaisesRegex(harness_control.ControlError, "unsafe Evidence path"):
            harness_control.load_evidence_metadata(
                Path(nested_relative), self.root, self.manifest["featureId"]
            )
        self.assertFalse(outside.exists())

    def test_evidence_kind_must_match_kind_specific_directory(self):
        cases = (
            (self.run_metadata(run_id="run-in-reviews"), "reviews", "runId"),
            (
                self.review_metadata(review_id="review-in-runs"),
                "runs",
                "reviewId",
            ),
        )
        for metadata, directory, identity_field in cases:
            with self.subTest(kind=metadata["kind"], directory=directory):
                identity = metadata[identity_field]
                prefix = (
                    f"docs/harness/features/{self.manifest['featureId']}"
                    f"/evidence/{directory}/{identity}"
                )
                metadata["reportPath"] = f"{prefix}.md"
                report = self.root / metadata["reportPath"]
                sidecar = self.root / f"{prefix}.meta.json"
                report.parent.mkdir(parents=True, exist_ok=True)
                report.write_text("# Evidence\n", encoding="utf-8")
                sidecar.write_text(json.dumps(metadata), encoding="utf-8")

                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "kind.*directory|directory.*kind|runs|reviews",
                ):
                    harness_control.load_evidence_metadata(
                        sidecar.relative_to(self.root),
                        self.root,
                        self.manifest["featureId"],
                    )

    def test_control_cli_confines_explicit_manifest_to_caller_root(self):
        with tempfile.TemporaryDirectory(dir=self.root.parent) as foreign_directory:
            foreign_root = Path(foreign_directory)
            foreign_bundle = (
                foreign_root
                / "docs"
                / "harness"
                / "features"
                / self.manifest["featureId"]
            )
            foreign_bundle.mkdir(parents=True)
            foreign_manifest = foreign_bundle / "manifest.json"
            foreign_manifest.write_bytes(self.manifest_path.read_bytes())
            (foreign_bundle / "plan.md").write_text("# Plan\n", encoding="utf-8")
            original = foreign_manifest.read_bytes()
            escaped_relative = os.path.relpath(foreign_manifest, self.root)

            for supplied in (str(foreign_manifest), escaped_relative):
                with self.subTest(supplied=supplied), redirect_stderr(io.StringIO()):
                    result = harness_control.main(
                        [
                            "transition",
                            supplied,
                            "BLOCKED",
                            "--expected-status",
                            "TEST_READY",
                            "--expected-revision",
                            "1",
                            "--role",
                            "workflow-coordinator",
                            "--dry-run",
                            "--root",
                            str(self.root),
                        ]
                    )

                self.assertEqual(1, result)
                self.assertEqual(original, foreign_manifest.read_bytes())
                self.assertFalse((foreign_bundle / ".harness-transition.lock").exists())

    def test_validate_feature_rejects_symlinked_manifest(self):
        real_manifest = self.manifest_path.with_name("real-manifest.json")
        self.manifest_path.replace(real_manifest)
        self.manifest_path.symlink_to(real_manifest)
        with self.assertRaisesRegex(harness_control.ControlError, "symbolic link"):
            harness_control.validate_feature(
                self.manifest_path, self.root, "protocol"
            )

    def test_evidence_identity_revision_commit_and_gate_mismatches_are_rejected(self):
        metadata = self.run_metadata()
        metadata["featureId"] = "another-feature-v1"
        relative = self._write_metadata(metadata)
        with self.assertRaisesRegex(harness_control.ControlError, "Feature ID mismatch"):
            harness_control.load_evidence_metadata(
                Path(relative), self.root, self.manifest["featureId"]
            )

        self.manifest["status"] = "RED_CONFIRMED"
        self.manifest["previousStatus"] = "TEST_READY"
        self.manifest["currentRole"] = "implementation"
        metadata = self.run_metadata(revision=2, run_id="red-revision")
        self.write_run(metadata, slot="red")
        with self.assertRaisesRegex(harness_control.ControlError, "Revision mismatch"):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "protocol"
            )

        self.manifest = strict_manifest()
        self.make_verified()
        verify_path = self.root / self.manifest["control"]["evidence"]["verify"]
        verify = json.loads(verify_path.read_text(encoding="utf-8"))
        verify["sourceCommit"] = "4" * 40
        verify_path.write_text(json.dumps(verify), encoding="utf-8")
        with self.assertRaisesRegex(harness_control.ControlError, "Commit mismatch"):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "review"
            )

        verify["sourceCommit"] = "2" * 40
        verify["gate"] = "RED"
        verify_path.write_text(json.dumps(verify), encoding="utf-8")
        with self.assertRaisesRegex(harness_control.ControlError, "Gate mismatch"):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "review"
            )

    def test_sidecar_commit_identity_comparisons_are_case_insensitive(self):
        self.make_approved(profile="LIGHTWEIGHT")
        implementation = "a" * 40
        self.manifest["provenance"]["implementationCommit"] = implementation

        verify_path = self.root / self.manifest["control"]["evidence"]["verify"]
        verify = json.loads(verify_path.read_text(encoding="utf-8"))
        verify["sourceCommit"] = implementation.upper()
        verify["executionTree"]["sourceCommit"] = implementation
        verify_path.write_text(json.dumps(verify), encoding="utf-8")

        review_path = self.root / self.manifest["control"]["evidence"]["review"]
        review = json.loads(review_path.read_text(encoding="utf-8"))
        review["reviewedCommit"] = implementation.upper()
        review_path.write_text(json.dumps(review), encoding="utf-8")

        harness_control.validate_state_invariants(
            self.manifest, self.manifest_path, self.root, "review"
        )

    def test_manifest_artifacts_must_match_sidecar_reports(self):
        self.manifest["status"] = "RED_CONFIRMED"
        self.manifest["previousStatus"] = "TEST_READY"
        metadata = self.run_metadata()
        self.write_run(metadata, slot="red")
        self.manifest["artifacts"]["latestRun"] = (
            f"docs/harness/features/{self.manifest['featureId']}"
            "/evidence/runs/wrong.md"
        )
        with self.assertRaisesRegex(harness_control.ControlError, "latestRun mismatch"):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "protocol"
            )

    def test_verify_required_test_classes_must_match_manifest(self):
        self.make_verified(profile="LIGHTWEIGHT")
        self.manifest["verification"]["requiredTestClasses"] = [
            "sample.RequiredTest"
        ]
        with self.assertRaisesRegex(
            harness_control.ControlError, "Required Test Classes mismatch"
        ):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "review"
            )

    def test_new_verified_state_requires_execution_tree_bound_v2_evidence(self):
        self.make_verified(profile="LIGHTWEIGHT")
        verify_path = self.root / self.manifest["control"]["evidence"]["verify"]
        verify = json.loads(verify_path.read_text(encoding="utf-8"))
        verify["schemaVersion"] = 1
        verify.pop("executionTree")
        verify_path.write_text(json.dumps(verify), encoding="utf-8")

        with self.assertRaisesRegex(
            harness_control.ControlError, "schemaVersion 2|execution tree"
        ):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "review"
            )

        self.manifest["status"] = "CHANGES_REQUIRED"
        self.manifest["previousStatus"] = "VERIFIED"
        self.manifest["currentRole"] = "implementation"
        self.write_review(self.review_metadata(verdict="CHANGES_REQUIRED"))
        harness_control.validate_state_invariants(
            self.manifest, self.manifest_path, self.root, "transition"
        )

    def test_execution_tree_checked_scopes_must_match_manifest(self):
        self.make_verified(profile="LIGHTWEIGHT")
        verify_path = self.root / self.manifest["control"]["evidence"]["verify"]
        verify = json.loads(verify_path.read_text(encoding="utf-8"))
        verify["executionTree"]["checkedScopes"] = ["outside/**"]
        verify_path.write_text(json.dumps(verify), encoding="utf-8")

        with self.assertRaisesRegex(
            harness_control.ControlError, "checkedScopes"
        ):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "review"
            )

    def test_done_requires_current_approved_review(self):
        value = strict_manifest()
        value["status"] = "DONE"
        value["previousStatus"] = "APPROVED"
        value["provenance"]["implementationCommit"] = "2" * 40
        with self.assertRaisesRegex(
            harness_control.ControlError, "DONE requires approved review evidence"
        ):
            harness_control.validate_state_invariants(
                value, self.manifest_path, self.root, "complete"
            )

    def test_reviewer_cannot_be_implementer(self):
        metadata = self.review_metadata(reviewer_id="implementer-a")
        self.write_review(metadata)
        with self.assertRaisesRegex(
            harness_control.ControlError, "reviewer participated in implementation"
        ):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "review"
            )

    def test_state_role_must_match_current_state(self):
        self.manifest["currentRole"] = "review"
        with self.assertRaisesRegex(harness_control.ControlError, "role is not allowed"):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "protocol"
            )

    def test_state_must_belong_to_workflow_profile(self):
        self.manifest["status"] = "CHANGE_READY"
        self.manifest["previousStatus"] = "INTENT"
        with self.assertRaisesRegex(
            harness_control.ControlError, "state is not valid for FULL"
        ):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "protocol"
            )

    def test_current_state_requires_legal_previous_status(self):
        self.manifest["previousStatus"] = "INTENT"
        with self.assertRaisesRegex(
            harness_control.ControlError, "invalid previousStatus"
        ):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "protocol"
            )

        initial = strict_manifest()
        initial["status"] = "INTENT"
        initial["previousStatus"] = None
        initial["currentRole"] = "product-planner"
        harness_control.validate_state_invariants(
            initial, self.manifest_path, self.root, "protocol"
        )

    def test_fast_without_review_rejects_unreachable_approved_state(self):
        self.make_approved(profile="FAST")
        self.manifest["control"]["reviewRequired"] = False
        with self.assertRaisesRegex(
            harness_control.ControlError, "state is not valid for FAST"
        ):
            harness_control.validate_state_invariants(
                self.manifest, self.manifest_path, self.root, "protocol"
            )

    def test_full_lightweight_and_fast_legal_transitions(self):
        cases = (
            ("FULL", True, "INTENT", "REQUEST_READY", "product-planner", "architecture"),
            ("LIGHTWEIGHT", True, "INTENT", "CHANGE_READY", "change-planner", "implementation"),
        )
        for profile, required, source, target, source_role, target_role in cases:
            with self.subTest(profile=profile):
                before = strict_manifest()
                before["workflowProfile"] = profile
                before["control"]["reviewRequired"] = required
                before["status"] = source
                before["previousStatus"] = None
                before["currentRole"] = source_role
                after = deepcopy(before)
                after["status"] = target
                after["previousStatus"] = source
                after["currentRole"] = target_role
                harness_control.validate_transition(before, after, self.root)

        self.manifest = strict_manifest()
        self.make_verified(profile="FAST", review_required=False)
        before = deepcopy(self.manifest)
        after = deepcopy(before)
        after["status"] = "DONE"
        after["previousStatus"] = "VERIFIED"
        after["currentRole"] = "workflow-coordinator"
        harness_control.validate_transition(before, after, self.root)

        after["status"] = "APPROVED"
        with self.assertRaisesRegex(harness_control.ControlError, "illegal FAST transition"):
            harness_control.validate_transition(before, after, self.root)

    def test_manifest_transition_is_atomic_compare_and_swap_across_processes(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.write_manifest()
        lock_path = self.bundle / ".harness-transition.lock"
        lock_path.touch(mode=0o600)
        lock_stream = lock_path.open("r+b")
        fcntl.flock(lock_stream.fileno(), fcntl.LOCK_EX)
        script = str(Path(harness_control.__file__).resolve())
        argv = [
            sys.executable,
            script,
            "transition",
            str(self.manifest_path),
            "REQUEST_READY",
            "--expected-status",
            "INTENT",
            "--expected-revision",
            "1",
            "--role",
            "architecture",
            "--root",
            str(self.root),
        ]
        processes = [
            subprocess.Popen(
                argv,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
            for _ in range(2)
        ]
        both_waited_for_lock = False
        try:
            for _ in range(100):
                if any(process.poll() is not None for process in processes):
                    break
                time.sleep(0.01)
            both_waited_for_lock = all(
                process.poll() is None for process in processes
            )
        finally:
            fcntl.flock(lock_stream.fileno(), fcntl.LOCK_UN)
            lock_stream.close()

        outputs = [process.communicate(timeout=10) for process in processes]
        return_codes = sorted(process.returncode for process in processes)
        self.assertTrue(both_waited_for_lock, outputs)
        self.assertEqual([0, 1], return_codes, outputs)
        self.assertEqual(
            "REQUEST_READY",
            json.loads(self.manifest_path.read_text(encoding="utf-8"))["status"],
        )

    def test_atomic_manifest_replace_fsyncs_file_and_parent_directory(self):
        candidate = deepcopy(self.manifest)
        candidate["displayName"] = "Durable Manifest"
        real_fsync = os.fsync

        with mock.patch.object(
            harness_control.os, "fsync", wraps=real_fsync
        ) as fsync:
            harness_control._atomic_write_manifest(self.manifest_path, candidate)

        self.assertGreaterEqual(fsync.call_count, 2)
        self.assertEqual(
            "Durable Manifest",
            json.loads(self.manifest_path.read_text(encoding="utf-8"))[
                "displayName"
            ],
        )

    def test_transition_does_not_write_through_symlinked_bundle_parent(self):
        outside_directory = tempfile.TemporaryDirectory()
        self.addCleanup(outside_directory.cleanup)
        outside = Path(outside_directory.name)
        outside_manifest = outside / "manifest.json"
        outside_manifest.write_bytes(self.manifest_path.read_bytes())
        backup = self.bundle.with_name(f"{self.bundle.name}-backup")
        self.bundle.rename(backup)
        self.bundle.symlink_to(outside, target_is_directory=True)

        with self.assertRaisesRegex(
            harness_control.ControlError, "symbolic link|symlink|unsafe"
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "BLOCKED",
                "TEST_READY",
                1,
                None,
                "workflow-coordinator",
                True,
            )

        self.assertFalse((outside / ".harness-transition.lock").exists())
        self.assertEqual(self.manifest, json.loads(outside_manifest.read_text()))

    def test_transition_validates_manifest_symlink_before_creating_lock(self):
        real_manifest = self.bundle / "real-manifest.json"
        self.manifest_path.replace(real_manifest)
        self.manifest_path.symlink_to(real_manifest)
        lock_path = self.bundle / ".harness-transition.lock"

        with self.assertRaisesRegex(
            harness_control.ControlError, "symbolic link|symlink|unsafe"
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "BLOCKED",
                "TEST_READY",
                1,
                None,
                "workflow-coordinator",
                True,
            )

        self.assertFalse(lock_path.exists())

    def test_transition_rejects_lock_symlink_swap_before_relative_open(self):
        outside_directory = tempfile.TemporaryDirectory()
        self.addCleanup(outside_directory.cleanup)
        outside_lock = Path(outside_directory.name) / "outside-lock"
        outside_lock.write_text("do-not-touch", encoding="utf-8")
        real_open_anchor = harness_control._open_bundle_anchor

        def swap_lock(path, trusted_root):
            anchor = real_open_anchor(path, trusted_root)
            (self.bundle / ".harness-transition.lock").symlink_to(outside_lock)
            return anchor

        with mock.patch.object(
            harness_control,
            "_open_bundle_anchor",
            side_effect=swap_lock,
        ), self.assertRaisesRegex(
            harness_control.ControlError, "lock.*symbolic link|lock.*invalid"
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "BLOCKED",
                "TEST_READY",
                1,
                None,
                "workflow-coordinator",
                True,
            )

        self.assertEqual("do-not-touch", outside_lock.read_text(encoding="utf-8"))

    def test_transition_rejects_manifest_symlink_swap_before_atomic_replace(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.write_manifest()
        outside_directory = tempfile.TemporaryDirectory()
        self.addCleanup(outside_directory.cleanup)
        outside_manifest = Path(outside_directory.name) / "outside.json"
        outside_manifest.write_text("do-not-touch", encoding="utf-8")
        real_atomic_write = harness_control._atomic_write_manifest_at

        def swap_manifest(
            anchor, candidate, expected_payload, expected_identity
        ):
            self.manifest_path.unlink()
            self.manifest_path.symlink_to(outside_manifest)
            return real_atomic_write(
                anchor,
                candidate,
                expected_payload,
                expected_identity,
            )

        with mock.patch.object(
            harness_control,
            "_atomic_write_manifest_at",
            side_effect=swap_manifest,
        ), self.assertRaisesRegex(
            harness_control.ControlError, "Manifest.*symbolic link|changed concurrently"
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "REQUEST_READY",
                "INTENT",
                1,
                None,
                "architecture",
                False,
            )

        self.assertEqual(
            "do-not-touch", outside_manifest.read_text(encoding="utf-8")
        )

    def test_transition_rejects_canonical_bundle_rename_and_replacement(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.write_manifest()
        original_payload = self.manifest_path.read_bytes()
        moved_bundle = self.bundle.with_name(f"{self.bundle.name}-moved")
        real_atomic_write = harness_control._atomic_write_manifest_at

        def replace_canonical_bundle(*arguments, **keywords):
            self.bundle.rename(moved_bundle)
            self.bundle.mkdir()
            self.manifest_path.write_bytes(original_payload)
            return real_atomic_write(*arguments, **keywords)

        with mock.patch.object(
            harness_control,
            "_atomic_write_manifest_at",
            side_effect=replace_canonical_bundle,
        ), self.assertRaisesRegex(
            harness_control.ControlError,
            "canonical|Bundle.*changed|directory entry",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "REQUEST_READY",
                "INTENT",
                1,
                None,
                "architecture",
                False,
            )

        self.assertEqual(
            "INTENT",
            json.loads(self.manifest_path.read_text(encoding="utf-8"))["status"],
        )
        self.assertEqual(
            "INTENT",
            json.loads(
                (moved_bundle / "manifest.json").read_text(encoding="utf-8")
            )["status"],
        )

    def test_transition_reports_failure_when_bundle_drifts_after_replace(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.write_manifest()
        original_payload = self.manifest_path.read_bytes()
        moved_bundle = self.bundle.with_name(f"{self.bundle.name}-postwrite")
        real_validate = harness_control._validate_canonical_bundle_entry
        validations = 0

        def drift_after_replace(anchor):
            nonlocal validations
            validations += 1
            if validations == 4:
                self.bundle.rename(moved_bundle)
                self.bundle.mkdir()
                self.manifest_path.write_bytes(original_payload)
            return real_validate(anchor)

        with mock.patch.object(
            harness_control,
            "_validate_canonical_bundle_entry",
            side_effect=drift_after_replace,
        ), self.assertRaisesRegex(
            harness_control.ControlError,
            "canonical|Bundle.*changed|directory entry",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "REQUEST_READY",
                "INTENT",
                1,
                None,
                "architecture",
                False,
            )

        self.assertEqual(
            "INTENT",
            json.loads(self.manifest_path.read_text(encoding="utf-8"))["status"],
        )
        self.assertEqual(
            "REQUEST_READY",
            json.loads(
                (moved_bundle / "manifest.json").read_text(encoding="utf-8")
            )["status"],
        )

    def test_transition_rejects_features_parent_rename_before_writer(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.write_manifest()
        original_payload = self.manifest_path.read_bytes()
        features = self.bundle.parent
        moved_features = features.with_name("features-prewrite-moved")
        real_atomic_write = harness_control._atomic_write_manifest_at
        retained_descriptors: list[int] = []

        def replace_features_parent(*arguments, **keywords):
            retained_descriptors.extend(arguments[0].descriptors)
            features.rename(moved_features)
            self.bundle.mkdir(parents=True)
            self.manifest_path.write_bytes(original_payload)
            return real_atomic_write(*arguments, **keywords)

        with mock.patch.object(
            harness_control,
            "_atomic_write_manifest_at",
            side_effect=replace_features_parent,
        ), self.assertRaisesRegex(
            harness_control.ControlError,
            "canonical|ancestor|directory entry|path chain",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "REQUEST_READY",
                "INTENT",
                1,
                None,
                "architecture",
                False,
            )

        self.assertEqual(
            "INTENT",
            json.loads(self.manifest_path.read_text(encoding="utf-8"))["status"],
        )
        self.assertEqual(
            "INTENT",
            json.loads(
                (
                    moved_features
                    / self.bundle.name
                    / "manifest.json"
                ).read_text(encoding="utf-8")
            )["status"],
        )
        for descriptor in retained_descriptors:
            with self.assertRaises(OSError):
                os.fstat(descriptor)

    def test_transition_rejects_features_parent_rename_before_final_success(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.write_manifest()
        original_payload = self.manifest_path.read_bytes()
        features = self.bundle.parent
        moved_features = features.with_name("features-postwrite-moved")
        real_validate = harness_control._validate_canonical_bundle_entry
        validations = 0

        def replace_features_before_final(anchor):
            nonlocal validations
            validations += 1
            if validations == 5:
                features.rename(moved_features)
                self.bundle.mkdir(parents=True)
                self.manifest_path.write_bytes(original_payload)
            return real_validate(anchor)

        with mock.patch.object(
            harness_control,
            "_validate_canonical_bundle_entry",
            side_effect=replace_features_before_final,
        ), self.assertRaisesRegex(
            harness_control.ControlError,
            "canonical|ancestor|directory entry|path chain",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "REQUEST_READY",
                "INTENT",
                1,
                None,
                "architecture",
                False,
            )

        self.assertEqual(
            "INTENT",
            json.loads(self.manifest_path.read_text(encoding="utf-8"))["status"],
        )
        self.assertEqual(
            "REQUEST_READY",
            json.loads(
                (
                    moved_features
                    / self.bundle.name
                    / "manifest.json"
                ).read_text(encoding="utf-8")
            )["status"],
        )

    def test_transition_closes_full_anchor_chain_after_success(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.write_manifest()
        real_open_anchor = harness_control._open_bundle_anchor
        retained_descriptors: list[int] = []

        def capture_anchor(path, root):
            anchor = real_open_anchor(path, root)
            retained_descriptors.extend(anchor.descriptors)
            return anchor

        with mock.patch.object(
            harness_control,
            "_open_bundle_anchor",
            side_effect=capture_anchor,
        ):
            candidate = harness_control.transition_manifest(
                self.manifest_path,
                "REQUEST_READY",
                "INTENT",
                1,
                None,
                "architecture",
                True,
            )

        self.assertEqual("REQUEST_READY", candidate["status"])
        self.assertTrue(retained_descriptors)
        for descriptor in retained_descriptors:
            with self.assertRaises(OSError):
                os.fstat(descriptor)

    def test_transition_rejects_invalid_source_state(self):
        before = strict_manifest()
        before["status"] = "INTENT"
        before["previousStatus"] = None
        before["currentRole"] = "review"
        after = deepcopy(before)
        after["status"] = "REQUEST_READY"
        after["previousStatus"] = "INTENT"
        after["currentRole"] = "architecture"
        with self.assertRaisesRegex(harness_control.ControlError, "role is not allowed"):
            harness_control.validate_transition(before, after, self.root)

    def test_blocked_transition_only_restores_recorded_status(self):
        before = strict_manifest()
        blocked = deepcopy(before)
        blocked["status"] = "BLOCKED"
        blocked["previousStatus"] = "TEST_READY"
        blocked["currentRole"] = "workflow-coordinator"
        blocked["blockers"] = ["external dependency"]
        harness_control.validate_transition(before, blocked, self.root)

        restored = deepcopy(blocked)
        restored["status"] = "TEST_READY"
        restored["previousStatus"] = "BLOCKED"
        restored["currentRole"] = "implementation"
        restored["blockers"] = []
        harness_control.validate_transition(blocked, restored, self.root)

        restored["status"] = "SPEC_READY"
        with self.assertRaisesRegex(
            harness_control.ControlError, "BLOCKED can only restore previousStatus"
        ):
            harness_control.validate_transition(blocked, restored, self.root)

    def test_atomic_transition_can_enter_blocked_with_coordinator_role(self):
        blocked = harness_control.transition_manifest(
            self.manifest_path,
            "BLOCKED",
            "TEST_READY",
            1,
            None,
            "workflow-coordinator",
            False,
        )
        self.assertEqual("TEST_READY", blocked["previousStatus"])
        self.assertEqual("workflow-coordinator", blocked["currentRole"])

    def test_transition_rejects_invalid_red_source_without_manifest_mutation(self):
        repository = TemporaryGitRepository(self.root)
        base = repository.commit({"README.md": "base\n"}, "feature base")
        self.manifest["provenance"]["baseCommit"] = base
        self.write_manifest()
        relative = self.write_run(
            self.run_metadata(
                source_commit="f" * 40,
                run_id="invalid-red-source",
            )
        )
        original = self.manifest_path.read_bytes()
        failure = None

        try:
            harness_control.transition_manifest(
                self.manifest_path,
                "RED_CONFIRMED",
                "TEST_READY",
                1,
                self.root / relative,
                "harness-maintainer",
                False,
            )
        except harness_control.ControlError as error:
            failure = error

        self.assertEqual(original, self.manifest_path.read_bytes())
        self.assertIsNotNone(failure, "transition accepted nonexistent RED source")
        self.assertRegex(str(failure), "RED.*sourceCommit.*does not exist")

    def test_stale_expected_status_and_revision_preserve_manifest(self):
        original = self.manifest_path.read_bytes()
        with self.assertRaisesRegex(harness_control.ControlError, "expected status"):
            harness_control.transition_manifest(
                self.manifest_path,
                "RED_CONFIRMED",
                "SPEC_READY",
                1,
                None,
                "implementation",
                False,
            )
        self.assertEqual(original, self.manifest_path.read_bytes())

        with self.assertRaisesRegex(harness_control.ControlError, "expected revision"):
            harness_control.transition_manifest(
                self.manifest_path,
                "RED_CONFIRMED",
                "TEST_READY",
                2,
                None,
                "implementation",
                False,
            )
        self.assertEqual(original, self.manifest_path.read_bytes())

    def test_transition_synchronizes_canonical_role_display_name(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.manifest["currentRoleDisplayName"] = "Product Planner Agent"
        self.write_manifest()

        transitioned = harness_control.transition_manifest(
            self.manifest_path,
            "REQUEST_READY",
            "INTENT",
            1,
            None,
            "architecture",
            False,
        )

        self.assertEqual("architecture", transitioned["currentRole"])
        self.assertEqual(
            "Architecture Agent", transitioned["currentRoleDisplayName"]
        )

    def test_revision_increment_invalidates_all_downstream_evidence(self):
        before = strict_manifest()
        before["status"] = "INTENT"
        before["previousStatus"] = None
        before["currentRole"] = "product-planner"
        after = deepcopy(before)
        after["revision"] = 2
        after["status"] = "REQUEST_READY"
        after["previousStatus"] = "INTENT"
        after["currentRole"] = "architecture"
        stale_fields = (
            (
                "control.evidence.red",
                lambda value: value["control"]["evidence"].__setitem__(
                    "red", "red.meta.json"
                ),
            ),
            (
                "control.evidence.verify",
                lambda value: value["control"]["evidence"].__setitem__(
                    "verify", "verify.meta.json"
                ),
            ),
            (
                "control.evidence.review",
                lambda value: value["control"]["evidence"].__setitem__(
                    "review", "review.meta.json"
                ),
            ),
            (
                "provenance.implementationCommit",
                lambda value: value["provenance"].__setitem__(
                    "implementationCommit", "2" * 40
                ),
            ),
            (
                "artifacts.latestRun",
                lambda value: value["artifacts"].__setitem__(
                    "latestRun",
                    f"docs/harness/features/{value['featureId']}"
                    "/evidence/runs/run.md",
                ),
            ),
            (
                "artifacts.latestReview",
                lambda value: value["artifacts"].__setitem__(
                    "latestReview",
                    f"docs/harness/features/{value['featureId']}"
                    "/evidence/reviews/review.md",
                ),
            ),
        )
        for label, mutate in stale_fields:
            with self.subTest(label=label):
                candidate = deepcopy(after)
                mutate(candidate)
                with self.assertRaisesRegex(
                    harness_control.ControlError, "Revision change must clear"
                ):
                    harness_control.validate_transition(before, candidate, self.root)
        harness_control.validate_transition(before, after, self.root)

    def test_revision_increment_still_requires_legal_transition_and_history(self):
        before = strict_manifest()
        before["status"] = "INTENT"
        before["previousStatus"] = None
        before["currentRole"] = "product-planner"

        skipped = deepcopy(before)
        skipped["revision"] = 2
        skipped["status"] = "TEST_READY"
        skipped["previousStatus"] = "INTENT"
        skipped["currentRole"] = "implementation"
        with self.assertRaisesRegex(
            harness_control.ControlError, "illegal FULL transition"
        ):
            harness_control.validate_transition(before, skipped, self.root)

        downgraded = deepcopy(before)
        downgraded["revision"] = 2
        downgraded["workflowProfile"] = "FAST"
        downgraded["control"]["reviewRequired"] = False
        downgraded["status"] = "CHANGE_READY"
        downgraded["previousStatus"] = "INTENT"
        downgraded["currentRole"] = "change-executor"
        with self.assertRaisesRegex(
            harness_control.ControlError,
            "Profile change requires an explicit lower-profile to FULL upgrade",
        ):
            harness_control.validate_transition(before, downgraded, self.root)

        legal = deepcopy(before)
        legal["revision"] = 2
        legal["status"] = "REQUEST_READY"
        legal["previousStatus"] = "INTENT"
        legal["currentRole"] = "architecture"
        harness_control.validate_transition(before, legal, self.root)

    def test_revision_profile_downgrade_cannot_hide_in_blocked(self):
        before = strict_manifest()
        before["status"] = "INTENT"
        before["previousStatus"] = None
        before["currentRole"] = "product-planner"

        for profile in ("FAST", "LIGHTWEIGHT"):
            with self.subTest(profile=profile):
                blocked = deepcopy(before)
                blocked["revision"] = 2
                blocked["workflowProfile"] = profile
                blocked["control"]["reviewRequired"] = profile != "FAST"
                blocked["status"] = "BLOCKED"
                blocked["previousStatus"] = "INTENT"
                blocked["currentRole"] = "workflow-coordinator"
                blocked["blockers"] = ["profile downgrade must not persist"]
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "Profile change requires an explicit lower-profile to FULL upgrade",
                ):
                    harness_control.validate_transition(before, blocked, self.root)

                restored = deepcopy(blocked)
                restored["status"] = "INTENT"
                restored["previousStatus"] = "BLOCKED"
                restored["currentRole"] = "change-planner"
                restored["blockers"] = []
                harness_control.validate_transition(blocked, restored, self.root)

    def test_lower_profile_changes_required_can_upgrade_to_full_planning(self):
        before = self.make_changes_required(profile="LIGHTWEIGHT")
        cases = (
            ("SPEC_READY", "test-designer"),
            ("TEST_READY", "implementation"),
        )
        for target, role in cases:
            with self.subTest(target=target):
                after = self.full_upgrade_candidate(
                    before, target=target, role=role
                )
                harness_control.validate_transition(before, after, self.root)

    def test_lower_profile_upgrade_to_full_rejects_non_planning_target(self):
        for profile in ("FAST", "LIGHTWEIGHT"):
            with self.subTest(profile=profile):
                before = self.make_changes_required(profile=profile)
                after = self.full_upgrade_candidate(
                    before, target="REQUEST_READY", role="architecture"
                )
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "Profile upgrade must return to SPEC_READY or TEST_READY",
                ):
                    harness_control.validate_transition(before, after, self.root)

    def test_changes_required_review_and_rework_clear_failed_evidence(self):
        self.make_verified(profile="LIGHTWEIGHT")
        self.write_manifest()
        review = self.review_metadata(verdict="CHANGES_REQUIRED")
        review_path = Path(self._write_metadata(review))
        with mock.patch.object(harness_control, "_validate_verify_git_identity"):
            changed = harness_control.transition_manifest(
                self.manifest_path,
                "CHANGES_REQUIRED",
                "VERIFIED",
                1,
                review_path,
                "implementation",
                False,
            )
        self.assertEqual("CHANGES_REQUIRED", changed["status"])
        self.assertEqual(
            review_path.as_posix(), changed["control"]["evidence"]["review"]
        )

        with mock.patch.object(
            harness_control, "_validate_verify_git_identity"
        ), self.assertRaisesRegex(
            harness_control.ControlError, "implementation commit"
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "CHANGES_REQUIRED",
                1,
                None,
                "harness-runner",
                False,
            )

    def test_changes_required_rework_atomically_binds_new_implementation_commit(self):
        repository = TemporaryGitRepository(self.root)
        base = repository.commit({"README.md": "base\n"}, "base")
        self.manifest["provenance"]["baseCommit"] = base
        self.manifest["control"]["writeScopes"] = [
            "scripts/**",
            f"docs/harness/features/{self.manifest['featureId']}/**",
        ]
        self.make_verified(profile="LIGHTWEIGHT")
        self.write_review(self.review_metadata(verdict="CHANGES_REQUIRED"))
        self.manifest["status"] = "CHANGES_REQUIRED"
        self.manifest["previousStatus"] = "VERIFIED"
        self.manifest["currentRole"] = "implementation"
        self.write_manifest()
        repository.run("add", "-A")
        repository.run("commit", "-qm", "rejected implementation")
        rejected = self.manifest["provenance"]["implementationCommit"]
        implementation = repository.commit(
            {"scripts/fix.py": "FIXED = True\n"}, "replacement implementation"
        )

        with mock.patch.object(harness_control, "_validate_verify_git_identity"):
            rework = harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "CHANGES_REQUIRED",
                1,
                None,
                "harness-runner",
                False,
                implementation_commit=implementation,
            )

        self.assertNotEqual(rejected, rework["provenance"]["implementationCommit"])
        self.assertEqual(
            implementation, rework["provenance"]["implementationCommit"]
        )
        self.assertIsNone(rework["control"]["evidence"]["verify"])
        self.assertIsNone(rework["control"]["evidence"]["review"])
        self.assertIsNone(rework["artifacts"]["latestRun"])
        self.assertIsNone(rework["artifacts"]["latestReview"])

    def test_red_confirmed_transition_atomically_binds_implementation_commit(self):
        _repository, implementation = self.prepare_red_confirmed_repository(
            {"scripts/fix.py": "FIXED = True\n"}
        )

        try:
            transitioned = harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "RED_CONFIRMED",
                1,
                None,
                "harness-runner",
                False,
                implementation_commit=implementation,
            )
        except harness_control.ControlError as error:
            self.fail(f"initial implementation binding was rejected: {error}")

        self.assertEqual(
            implementation,
            transitioned["provenance"]["implementationCommit"],
        )
        self.assertEqual("IMPLEMENTED", transitioned["status"])
        self.assertEqual("RED_CONFIRMED", transitioned["previousStatus"])
        self.assertEqual(
            self.manifest["control"]["evidence"]["red"],
            transitioned["control"]["evidence"]["red"],
        )

    def test_initial_binding_canonicalizes_uppercase_current_head(self):
        _repository, implementation = self.prepare_red_confirmed_repository(
            {"scripts/fix.py": "FIXED = True\n"}
        )

        transitioned = harness_control.transition_manifest(
            self.manifest_path,
            "IMPLEMENTED",
            "RED_CONFIRMED",
            1,
            None,
            "harness-runner",
            False,
            implementation_commit=implementation.upper(),
        )

        self.assertEqual(
            implementation,
            transitioned["provenance"]["implementationCommit"],
        )

    def test_production_rework_rejects_case_only_current_head_binding(self):
        repository = TemporaryGitRepository(self.root)
        rejected = repository.commit({"README.md": "rejected\n"}, "rejected")
        self.make_changes_required(profile="LIGHTWEIGHT")
        self.manifest["provenance"] = {
            "baseCommit": rejected,
            "implementationCommit": rejected,
        }
        self.write_manifest()

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "replacement implementation commit must differ",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "CHANGES_REQUIRED",
                1,
                None,
                "harness-runner",
                False,
                implementation_commit=rejected.upper(),
            )

    def test_initial_implementation_binding_accepts_valid_task_provenance(self):
        repository, implementation = self.prepare_red_confirmed_repository(
            {"scripts/harness_control.py": "FIXED = True\n"}
        )
        self.attach_successful_execution_tasks(repository, implementation)
        self.assert_valid_execution_provenance(repository, implementation)

        try:
            transitioned = harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "RED_CONFIRMED",
                1,
                None,
                "harness-runner",
                False,
                implementation_commit=implementation,
            )
        except harness_control.ControlError as error:
            self.fail(f"valid task provenance was rejected: {error}")

        self.assertEqual(
            implementation,
            transitioned["provenance"]["implementationCommit"],
        )
        self.assertEqual(
            ["red-test", "red-evidence", "red-transition", "implementation"],
            [task["id"] for task in transitioned["execution"]["tasks"]],
        )

    def test_initial_binding_rejects_uncovered_task_diff_atomically(self):
        repository, task_commit = self.prepare_red_confirmed_repository(
            {"scripts/harness_control.py": "FIXED = True\n"}
        )
        self.attach_successful_execution_tasks(repository, task_commit)
        self.assert_valid_execution_provenance(repository, task_commit)
        implementation = repository.commit(
            {"scripts/tests/uncovered_test.py": "UNCOVERED = True\n"},
            "uncovered integration path",
        )
        original = self.manifest_path.read_bytes()

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "only.*CHANGES_REQUIRED|validated task|not covered",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "RED_CONFIRMED",
                1,
                None,
                "harness-runner",
                False,
                implementation_commit=implementation,
            )

        self.assertEqual(original, self.manifest_path.read_bytes())

    def test_initial_implementation_binding_rejects_nonexistent_candidate_atomically(self):
        _repository, _implementation = self.prepare_red_confirmed_repository(
            {"scripts/fix.py": "FIXED = True\n"}
        )
        original = self.manifest_path.read_bytes()

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "only.*CHANGES_REQUIRED|does not exist",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "RED_CONFIRMED",
                1,
                None,
                "harness-runner",
                False,
                implementation_commit="f" * 40,
            )

        self.assertEqual(original, self.manifest_path.read_bytes())

    def test_initial_implementation_binding_rejects_non_head_candidate_atomically(self):
        repository, candidate = self.prepare_red_confirmed_repository(
            {"scripts/fix.py": "FIXED = True\n"}
        )
        repository.commit({"notes.txt": "later HEAD\n"}, "later head")
        original = self.manifest_path.read_bytes()

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "only.*CHANGES_REQUIRED|current Git HEAD|equal.*HEAD",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "RED_CONFIRMED",
                1,
                None,
                "harness-runner",
                False,
                implementation_commit=candidate,
            )

        self.assertEqual(original, self.manifest_path.read_bytes())

    def test_initial_implementation_binding_rejects_out_of_scope_head_atomically(self):
        _repository, implementation = self.prepare_red_confirmed_repository(
            {"outside.py": "OUTSIDE = True\n"}
        )
        original = self.manifest_path.read_bytes()

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "only.*CHANGES_REQUIRED|outside control.writeScopes",
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "IMPLEMENTED",
                "RED_CONFIRMED",
                1,
                None,
                "harness-runner",
                False,
                implementation_commit=implementation,
            )

        self.assertEqual(original, self.manifest_path.read_bytes())

    def test_implementation_commit_option_is_limited_to_binding_edges(self):
        self.manifest["status"] = "INTENT"
        self.manifest["previousStatus"] = None
        self.manifest["currentRole"] = "product-planner"
        self.write_manifest()
        with self.assertRaisesRegex(
            harness_control.ControlError, "only.*IMPLEMENTED"
        ):
            harness_control.transition_manifest(
                self.manifest_path,
                "REQUEST_READY",
                "INTENT",
                1,
                None,
                "architecture",
                False,
                implementation_commit="f" * 40,
            )

    def test_direct_changes_required_rework_rejects_stale_evidence(self):
        self.make_verified(profile="LIGHTWEIGHT")
        self.write_review(self.review_metadata(verdict="CHANGES_REQUIRED"))
        self.manifest["status"] = "CHANGES_REQUIRED"
        self.manifest["previousStatus"] = "VERIFIED"
        self.manifest["currentRole"] = "implementation"

        after = deepcopy(self.manifest)
        after["status"] = "IMPLEMENTED"
        after["previousStatus"] = "CHANGES_REQUIRED"
        after["currentRole"] = "harness-runner"
        with self.assertRaisesRegex(
            harness_control.ControlError, "rework must clear"
        ):
            harness_control.validate_transition(self.manifest, after, self.root)

    def test_direct_rework_rejects_case_only_implementation_identity(self):
        before = self.make_changes_required(profile="LIGHTWEIGHT")
        implementation = "a" * 40
        before["provenance"]["implementationCommit"] = implementation

        verify_path = self.root / before["control"]["evidence"]["verify"]
        verify = json.loads(verify_path.read_text(encoding="utf-8"))
        verify["sourceCommit"] = implementation
        verify["executionTree"]["sourceCommit"] = implementation
        verify_path.write_text(json.dumps(verify), encoding="utf-8")

        review_path = self.root / before["control"]["evidence"]["review"]
        review = json.loads(review_path.read_text(encoding="utf-8"))
        review["reviewedCommit"] = implementation
        review_path.write_text(json.dumps(review), encoding="utf-8")

        after = deepcopy(before)
        after["status"] = "IMPLEMENTED"
        after["previousStatus"] = "CHANGES_REQUIRED"
        after["currentRole"] = "harness-runner"
        after["provenance"]["implementationCommit"] = implementation.upper()
        after["control"]["evidence"]["verify"] = None
        after["control"]["evidence"]["review"] = None
        after["artifacts"]["latestRun"] = None
        after["artifacts"]["latestReview"] = None

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "rework must bind a new implementationCommit",
        ):
            harness_control.validate_transition(before, after, self.root)

    def test_direct_non_binding_transition_cannot_replace_implementation(self):
        self.make_verified(profile="LIGHTWEIGHT")
        before = deepcopy(self.manifest)
        before["status"] = "IMPLEMENTED"
        before["previousStatus"] = "CHANGE_READY"
        before["currentRole"] = "harness-runner"
        before["control"]["evidence"]["verify"] = None
        before["artifacts"]["latestRun"] = None
        before["provenance"]["implementationCommit"] = "a" * 40

        after = deepcopy(self.manifest)
        after["provenance"]["implementationCommit"] = "b" * 40
        verify_path = self.root / after["control"]["evidence"]["verify"]
        verify = json.loads(verify_path.read_text(encoding="utf-8"))
        verify["sourceCommit"] = "b" * 40
        verify["executionTree"]["sourceCommit"] = "b" * 40
        verify_path.write_text(json.dumps(verify), encoding="utf-8")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "non-binding.*implementationCommit|cannot change implementationCommit",
        ):
            harness_control.validate_transition(before, after, self.root)

    def test_changes_required_planning_rework_clears_implementation_identity(self):
        cases = (
            ("FULL", "SPEC_READY", "test-designer"),
            ("FULL", "TEST_READY", "implementation"),
            ("LIGHTWEIGHT", "CHANGE_READY", "change-executor"),
        )
        for profile, target, role in cases:
            with self.subTest(profile=profile, target=target):
                before = self.make_changes_required(profile=profile)
                after = deepcopy(before)
                after["status"] = target
                after["previousStatus"] = "CHANGES_REQUIRED"
                after["currentRole"] = role
                after["control"]["evidence"] = {
                    "red": None,
                    "verify": None,
                    "review": None,
                }
                after["provenance"]["implementationCommit"] = None
                after["artifacts"]["latestRun"] = None
                after["artifacts"]["latestReview"] = None

                harness_control.validate_transition(before, after, self.root)

    def test_completion_is_atomic_and_dry_run_does_not_write(self):
        self.make_approved()
        self.write_manifest()
        original = self.manifest_path.read_bytes()
        with mock.patch.object(harness_control, "_validate_verify_git_identity"):
            candidate = harness_control.complete_manifest(
                self.manifest_path, "APPROVED", 1, True
            )
        self.assertEqual("DONE", candidate["status"])
        self.assertEqual(original, self.manifest_path.read_bytes())

        with mock.patch.object(harness_control, "_validate_verify_git_identity"):
            completed = harness_control.complete_manifest(
                self.manifest_path, "APPROVED", 1, False
            )
        self.assertEqual("DONE", completed["status"])
        self.assertEqual(0o600, os.stat(self.manifest_path).st_mode & 0o777)

    def test_failed_completion_validation_preserves_source_manifest(self):
        self.make_approved()
        self.manifest["blockers"] = ["still blocked"]
        self.write_manifest()
        original = self.manifest_path.read_bytes()
        with mock.patch.object(
            harness_control, "_validate_verify_git_identity"
        ), self.assertRaisesRegex(harness_control.ControlError, "requires no blockers"):
            harness_control.complete_manifest(
                self.manifest_path, "APPROVED", 1, False
            )
        self.assertEqual(original, self.manifest_path.read_bytes())


class RedEvidenceGitIdentityTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        self.repo = TemporaryGitRepository(self.root)
        self.manifest = strict_manifest()
        self.manifest["control"]["writeScopes"] = ["app/**"]
        self.bundle = (
            self.root
            / "docs"
            / "harness"
            / "features"
            / self.manifest["featureId"]
        )
        self.manifest_path = self.bundle / "manifest.json"

    def write_red_state(
        self,
        *,
        base_commit: str,
        source_commit: str | None,
        implementation_commit: str | None = None,
    ) -> None:
        self.bundle.mkdir(parents=True, exist_ok=True)
        (self.bundle / "plan.md").write_text("# Plan\n", encoding="utf-8")
        self.manifest["provenance"] = {
            "baseCommit": base_commit,
            "implementationCommit": implementation_commit,
        }
        if source_commit is None:
            self.manifest["status"] = "BLOCKED"
            self.manifest["previousStatus"] = "TEST_READY"
            self.manifest["currentRole"] = "workflow-coordinator"
            self.manifest["blockers"] = [
                "Historical RED commit was never bound."
            ]
        else:
            run_id = "red-git-identity"
            report = (
                f"docs/harness/features/{self.manifest['featureId']}"
                f"/evidence/runs/{run_id}.md"
            )
            sidecar = report.removesuffix(".md") + ".meta.json"
            report_path = self.root / report
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text("# RED\n", encoding="utf-8")
            (self.root / sidecar).write_text(
                json.dumps(
                    {
                        "schemaVersion": 1,
                        "kind": "run",
                        "featureId": self.manifest["featureId"],
                        "revision": self.manifest["revision"],
                        "gate": "RED",
                        "runId": run_id,
                        "status": "PASSED",
                        "sourceCommit": source_commit,
                        "reportPath": report,
                        "commands": ["python3 -m unittest red"],
                        "requiredTestClasses": [],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            self.manifest["control"]["evidence"]["red"] = sidecar
            self.manifest["artifacts"]["latestRun"] = report
            if implementation_commit is None:
                self.manifest["status"] = "RED_CONFIRMED"
                self.manifest["previousStatus"] = "TEST_READY"
                self.manifest["currentRole"] = "implementation"
            else:
                self.manifest["status"] = "IMPLEMENTED"
                self.manifest["previousStatus"] = "RED_CONFIRMED"
                self.manifest["currentRole"] = "harness-runner"
        self.manifest_path.write_text(
            json.dumps(self.manifest, indent=2) + "\n", encoding="utf-8"
        )

    def validate(self) -> None:
        harness_control.validate_feature(
            self.manifest_path, self.root, "protocol"
        )

    def test_red_source_commit_must_exist(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        self.write_red_state(
            base_commit=base,
            source_commit="f" * 40,
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "RED.*sourceCommit.*does not exist"
        ):
            self.validate()

    def test_red_source_commit_must_be_reachable_from_feature_base(self):
        root_commit = self.repo.commit({"README.md": "root\n"}, "root")
        main_branch = self.repo.run("branch", "--show-current")
        base = self.repo.commit({"README.md": "base\n"}, "feature base")
        self.repo.checkout(root_commit, branch="red-sibling")
        red_commit = self.repo.commit(
            {"app/red_test.py": "raise AssertionError('RED')\n"}, "red sibling"
        )
        self.repo.run("checkout", "-q", main_branch)
        self.write_red_state(base_commit=base, source_commit=red_commit)

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "RED.*sourceCommit.*base|baseCommit.*RED",
        ):
            self.validate()

    def test_bound_red_must_be_ancestor_of_implementation(self):
        base = self.repo.commit({"app/base.py": "BASE = True\n"}, "base")
        main_branch = self.repo.run("branch", "--show-current")
        self.repo.checkout(base, branch="red-branch")
        red_commit = self.repo.commit(
            {"app/red_test.py": "raise AssertionError('RED')\n"}, "red"
        )
        self.repo.run("checkout", "-q", main_branch)
        implementation = self.repo.commit(
            {"app/implementation.py": "FIXED = True\n"}, "implementation"
        )
        self.write_red_state(
            base_commit=base,
            source_commit=red_commit,
            implementation_commit=implementation,
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "RED.*sourceCommit.*ancestor|ancestor.*implementation",
        ):
            self.validate()

    def test_reachable_red_source_commit_is_accepted(self):
        base = self.repo.commit({"app/base.py": "BASE = True\n"}, "base")
        red_commit = self.repo.commit(
            {"app/red_test.py": "raise AssertionError('RED')\n"}, "red"
        )
        implementation = self.repo.commit(
            {"app/implementation.py": "FIXED = True\n"}, "implementation"
        )
        self.write_red_state(
            base_commit=base,
            source_commit=red_commit,
            implementation_commit=implementation,
        )

        self.validate()

    def test_conservative_blocked_state_without_red_binding_remains_valid(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        self.write_red_state(base_commit=base, source_commit=None)

        self.validate()


class CiTransitionTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.repo = TemporaryGitRepository(Path(self.temporary_directory.name))

    def manifest(self, *, feature_id: str = "ci-control-v1") -> dict:
        value = strict_manifest()
        value["featureId"] = feature_id
        value["artifacts"]["plan"] = (
            f"docs/harness/features/{feature_id}/plan.md"
        )
        return value

    def manifest_path(self, feature_id: str = "ci-control-v1") -> str:
        return f"docs/harness/features/{feature_id}/manifest.json"

    def commit_manifest(
        self,
        manifest: dict,
        *,
        changes: dict[str, str | None] | None = None,
        message: str = "manifest",
    ) -> str:
        files = {} if changes is None else dict(changes)
        files.setdefault(manifest["artifacts"]["plan"], valid_plan_text())
        files[self.manifest_path(manifest["featureId"])] = (
            json.dumps(manifest, indent=2) + "\n"
        )
        return self.repo.commit(files, message)

    def evidence_files(
        self,
        manifest: dict,
        *,
        red_commit: str,
        implementation_commit: str,
    ) -> dict[str, str]:
        feature_id = manifest["featureId"]
        prefix = f"docs/harness/features/{feature_id}/evidence"
        run_files: dict[str, str] = {}
        for gate, run_id, source_commit in (
            ("RED", "red-1", red_commit),
            ("VERIFY", "verify-1", implementation_commit),
        ):
            report = f"{prefix}/runs/{run_id}.md"
            sidecar = f"{prefix}/runs/{run_id}.meta.json"
            metadata = {
                "schemaVersion": 2 if gate == "VERIFY" else 1,
                "kind": "run",
                "featureId": feature_id,
                "revision": manifest["revision"],
                "gate": gate,
                "runId": run_id,
                "status": "PASSED",
                "sourceCommit": source_commit,
                "reportPath": report,
                "commands": (
                    [
                        {
                            "argv": ["fixture"],
                            "startedAt": "2026-07-27T01:00:00Z",
                            "finishedAt": "2026-07-27T01:00:01Z",
                            "exitCode": 0,
                            "stdout": "",
                            "stderr": "",
                        }
                    ]
                    if gate == "VERIFY"
                    else ["fixture"]
                ),
                "requiredTestClasses": [],
            }
            if gate == "VERIFY":
                source_tree = "4" * 40
                if harness_control.git_commit_exists(
                    self.repo.path, source_commit
                ):
                    source_tree = self.repo.run(
                        "rev-parse", f"{source_commit}^{{tree}}"
                    )
                metadata["executionTree"] = {
                    "sourceCommit": source_commit,
                    "sourceTree": source_tree,
                    "checkedScopes": list(manifest["control"]["writeScopes"]),
                }
            run_files[report] = f"# {gate}\n"
            run_files[sidecar] = json.dumps(metadata) + "\n"

        review_report = f"{prefix}/reviews/review-1.md"
        review_sidecar = f"{prefix}/reviews/review-1.meta.json"
        review = {
            "schemaVersion": 1,
            "kind": "review",
            "featureId": feature_id,
            "revision": manifest["revision"],
            "reviewId": "review-1",
            "verdict": "APPROVED",
            "reviewerId": "reviewer-a",
            "reviewedCommit": implementation_commit,
            "implementationParticipants": manifest["control"]["implementers"],
            "reportPath": review_report,
        }
        run_files[review_report] = "# Review\n"
        run_files[review_sidecar] = json.dumps(review) + "\n"
        return run_files

    def completed_owner(
        self,
        *,
        base: str,
        implementation: str,
        feature_id: str = "governance-owner-v1",
        write_scopes: list[str] | None = None,
        revision: int = 1,
    ) -> tuple[dict, dict[str, str]]:
        owner = self.manifest(feature_id=feature_id)
        owner["revision"] = revision
        owner["status"] = "DONE"
        owner["previousStatus"] = "APPROVED"
        owner["currentRole"] = "workflow-coordinator"
        owner["provenance"] = {
            "baseCommit": base,
            "implementationCommit": implementation,
        }
        owner["control"]["writeScopes"] = (
            ["HARNESS.md"] if write_scopes is None else write_scopes
        )
        prefix = f"docs/harness/features/{feature_id}/evidence"
        owner["control"]["evidence"] = {
            "red": f"{prefix}/runs/red-1.meta.json",
            "verify": f"{prefix}/runs/verify-1.meta.json",
            "review": f"{prefix}/reviews/review-1.meta.json",
        }
        owner["artifacts"]["latestRun"] = f"{prefix}/runs/verify-1.md"
        owner["artifacts"]["latestReview"] = f"{prefix}/reviews/review-1.md"
        return owner, self.evidence_files(
            owner,
            red_commit=base,
            implementation_commit=implementation,
        )

    def legacy_flat_manifest(self, feature_id: str = "legacy-flat-v1") -> dict:
        manifest = self.manifest(feature_id=feature_id)
        manifest["schemaVersion"] = 2
        manifest["status"] = "DONE"
        manifest["previousStatus"] = "APPROVED"
        manifest["currentRole"] = "workflow-coordinator"
        manifest.pop("control")
        return manifest

    def pre_control_active_manifest(
        self,
        *,
        feature_id: str,
        status: str,
        previous_status: str,
        role: str,
    ) -> dict:
        manifest = self.manifest(feature_id=feature_id)
        manifest["status"] = status
        manifest["previousStatus"] = previous_status
        manifest["currentRole"] = role
        manifest.pop("control")
        manifest["provenance"] = {
            "baseCommit": None,
            "implementationCommit": None,
        }
        manifest["verification"] = {
            "requiredHarnessTasks": ["unit", "build"],
            "requiredTestClasses": [],
        }
        return manifest

    def strict_active_migration(
        self,
        before: dict,
        *,
        base_commit: str,
        blocked: bool,
        ui_change: bool = False,
    ) -> dict:
        after = deepcopy(before)
        after["control"] = {
            "contractVersion": 1,
            "writeScopes": [
                f"docs/harness/features/{before['featureId']}/**"
            ],
            "reviewRequired": True,
            "implementers": ["migration-agent"],
            "evidence": {"red": None, "verify": None, "review": None},
        }
        after["verification"] = {
            "uiChange": ui_change,
            "screenshotPlan": None,
            "screenshotRunId": None,
            "requiredHarnessTasks": before["verification"][
                "requiredHarnessTasks"
            ],
            "requiredTestClasses": before["verification"][
                "requiredTestClasses"
            ],
        }
        after["artifacts"]["latestRun"] = None
        after["artifacts"]["latestReview"] = None
        after["provenance"]["baseCommit"] = base_commit
        if blocked:
            after["status"] = "BLOCKED"
            after["previousStatus"] = before["status"]
            after["currentRole"] = "workflow-coordinator"
            after["blockers"] = [
                "MISSING_SCREENSHOT_BINDING: legacy UI evidence is unbound"
                if ui_change
                else "Legacy gate evidence cannot be bound to the strict contract."
            ]
        else:
            after["blockers"] = []
        return after

    def test_ci_accepts_narrow_pre_control_active_v3_migrations(self):
        inputs = (
            ("legacy-implemented-v1", "IMPLEMENTED", "TEST_READY", "harness-runner", True, False),
            ("legacy-verified-ui-v1", "VERIFIED", "IMPLEMENTED", "review", True, True),
            ("legacy-test-ready-v1", "TEST_READY", "SPEC_READY", "implementation", False, False),
            ("legacy-spec-ready-ui-v1", "SPEC_READY", "RED_CONFIRMED", "test-designer", True, True),
        )
        before_manifests: list[dict] = []
        base_files: dict[str, str] = {}
        for feature_id, status, previous, role, _blocked, _ui in inputs:
            before = self.pre_control_active_manifest(
                feature_id=feature_id,
                status=status,
                previous_status=previous,
                role=role,
            )
            if status in {"VERIFIED", "SPEC_READY"}:
                before["artifacts"]["latestRun"] = (
                    f"docs/harness/features/{feature_id}/evidence/runs/legacy.md"
                )
            before_manifests.append(before)
            base_files[before["artifacts"]["plan"]] = "# Plan\n"
            base_files[self.manifest_path(feature_id)] = json.dumps(before) + "\n"
        base = self.repo.commit(base_files, "pre-control active manifests")

        head_files: dict[str, str] = {}
        for before, (_feature_id, _status, _previous, _role, blocked, ui) in zip(
            before_manifests, inputs
        ):
            after = self.strict_active_migration(
                before,
                base_commit=base,
                blocked=blocked,
                ui_change=ui,
            )
            head_files[self.manifest_path(after["featureId"])] = (
                json.dumps(after) + "\n"
            )
        head = self.repo.commit(head_files, "strict conservative migrations")

        result = harness_control.validate_ci_range(self.repo.path, base, head)

        self.assertEqual(
            sorted(head_files),
            result["changedManifests"],
        )

    def test_ci_rejects_non_conservative_pre_control_active_v3_migrations(self):
        before = self.pre_control_active_manifest(
            feature_id="legacy-active-v1",
            status="IMPLEMENTED",
            previous_status="TEST_READY",
            role="harness-runner",
        )
        base = self.commit_manifest(before, message="pre-control active")
        valid = self.strict_active_migration(
            before,
            base_commit=base,
            blocked=True,
        )
        invalid_cases = {
            "advances state": {
                "status": "VERIFIED",
                "previousStatus": "IMPLEMENTED",
                "blockers": [],
            },
            "retains latest Run": {
                "artifacts": {
                    **valid["artifacts"],
                    "latestRun": "docs/harness/features/legacy-active-v1/evidence/runs/legacy.md",
                }
            },
            "changes verification tasks": {
                "verification": {
                    **valid["verification"],
                    "requiredHarnessTasks": ["protocol"],
                }
            },
            "has no blocker": {"blockers": []},
        }
        for index, (label, changes) in enumerate(invalid_cases.items()):
            with self.subTest(label=label):
                self.repo.checkout(base, branch=f"invalid-migration-{index}")
                after = deepcopy(valid)
                after.update(changes)
                head = self.commit_manifest(after, message=label)
                with self.assertRaisesRegex(
                    harness_control.ControlError,
                    "pre-control|migration|illegal Git transition",
                ):
                    harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_pre_control_blocked_ui_migration_without_exact_exception(self):
        before = self.pre_control_active_manifest(
            feature_id="legacy-ui-v1",
            status="VERIFIED",
            previous_status="IMPLEMENTED",
            role="review",
        )
        base = self.commit_manifest(before, message="pre-control UI")
        after = self.strict_active_migration(
            before,
            base_commit=base,
            blocked=True,
            ui_change=True,
        )
        after["blockers"] = ["missing_screenshot_binding: not exact"]
        head = self.commit_manifest(after, message="invalid UI migration")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "screenshot|MISSING_SCREENSHOT_BINDING|migration",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_pre_control_ui_true_to_false_migration(self):
        before = self.pre_control_active_manifest(
            feature_id="legacy-bound-ui-v1",
            status="TEST_READY",
            previous_status="SPEC_READY",
            role="implementation",
        )
        before["verification"].update(
            {
                "uiChange": True,
                "screenshotPlan": (
                    "docs/harness/features/legacy-bound-ui-v1/screenshot-plan.json"
                ),
                "screenshotRunId": "legacy-ui-run",
            }
        )
        base = self.commit_manifest(before, message="pre-control bound UI")
        after = self.strict_active_migration(
            before,
            base_commit=base,
            blocked=False,
            ui_change=False,
        )
        head = self.commit_manifest(after, message="erase UI declaration")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "uiChange|screenshot|pre-control|migration",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_requires_full_existing_ancestral_commits(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        head = self.repo.commit({"README.md": "head\n"}, "head")

        for invalid, message in (
            (base[:12], "full 40-character"),
            ("0" * 40, "does not exist"),
            ("f" * 40, "does not exist"),
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(harness_control.ControlError, message):
                    harness_control.validate_ci_range(self.repo.path, invalid, head)

        self.repo.checkout(base, branch="sibling")
        sibling = self.repo.commit({"sibling.txt": "sibling\n"}, "sibling")
        with self.assertRaisesRegex(harness_control.ControlError, "not an ancestor"):
            harness_control.validate_ci_range(self.repo.path, head, sibling)

    def test_ci_rejects_forged_manifest_transition(self):
        before = self.manifest()
        before["status"] = "INTENT"
        before["previousStatus"] = None
        before["currentRole"] = "product-planner"
        base = self.commit_manifest(before, message="base intent")

        after = deepcopy(before)
        after["status"] = "SPEC_READY"
        after["previousStatus"] = "REQUEST_READY"
        after["currentRole"] = "test-designer"
        head = self.commit_manifest(after, message="forge status history")

        with self.assertRaisesRegex(
            harness_control.ControlError, "illegal Git transition"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_implementation_swap_on_verified_edge(self):
        feature_id = "ci-implementation-swap-v1"
        feature_base = self.repo.commit({"README.md": "base\n"}, "feature base")
        implementation_a = self.repo.commit(
            {"app/allowed.py": "IMPLEMENTATION = 'A'\n"}, "implementation A"
        )
        before = self.manifest(feature_id=feature_id)
        before["workflowProfile"] = "LIGHTWEIGHT"
        before["status"] = "IMPLEMENTED"
        before["previousStatus"] = "CHANGE_READY"
        before["currentRole"] = "harness-runner"
        before["provenance"] = {
            "baseCommit": feature_base,
            "implementationCommit": implementation_a,
        }
        before["control"]["writeScopes"] = ["app/**"]
        base = self.commit_manifest(before, message="implemented A")

        implementation_b = self.repo.commit(
            {"app/allowed.py": "IMPLEMENTATION = 'B'\n"}, "implementation B"
        )
        after = deepcopy(before)
        after["status"] = "VERIFIED"
        after["previousStatus"] = "IMPLEMENTED"
        after["currentRole"] = "review"
        after["provenance"]["implementationCommit"] = implementation_b
        evidence = self.evidence_files(
            after,
            red_commit=feature_base,
            implementation_commit=implementation_b,
        )
        prefix = f"docs/harness/features/{feature_id}/evidence"
        verify_report = f"{prefix}/runs/verify-1.md"
        verify_sidecar = f"{prefix}/runs/verify-1.meta.json"
        after["control"]["evidence"]["verify"] = verify_sidecar
        after["artifacts"]["latestRun"] = verify_report
        head = self.commit_manifest(
            after,
            changes={
                verify_report: evidence[verify_report],
                verify_sidecar: evidence[verify_sidecar],
            },
            message="forge verified implementation B",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "non-binding.*implementationCommit|cannot change implementationCommit",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_accepts_red_confirmed_initial_implementation_binding(self):
        feature_id = "ci-initial-binding-v1"
        bundle = f"docs/harness/features/{feature_id}"
        feature_base = self.repo.commit({"README.md": "base\n"}, "feature base")
        red_commit = self.repo.commit(
            {"app/red_test.py": "raise AssertionError('RED')\n"}, "red"
        )
        before = self.manifest(feature_id=feature_id)
        before["status"] = "RED_CONFIRMED"
        before["previousStatus"] = "TEST_READY"
        before["currentRole"] = "implementation"
        before["provenance"] = {
            "baseCommit": feature_base,
            "implementationCommit": None,
        }
        before["control"]["writeScopes"] = ["app/**", f"{bundle}/**"]
        evidence = self.evidence_files(
            before,
            red_commit=red_commit,
            implementation_commit=red_commit,
        )
        prefix = f"{bundle}/evidence"
        red_report = f"{prefix}/runs/red-1.md"
        red_sidecar = f"{prefix}/runs/red-1.meta.json"
        before["control"]["evidence"]["red"] = red_sidecar
        before["artifacts"]["latestRun"] = red_report
        base = self.commit_manifest(
            before,
            changes={
                red_report: evidence[red_report],
                red_sidecar: evidence[red_sidecar],
            },
            message="red confirmed",
        )

        implementation = self.repo.commit(
            {"app/implementation.py": "FIXED = True\n"}, "implementation"
        )
        after = deepcopy(before)
        after["status"] = "IMPLEMENTED"
        after["previousStatus"] = "RED_CONFIRMED"
        after["currentRole"] = "harness-runner"
        after["provenance"]["implementationCommit"] = implementation
        head = self.commit_manifest(after, message="bind implementation")

        harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_accepts_changes_required_replacement_binding(self):
        feature_id = "ci-replacement-binding-v1"
        bundle = f"docs/harness/features/{feature_id}"
        feature_base = self.repo.commit({"README.md": "base\n"}, "feature base")
        rejected = self.repo.commit(
            {"app/allowed.py": "IMPLEMENTATION = 'rejected'\n"},
            "rejected implementation",
        )
        before = self.manifest(feature_id=feature_id)
        before["workflowProfile"] = "LIGHTWEIGHT"
        before["status"] = "CHANGES_REQUIRED"
        before["previousStatus"] = "VERIFIED"
        before["currentRole"] = "implementation"
        before["provenance"] = {
            "baseCommit": feature_base,
            "implementationCommit": rejected,
        }
        before["control"]["writeScopes"] = ["app/**", f"{bundle}/**"]
        evidence = self.evidence_files(
            before,
            red_commit=feature_base,
            implementation_commit=rejected,
        )
        prefix = f"{bundle}/evidence"
        red_report = f"{prefix}/runs/red-1.md"
        red_sidecar = f"{prefix}/runs/red-1.meta.json"
        verify_report = f"{prefix}/runs/verify-1.md"
        verify_sidecar = f"{prefix}/runs/verify-1.meta.json"
        review_report = f"{prefix}/reviews/review-1.md"
        review_sidecar = f"{prefix}/reviews/review-1.meta.json"
        review = json.loads(evidence[review_sidecar])
        review["verdict"] = "CHANGES_REQUIRED"
        evidence[review_sidecar] = json.dumps(review) + "\n"
        before["control"]["evidence"] = {
            "red": red_sidecar,
            "verify": verify_sidecar,
            "review": review_sidecar,
        }
        before["artifacts"]["latestRun"] = verify_report
        before["artifacts"]["latestReview"] = review_report
        base = self.commit_manifest(before, changes=evidence, message="review rejected")

        replacement = self.repo.commit(
            {"app/allowed.py": "IMPLEMENTATION = 'replacement'\n"},
            "replacement implementation",
        )
        after = deepcopy(before)
        after["status"] = "IMPLEMENTED"
        after["previousStatus"] = "CHANGES_REQUIRED"
        after["currentRole"] = "harness-runner"
        after["provenance"]["implementationCommit"] = replacement
        after["control"]["evidence"]["verify"] = None
        after["control"]["evidence"]["review"] = None
        after["artifacts"]["latestRun"] = red_report
        after["artifacts"]["latestReview"] = None
        head = self.commit_manifest(after, message="bind replacement")

        harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_revision_change_without_evidence_invalidation(self):
        before = self.manifest()
        red_report = (
            "docs/harness/features/ci-control-v1/evidence/runs/red-1.md"
        )
        red_sidecar = red_report.removesuffix(".md") + ".meta.json"
        before["control"]["evidence"]["red"] = red_sidecar
        before["artifacts"]["latestRun"] = red_report
        red_metadata = {
            "schemaVersion": 1,
            "kind": "run",
            "featureId": before["featureId"],
            "revision": 1,
            "gate": "RED",
            "runId": "red-1",
            "status": "PASSED",
            "sourceCommit": "1" * 40,
            "reportPath": red_report,
            "commands": ["fixture"],
            "requiredTestClasses": [],
        }
        base = self.commit_manifest(
            before,
            changes={
                red_report: "# RED\n",
                red_sidecar: json.dumps(red_metadata) + "\n",
            },
            message="base with red",
        )

        after = deepcopy(before)
        after["revision"] = 2
        after["status"] = "RED_CONFIRMED"
        after["previousStatus"] = "TEST_READY"
        head = self.commit_manifest(after, message="retain stale red")

        with self.assertRaisesRegex(
            harness_control.ControlError, "illegal Git transition"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_modification_of_append_only_evidence(self):
        before = self.manifest()
        red_report = (
            "docs/harness/features/ci-control-v1/evidence/runs/red-1.md"
        )
        red_sidecar = red_report.removesuffix(".md") + ".meta.json"
        before["control"]["evidence"]["red"] = red_sidecar
        before["artifacts"]["latestRun"] = red_report
        red_metadata = {
            "schemaVersion": 1,
            "kind": "run",
            "featureId": before["featureId"],
            "revision": 1,
            "gate": "RED",
            "runId": "red-1",
            "status": "PASSED",
            "sourceCommit": "1" * 40,
            "reportPath": red_report,
            "commands": ["fixture"],
            "requiredTestClasses": [],
        }
        base = self.commit_manifest(
            before,
            changes={
                red_report: "# Original RED\n",
                red_sidecar: json.dumps(red_metadata) + "\n",
            },
            message="base evidence",
        )
        after = deepcopy(before)
        after["status"] = "RED_CONFIRMED"
        after["previousStatus"] = "TEST_READY"
        head = self.commit_manifest(
            after,
            changes={red_report: "# Rewritten RED\n"},
            message="rewrite evidence",
        )

        with self.assertRaisesRegex(harness_control.ControlError, "append-only"):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_evidence_rewrite_restored_before_head(self):
        evidence_path = (
            "docs/harness/features/ci-control-v1/evidence/runs/history.md"
        )
        base = self.repo.commit({evidence_path: "# Original\n"}, "base evidence")
        self.repo.commit({evidence_path: "# Rewritten\n"}, "rewrite evidence")
        head = self.repo.commit({evidence_path: "# Original\n"}, "restore evidence")

        with self.assertRaisesRegex(harness_control.ControlError, "append-only"):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_evidence_delete_restored_before_head(self):
        evidence_path = (
            "docs/harness/features/ci-control-v1/evidence/runs/history.md"
        )
        base = self.repo.commit({evidence_path: "# Original\n"}, "base evidence")
        self.repo.commit({evidence_path: None}, "delete evidence")
        head = self.repo.commit({evidence_path: "# Original\n"}, "restore evidence")

        with self.assertRaisesRegex(harness_control.ControlError, "append-only"):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_allows_append_only_evidence_addition_through_merge(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        self.repo.checkout(base, branch="evidence-branch")
        evidence_path = (
            "docs/harness/features/ci-control-v1/evidence/runs/new-run.md"
        )
        evidence_commit = self.repo.commit(
            {evidence_path: "# New Evidence\n"}, "add evidence"
        )
        self.repo.checkout(base, branch="merge-target")
        self.repo.commit({"notes.txt": "target\n"}, "target change")
        self.repo.run("merge", "--no-ff", "-qm", "merge evidence", evidence_commit)
        head = self.repo.run("rev-parse", "HEAD")

        harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_allows_canonical_bundle_screenshot_evidence_without_manifest(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        screenshot = (
            "docs/harness/features/ci-control-v1/evidence/screenshots/"
            "run-1/default.png"
        )
        head = self.repo.commit({screenshot: "PNG fixture\n"}, "screenshot evidence")

        harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_unknown_bundle_evidence_directory_without_manifest(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        unknown = "docs/harness/features/ci-control-v1/evidence/notes/a.md"
        head = self.repo.commit({unknown: "# Unbound note\n"}, "unknown evidence")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "bundle artifact.*Manifest|revision-bound",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_validates_manifest_add_delete_rename_and_modify_fail_closed(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        added = self.manifest()
        added["status"] = "INTENT"
        added["previousStatus"] = None
        added["currentRole"] = "product-planner"
        added["provenance"]["baseCommit"] = base
        self.assertEqual(1, added["revision"])
        self.assertIsNone(added["provenance"]["implementationCommit"])
        self.assertEqual(
            {"red": None, "verify": None, "review": None},
            added["control"]["evidence"],
        )
        self.assertIsNone(added["artifacts"]["latestRun"])
        self.assertIsNone(added["artifacts"]["latestReview"])
        add_head = self.commit_manifest(added, message="add strict manifest")
        harness_control.validate_ci_range(self.repo.path, base, add_head)

        modified = deepcopy(added)
        modified["status"] = "REQUEST_READY"
        modified["previousStatus"] = "INTENT"
        modified["currentRole"] = "architecture"
        modify_head = self.commit_manifest(modified, message="legal transition")
        harness_control.validate_ci_range(self.repo.path, add_head, modify_head)

        delete_head = self.repo.commit(
            {self.manifest_path(): None}, "delete manifest"
        )
        with self.assertRaisesRegex(harness_control.ControlError, "deleted"):
            harness_control.validate_ci_range(
                self.repo.path, modify_head, delete_head
            )

        self.repo.checkout(modify_head, branch="rename-manifest")
        renamed_path = self.manifest_path("renamed-control-v1")
        (self.repo.path / renamed_path).parent.mkdir(parents=True)
        self.repo.run("mv", self.manifest_path(), renamed_path)
        self.repo.run("commit", "-qm", "rename manifest")
        rename_head = self.repo.run("rev-parse", "HEAD")
        with self.assertRaisesRegex(harness_control.ControlError, "renamed|deleted"):
            harness_control.validate_ci_range(
                self.repo.path, modify_head, rename_head
            )

    def test_ci_rejects_new_manifest_that_starts_mid_lifecycle(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        added = self.manifest(feature_id="forged-new-v1")
        added["status"] = "TEST_READY"
        added["previousStatus"] = "SPEC_READY"
        added["currentRole"] = "implementation"
        added["provenance"]["baseCommit"] = base
        head = self.commit_manifest(added, message="forge planning history")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "new Feature.*INTENT",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_new_intent_manifest_with_revision_two(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        added = self.manifest(feature_id="forged-revision-v1")
        added["revision"] = 2
        added["status"] = "INTENT"
        added["previousStatus"] = None
        added["currentRole"] = "product-planner"
        added["provenance"]["baseCommit"] = base
        head = self.commit_manifest(added, message="forge initial revision")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "new Feature.*revision.*1|canonical.*revision",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_new_intent_manifest_with_blockers(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        added = self.manifest(feature_id="blocked-initial-intent-v1")
        added["status"] = "INTENT"
        added["previousStatus"] = None
        added["currentRole"] = "product-planner"
        added["provenance"]["baseCommit"] = base
        added["blockers"] = ["must not pre-bind blocked state"]
        head = self.commit_manifest(added, message="forge initial blockers")

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "canonical.*INTENT.*no blockers|new Feature.*INTENT",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_new_intent_manifest_with_implementation_commit(self):
        base = self.repo.commit({"app/allowed.py": "OLD = True\n"}, "base")
        implementation = self.repo.commit(
            {"app/allowed.py": "NEW = True\n"}, "premature implementation"
        )
        added = self.manifest(feature_id="forged-implementation-v1")
        added["status"] = "INTENT"
        added["previousStatus"] = None
        added["currentRole"] = "product-planner"
        added["provenance"] = {
            "baseCommit": base,
            "implementationCommit": implementation,
        }
        head = self.commit_manifest(
            added, message="forge initial implementation binding"
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "new Feature.*implementationCommit.*null|canonical.*implementationCommit",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_new_intent_manifest_with_prebound_red_evidence(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        feature_id = "intent-with-red-v1"
        added = self.manifest(feature_id=feature_id)
        added["status"] = "INTENT"
        added["previousStatus"] = None
        added["currentRole"] = "product-planner"
        added["provenance"] = {
            "baseCommit": base,
            "implementationCommit": None,
        }
        prefix = f"docs/harness/features/{feature_id}/evidence/runs"
        red_report = f"{prefix}/prebound-red.md"
        red_sidecar = f"{prefix}/prebound-red.meta.json"
        red_metadata = {
            "schemaVersion": 1,
            "kind": "run",
            "featureId": feature_id,
            "revision": 1,
            "gate": "RED",
            "runId": "prebound-red",
            "status": "PASSED",
            "sourceCommit": base,
            "reportPath": red_report,
            "commands": ["fixture"],
            "requiredTestClasses": [],
        }
        added["control"]["evidence"]["red"] = red_sidecar
        added["artifacts"]["latestRun"] = red_report
        head = self.commit_manifest(
            added,
            changes={
                red_report: "# RED\n",
                red_sidecar: json.dumps(red_metadata) + "\n",
            },
            message="prebind red evidence to initial intent",
        )
        loaded = harness_control.load_evidence_metadata(
            Path(red_sidecar), self.repo.path, feature_id
        )
        self.assertEqual(base, loaded["sourceCommit"])
        self.assertEqual(red_report, loaded["reportPath"])

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "(?:new Feature|canonical).*(?:Evidence|evidence|artifact)",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_accepts_completed_strict_import_with_exact_bindings(self):
        base = self.repo.commit({"app/allowed.py": "OLD = True\n"}, "base")
        implementation = self.repo.commit(
            {"app/allowed.py": "NEW = True\n"}, "implementation"
        )
        imported, evidence = self.completed_owner(
            base=base,
            implementation=implementation,
            feature_id="completed-import-v1",
            write_scopes=["app/**"],
            revision=3,
        )
        head = self.commit_manifest(
            imported,
            changes=evidence,
            message="completed strict import",
        )

        result = harness_control.validate_ci_range(self.repo.path, base, head)

        self.assertEqual(
            [self.manifest_path("completed-import-v1")],
            result["changedManifests"],
        )
        self.assertEqual(3, imported["revision"])

    def test_ci_completed_strict_import_requires_done_state(self):
        base = self.repo.commit({"app/allowed.py": "OLD = True\n"}, "base")
        implementation = self.repo.commit(
            {"app/allowed.py": "NEW = True\n"}, "implementation"
        )
        imported, evidence = self.completed_owner(
            base=base,
            implementation=implementation,
            feature_id="incomplete-import-v1",
            write_scopes=["app/**"],
        )
        imported["status"] = "APPROVED"
        imported["previousStatus"] = "VERIFIED"
        head = self.commit_manifest(
            imported,
            changes=evidence,
            message="incomplete strict import",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "completed.*import.*DONE|new Feature.*INTENT"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_completed_strict_import_validates_diff_scope(self):
        base = self.repo.commit({"app/allowed.py": "OLD = True\n"}, "base")
        implementation = self.repo.commit(
            {"app/allowed.py": "NEW = True\n"}, "implementation"
        )
        imported, evidence = self.completed_owner(
            base=base,
            implementation=implementation,
            feature_id="bad-scope-import-v1",
            write_scopes=["app/other.py"],
        )
        head = self.commit_manifest(
            imported,
            changes=evidence,
            message="out-of-scope strict import",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "outside control.writeScopes"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_completed_strict_import_requires_feature_base_equal_ci_base(self):
        feature_base = self.repo.commit(
            {"app/base.py": "BASE = True\n"}, "feature base"
        )
        ci_base = self.repo.commit(
            {"app/ci-base.py": "CI_BASE = True\n"}, "CI base"
        )
        implementation = self.repo.commit(
            {"app/allowed.py": "NEW = True\n"}, "implementation"
        )
        imported, evidence = self.completed_owner(
            base=feature_base,
            implementation=implementation,
            feature_id="wrong-import-base-v1",
            write_scopes=["app/**"],
        )
        head = self.commit_manifest(
            imported,
            changes=evidence,
            message="strict import with earlier feature base",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "import.*base.*CI base|Feature base.*CI base",
        ):
            harness_control.validate_ci_range(self.repo.path, ci_base, head)

    def test_ci_completed_strict_import_requires_implementation_ancestor_of_head(self):
        base = self.repo.commit({"app/allowed.py": "OLD = True\n"}, "CI base")
        main_branch = self.repo.run("branch", "--show-current")
        self.repo.checkout(base, branch="detached-implementation")
        implementation = self.repo.commit(
            {"app/allowed.py": "NEW = True\n"}, "detached implementation"
        )
        self.repo.run("checkout", "-q", main_branch)
        imported, evidence = self.completed_owner(
            base=base,
            implementation=implementation,
            feature_id="detached-import-v1",
            write_scopes=["app/**"],
        )
        head = self.commit_manifest(
            imported,
            changes={**evidence, "app/allowed.py": "NEW = True\n"},
            message="detached strict import",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "implementationCommit.*ancestor.*CI head",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_plan_only_bundle_change(self):
        root = self.repo.commit({"README.md": "root\n"}, "root")
        manifest = self.manifest(feature_id="plan-bound-v1")
        manifest["status"] = "INTENT"
        manifest["previousStatus"] = None
        manifest["currentRole"] = "product-planner"
        manifest["provenance"]["baseCommit"] = root
        base = self.commit_manifest(manifest, message="initial plan")
        head = self.repo.commit(
            {manifest["artifacts"]["plan"]: "# Rewritten Plan\n"},
            "plan only rewrite",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "bundle artifact.*Manifest|plan.*Manifest|revision-bound",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_screenshot_plan_only_bundle_change(self):
        root = self.repo.commit({"README.md": "root\n"}, "root")
        manifest = self.manifest(feature_id="screenshot-plan-bound-v1")
        manifest["status"] = "INTENT"
        manifest["previousStatus"] = None
        manifest["currentRole"] = "product-planner"
        manifest["provenance"]["baseCommit"] = root
        screenshot_plan = (
            "docs/harness/features/screenshot-plan-bound-v1/"
            "screenshot-plan.json"
        )
        manifest["verification"].update(
            {
                "uiChange": True,
                "screenshotPlan": screenshot_plan,
                "screenshotRunId": None,
                "requiredHarnessTasks": ["screenshot-test"],
            }
        )
        initial_plan = minimal_screenshot_plan(manifest["featureId"])
        base = self.commit_manifest(
            manifest,
            changes={screenshot_plan: json.dumps(initial_plan) + "\n"},
            message="initial screenshot plan",
        )
        harness_control.validate_manifest_declaration(
            manifest,
            self.repo.path / self.manifest_path(manifest["featureId"]),
            self.repo.path,
            structure_only=True,
        )
        changed_plan = deepcopy(initial_plan)
        changed_plan["scenarios"][0]["description"] = "changed compact"
        head = self.repo.commit(
            {screenshot_plan: json.dumps(changed_plan) + "\n"},
            "screenshot plan only rewrite",
        )
        harness_control.validate_manifest_declaration(
            manifest,
            self.repo.path / self.manifest_path(manifest["featureId"]),
            self.repo.path,
            structure_only=True,
        )

        with self.assertRaisesRegex(
            harness_control.ControlError,
            "bundle artifact.*Manifest|screenshot-plan.*Manifest|revision-bound",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_accepts_revisioned_planning_transition_with_plan_change(self):
        root = self.repo.commit({"README.md": "root\n"}, "root")
        before = self.manifest(feature_id="revisioned-plan-v1")
        before["status"] = "INTENT"
        before["previousStatus"] = None
        before["currentRole"] = "product-planner"
        before["provenance"]["baseCommit"] = root
        base = self.commit_manifest(before, message="initial planning")
        after = deepcopy(before)
        after["revision"] = 2
        after["status"] = "REQUEST_READY"
        after["previousStatus"] = "INTENT"
        after["currentRole"] = "architecture"
        head = self.commit_manifest(
            after,
            changes={
                after["artifacts"]["plan"]: valid_plan_text("Revised Plan")
            },
            message="revisioned plan transition",
        )

        result = harness_control.validate_ci_range(self.repo.path, base, head)

        self.assertEqual(
            [self.manifest_path("revisioned-plan-v1")],
            result["changedManifests"],
        )

    def test_ci_rejects_structurally_invalid_revisioned_plan(self):
        root = self.repo.commit({"README.md": "root\n"}, "root")
        before = self.manifest(feature_id="invalid-revisioned-plan-v1")
        before["status"] = "INTENT"
        before["previousStatus"] = None
        before["currentRole"] = "product-planner"
        before["provenance"]["baseCommit"] = root
        base = self.commit_manifest(before, message="initial planning")
        after = deepcopy(before)
        after["revision"] = 2
        after["status"] = "REQUEST_READY"
        after["previousStatus"] = "INTENT"
        after["currentRole"] = "architecture"
        head = self.commit_manifest(
            after,
            changes={after["artifacts"]["plan"]: "# Missing sections\n"},
            message="invalid revisioned plan",
        )

        with self.assertRaisesRegex(
            (harness_control.ControlError, harness_scheduler.HarnessError),
            "Plan.*missing section|invalid.*plan",
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_evidence_only_addition_is_not_revision_bound_artifact(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        evidence = (
            "docs/harness/features/evidence-only-v1/evidence/runs/new-run.md"
        )
        head = self.repo.commit({evidence: "# Immutable Run\n"}, "add evidence")

        result = harness_control.validate_ci_range(self.repo.path, base, head)

        self.assertEqual([], result["changedManifests"])

    def test_ci_rejects_added_legacy_frozen_manifest(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        legacy = self.manifest()
        legacy["status"] = "DONE"
        legacy.pop("control")
        head = self.commit_manifest(legacy, message="forge legacy history")

        with self.assertRaisesRegex(harness_control.ControlError, "new Feature.*strict"):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_flat_manifest_add_modify_delete_and_rename(self):
        root = self.repo.commit({"README.md": "base\n"}, "base")
        legacy = self.legacy_flat_manifest()
        flat_path = "docs/harness/features/legacy-flat-v1.json"
        added = self.repo.commit(
            {flat_path: json.dumps(legacy) + "\n"}, "add flat legacy"
        )
        with self.assertRaisesRegex(harness_control.ControlError, "new flat"):
            harness_control.validate_ci_range(self.repo.path, root, added)

        changed = deepcopy(legacy)
        changed["displayName"] = "Rewritten Legacy"
        modified = self.repo.commit(
            {flat_path: json.dumps(changed) + "\n"}, "modify flat legacy"
        )
        with self.assertRaisesRegex(harness_control.ControlError, "legacy-frozen"):
            harness_control.validate_ci_range(self.repo.path, added, modified)

        self.repo.checkout(added, branch="delete-flat")
        deleted = self.repo.commit({flat_path: None}, "delete flat legacy")
        with self.assertRaisesRegex(harness_control.ControlError, "deleted"):
            harness_control.validate_ci_range(self.repo.path, added, deleted)

        self.repo.checkout(added, branch="rename-flat")
        renamed_path = "docs/harness/features/renamed-flat-v1.json"
        self.repo.run("mv", flat_path, renamed_path)
        self.repo.run("commit", "-qm", "rename flat legacy")
        renamed = self.repo.run("rev-parse", "HEAD")
        with self.assertRaisesRegex(harness_control.ControlError, "renamed"):
            harness_control.validate_ci_range(self.repo.path, added, renamed)

    def test_ci_rejects_governance_change_without_completed_full_owner(self):
        base = self.repo.commit({"HARNESS.md": "base\n"}, "base")
        unowned = self.repo.commit({"HARNESS.md": "unowned\n"}, "unowned")
        with self.assertRaisesRegex(
            harness_control.ControlError, "governance.*FULL Feature"
        ):
            harness_control.validate_ci_range(self.repo.path, base, unowned)

        before = self.manifest()
        before["status"] = "INTENT"
        before["previousStatus"] = None
        before["currentRole"] = "product-planner"
        before["control"]["writeScopes"] = ["HARNESS.md"]
        manifest_base = self.commit_manifest(before, message="owner intent")
        after = deepcopy(before)
        after["status"] = "REQUEST_READY"
        after["previousStatus"] = "INTENT"
        after["currentRole"] = "architecture"
        incomplete = self.commit_manifest(
            after,
            changes={"HARNESS.md": "still incomplete\n"},
            message="incomplete owner",
        )
        with self.assertRaisesRegex(
            harness_control.ControlError, "RED, Verify and Review"
        ):
            harness_control.validate_ci_range(
                self.repo.path, manifest_base, incomplete
            )

    def test_ci_accepts_governance_change_owned_by_completed_new_full_feature(self):
        base = self.repo.commit({"HARNESS.md": "base\n"}, "base")
        implementation = self.repo.commit(
            {"HARNESS.md": "governance implementation\n"}, "implementation"
        )
        owner, evidence = self.completed_owner(
            base=base, implementation=implementation
        )
        head = self.commit_manifest(
            owner,
            changes=evidence,
            message="complete owner",
        )

        result = harness_control.validate_ci_range(self.repo.path, base, head)

        self.assertEqual(["HARNESS.md"], result["governancePaths"])
        self.assertEqual(["governance-owner-v1"], result["governanceOwners"])

    def test_ci_rejects_governance_owner_with_missing_implementation_commit(self):
        base = self.repo.commit({"HARNESS.md": "base\n"}, "base")
        missing = "f" * 40
        owner, evidence = self.completed_owner(
            base=base, implementation=missing
        )
        head = self.commit_manifest(
            owner,
            changes={**evidence, "HARNESS.md": "unverified governance\n"},
            message="missing implementation",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "implementationCommit.*does not exist"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_governance_owner_bound_before_governance_diff(self):
        base = self.repo.commit({"HARNESS.md": "base\n"}, "base")
        owner, evidence = self.completed_owner(
            base=base, implementation=base
        )
        head = self.commit_manifest(
            owner,
            changes={**evidence, "HARNESS.md": "changed only at head\n"},
            message="borrow base evidence",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "not present in Feature implementation diff"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_governance_path_changed_after_implementation_commit(self):
        base = self.repo.commit({"HARNESS.md": "base\n"}, "base")
        implementation = self.repo.commit(
            {"HARNESS.md": "reviewed governance\n"}, "implementation"
        )
        owner, evidence = self.completed_owner(
            base=base, implementation=implementation
        )
        head = self.commit_manifest(
            owner,
            changes={**evidence, "HARNESS.md": "detached later change\n"},
            message="change after review",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "differs from implementationCommit"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_governance_mode_changed_after_implementation_commit(self):
        base = self.repo.commit({"HARNESS.md": "base\n"}, "base")
        implementation = self.repo.commit(
            {"HARNESS.md": "reviewed governance\n"}, "implementation"
        )
        owner, evidence = self.completed_owner(
            base=base, implementation=implementation
        )
        (self.repo.path / "HARNESS.md").chmod(0o755)
        head = self.commit_manifest(owner, changes=evidence, message="change mode")

        with self.assertRaisesRegex(
            harness_control.ControlError, "differs from implementationCommit"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_governance_implementation_outside_feature_scope(self):
        base = self.repo.commit({"HARNESS.md": "base\n"}, "base")
        implementation = self.repo.commit(
            {
                "HARNESS.md": "reviewed governance\n",
                "outside.txt": "not in Feature scope\n",
            },
            "implementation outside scope",
        )
        owner, evidence = self.completed_owner(
            base=base, implementation=implementation
        )
        head = self.commit_manifest(owner, changes=evidence, message="owner")

        with self.assertRaisesRegex(
            harness_control.ControlError, "outside control.writeScopes"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_governance_implementation_not_reachable_from_head(self):
        base = self.repo.commit({"HARNESS.md": "base\n"}, "base")
        self.repo.checkout(base, branch="reviewed-implementation")
        implementation = self.repo.commit(
            {"HARNESS.md": "same governance\n"}, "implementation"
        )
        owner, evidence = self.completed_owner(
            base=base, implementation=implementation
        )
        self.repo.checkout(base, branch="detached-head")
        head = self.commit_manifest(
            owner,
            changes={**evidence, "HARNESS.md": "same governance\n"},
            message="detached owner",
        )

        with self.assertRaisesRegex(
            harness_control.ControlError, "implementationCommit.*ancestor.*CI head"
        ):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_symlink_manifest_snapshot(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        manifest = self.manifest()
        manifest["status"] = "INTENT"
        manifest["previousStatus"] = None
        manifest["currentRole"] = "product-planner"
        manifest_path = self.repo.path / self.manifest_path()
        manifest_path.parent.mkdir(parents=True)
        (manifest_path.parent / "{}").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        manifest_path.symlink_to("{}")
        self.repo.run("add", "-A")
        self.repo.run("commit", "-qm", "symlink manifest")
        head = self.repo.run("rev-parse", "HEAD")

        with self.assertRaisesRegex(ValueError, "symbolic link"):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_symlink_plan_snapshot(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        manifest = self.manifest()
        manifest["status"] = "INTENT"
        manifest["previousStatus"] = None
        manifest["currentRole"] = "product-planner"
        plan_path = self.repo.path / manifest["artifacts"]["plan"]
        plan_path.parent.mkdir(parents=True)
        (plan_path.parent / "real-plan.md").write_text(
            "# Real Plan\n", encoding="utf-8"
        )
        plan_path.symlink_to("real-plan.md")
        head = self.commit_manifest(manifest, message="symlink plan")

        with self.assertRaisesRegex(harness_control.ControlError, "symbolic link"):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_symlink_evidence_report_snapshot(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        owner, evidence = self.completed_owner(
            base=base,
            implementation=base,
            write_scopes=["README.md"],
        )
        red_report = owner["artifacts"]["latestRun"].replace(
            "verify-1.md", "red-1.md"
        )
        evidence.pop(red_report)
        report_path = self.repo.path / red_report
        report_path.parent.mkdir(parents=True)
        (report_path.parent / "red-target.md").write_text(
            "# RED target\n", encoding="utf-8"
        )
        report_path.symlink_to("red-target.md")
        head = self.commit_manifest(owner, changes=evidence, message="symlink report")

        with self.assertRaisesRegex(harness_control.ControlError, "symbolic link"):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_rejects_symlink_evidence_sidecar_snapshot(self):
        base = self.repo.commit({"README.md": "base\n"}, "base")
        owner, evidence = self.completed_owner(
            base=base,
            implementation=base,
            write_scopes=["README.md"],
        )
        red_sidecar = owner["control"]["evidence"]["red"]
        sidecar_content = evidence.pop(red_sidecar)
        sidecar_path = self.repo.path / red_sidecar
        sidecar_path.parent.mkdir(parents=True)
        (sidecar_path.parent / "null").write_text(
            sidecar_content, encoding="utf-8"
        )
        sidecar_path.symlink_to("null")
        head = self.commit_manifest(owner, changes=evidence, message="symlink sidecar")

        with self.assertRaisesRegex(harness_control.ControlError, "symbolic link"):
            harness_control.validate_ci_range(self.repo.path, base, head)

    def test_ci_workflow_runs_repository_checks_before_range_validation(self):
        repository_root = Path(__file__).resolve().parents[2]
        workflow = repository_root / ".github" / "workflows" / "harness.yml"

        content = workflow.read_text(encoding="utf-8")

        self.assertIn("pull_request:", content)
        self.assertIn("push:", content)
        self.assertIn("fetch-depth: 0", content)
        self.assertIn("permissions:\n  contents: read", content)
        expected_commands = (
            "scripts/harness.sh protocol",
            "scripts/harness.sh control-test",
            "scripts/harness.sh scheduler-test",
            "scripts/harness.sh screenshot-validator-test",
            'scripts/harness.sh ci-validate "$BASE_SHA" "$GITHUB_SHA"',
        )
        positions = [content.index(command) for command in expected_commands]
        self.assertEqual(sorted(positions), positions)
        self.assertIn('[[ "$BASE_SHA" == "0000000000000000000000000000000000000000" ]]', content)


class ControlPlaneHardeningTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        self.repo = TemporaryGitRepository(self.root)
        policy = self.root / "docs" / "harness" / "policy.json"
        policy.parent.mkdir(parents=True, exist_ok=True)
        policy.write_text(
            json.dumps({"schemaVersion": 1, "collaborationMode": "SOLO"}) + "\n",
            encoding="utf-8",
        )

    # --- helpers -------------------------------------------------------
    def _bundle_manifest(
        self,
        *,
        feature_id: str = "harden-v1",
        status: str = "INTENT",
        previous_status=None,
        role: str = "plan-integrator",
        revision: int = 1,
        contract_version: int = 1,
        implementers=None,
        implementation_commit=None,
        base_commit: str = "1" * 40,
    ) -> dict:
        value = strict_manifest()
        value["featureId"] = feature_id
        value["displayName"] = feature_id
        value["revision"] = revision
        value["status"] = status
        value["previousStatus"] = previous_status
        value["currentRole"] = role
        value.pop("currentRoleDisplayName", None)
        value["artifacts"]["plan"] = f"docs/harness/features/{feature_id}/plan.md"
        value["provenance"] = {
            "baseCommit": base_commit,
            "implementationCommit": implementation_commit,
        }
        value["control"]["contractVersion"] = contract_version
        value["control"]["implementers"] = implementers or ["implementer-a"]
        if contract_version == 2:
            value["control"]["collaborationMode"] = "TEAM"
            value["control"]["implementationContexts"] = [
                "implementation-context"
            ]
        return value

    def _write_manifest(self, manifest: dict) -> None:
        feature_id = manifest["featureId"]
        bundle = self.root / "docs" / "harness" / "features" / feature_id
        (bundle / "evidence").mkdir(parents=True, exist_ok=True)
        (bundle / "plan.md").write_text(valid_plan_text(), encoding="utf-8")
        (bundle / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )

    def _commit_manifest(self, manifest: dict, message: str = "manifest") -> str:
        feature_id = manifest["featureId"]
        prefix = f"docs/harness/features/{feature_id}"
        return self.repo.commit(
            {
                f"{prefix}/plan.md": valid_plan_text(),
                f"{prefix}/manifest.json": json.dumps(manifest, indent=2) + "\n",
            },
            message,
        )

    def _commit_as(
        self, changes: dict[str, str | None], author_email: str, message: str
    ) -> str:
        for relative, content in changes.items():
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        self.repo.run("add", "-A")
        self.repo.run(
            "-c",
            f"user.email={author_email}",
            "-c",
            "user.name=Author",
            "commit",
            "-qm",
            message,
        )
        return self.repo.run("rev-parse", "HEAD")

    # --- Fix 2: contractVersion 2 shape --------------------------------
    def test_contract_version_two_is_strict(self):
        manifest = self._bundle_manifest(contract_version=2)
        self.assertEqual(
            harness_control.EnforcementMode.STRICT,
            harness_control.enforcement_mode(manifest),
        )

    def test_unknown_contract_version_is_rejected(self):
        manifest = self._bundle_manifest(contract_version=3)
        with self.assertRaises(harness_control.ControlError):
            harness_control.enforcement_mode(manifest)

    def test_allow_self_review_valid_on_v2(self):
        manifest = self._bundle_manifest(contract_version=2)
        manifest["control"]["allowSelfReview"] = {"reason": "single git identity"}
        harness_control.validate_manifest_shape(manifest)

    def test_allow_self_review_reason_must_be_non_empty(self):
        manifest = self._bundle_manifest(contract_version=2)
        manifest["control"]["allowSelfReview"] = {"reason": ""}
        with self.assertRaises(harness_control.ControlError):
            harness_control.validate_manifest_shape(manifest)

    def test_allow_self_review_forbidden_on_v1(self):
        manifest = self._bundle_manifest(contract_version=1)
        manifest["control"]["allowSelfReview"] = {"reason": "x"}
        with self.assertRaises(harness_control.ControlError):
            harness_control.validate_manifest_shape(manifest)

    # --- Fix 1: changed_strict_features & verify-changed ---------------
    def test_changed_strict_features_returns_touched_implemented_feature(self):
        base = self.repo.commit({"seed.txt": "seed"}, "seed")
        manifest = self._bundle_manifest(
            feature_id="impl-v1",
            status="VERIFIED",
            previous_status="IMPLEMENTED",
            role="review",
            implementation_commit="2" * 40,
        )
        head = self._commit_manifest(manifest, "add implemented feature")
        self.assertEqual(
            ["impl-v1"],
            harness_control.changed_strict_features(self.root, base, head),
        )

    def test_changed_strict_features_skips_planning_state(self):
        base = self.repo.commit({"seed.txt": "seed"}, "seed")
        manifest = self._bundle_manifest(
            feature_id="plan-v1", status="TEST_READY", previous_status="SPEC_READY",
            role="harness-maintainer",
        )
        head = self._commit_manifest(manifest, "add planning feature")
        self.assertEqual(
            [], harness_control.changed_strict_features(self.root, base, head)
        )

    def test_verify_changed_nonzero_when_a_feature_fails(self):
        with mock.patch.object(
            harness_control, "changed_strict_features", return_value=["impl-v1"]
        ), mock.patch.object(
            harness_control, "reverify_feature", return_value="FAILED"
        ):
            exit_code = harness_control.verify_changed(
                self.root, "1" * 40, "2" * 40
            )
        self.assertNotEqual(0, exit_code)

    def test_verify_changed_zero_when_all_pass(self):
        with mock.patch.object(
            harness_control, "changed_strict_features", return_value=["impl-v1"]
        ), mock.patch.object(
            harness_control, "reverify_feature", return_value="PASSED"
        ):
            exit_code = harness_control.verify_changed(
                self.root, "1" * 40, "2" * 40
            )
        self.assertEqual(0, exit_code)

    # --- Fix 2: git identity binding -----------------------------------
    def test_git_commit_authors_collects_range_authors(self):
        base = self.repo.commit({"seed.txt": "seed"}, "seed")
        self._commit_as({"a.txt": "a"}, "alice@example.com", "a")
        head = self._commit_as({"b.txt": "b"}, "bob@example.com", "b")
        self.assertEqual(
            {"alice@example.com", "bob@example.com"},
            harness_control._git_commit_authors(self.root, base, head),
        )

    def _review_metadata(self, *, reviewer_id: str, report_path: str, implementers):
        return {
            "schemaVersion": 2,
            "kind": "review",
            "reviewId": "review-1",
            "verdict": "APPROVED",
            "reviewerId": reviewer_id,
            "reportPath": report_path,
            "implementationParticipants": implementers,
            "collaborationMode": "TEAM",
            "reviewContextId": "review-context",
            "implementationContexts": ["implementation-context"],
        }

    def _v2_repo_with_review(self, *, reviewer_email: str, implementers):
        base = self.repo.commit({"seed.txt": "seed"}, "seed")
        implementation = self._commit_as(
            {"app/src/main/Feature.kt": "impl"}, "alice@example.com", "impl"
        )
        report = "docs/harness/features/harden-v1/evidence/reviews/review-1.md"
        self._commit_as({report: "# Review\n"}, reviewer_email, "review")
        manifest = self._bundle_manifest(
            feature_id="harden-v1",
            status="APPROVED",
            previous_status="VERIFIED",
            role="workflow-coordinator",
            contract_version=2,
            implementers=implementers,
            implementation_commit=implementation,
            base_commit=base,
        )
        review = self._review_metadata(
            reviewer_id=reviewer_email, report_path=report, implementers=implementers
        )
        return manifest, review

    def test_review_identity_rejects_underreported_implementers(self):
        manifest, review = self._v2_repo_with_review(
            reviewer_email="carol@example.com", implementers=["carol@example.com"]
        )
        with self.assertRaises(harness_control.ControlError):
            harness_control._validate_review_git_identity(self.root, manifest, review)

    def test_review_identity_rejects_wrong_review_author(self):
        manifest, review = self._v2_repo_with_review(
            reviewer_email="carol@example.com",
            implementers=["alice@example.com", "carol@example.com"],
        )
        review["reviewerId"] = "mallory@example.com"
        review["implementationParticipants"] = manifest["control"]["implementers"]
        with self.assertRaises(harness_control.ControlError):
            harness_control._validate_review_git_identity(self.root, manifest, review)

    def test_review_identity_blocks_self_review_without_exception(self):
        # reviewer authored implementation and review
        base = self.repo.commit({"seed.txt": "seed"}, "seed")
        implementation = self._commit_as(
            {"app/src/main/Feature.kt": "impl"}, "alice@example.com", "impl"
        )
        report = "docs/harness/features/harden-v1/evidence/reviews/review-1.md"
        self._commit_as({report: "# Review\n"}, "alice@example.com", "review")
        manifest = self._bundle_manifest(
            feature_id="harden-v1", status="APPROVED", previous_status="VERIFIED",
            role="workflow-coordinator", contract_version=2,
            implementers=["alice@example.com"], implementation_commit=implementation,
            base_commit=base,
        )
        review = self._review_metadata(
            reviewer_id="alice@example.com", report_path=report,
            implementers=["alice@example.com"],
        )
        with self.assertRaises(harness_control.ControlError):
            harness_control._validate_review_git_identity(self.root, manifest, review)
        manifest["control"]["allowSelfReview"] = {"reason": "solo maintainer"}
        with self.assertRaises(harness_control.ControlError):
            harness_control._validate_review_git_identity(self.root, manifest, review)

    # --- Fix 3: chained transitions in ci-validate ---------------------
    def test_ci_range_allows_multi_edge_transition_chain(self):
        intent = self._bundle_manifest(
            feature_id="chain-v1", status="INTENT", previous_status=None,
            role="plan-integrator",
        )
        base = self._commit_manifest(intent, "intent")
        request = self._bundle_manifest(
            feature_id="chain-v1", status="REQUEST_READY", previous_status="INTENT",
            role="plan-integrator",
        )
        self._commit_manifest(request, "request ready")
        spec = self._bundle_manifest(
            feature_id="chain-v1", status="SPEC_READY", previous_status="REQUEST_READY",
            role="test-designer",
        )
        head = self._commit_manifest(spec, "spec ready")
        harness_control.validate_ci_range(self.root, base, head)

    def test_ci_range_rejects_illegal_edge_in_chain(self):
        intent = self._bundle_manifest(
            feature_id="chain-v1", status="INTENT", previous_status=None,
            role="plan-integrator",
        )
        base = self._commit_manifest(intent, "intent")
        illegal = self._bundle_manifest(
            feature_id="chain-v1", status="DONE", previous_status="APPROVED",
            role="workflow-coordinator",
        )
        head = self._commit_manifest(illegal, "illegal jump")
        with self.assertRaises(harness_control.ControlError):
            harness_control.validate_ci_range(self.root, base, head)

    # --- Fix 1: CI workflow re-runs verify -----------------------------
    def test_ci_workflow_reruns_verify_with_android_after_range(self):
        repository_root = Path(__file__).resolve().parents[2]
        content = (
            repository_root / ".github" / "workflows" / "harness.yml"
        ).read_text(encoding="utf-8")
        self.assertIn("android-actions/setup-android", content)
        self.assertIn("actions/setup-java", content)
        ci_validate = content.index(
            'scripts/harness.sh ci-validate "$BASE_SHA" "$GITHUB_SHA"'
        )
        verify_changed = content.index(
            'scripts/harness.sh verify-changed "$BASE_SHA" "$GITHUB_SHA"'
        )
        self.assertLess(ci_validate, verify_changed)

    def test_ci_range_chain_when_head_commit_does_not_touch_manifest(self):
        intent = self._bundle_manifest(
            feature_id="chain-v1", status="INTENT", previous_status=None,
            role="plan-integrator",
        )
        base = self._commit_manifest(intent, "intent")
        request = self._bundle_manifest(
            feature_id="chain-v1", status="REQUEST_READY", previous_status="INTENT",
            role="plan-integrator",
        )
        self._commit_manifest(request, "request ready")
        spec = self._bundle_manifest(
            feature_id="chain-v1", status="SPEC_READY", previous_status="REQUEST_READY",
            role="test-designer",
        )
        self._commit_manifest(spec, "spec ready")
        head = self.repo.commit({"unrelated.txt": "later work"}, "unrelated head")
        harness_control.validate_ci_range(self.root, base, head)


class OverheadReductionTest(unittest.TestCase):
    def _fast_manifest(self, *, tasks=None, classes=None, ui=False):
        m = strict_manifest()
        m["workflowProfile"] = "FAST"
        m["verification"]["requiredHarnessTasks"] = tasks or []
        m["verification"]["requiredTestClasses"] = classes or []
        m["verification"]["uiChange"] = ui
        return m

    def test_no_runtime_verify_true_for_empty_fast(self):
        self.assertTrue(harness_control._is_no_runtime_verify(self._fast_manifest()))

    def test_no_runtime_verify_false_when_tasks_present(self):
        self.assertFalse(
            harness_control._is_no_runtime_verify(self._fast_manifest(tasks=["unit"]))
        )

    def test_no_runtime_verify_false_when_classes_present(self):
        self.assertFalse(
            harness_control._is_no_runtime_verify(
                self._fast_manifest(classes=["com.x.Test"])
            )
        )

    def test_no_runtime_verify_false_for_ui_change(self):
        self.assertFalse(
            harness_control._is_no_runtime_verify(self._fast_manifest(ui=True))
        )

    def test_no_runtime_verify_false_for_non_fast(self):
        m = strict_manifest()
        m["verification"]["requiredHarnessTasks"] = []
        m["verification"]["requiredTestClasses"] = []
        self.assertFalse(harness_control._is_no_runtime_verify(m))

    def test_run_verify_command_sets_test_filter_env(self):
        captured = {}

        def fake_run(argv, cwd, env, text, capture_output):
            captured["filter"] = env.get("HARNESS_TEST_FILTER")
            captured["fresh"] = env.get("HARNESS_FRESH_TESTS")

            class R:
                returncode = 0
                stdout = ""
                stderr = ""

            return R()

        with mock.patch("subprocess.run", side_effect=fake_run):
            harness_control._run_verify_command(
                ["scripts/harness.sh", "unit"],
                Path.cwd(),
                fresh_tests=True,
                test_filter=["com.x.ReducerTest", "com.x.RepoTest"],
            )
        self.assertEqual("com.x.ReducerTest com.x.RepoTest", captured["filter"])
        self.assertEqual("1", captured["fresh"])

    def test_harness_sh_incremental_and_quickfix_wiring(self):
        content = (
            Path(__file__).resolve().parents[1] / "harness.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("HARNESS_TEST_FILTER", content)
        self.assertIn("--tests", content)
        self.assertIn("quick-fix)", content)
        self.assertIn("quick-fix only supports FAST", content)
        self.assertIn("quick-fix requires status CHANGE_READY", content)

    def test_change_ready_to_implemented_is_binding_edge(self):
        # FAST/LIGHTWEIGHT reach IMPLEMENTED via CHANGE_READY; it must bind the
        # implementation commit just like RED_CONFIRMED does for FULL.
        self.assertTrue(
            harness_control._is_implementation_binding_edge(
                "CHANGE_READY", "IMPLEMENTED"
            )
        )

    def test_change_ready_implemented_binds_commit_from_null(self):
        before = strict_manifest()
        before["workflowProfile"] = "FAST"
        before["status"] = "CHANGE_READY"
        before["provenance"]["implementationCommit"] = None
        after = deepcopy(before)
        after["status"] = "IMPLEMENTED"
        after["provenance"]["implementationCommit"] = "a" * 40
        self.assertTrue(
            harness_control._validate_implementation_identity_transition(
                before, after, False
            )
        )


class CollaborationModeTest(unittest.TestCase):
    def _v2_manifest(self, mode="SOLO", contexts=None):
        manifest = strict_manifest()
        manifest["control"]["contractVersion"] = 2
        manifest["control"]["collaborationMode"] = mode
        manifest["control"]["implementationContexts"] = contexts or [
            "implementation-context"
        ]
        manifest["control"]["implementers"] = ["alice@example.com"]
        manifest["provenance"]["baseCommit"] = "a" * 40
        manifest["provenance"]["implementationCommit"] = "b" * 40
        return manifest

    def _review(self, mode="SOLO", review_context="review-context"):
        return {
            "schemaVersion": 2,
            "kind": "review",
            "featureId": "feature-v1",
            "revision": 1,
            "reviewId": "review-1",
            "verdict": "APPROVED",
            "reviewerId": "alice@example.com",
            "reviewedCommit": "b" * 40,
            "implementationParticipants": ["alice@example.com"],
            "collaborationMode": mode,
            "reviewContextId": review_context,
            "implementationContexts": ["implementation-context"],
            "reportPath": (
                "docs/harness/features/feature-v1/evidence/reviews/review-1.md"
            ),
        }

    def test_policy_accepts_solo_and_team_only(self):
        for mode in ("SOLO", "TEAM"):
            self.assertEqual(
                mode,
                harness_control.validate_collaboration_policy(
                    {"schemaVersion": 1, "collaborationMode": mode}
                ),
            )
        for policy in (
            {"schemaVersion": 1, "collaborationMode": "PAIR"},
            {"schemaVersion": 1, "collaborationMode": "SOLO", "extra": True},
            {"schemaVersion": 2, "collaborationMode": "SOLO"},
        ):
            with self.subTest(policy=policy):
                with self.assertRaises(harness_control.ControlError):
                    harness_control.validate_collaboration_policy(policy)

    def test_contract_v2_requires_mode_and_contexts(self):
        manifest = strict_manifest()
        manifest["control"]["contractVersion"] = 2
        with self.assertRaisesRegex(
            harness_control.ControlError, "collaborationMode"
        ):
            harness_control.validate_manifest_shape(manifest)

    def test_active_v2_revision_keeps_bound_mode_after_policy_switch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self._v2_manifest("SOLO")
            manifest["featureId"] = "feature-v1"
            manifest["artifacts"]["plan"] = (
                "docs/harness/features/feature-v1/plan.md"
            )
            manifest["status"] = "TEST_READY"
            manifest["previousStatus"] = "SPEC_READY"
            manifest["currentRole"] = "harness-maintainer"
            manifest["currentRoleDisplayName"] = "Harness Maintainer Agent"
            manifest["provenance"]["implementationCommit"] = None
            feature = root / "docs/harness/features/feature-v1"
            feature.mkdir(parents=True)
            manifest_path = feature / "manifest.json"
            manifest_path.write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            (feature / "plan.md").write_text(valid_plan_text(), encoding="utf-8")
            policy = root / "docs/harness/policy.json"
            policy.write_text(
                json.dumps({"schemaVersion": 1, "collaborationMode": "TEAM"}),
                encoding="utf-8",
            )
            harness_control.validate_feature(manifest_path, root, "protocol")

            policy.write_text(
                json.dumps({"schemaVersion": 1, "collaborationMode": "SOLO"}),
                encoding="utf-8",
            )
            harness_control.validate_feature(manifest_path, root, "protocol")

    def test_allow_self_review_never_bypasses_context_or_team_author(self):
        manifest = self._v2_manifest("TEAM")
        manifest["control"]["allowSelfReview"] = {"reason": "emergency"}
        review = self._review("TEAM", "implementation-context")
        with mock.patch.object(
            harness_control, "_git_commit_authors", return_value={"alice@example.com"}
        ), mock.patch.object(
            harness_control, "_require_git_commit"
        ), mock.patch.object(
            harness_control,
            "_review_evidence_author",
            return_value="alice@example.com",
        ), self.assertRaises(harness_control.ControlError):
            harness_control._validate_review_git_identity(Path.cwd(), manifest, review)

    def test_policy_downgrade_requires_team_bound_governance_owner(self):
        solo_owner = self._v2_manifest("SOLO")
        team_owner = self._v2_manifest("TEAM")
        with mock.patch.object(
            harness_control, "_has_completed_governance_bindings", return_value=True
        ), self.assertRaisesRegex(
            harness_control.ControlError, "TEAM.*governance owner"
        ):
            harness_control._validate_collaboration_policy_change(
                "TEAM", "SOLO", [solo_owner]
            )
        with mock.patch.object(
            harness_control, "_has_completed_governance_bindings", return_value=True
        ):
            harness_control._validate_collaboration_policy_change(
                "TEAM", "SOLO", [team_owner]
            )

    def test_implemented_retry_requires_a_new_implementation_commit(self):
        self.assertTrue(
            harness_control._is_implementation_binding_edge(
                "IMPLEMENTED", "IMPLEMENTED"
            )
        )
        before = strict_manifest()
        before["status"] = "IMPLEMENTED"
        before["previousStatus"] = "RED_CONFIRMED"
        before["provenance"]["implementationCommit"] = "a" * 40
        after = deepcopy(before)
        after["previousStatus"] = "IMPLEMENTED"

        with self.assertRaisesRegex(
            harness_control.ControlError, "new implementationCommit"
        ):
            harness_control._validate_implementation_identity_transition(
                before, after, False
            )

        after["provenance"]["implementationCommit"] = "b" * 40
        self.assertTrue(
            harness_control._validate_implementation_identity_transition(
                before, after, False
            )
        )

    def test_protocol_requires_policy_validation(self):
        content = (
            Path(__file__).resolve().parents[1] / "harness.sh"
        ).read_text(encoding="utf-8")
        self.assertIn('"docs/harness/policy.json"', content)
        self.assertIn("validate-policy", content)

        with tempfile.TemporaryDirectory() as directory:
            repo = TemporaryGitRepository(Path(directory))
            base = repo.commit({"README.md": "base\n"})
            head = repo.commit(
                {"docs/harness/policy.json": None}, "remove required policy"
            )
            with self.assertRaisesRegex(
                harness_control.ControlError, "policy.json"
            ):
                harness_control.validate_ci_range(repo.path, base, head)

        manifest = self._v2_manifest(contexts=["same", "same"])
        with self.assertRaisesRegex(
            harness_control.ControlError, "implementationContexts"
        ):
            harness_control.validate_manifest_shape(manifest)

    def test_review_schema_v2_requires_context_binding(self):
        review = self._review()
        harness_control._validate_review_metadata(review)
        del review["reviewContextId"]
        with self.assertRaises(harness_control.ControlError):
            harness_control._validate_review_metadata(review)

    def test_review_schema_v2_sidecar_loads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = Path(
                "docs/harness/features/feature-v1/evidence/reviews/review-1"
            )
            report = root / relative.with_suffix(".md")
            sidecar = root / Path(f"{relative}.meta.json")
            report.parent.mkdir(parents=True)
            report.write_text("# Review\n", encoding="utf-8")
            sidecar.write_text(
                json.dumps(self._review(), indent=2) + "\n", encoding="utf-8"
            )
            loaded = harness_control.load_evidence_metadata(
                Path(f"{relative}.meta.json"), root, "feature-v1"
            )
            self.assertEqual(2, loaded["schemaVersion"])

    def test_solo_allows_same_git_author_with_independent_context(self):
        manifest = self._v2_manifest("SOLO")
        review = self._review("SOLO")
        with mock.patch.object(
            harness_control, "_git_commit_authors", return_value={"alice@example.com"}
        ), mock.patch.object(
            harness_control, "_require_git_commit"
        ), mock.patch.object(
            harness_control,
            "_review_evidence_author",
            return_value="alice@example.com",
        ):
            harness_control._validate_review_git_identity(Path.cwd(), manifest, review)

    def test_solo_rejects_implementation_review_context(self):
        manifest = self._v2_manifest("SOLO")
        review = self._review("SOLO", "implementation-context")
        with mock.patch.object(
            harness_control, "_git_commit_authors", return_value={"alice@example.com"}
        ), mock.patch.object(
            harness_control, "_require_git_commit"
        ), mock.patch.object(
            harness_control,
            "_review_evidence_author",
            return_value="alice@example.com",
        ), self.assertRaisesRegex(
            harness_control.ControlError, "review context participated in implementation"
        ):
            harness_control._validate_review_git_identity(Path.cwd(), manifest, review)

    def test_team_requires_git_author_and_context_independence(self):
        manifest = self._v2_manifest("TEAM")
        review = self._review("TEAM")
        with mock.patch.object(
            harness_control, "_git_commit_authors", return_value={"alice@example.com"}
        ), mock.patch.object(
            harness_control, "_require_git_commit"
        ), mock.patch.object(
            harness_control,
            "_review_evidence_author",
            return_value="alice@example.com",
        ), self.assertRaisesRegex(
            harness_control.ControlError, "reviewer participated in implementation"
        ):
            harness_control._validate_review_git_identity(Path.cwd(), manifest, review)

        review["reviewerId"] = "bob@example.com"
        with mock.patch.object(
            harness_control, "_git_commit_authors", return_value={"alice@example.com"}
        ), mock.patch.object(
            harness_control, "_require_git_commit"
        ), mock.patch.object(
            harness_control,
            "_review_evidence_author",
            return_value="bob@example.com",
        ):
            harness_control._validate_review_git_identity(Path.cwd(), manifest, review)
