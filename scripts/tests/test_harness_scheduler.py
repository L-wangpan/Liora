import copy
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "scripts" / "harness_scheduler.py"
SPEC = importlib.util.spec_from_file_location("harness_scheduler", MODULE_PATH)
scheduler = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(scheduler)


def task(task_id, **overrides):
    value = {
        "id": task_id,
        "kind": "task",
        "role": "harness-maintainer",
        "parentTask": None,
        "dependsOn": [],
        "readScopes": [],
        "writeScopes": [],
        "status": "PENDING",
        "attempt": 0,
        "maxAttempts": 1,
        "required": True,
        "riskLevel": "LOW",
        "output": None,
    }
    value.update(overrides)
    return value


def output(summary="done", **overrides):
    value = {
        "summary": summary,
        "changedPaths": [],
        "evidence": [],
        "blockers": [],
    }
    value.update(overrides)
    return value


def manifest(tasks=None, **execution_overrides):
    execution = {
        "revision": 1,
        "strategy": "parallel",
        "maxWorkers": 3,
        "maxDepth": 2,
        "tasks": tasks or [],
    }
    execution.update(execution_overrides)
    return {
        "schemaVersion": 2,
        "featureId": "scheduler-test-v1",
        "revision": 1,
        "status": "SPEC_READY",
        "previousStatus": "REQUEST_READY",
        "currentRole": "workflow-coordinator",
        "artifacts": {},
        "provenance": {},
        "verification": {},
        "blockers": [],
        "workflowProfile": "FULL",
        "execution": execution,
    }


