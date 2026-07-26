import json
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "screenshot_validator.py"


def write_png(path: Path, width: int, height: int) -> None:
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", width, height) + b"\x08\x06\x00\x00\x00")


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
        (self.root / "docs/harness/screenshots/example-v1/run").mkdir(parents=True)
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
        base = f"docs/harness/screenshots/example-v1/run/{profile}"
        return {
            "id": profile,
            "description": profile,
            "deviceProfile": profile,
            "screenshot": f"{base}.png",
            "hierarchy": f"{base}.xml",
            "checks": [
                {"type": "withinViewport", "viewIds": ["title", "action"]},
                {"type": "aligned", "axis": "left", "tolerancePx": 2, "viewIds": ["title", "action"]},
                {"type": "noOverlap", "viewIds": ["title", "action"]},
            ],
        }

    def write_evidence(self, plan):
        for scenario in plan["scenarios"]:
            png = self.root / scenario["screenshot"]
            xml = self.root / scenario["hierarchy"]
            write_png(png, 320, 480)
            write_hierarchy(xml)

    def run_validator(self, *extra):
        return subprocess.run(
            ["python3", str(SCRIPT), "validate-plan", str(self.plan_path), "--root", str(self.root), *extra],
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
        write_png(self.root / plan["scenarios"][0]["screenshot"], 321, 480)
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("PNG size", result.stderr)

    def test_out_of_viewport_node_fails(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        path = self.root / plan["scenarios"][0]["hierarchy"]
        path.write_text('<hierarchy><node resource-id="app:id/title" bounds="[-1,0][10,10]"/><node resource-id="app:id/action" bounds="[0,20][10,30]"/></hierarchy>', encoding="utf-8")
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("outside viewport", result.stderr)

    def test_alignment_failure_is_reported(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        write_hierarchy(self.root / plan["scenarios"][0]["hierarchy"], second_left=20)
        result = self.run_validator()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("alignment delta", result.stderr)

    def test_overlap_failure_is_reported(self):
        plan = self.plan()
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        self.write_evidence(plan)
        write_hierarchy(self.root / plan["scenarios"][0]["hierarchy"], overlap=True)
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


if __name__ == "__main__":
    unittest.main()
