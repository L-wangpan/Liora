import json
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "screenshot_validator.py"


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def write_png(path: Path, width: int, height: int) -> None:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    pixels = b"".join(b"\x00" + b"\x00" * (width * 4) for _ in range(height))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", zlib.compress(pixels))
        + png_chunk(b"IEND", b"")
    )


def write_hierarchy(path: Path, second_left: int = 10, overlap: bool = False) -> None:
    second_top = 10 if overlap else 70
    path.write_text(
        '<?xml version="1.0"?><hierarchy rotation="0">'
        '<node resource-id="app:id/title" bounds="[10,10][110,60]" />'
        f'<node resource-id="app:id/action" bounds="[{second_left},{second_top}][110,{second_top + 50}]" />'
        '</hierarchy>',
        encoding="utf-8",
    )


class ScreenshotValidatorTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.run_id = "run-1"
        self.source_commit = "a" * 40
        self.evidence_dir = self.root / f"docs/harness/screenshots/example-v1/{self.run_id}"
        self.evidence_dir.mkdir(parents=True)
        (self.root / "docs/harness/screenshot-plans").mkdir(parents=True)
        self.plan_path = self.root / "docs/harness/screenshot-plans/example-v1.json"

    def tearDown(self):
        self.temp.cleanup()

    def plan(self):
        return {
            "schemaVersion": 1,
            "featureId": "example-v1",
            "deviceProfiles": [
                {"id": "compact", "widthPx": 320, "heightPx": 480, "densityDpi": 320, "fontScale": 1.0, "locale": "zh-CN", "coverageTags": ["compact"]},
                {"id": "large-font", "widthPx": 320, "heightPx": 480, "densityDpi": 320, "fontScale": 1.5, "locale": "zh-CN", "coverageTags": ["large-font"]},
            ],
            "scenarios": [self.scenario("compact"), self.scenario("large-font")],
        }

    def scenario(self, profile):
        return {
            "id": profile,
            "description": profile,
            "deviceProfile": profile,
            "screenshot": f"{profile}.png",
            "hierarchy": f"{profile}.xml",
            "checks": [
                {"type": "withinViewport", "viewIds": ["title", "action"]},
                {"type": "aligned", "axis": "left", "tolerancePx": 2, "viewIds": ["title", "action"]},
                {"type": "noOverlap", "viewIds": ["title", "action"]},
            ],
        }

    def write_evidence(self, plan):
        (self.evidence_dir / "evidence.json").write_text(
            json.dumps(
                {
                    "schemaVersion": 1,
                    "featureId": "example-v1",
                    "runId": self.run_id,
                    "sourceCommit": self.source_commit,
                }
            ),
            encoding="utf-8",
        )
        for scenario in plan["scenarios"]:
            png = self.evidence_dir / scenario["screenshot"]
            xml = self.evidence_dir / scenario["hierarchy"]
            write_png(png, 320, 480)
            write_hierarchy(xml)

    def run_validator(self, *extra):
        return subprocess.run(
            [
                "python3", str(SCRIPT), "validate-plan", str(self.plan_path),
                "--root", str(self.root), "--run-id", self.run_id,
                "--source-commit", self.source_commit, *extra,
            ],
            text=True,
            capture_output=True,
            check=False,
        )

    def write_manifest(self, ui_change, screenshot_plan):
        path = self.root / "docs/harness/features/example-v1.json"
        path.parent.mkdir(parents=True)
        path.write_text(
            json.dumps(
                {
                    "schemaVersion": 2,
                    "featureId": "example-v1",
                    "verification": {
                        "uiChange": ui_change,
                        "screenshotPlan": screenshot_plan,
                        "requiredHarnessTasks": ["screenshot-test"] if ui_change else [],
                    },
                }
            ),
            encoding="utf-8",
        )
        return path

    def write_schema_v3_ui_manifest(
        self,
        *,
        status="BLOCKED",
        blockers=None,
        screenshot_plan=None,
        screenshot_run_id=None,
        required_tasks=None,
        include_screenshot_plan=True,
        include_screenshot_run_id=True,
    ):
        feature_id = "blocked-ui-v1"
        bundle = self.root / f"docs/harness/features/{feature_id}"
        bundle.mkdir(parents=True, exist_ok=True)
        path = bundle / "manifest.json"
        verification = {
            "uiChange": True,
            "requiredHarnessTasks": [] if required_tasks is None else required_tasks,
        }
        if include_screenshot_plan:
            verification["screenshotPlan"] = screenshot_plan
        if include_screenshot_run_id:
            verification["screenshotRunId"] = screenshot_run_id
        path.write_text(
            json.dumps(
                {
                    "schemaVersion": 3,
                    "featureId": feature_id,
                    "status": status,
                    "blockers": (
                        [
                            "MISSING_SCREENSHOT_BINDING: schema v3 Screenshot Plan "
                            "and evidence binding are unavailable."
                        ]
                        if blockers is None
                        else blockers
                    ),
                    "verification": verification,
                }
            ),
            encoding="utf-8",
        )
        return path

    def run_manifest_validator(self, path, *, structure_only):
        command = [
            "python3",
            str(SCRIPT),
            "validate-manifest",
            str(path),
            "--root",
            str(self.root),
        ]
        if structure_only:
            command.append("--structure-only")
        return subprocess.run(
            command,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_valid_plan_and_evidence_pass(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        result = self.run_validator()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('"scenariosValidated": 2', result.stdout)

    def test_structure_only_does_not_require_evidence_files(self):
        self.plan_path.write_text(json.dumps(self.plan()), encoding="utf-8")
        result = self.run_validator("--structure-only")
        self.assertEqual(0, result.returncode, result.stderr)

    def test_png_size_mismatch_fails(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        write_png(self.evidence_dir / plan["scenarios"][0]["screenshot"], 321, 480)
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("PNG size", result.stderr)

    def test_out_of_viewport_node_fails(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        path = self.evidence_dir / plan["scenarios"][0]["hierarchy"]
        path.write_text('<hierarchy><node resource-id="app:id/title" bounds="[-1,0][10,10]"/><node resource-id="app:id/action" bounds="[0,20][10,30]"/></hierarchy>', encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("outside viewport", result.stderr)

    def test_alignment_failure_is_reported(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        write_hierarchy(self.evidence_dir / plan["scenarios"][0]["hierarchy"], second_left=20)
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("alignment delta", result.stderr)

    def test_overlap_failure_is_reported(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        write_hierarchy(self.evidence_dir / plan["scenarios"][0]["hierarchy"], overlap=True)
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("overlap", result.stderr)

    def test_ui_manifest_requires_screenshot_plan(self):
        manifest = self.write_manifest(True, None)
        result = subprocess.run(
            ["python3", str(SCRIPT), "validate-manifest", str(manifest), "--root", str(self.root), "--structure-only"],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("screenshotPlan must be", result.stderr)

    def test_non_ui_manifest_is_backward_compatible(self):
        manifest = self.write_manifest(False, None)
        result = subprocess.run(
            ["python3", str(SCRIPT), "validate-manifest", str(manifest), "--root", str(self.root), "--structure-only"],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('"uiChange": false', result.stdout)

    def test_blocked_schema_v3_ui_can_declare_missing_screenshot_binding_structure_only(self):
        manifest = self.write_schema_v3_ui_manifest()

        result = self.run_manifest_validator(manifest, structure_only=True)

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('"uiChange": true', result.stdout)
        self.assertIn('"blockedScreenshotDeclaration": true', result.stdout)

    def test_blocked_ui_exception_rejects_missing_or_unrelated_blocker(self):
        manifest = self.write_schema_v3_ui_manifest()
        value = json.loads(manifest.read_text(encoding="utf-8"))
        value.pop("blockers")
        manifest.write_text(json.dumps(value), encoding="utf-8")
        missing = self.run_manifest_validator(manifest, structure_only=True)
        self.assertNotEqual(0, missing.returncode)
        self.assertIn("explicit screenshot blocker", missing.stderr)

        for blockers in ([], ["Waiting for an unrelated external dependency."]):
            with self.subTest(blockers=blockers):
                manifest = self.write_schema_v3_ui_manifest(blockers=blockers)

                result = self.run_manifest_validator(manifest, structure_only=True)

                self.assertNotEqual(0, result.returncode)
                self.assertIn("explicit screenshot blocker", result.stderr)

    def test_blocked_ui_exception_rejects_misleading_or_inexact_blocker_markers(self):
        invalid_blockers = (
            ["Screenshot Plan binding is not missing."],
            ["The migration is missing a Screenshot Plan binding."],
            ["missing_screenshot_binding: evidence is unavailable."],
            [" MISSING_SCREENSHOT_BINDING: evidence is unavailable."],
            ["MISSING_SCREENSHOT_BINDINGS: evidence is unavailable."],
            ["MISSING_SCREENSHOT_BINDING : evidence is unavailable."],
        )
        for blockers in invalid_blockers:
            with self.subTest(blockers=blockers):
                manifest = self.write_schema_v3_ui_manifest(blockers=blockers)

                result = self.run_manifest_validator(manifest, structure_only=True)

                self.assertNotEqual(0, result.returncode)
                self.assertIn("explicit screenshot blocker", result.stderr)

    def test_blocked_ui_exception_requires_explicit_null_screenshot_keys(self):
        missing_key_declarations = (
            {"include_screenshot_plan": False},
            {"include_screenshot_run_id": False},
        )
        for declaration in missing_key_declarations:
            with self.subTest(declaration=declaration):
                manifest = self.write_schema_v3_ui_manifest(**declaration)

                result = self.run_manifest_validator(manifest, structure_only=True)

                self.assertNotEqual(0, result.returncode)
                self.assertIn("explicitly set", result.stderr)

    def test_blocked_ui_exception_rejects_non_blocked_states(self):
        states = (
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
            "DONE",
        )
        for status in states:
            with self.subTest(status=status):
                manifest = self.write_schema_v3_ui_manifest(status=status)

                result = self.run_manifest_validator(manifest, structure_only=True)

                self.assertNotEqual(0, result.returncode)
                self.assertIn("UI feature must require screenshot-test", result.stderr)

        manifest = self.write_schema_v3_ui_manifest()
        value = json.loads(manifest.read_text(encoding="utf-8"))
        value["schemaVersion"] = 2
        manifest.write_text(json.dumps(value), encoding="utf-8")
        schema_v2 = self.run_manifest_validator(manifest, structure_only=True)
        self.assertNotEqual(0, schema_v2.returncode)
        self.assertIn("UI feature must require screenshot-test", schema_v2.stderr)

    def test_blocked_ui_exception_rejects_partial_declarations_and_runtime_validation(self):
        expected_plan = (
            "docs/harness/features/blocked-ui-v1/screenshot-plan.json"
        )
        partial_declarations = (
            {"screenshot_plan": expected_plan},
            {"screenshot_run_id": "run-1"},
            {"required_tasks": ["screenshot-test"]},
            {
                "screenshot_plan": "docs/harness/features/blocked-ui-v1/wrong.json",
                "required_tasks": ["screenshot-test"],
            },
        )
        for declaration in partial_declarations:
            with self.subTest(declaration=declaration):
                manifest = self.write_schema_v3_ui_manifest(**declaration)

                result = self.run_manifest_validator(manifest, structure_only=True)

                self.assertNotEqual(0, result.returncode)

        manifest = self.write_schema_v3_ui_manifest()
        runtime = self.run_manifest_validator(manifest, structure_only=False)
        self.assertNotEqual(0, runtime.returncode)
        self.assertIn("UI feature must require screenshot-test", runtime.stderr)

    def test_ui_manifest_validates_bound_evidence(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        manifest = self.root / "docs/harness/features/example-v1.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(
            json.dumps(
                {
                    "schemaVersion": 2,
                    "featureId": "example-v1",
                    "provenance": {"implementationCommit": self.source_commit},
                    "verification": {
                        "uiChange": True,
                        "screenshotPlan": "docs/harness/screenshot-plans/example-v1.json",
                        "screenshotRunId": self.run_id,
                        "requiredHarnessTasks": ["screenshot-test"],
                    },
                }
            ),
            encoding="utf-8",
        )
        result = subprocess.run(
            ["python3", str(SCRIPT), "validate-manifest", str(manifest), "--root", str(self.root)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('"scenariosValidated": 2', result.stdout)

    def test_schema_v3_ui_manifest_uses_bundle_paths(self):
        feature_id = "bundle-v1"
        run_id = "run-1"
        bundle = self.root / f"docs/harness/features/{feature_id}"
        evidence = bundle / f"evidence/screenshots/{run_id}"
        evidence.mkdir(parents=True)
        plan_path = bundle / "screenshot-plan.json"
        plan = self.plan()
        plan["featureId"] = feature_id
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        (evidence / "evidence.json").write_text(json.dumps({
            "schemaVersion": 1,
            "featureId": feature_id,
            "runId": run_id,
            "sourceCommit": self.source_commit,
        }), encoding="utf-8")
        for scenario in plan["scenarios"]:
            write_png(evidence / scenario["screenshot"], 320, 480)
            write_hierarchy(evidence / scenario["hierarchy"])
        manifest_path = bundle / "manifest.json"
        manifest_path.write_text(json.dumps({
            "schemaVersion": 3,
            "featureId": feature_id,
            "provenance": {"implementationCommit": self.source_commit},
            "verification": {
                "uiChange": True,
                "screenshotPlan": f"docs/harness/features/{feature_id}/screenshot-plan.json",
                "screenshotRunId": run_id,
                "requiredHarnessTasks": ["screenshot-test"],
            },
        }), encoding="utf-8")
        result = subprocess.run(
            ["python3", str(SCRIPT), "validate-manifest", str(manifest_path),
             "--root", str(self.root)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('"scenariosValidated": 2', result.stdout)

    def test_truncated_png_is_rejected(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        path = self.evidence_dir / plan["scenarios"][0]["screenshot"]
        path.write_bytes(path.read_bytes()[:24])
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Truncated PNG", result.stderr)

    def test_incomplete_png_scanlines_are_rejected(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        path = self.evidence_dir / plan["scenarios"][0]["screenshot"]
        ihdr = struct.pack(">IIBBBBB", 320, 480, 8, 6, 0, 0, 0)
        path.write_bytes(
            b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", zlib.compress(b"\x00"))
            + png_chunk(b"IEND", b"")
        )
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("scanline data length is invalid", result.stderr)

    def test_symlinked_plan_is_rejected_by_direct_cli(self):
        real_plan = self.root / "real-plan.json"
        real_plan.write_text(json.dumps(self.plan()), encoding="utf-8")
        self.plan_path.symlink_to(real_plan)
        result = self.run_validator("--structure-only")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("must not use symlinks", result.stderr)

    def test_scenarios_cannot_reuse_evidence_files(self):
        plan = self.plan()
        plan["scenarios"][1]["screenshot"] = plan["scenarios"][0]["screenshot"]
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        result = self.run_validator("--structure-only")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("reused across Scenarios", result.stderr)

    def test_symlinked_evidence_is_rejected(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        outside = self.root / "outside.png"
        write_png(outside, 320, 480)
        screenshot = self.evidence_dir / plan["scenarios"][0]["screenshot"]
        screenshot.unlink()
        screenshot.symlink_to(outside)
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("must not be a symlink", result.stderr)

    def test_symlinked_evidence_directory_is_rejected(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        outside = self.root / "outside-evidence"
        self.evidence_dir.rename(outside)
        self.evidence_dir.symlink_to(outside, target_is_directory=True)
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("must not use symlinks", result.stderr)

    def test_evidence_metadata_must_match_current_commit(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        metadata = self.evidence_dir / "evidence.json"
        value = json.loads(metadata.read_text(encoding="utf-8"))
        value["sourceCommit"] = "b" * 40
        metadata.write_text(json.dumps(value), encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("does not match Feature run/commit", result.stderr)

    def test_verify_cannot_bypass_ui_screenshot_declaration(self):
        repo = self.root / "verify-repo"
        scripts = repo / "scripts"
        scripts.mkdir(parents=True)
        for name in ("harness.sh", "harness_scheduler.py", "screenshot_validator.py"):
            shutil.copy2(ROOT / "scripts" / name, scripts / name)
        feature_id = "bypass-v1"
        feature_dir = repo / "docs/harness/features"
        feature_dir.mkdir(parents=True)
        artifacts = {
            "request": "docs/request.md",
            "spec": "docs/spec.md",
            "testPlan": "docs/test.md",
        }
        for artifact in artifacts.values():
            path = repo / artifact
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture", encoding="utf-8")
        manifest_path = feature_dir / f"{feature_id}.json"
        manifest = {
            "schemaVersion": 2,
            "featureId": feature_id,
            "status": "IMPLEMENTED",
            "workflowProfile": "FULL",
            "artifacts": artifacts,
            "provenance": {"implementationCommit": "0" * 40},
            "verification": {
                "uiChange": True,
                "screenshotPlan": None,
                "requiredHarnessTasks": [],
                "requiredTestClasses": [],
            },
        }
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.email", "fixture@example.com"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.name", "Fixture"], cwd=repo, check=True)
        subprocess.run(["git", "add", "."], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "fixture"], cwd=repo, check=True)
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=repo, text=True, capture_output=True, check=True
        ).stdout.strip()
        manifest["provenance"]["implementationCommit"] = commit
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        result = subprocess.run(
            ["bash", "scripts/harness.sh", "verify", feature_id],
            cwd=repo,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("UI feature", result.stderr)


if __name__ == "__main__":
    unittest.main()