class ValidationTest(unittest.TestCase):
    def assert_invalid(self, value, fragment):
        with self.assertRaisesRegex(scheduler.HarnessError, fragment):
            scheduler.validate_manifest(value, Path("fixture.json"))

    def test_legacy_v1_is_accepted_without_migration(self):
        value = {
            "schemaVersion": 1,
            "featureId": "legacy-v1",
            "revision": 1,
            "status": "DONE",
            "previousStatus": "APPROVED",
            "currentRole": "workflow-coordinator",
            "artifacts": {},
            "provenance": {},
            "verification": {},
            "blockers": [],
        }
        normalized = scheduler.validate_manifest(value, Path("legacy.json"))
        self.assertEqual("FULL", normalized["workflowProfile"])
        self.assertIsNone(normalized["execution"])
        self.assertEqual("NO_EXECUTION_PLAN", scheduler.schedule_manifest(value)["outcome"])

    def test_v1_rejects_v2_fields_and_v2_defaults_full(self):
        value = manifest([])
        del value["workflowProfile"]
        self.assertEqual("FULL", scheduler.validate_manifest(value)["workflowProfile"])
        value["schemaVersion"] = 1
        self.assert_invalid(value, "schemaVersion 1 cannot declare")

    def test_rejects_invalid_enums_and_ranges(self):
        cases = [
            ({"workflowProfile": "TURBO"}, "workflowProfile"),
            ({"strategy": "random"}, "strategy"),
            ({"maxWorkers": 0}, "maxWorkers"),
            ({"maxDepth": 3}, "maxDepth"),
        ]
        for override, fragment in cases:
            with self.subTest(override=override):
                value = manifest([])
                if "workflowProfile" in override:
                    value.update(override)
                else:
                    value["execution"].update(override)
                self.assert_invalid(value, fragment)

        self.assert_invalid(manifest([task("x", status="READY")]), "invalid status")
        self.assert_invalid(manifest([task("x", attempt=2, maxAttempts=1)]), "attempt")

    def test_rejects_bad_references_and_duplicate_ids(self):
        self.assert_invalid(manifest([task("x"), task("x")]), "duplicate task id")
        self.assert_invalid(manifest([task("x", dependsOn=["x"])]), "cannot depend on itself")
        self.assert_invalid(manifest([task("x", dependsOn=["missing"])]), "unknown task")
        self.assert_invalid(manifest([task("x", parentTask="missing")]), "unknown parent")

    def test_rejects_dependency_and_parent_cycles(self):
        self.assert_invalid(
            manifest([task("a", dependsOn=["b"]), task("b", dependsOn=["a"])]),
            "dependency cycle",
        )
        self.assert_invalid(
            manifest([task("a", parentTask="b"), task("b", parentTask="a")]),
            "parent cycle",
        )

    def test_enforces_delegation_depth_and_parent_scope(self):
        valid = manifest(
            [
                task("root", readScopes=["docs/**"]),
                task("child", parentTask="root", readScopes=["docs/harness/**"]),
            ]
        )
        scheduler.validate_manifest(valid)
        invalid_depth = manifest(
            [
                task("a", readScopes=["docs/**"]),
                task("b", parentTask="a", readScopes=["docs/**"]),
                task("c", parentTask="b", readScopes=["docs/**"]),
            ]
        )
        self.assert_invalid(invalid_depth, "exceeds maxDepth")
        invalid_scope = manifest(
            [
                task("a", readScopes=["docs/harness/**"]),
                task("b", parentTask="a", readScopes=["app/**"]),
            ]
        )
        self.assert_invalid(invalid_scope, "outside parent")

    def test_rejects_unsafe_and_unordered_conflicting_scopes(self):
        self.assert_invalid(manifest([task("x", readScopes=["../app"])]), "unsafe scope")
        for scope in (
            "scripts//harness_control.py",
            "scripts/./harness_control.py",
            "scripts/harness_control.py/",
        ):
            with self.subTest(scope=scope):
                self.assert_invalid(
                    manifest([task("x", readScopes=[scope])]),
                    "unsafe scope",
                )
        self.assert_invalid(
            manifest(
                [
                    task("a", writeScopes=["docs/harness/**"]),
                    task("b", writeScopes=["docs/harness/specs/a.md"]),
                ]
            ),
            "conflicting scopes",
        )
        self.assert_invalid(
            manifest(
                [
                    task("a", writeScopes=["scripts/harness_scheduler.py"]),
                    task("b", readScopes=["scripts/harness_scheduler.py"]),
                ]
            ),
            "conflicting scopes",
        )

    def test_allows_overlap_with_transitive_dependency(self):
        value = manifest(
            [
                task("a", writeScopes=["scripts/tests/**"]),
                task("b", dependsOn=["a"], readScopes=["scripts/tests/a.py"]),
                task("c", dependsOn=["b"], writeScopes=["scripts/tests/c.py"]),
            ]
        )
        scheduler.validate_manifest(value)

    def test_join_must_cover_direct_children(self):
        value = manifest(
            [
                task("join", kind="join"),
                task("child", parentTask="join"),
            ]
        )
        self.assert_invalid(value, "does not depend on child")

    def test_terminal_task_requires_output_and_skip_reason(self):
        self.assert_invalid(manifest([task("x", status="SUCCEEDED")]), "has no output")
        self.assert_invalid(
            manifest([task("x", status="SKIPPED", output=output("n/a"))]),
            "skip reason",
        )
        self.assert_invalid(
            manifest([task("x", status="SUCCEEDED", output={"summary": "done"})]),
            "output.changedPaths",
        )

    def test_changed_terminal_task_requires_full_commit_pair(self):
        changed = output("changed", changedPaths=["scripts/tests/example.py"])
        self.assert_invalid(
            manifest([task("x", status="SUCCEEDED", output=changed)]),
            "output.baseCommit",
        )
        for field, value in (("baseCommit", "abc123"), ("commit", None)):
            with self.subTest(field=field, value=value):
                invalid = output(
                    "changed",
                    changedPaths=["scripts/tests/example.py"],
                    baseCommit="1" * 40,
                    commit="2" * 40,
                )
                invalid[field] = value
                self.assert_invalid(
                    manifest([task("x", status="SUCCEEDED", output=invalid)]),
                    f"output.{field}",
                )

        self.assert_invalid(
            manifest(
                [
                    task(
                        "x",
                        status="SUCCEEDED",
                        output=output(baseCommit=None),
                    )
                ]
            ),
            "output.baseCommit",
        )

    def test_read_only_terminal_task_cannot_claim_changed_paths(self):
        changed = output(
            "changed",
            changedPaths=["scripts/tests/example.py"],
            baseCommit="1" * 40,
            commit="2" * 40,
        )
        self.assert_invalid(
            manifest([task("x", status="SUCCEEDED", output=changed)]),
            "read-only task.*changedPaths must be empty",
        )

    def test_legacy_approval_fields_are_ignored(self):
        value = manifest([task("x", approvalMode="EXPLICIT_REQUIRED")])
        value["execution"]["approval"] = {
            "mode": "INHERIT_FEATURE_PLAN",
            "scopeRevision": 999,
            "inheritToDescendants": False,
        }
        result = scheduler.schedule_manifest(value)
        self.assertEqual("READY", result["outcome"])
        self.assertEqual(["x"], [item["taskId"] for item in result["wave"]])

    def test_role_scope_and_metadata_are_enforced(self):
        outside_role = manifest(
            [task("x", role="review", writeScopes=["scripts/a.py"])]
        )
        self.assert_invalid(outside_role, "outside role permission")
        scheduler.validate_manifest(
            manifest(
                [
                    task(
                        "x",
                        riskLevel="HIGH",
                        externalActions=["github:push"],
                        destructive=True,
                    )
                ]
            )
        )
        feature_bound = manifest(
            [
                task(
                    "x",
                    role="review",
                    writeScopes=["docs/harness/reviews/other-feature-v1.review.md"],
                )
            ]
        )
        self.assert_invalid(feature_bound, "outside role permission")
        for role, scope in (
            ("workflow-coordinator", "docs/harness/features/other-feature-v1.json"),
            ("architecture", "docs/harness/architecture/android-architecture.md"),
            ("harness-runner", "docs/harness/runs/other-feature-v1.run.md"),
        ):
            with self.subTest(role=role):
                self.assert_invalid(
                    manifest([task("x", role=role, writeScopes=[scope])]),
                    "outside role permission",
                )
        unknown = manifest([task("x", securityRisk="HIGH")])
        self.assert_invalid(unknown, "unknown field 'securityRisk'")

    def test_screenshot_artifact_scopes_follow_feature_roles(self):
        scheduler.validate_manifest(
            manifest(
                [
                    task(
                        "plan",
                        role="test-designer",
                        writeScopes=[
                            "docs/harness/screenshot-plans/scheduler-test-v1.json"
                        ],
                    )
                ]
            )
        )
        scheduler.validate_manifest(
            manifest(
                [
                    task(
                        "evidence",
                        role="harness-runner",
                        writeScopes=[
                            "docs/harness/screenshots/scheduler-test-v1/run-1/**"
                        ],
                    )
                ]
            )
        )
        self.assert_invalid(
            manifest(
                [
                    task(
                        "evidence",
                        role="harness-runner",
                        writeScopes=["docs/harness/screenshots/other-v1/run-1/**"],
                    )
                ]
            ),
            "outside role permission",
        )

    def test_integration_write_scope_is_dependency_union(self):
        valid = manifest(
            [
                task("worker", writeScopes=["scripts/tests/**"]),
                task(
                    "merge",
                    role="integration",
                    dependsOn=["worker"],
                    writeScopes=["scripts/tests/merged.py"],
                ),
            ]
        )
        scheduler.validate_manifest(valid)
        invalid = copy.deepcopy(valid)
        invalid["execution"]["tasks"][1]["writeScopes"] = ["docs/merged.md"]
        self.assert_invalid(invalid, "outside integration dependency scopes")

    def test_control_plane_is_single_writer_and_fast_uses_exact_safe_scope(self):
        manifest_path = "docs/harness/features/scheduler-test-v1.json"
        self.assert_invalid(
            manifest(
                [
                    task(
                        "maintainer",
                        role="harness-maintainer",
                        writeScopes=[manifest_path],
                    )
                ]
            ),
            "outside role permission",
        )
        for protected_harness_path in (
            "AGENTS.md",
            "HARNESS.md",
            "scripts/harness.sh",
            "scripts/harness_scheduler.py",
            "scripts/screenshot_validator.py",
            "scripts/tests/test_harness_scheduler.py",
        ):
            with self.subTest(protected_harness_path=protected_harness_path):
                self.assert_invalid(
                    manifest(
                        [
                            task(
                                "fast",
                                role="change-executor",
                                writeScopes=[protected_harness_path],
                            )
                        ]
                    ),
                    "outside role permission",
                )

        for maintainer_path in (
            ".github/workflows/harness.yml",
            "scripts/harness_control.py",
        ):
            with self.subTest(maintainer_path=maintainer_path):
                scheduler.validate_manifest(
                    manifest(
                        [
                            task(
                                "maintainer",
                                role="harness-maintainer",
                                writeScopes=[maintainer_path],
                            )
                        ]
                    )
                )
        for evidence_path in (
            "docs/harness/runs/scheduler-test-v1.run.md",
            "docs/harness/reviews/scheduler-test-v1.review.md",
            "docs/harness/screenshots/scheduler-test-v1/run-1/**",
        ):
            with self.subTest(evidence_path=evidence_path):
                self.assert_invalid(
                    manifest(
                        [
                            task(
                                "maintainer",
                                role="harness-maintainer",
                                writeScopes=[evidence_path],
                            )
                        ]
                    ),
                    "outside role permission",
                )
        fast = manifest(
            [
                task(
                    "fast",
                    role="change-executor",
                    writeScopes=["docs/README.md"],
                )
            ]
        )
        scheduler.validate_manifest(fast)
        self.assert_invalid(
            manifest(
                [
                    task(
                        "fast",
                        role="change-executor",
                        writeScopes=["docs/harness/workflow.md"],
                    )
                ]
            ),
            "outside role permission",
        )
        self.assert_invalid(
            manifest(
                [
                    task(
                        "fast",
                        role="change-executor",
                        writeScopes=["app/build.gradle.kts"],
                    )
                ]
            ),
            "outside role permission",
        )

    def test_noncanonical_scope_aliases_fail_before_role_boundaries(self):
        schema2_cases = (
            ("change-executor", "scripts//harness_control.py"),
            ("change-executor", "scripts/./harness_control.py"),
            (
                "harness-maintainer",
                "docs/harness/./features/scheduler-test-v1.json",
            ),
            (
                "harness-maintainer",
                "docs/harness//runs/scheduler-test-v1.run.md",
            ),
            (
                "workflow-coordinator",
                "docs/harness/features/./scheduler-test-v1.json",
            ),
            (
                "harness-runner",
                "docs/harness/runs/./scheduler-test-v1.run.md",
            ),
            (
                "review",
                "docs/harness/reviews//scheduler-test-v1.review.md",
            ),
        )
        for role, scope in schema2_cases:
            with self.subTest(schema=2, role=role, scope=scope):
                self.assert_invalid(
                    manifest([task("alias", role=role, writeScopes=[scope])]),
                    "unsafe scope",
                )

        schema3_cases = (
            (
                "workflow-coordinator",
                "docs/harness/features/bundle-v1/./manifest.json",
            ),
            (
                "harness-maintainer",
                "docs/harness/./features/bundle-v1/manifest.json",
            ),
            (
                "harness-maintainer",
                "docs/harness/features/bundle-v1/evidence//runs/run-1.meta.json",
            ),
            (
                "harness-runner",
                "docs/harness/features/bundle-v1/evidence/runs/./run-1.meta.json",
            ),
            (
                "review",
                "docs/harness/features/bundle-v1/evidence/reviews//review-1.meta.json",
            ),
        )
        manifest_path = Path("docs/harness/features/bundle-v1/manifest.json")
        for role, scope in schema3_cases:
            value = manifest([task("alias", role=role, writeScopes=[scope])])
            value.update(
                schemaVersion=3,
                featureId="bundle-v1",
                artifacts={
                    "plan": "docs/harness/features/bundle-v1/plan.md",
                    "latestRun": None,
                    "latestReview": None,
                },
            )
            with self.subTest(schema=3, role=role, scope=scope), self.assertRaisesRegex(
                scheduler.HarnessError, "unsafe scope"
            ):
                scheduler.validate_manifest(value, manifest_path)

    def test_profile_artifact_requirements(self):
        self.assertEqual(
            ("request", "spec", "testPlan"),
            scheduler.required_artifacts_for_profile("FULL"),
        )
        self.assertEqual(("changeSpec",), scheduler.required_artifacts_for_profile("LIGHTWEIGHT"))
        self.assertEqual(("changeRecord",), scheduler.required_artifacts_for_profile("FAST"))

    def test_schema_v3_uses_single_plan_for_every_profile(self):
        for profile in ("FULL", "LIGHTWEIGHT", "FAST"):
            value = manifest([])
            value.update(
                schemaVersion=3,
                featureId="bundle-v1",
                workflowProfile=profile,
                artifacts={
                    "plan": "docs/harness/features/bundle-v1/plan.md",
                    "latestRun": None,
                    "latestReview": None,
                },
            )
            normalized = scheduler.validate_manifest(
                value,
                Path("docs/harness/features/bundle-v1/manifest.json"),
            )
            self.assertEqual(("plan",), scheduler.required_artifacts_for_manifest(normalized))

    def test_schema_v3_manifest_identity_and_plan_path_are_strict(self):
        value = manifest([])
        value.update(
            schemaVersion=3,
            featureId="bundle-v1",
            artifacts={
                "plan": "docs/harness/features/bundle-v1/plan.md",
                "latestRun": None,
                "latestReview": None,
            },
        )
        scheduler.validate_manifest(
            value,
            Path("docs/harness/features/bundle-v1/manifest.json"),
        )
        value["artifacts"]["plan"] = "docs/harness/features/other/plan.md"
        with self.assertRaisesRegex(scheduler.HarnessError, "artifacts.plan must be"):
            scheduler.validate_manifest(
                value,
                Path("docs/harness/features/bundle-v1/manifest.json"),
            )

    def test_schema_v3_plan_requires_all_sections(self):
        with tempfile.TemporaryDirectory() as temporary:
            plan = Path(temporary) / "plan.md"
            plan.write_text("# Plan\n\n## Intent\n\nOnly intent.\n", encoding="utf-8")
            with self.assertRaisesRegex(scheduler.HarnessError, "missing section"):
                scheduler.validate_plan_document(plan)

    def test_bundle_manifest_discovery_and_duplicate_rejection(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "features"
            bundle = directory / "bundle-v1"
            bundle.mkdir(parents=True)
            value = manifest([])
            value.update(
                schemaVersion=3,
                featureId="bundle-v1",
                artifacts={
                    "plan": "docs/harness/features/bundle-v1/plan.md",
                    "latestRun": None,
                    "latestReview": None,
                },
            )
            (bundle / "manifest.json").write_text(json.dumps(value), encoding="utf-8")
            self.assertEqual(
                bundle / "manifest.json",
                scheduler.find_manifest_path(directory, "bundle-v1"),
            )
            (directory / "bundle-v1.json").write_text(json.dumps(manifest([])), encoding="utf-8")
            with self.assertRaisesRegex(scheduler.HarnessError, "Duplicate Feature Manifest"):
                scheduler.find_manifest_path(directory, "bundle-v1")

    def test_bundle_manifest_and_plan_reject_symlinks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = root / "features"
            outside = root / "outside"
            outside.mkdir()
            (outside / "manifest.json").write_text("{}", encoding="utf-8")
            directory.mkdir()
            (directory / "bundle-v1").symlink_to(outside, target_is_directory=True)
            with self.assertRaisesRegex(scheduler.HarnessError, "must not use symlinks"):
                scheduler.find_manifest_path(directory, "bundle-v1")

            (directory / "bundle-v1").unlink()
            bundle = directory / "bundle-v1"
            bundle.mkdir()
            external_plan = outside / "plan.md"
            external_plan.write_text("# external", encoding="utf-8")
            plan = bundle / "plan.md"
            plan.symlink_to(external_plan)
            with self.assertRaisesRegex(scheduler.HarnessError, "must not use symlinks"):
                scheduler.validate_plan_document(plan, directory)

    def test_plan_integrator_can_only_write_bundle_plan(self):
        value = manifest(
            [
                task(
                    "plan",
                    role="plan-integrator",
                    writeScopes=["docs/harness/features/bundle-v1/plan.md"],
                )
            ]
        )
        value.update(
            schemaVersion=3,
            featureId="bundle-v1",
            artifacts={
                "plan": "docs/harness/features/bundle-v1/plan.md",
                "latestRun": None,
                "latestReview": None,
            },
        )
        scheduler.validate_manifest(
            value,
            Path("docs/harness/features/bundle-v1/manifest.json"),
        )
        value["execution"]["tasks"][0]["writeScopes"] = ["docs/harness/features/other/plan.md"]
        with self.assertRaisesRegex(scheduler.HarnessError, "outside role permission"):
            scheduler.validate_manifest(
                value,
                Path("docs/harness/features/bundle-v1/manifest.json"),
            )

    def test_schema_v3_evidence_roles_reject_wide_directories(self):
        def schema3_value(role, scope):
            value = manifest([task("evidence", role=role, writeScopes=[scope])])
            value.update(
                schemaVersion=3,
                featureId="bundle-v1",
                artifacts={
                    "plan": "docs/harness/features/bundle-v1/plan.md",
                    "latestRun": None,
                    "latestReview": None,
                },
            )
            return value

        manifest_path = Path("docs/harness/features/bundle-v1/manifest.json")
        for role, scope in (
            ("harness-runner", "docs/harness/features/bundle-v1/evidence/runs/**"),
            ("review", "docs/harness/features/bundle-v1/evidence/reviews/**"),
            ("harness-runner", "docs/harness/features/bundle-v1/evidence/screenshots/**"),
        ):
            with self.subTest(scope=scope), self.assertRaisesRegex(
                scheduler.HarnessError, "outside role permission"
            ):
                scheduler.validate_manifest(schema3_value(role, scope), manifest_path)

        for role, scope in (
            ("harness-runner", "docs/harness/features/bundle-v1/evidence/runs/run-1.md"),
            (
                "harness-runner",
                "docs/harness/features/bundle-v1/evidence/runs/run-1.meta.json",
            ),
            ("review", "docs/harness/features/bundle-v1/evidence/reviews/review-1.md"),
            (
                "review",
                "docs/harness/features/bundle-v1/evidence/reviews/review-1.meta.json",
            ),
            (
                "harness-runner",
                "docs/harness/features/bundle-v1/evidence/screenshots/run-1/**",
            ),
        ):
            with self.subTest(scope=scope):
                scheduler.validate_manifest(schema3_value(role, scope), manifest_path)

    def test_role_catalog_matches_validator(self):
        role_ids = set(
            scheduler.re.findall(
                r"^Stable Role ID: `([a-z][a-z0-9-]*)`$",
                (ROOT / "docs/harness/roles.md").read_text(encoding="utf-8"),
                flags=scheduler.re.MULTILINE,
            )
        )
        self.assertEqual(scheduler.ROLE_IDS, role_ids)

    def test_active_protocol_has_no_human_confirmation_gate(self):
        for relative_path in (
            "AGENTS.md",
            "HARNESS.md",
            "docs/harness/workflow.md",
            "docs/harness/contracts.md",
        ):
            content = (ROOT / relative_path).read_text(encoding="utf-8")
            self.assertNotIn("Human Approval Gate", content)
            self.assertNotIn("等待明确确认", content)


class SchedulingTest(unittest.TestCase):
    def test_independent_tasks_share_wave_and_serial_uses_one_slot(self):
        value = manifest([task("a"), task("b")])
        self.assertEqual(["a", "b"], [item["taskId"] for item in scheduler.schedule_manifest(value)["wave"]])
        value["execution"]["strategy"] = "serial"
        self.assertEqual(["a"], [item["taskId"] for item in scheduler.schedule_manifest(value)["wave"]])

    def test_running_tasks_consume_global_slots(self):
        value = manifest(
            [
                task("running", status="RUNNING"),
                task("a"),
                task("b"),
                task("c"),
            ]
        )
        result = scheduler.schedule_manifest(value)
        self.assertEqual(2, result["availableSlots"])
        self.assertEqual(2, len(result["wave"]))

    def test_critical_path_then_id_order_is_deterministic(self):
        value = manifest(
            [
                task("a"),
                task("b"),
                task("c"),
                task("d", dependsOn=["c"]),
                task("e", dependsOn=["d"]),
            ],
            maxWorkers=2,
        )
        self.assertEqual(["c", "a"], [item["taskId"] for item in scheduler.schedule_manifest(value)["wave"]])

    def test_retry_is_local_and_exhausted_branch_blocks_only_downstream(self):
        retrying = manifest(
            [
                task("ok", status="SUCCEEDED", output=output()),
                task("failed", status="FAILED", attempt=1, maxAttempts=2, output=output("bad")),
            ]
        )
        wave = scheduler.schedule_manifest(retrying)["wave"]
        self.assertEqual([("failed", "RETRY")], [(item["taskId"], item["action"]) for item in wave])

        exhausted = manifest(
            [
                task("failed", status="FAILED", attempt=1, maxAttempts=1, output=output("bad")),
                task("downstream", dependsOn=["failed"]),
                task("independent"),
            ]
        )
        result = scheduler.schedule_manifest(exhausted)
        self.assertEqual(["independent"], [item["taskId"] for item in result["wave"]])
        self.assertIn("downstream", [item["taskId"] for item in result["waiting"]])

    def test_join_waits_for_terminal_children_and_propagates_blocked_hint(self):
        value = manifest(
            [
                task("join", kind="join", dependsOn=["a", "b"]),
                task("a", parentTask="join", status="SUCCEEDED", output=output("ok")),
                task("b", parentTask="join"),
            ]
        )
        self.assertEqual(["b"], [item["taskId"] for item in scheduler.schedule_manifest(value)["wave"]])
        value["execution"]["tasks"][2].update(
            status="FAILED", attempt=1, maxAttempts=1, output=output("bad")
        )
        join_wave = scheduler.schedule_manifest(value)["wave"]
        self.assertEqual("join", join_wave[0]["taskId"])
        self.assertEqual("BLOCKED", join_wave[0]["outcomeHint"])

    def test_succeeded_join_cannot_hide_failed_required_child(self):
        value = manifest(
            [
                task(
                    "join",
                    kind="join",
                    dependsOn=["child"],
                    status="SUCCEEDED",
                    output=output("incorrect"),
                ),
                task(
                    "child",
                    parentTask="join",
                    status="FAILED",
                    attempt=1,
                    maxAttempts=1,
                    output=output("failed"),
                ),
                task("downstream", dependsOn=["join"]),
            ]
        )
        with self.assertRaisesRegex(
            scheduler.HarnessError, "failed required dependency"
        ):
            scheduler.schedule_manifest(value)

    def test_optional_exhausted_failure_can_complete(self):
        value = manifest(
            [
                task("required", status="SUCCEEDED", output=output()),
                task(
                    "optional",
                    required=False,
                    status="FAILED",
                    attempt=1,
                    maxAttempts=1,
                    output=output("optional failed"),
                ),
            ]
        )
        self.assertEqual("COMPLETE", scheduler.schedule_manifest(value)["outcome"])

    def test_complete(self):
        value = manifest(
            [
                task("a", status="SUCCEEDED", output=output("ok")),
                task("b", status="SKIPPED", output=output("n/a", reason="not needed")),
            ]
        )
        self.assertEqual("COMPLETE", scheduler.schedule_manifest(value)["outcome"])


class ShellIntegrationTest(unittest.TestCase):
    def test_schedule_command_outputs_json(self):
        result = subprocess.run(
            ["bash", "scripts/harness.sh", "schedule", "harness-parallel-scheduling-v1"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(
            "harness-parallel-scheduling-v1",
            json.loads(result.stdout)["featureId"],
        )

    def test_schedule_rejects_invalid_feature_id(self):
        result = subprocess.run(
            ["bash", "scripts/harness.sh", "schedule", "../bad"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Invalid Feature ID", result.stderr)

    def test_schedule_rejects_missing_manifest(self):
        result = subprocess.run(
            ["bash", "scripts/harness.sh", "schedule", "missing-feature-v1"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Feature Manifest not found", result.stderr)


if __name__ == "__main__":
    unittest.main()
