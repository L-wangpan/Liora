#!/usr/bin/env python3
"""Validate Harness screenshot plans and captured Android UI evidence."""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
from itertools import combinations
from pathlib import Path, PurePosixPath
from typing import Any


FEATURE_ID = re.compile(r"^[a-z0-9]+(?:[a-z0-9-]*[a-z0-9])?$")
BOUNDS = re.compile(r"^\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]$")
AXES = {"left", "right", "top", "bottom", "centerX", "centerY"}
CHECK_TYPES = {"withinViewport", "aligned", "noOverlap"}
PLAN_KEYS = {"schemaVersion", "featureId", "deviceProfiles", "scenarios"}
PROFILE_KEYS = {
    "id",
    "widthPx",
    "heightPx",
    "densityDpi",
    "fontScale",
    "locale",
    "coverageTags",
}
SCENARIO_KEYS = {
    "id",
    "description",
    "deviceProfile",
    "screenshot",
    "hierarchy",
    "checks",
}


class ScreenshotValidationError(ValueError):
    pass


def _object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ScreenshotValidationError(f"{label} must be an object")
    return value


def _non_empty_string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScreenshotValidationError(f"{label} must be a non-empty string")
    return value


def _positive_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ScreenshotValidationError(f"{label} must be a positive integer")
    return value


def _repo_path(root: Path, value: Any, label: str, prefix: str) -> Path:
    raw = _non_empty_string(value, label)
    pure = PurePosixPath(raw)
    if pure.is_absolute() or ".." in pure.parts or "\\" in raw or not raw.startswith(prefix):
        raise ScreenshotValidationError(f"{label} has unsafe path: {raw}")
    resolved = (root / pure).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as error:
        raise ScreenshotValidationError(f"{label} escapes repository: {raw}") from error
    return resolved


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ScreenshotValidationError(f"Cannot read {label} {path}: {error}") from error
    return _object(value, label)


def _reject_unknown(value: dict[str, Any], allowed: set[str], label: str) -> None:
    unknown = sorted(set(value).difference(allowed))
    if unknown:
        raise ScreenshotValidationError(f"{label} has unknown field: {unknown[0]}")


def validate_manifest_declaration(
    manifest: dict[str, Any], manifest_path: Path, root: Path, structure_only: bool
) -> dict[str, Any] | None:
    if manifest.get("schemaVersion") == 1:
        return None
    verification = _object(manifest.get("verification"), "verification")
    ui_change = verification.get("uiChange", False)
    if not isinstance(ui_change, bool):
        raise ScreenshotValidationError(f"{manifest_path}: verification.uiChange must be boolean")
    plan_value = verification.get("screenshotPlan")
    required_tasks = verification.get("requiredHarnessTasks", [])
    if not isinstance(required_tasks, list) or not all(
        isinstance(task, str) and task for task in required_tasks
    ):
        raise ScreenshotValidationError(
            f"{manifest_path}: verification.requiredHarnessTasks must contain strings"
        )
    if not ui_change:
        if plan_value is not None:
            raise ScreenshotValidationError(
                f"{manifest_path}: non-UI feature must set screenshotPlan to null"
            )
        return None

    if "screenshot-test" not in required_tasks:
        raise ScreenshotValidationError(
            f"{manifest_path}: UI feature must require screenshot-test"
        )

    feature_id = _non_empty_string(manifest.get("featureId"), "featureId")
    expected = f"docs/harness/screenshot-plans/{feature_id}.json"
    if plan_value != expected:
        raise ScreenshotValidationError(
            f"{manifest_path}: UI feature screenshotPlan must be {expected}"
        )
    plan_path = _repo_path(root, plan_value, "verification.screenshotPlan", "docs/harness/screenshot-plans/")
    if not plan_path.is_file():
        raise ScreenshotValidationError(f"Screenshot Plan not found: {plan_value}")
    return validate_plan(plan_path, root=root, structure_only=structure_only, expected_feature=feature_id)


def _validate_profile(raw: Any, index: int) -> dict[str, Any]:
    profile = _object(raw, f"deviceProfiles[{index}]")
    _reject_unknown(profile, PROFILE_KEYS, f"deviceProfiles[{index}]")
    profile_id = _non_empty_string(profile.get("id"), f"deviceProfiles[{index}].id")
    if not FEATURE_ID.fullmatch(profile_id):
        raise ScreenshotValidationError(f"Invalid Device Profile ID: {profile_id}")
    _positive_int(profile.get("widthPx"), f"profile {profile_id} widthPx")
    _positive_int(profile.get("heightPx"), f"profile {profile_id} heightPx")
    _positive_int(profile.get("densityDpi"), f"profile {profile_id} densityDpi")
    font_scale = profile.get("fontScale")
    if isinstance(font_scale, bool) or not isinstance(font_scale, (int, float)) or font_scale <= 0:
        raise ScreenshotValidationError(f"profile {profile_id} fontScale must be positive")
    _non_empty_string(profile.get("locale"), f"profile {profile_id} locale")
    tags = profile.get("coverageTags")
    if not isinstance(tags, list) or not tags or not all(isinstance(tag, str) and tag for tag in tags):
        raise ScreenshotValidationError(f"profile {profile_id} coverageTags must contain strings")
    return profile


def _validate_view_ids(value: Any, label: str, minimum: int = 1) -> list[str]:
    if not isinstance(value, list) or len(value) < minimum:
        raise ScreenshotValidationError(f"{label} must contain at least {minimum} view IDs")
    if not all(isinstance(item, str) and item for item in value) or len(set(value)) != len(value):
        raise ScreenshotValidationError(f"{label} must contain unique non-empty strings")
    return value


def _validate_check(raw: Any, label: str) -> dict[str, Any]:
    check = _object(raw, label)
    check_type = check.get("type")
    if check_type not in CHECK_TYPES:
        raise ScreenshotValidationError(f"{label} has unknown check type: {check_type}")
    allowed = {"type", "viewIds"}
    minimum = 1
    if check_type == "aligned":
        allowed.update({"axis", "tolerancePx"})
        minimum = 2
        if check.get("axis") not in AXES:
            raise ScreenshotValidationError(f"{label} has invalid alignment axis")
        tolerance = check.get("tolerancePx")
        if isinstance(tolerance, bool) or not isinstance(tolerance, int) or tolerance < 0:
            raise ScreenshotValidationError(f"{label} tolerancePx must be a non-negative integer")
    elif check_type == "noOverlap":
        minimum = 2
    _reject_unknown(check, allowed, label)
    _validate_view_ids(check.get("viewIds"), f"{label}.viewIds", minimum)
    return check


def _validate_scenario(raw: Any, index: int, profiles: set[str], root: Path, feature_id: str) -> dict[str, Any]:
    scenario = _object(raw, f"scenarios[{index}]")
    _reject_unknown(scenario, SCENARIO_KEYS, f"scenarios[{index}]")
    scenario_id = _non_empty_string(scenario.get("id"), f"scenarios[{index}].id")
    if not FEATURE_ID.fullmatch(scenario_id):
        raise ScreenshotValidationError(f"Invalid Scenario ID: {scenario_id}")
    _non_empty_string(scenario.get("description"), f"scenario {scenario_id} description")
    profile = _non_empty_string(scenario.get("deviceProfile"), f"scenario {scenario_id} deviceProfile")
    if profile not in profiles:
        raise ScreenshotValidationError(f"scenario {scenario_id} references unknown profile: {profile}")
    evidence_prefix = f"docs/harness/screenshots/{feature_id}/"
    screenshot = _repo_path(root, scenario.get("screenshot"), f"scenario {scenario_id} screenshot", evidence_prefix)
    hierarchy = _repo_path(root, scenario.get("hierarchy"), f"scenario {scenario_id} hierarchy", evidence_prefix)
    if screenshot.suffix.lower() != ".png" or hierarchy.suffix.lower() != ".xml":
        raise ScreenshotValidationError(f"scenario {scenario_id} requires .png screenshot and .xml hierarchy")
    checks = scenario.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ScreenshotValidationError(f"scenario {scenario_id} checks must not be empty")
    for check_index, check in enumerate(checks):
        _validate_check(check, f"scenario {scenario_id} checks[{check_index}]")
    return scenario


def _png_size(path: Path) -> tuple[int, int]:
    try:
        header = path.read_bytes()[:24]
    except OSError as error:
        raise ScreenshotValidationError(f"Cannot read screenshot {path}: {error}") from error
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ScreenshotValidationError(f"Invalid PNG header: {path}")
    return struct.unpack(">II", header[16:24])


def _parse_bounds(raw: str, label: str) -> tuple[int, int, int, int]:
    match = BOUNDS.fullmatch(raw)
    if not match:
        raise ScreenshotValidationError(f"{label} has invalid bounds: {raw}")
    left, top, right, bottom = (int(value) for value in match.groups())
    if right <= left or bottom <= top:
        raise ScreenshotValidationError(f"{label} has non-positive bounds: {raw}")
    return left, top, right, bottom


def _hierarchy_nodes(path: Path, width: int, height: int, scenario_id: str) -> dict[str, tuple[int, int, int, int]]:
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as error:
        raise ScreenshotValidationError(f"Cannot read hierarchy {path}: {error}") from error
    resources: dict[str, tuple[int, int, int, int]] = {}
    duplicates: set[str] = set()
    for index, node in enumerate(root.iter("node")):
        raw_bounds = node.get("bounds")
        if raw_bounds is None:
            continue
        bounds = _parse_bounds(raw_bounds, f"scenario {scenario_id} node[{index}]")
        left, top, right, bottom = bounds
        if left < 0 or top < 0 or right > width or bottom > height:
            raise ScreenshotValidationError(
                f"scenario {scenario_id} node[{index}] is outside viewport {width}x{height}: {raw_bounds}"
            )
        resource_id = node.get("resource-id", "")
        if resource_id:
            short = resource_id.rsplit("/", 1)[-1]
            for key in {resource_id, short}:
                if key in resources:
                    duplicates.add(key)
                resources[key] = bounds
    for duplicate in duplicates:
        resources.pop(duplicate, None)
    return resources


def _required_bounds(resources: dict[str, tuple[int, int, int, int]], view_ids: list[str], scenario_id: str) -> list[tuple[str, tuple[int, int, int, int]]]:
    result = []
    for view_id in view_ids:
        if view_id not in resources:
            raise ScreenshotValidationError(
                f"scenario {scenario_id} view ID is missing or duplicated: {view_id}"
            )
        result.append((view_id, resources[view_id]))
    return result


def _axis_value(bounds: tuple[int, int, int, int], axis: str) -> float:
    left, top, right, bottom = bounds
    return {
        "left": left,
        "right": right,
        "top": top,
        "bottom": bottom,
        "centerX": (left + right) / 2,
        "centerY": (top + bottom) / 2,
    }[axis]


def _overlap(left: tuple[int, int, int, int], right: tuple[int, int, int, int]) -> bool:
    return min(left[2], right[2]) > max(left[0], right[0]) and min(left[3], right[3]) > max(left[1], right[1])


def _validate_evidence(scenario: dict[str, Any], profile: dict[str, Any], root: Path) -> None:
    scenario_id = scenario["id"]
    screenshot = root / PurePosixPath(scenario["screenshot"])
    hierarchy = root / PurePosixPath(scenario["hierarchy"])
    if not screenshot.is_file():
        raise ScreenshotValidationError(f"scenario {scenario_id} screenshot not found: {scenario['screenshot']}")
    if not hierarchy.is_file():
        raise ScreenshotValidationError(f"scenario {scenario_id} hierarchy not found: {scenario['hierarchy']}")
    actual_size = _png_size(screenshot)
    expected_size = (profile["widthPx"], profile["heightPx"])
    if actual_size != expected_size:
        raise ScreenshotValidationError(
            f"scenario {scenario_id} PNG size {actual_size[0]}x{actual_size[1]} does not match profile {expected_size[0]}x{expected_size[1]}"
        )
    resources = _hierarchy_nodes(hierarchy, *expected_size, scenario_id)
    for check in scenario["checks"]:
        items = _required_bounds(resources, check["viewIds"], scenario_id)
        if check["type"] == "aligned":
            values = [_axis_value(bounds, check["axis"]) for _, bounds in items]
            delta = max(values) - min(values)
            if delta > check["tolerancePx"]:
                raise ScreenshotValidationError(
                    f"scenario {scenario_id} {check['axis']} alignment delta {delta:g}px exceeds {check['tolerancePx']}px"
                )
        elif check["type"] == "noOverlap":
            for (left_id, left), (right_id, right) in combinations(items, 2):
                if _overlap(left, right):
                    raise ScreenshotValidationError(
                        f"scenario {scenario_id} overlap detected: {left_id} and {right_id}"
                    )


def validate_plan(path: Path, root: Path, structure_only: bool = False, expected_feature: str | None = None) -> dict[str, Any]:
    plan = _load_json(path, "Screenshot Plan")
    _reject_unknown(plan, PLAN_KEYS, "Screenshot Plan")
    if plan.get("schemaVersion") != 1:
        raise ScreenshotValidationError("Screenshot Plan schemaVersion must be 1")
    feature_id = _non_empty_string(plan.get("featureId"), "Screenshot Plan featureId")
    if not FEATURE_ID.fullmatch(feature_id) or (expected_feature and feature_id != expected_feature):
        raise ScreenshotValidationError(f"Screenshot Plan Feature ID mismatch: {feature_id}")
    raw_profiles = plan.get("deviceProfiles")
    if not isinstance(raw_profiles, list) or not raw_profiles:
        raise ScreenshotValidationError("deviceProfiles must not be empty")
    profiles: dict[str, dict[str, Any]] = {}
    tags: set[str] = set()
    for index, raw in enumerate(raw_profiles):
        profile = _validate_profile(raw, index)
        if profile["id"] in profiles:
            raise ScreenshotValidationError(f"Duplicate Device Profile ID: {profile['id']}")
        profiles[profile["id"]] = profile
        tags.update(profile["coverageTags"])
    missing_tags = sorted({"compact", "large-font"}.difference(tags))
    if missing_tags:
        raise ScreenshotValidationError(f"Screenshot Plan missing coverage tag: {missing_tags[0]}")
    raw_scenarios = plan.get("scenarios")
    if not isinstance(raw_scenarios, list) or not raw_scenarios:
        raise ScreenshotValidationError("scenarios must not be empty")
    scenarios = []
    scenario_ids: set[str] = set()
    used_profiles: set[str] = set()
    for index, raw in enumerate(raw_scenarios):
        scenario = _validate_scenario(raw, index, set(profiles), root, feature_id)
        if scenario["id"] in scenario_ids:
            raise ScreenshotValidationError(f"Duplicate Scenario ID: {scenario['id']}")
        scenario_ids.add(scenario["id"])
        used_profiles.add(scenario["deviceProfile"])
        scenarios.append(scenario)
    unused = sorted(set(profiles).difference(used_profiles))
    if unused:
        raise ScreenshotValidationError(f"Device Profile has no Scenario: {unused[0]}")
    if not structure_only:
        for scenario in scenarios:
            _validate_evidence(scenario, profiles[scenario["deviceProfile"]], root)
    return {
        "featureId": feature_id,
        "profilesValidated": len(profiles),
        "scenariosValidated": len(scenarios),
        "mode": "structure" if structure_only else "evidence",
    }


def validate_manifests(directory: Path, root: Path, structure_only: bool) -> dict[str, Any]:
    validated = 0
    ui_features = 0
    for path in sorted(directory.glob("*.json")):
        manifest = _load_json(path, "Feature Manifest")
        result = validate_manifest_declaration(manifest, path, root, structure_only)
        validated += 1
        ui_features += result is not None
    return {"manifestsValidated": validated, "uiFeaturesValidated": ui_features}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    plan_parser = subparsers.add_parser("validate-plan")
    plan_parser.add_argument("plan", type=Path)
    plan_parser.add_argument("--root", type=Path, default=Path.cwd())
    plan_parser.add_argument("--structure-only", action="store_true")
    manifest_parser = subparsers.add_parser("validate-manifest")
    manifest_parser.add_argument("manifest", type=Path)
    manifest_parser.add_argument("--root", type=Path, default=Path.cwd())
    manifest_parser.add_argument("--structure-only", action="store_true")
    all_parser = subparsers.add_parser("validate-manifests")
    all_parser.add_argument("directory", type=Path)
    all_parser.add_argument("--root", type=Path, default=Path.cwd())
    all_parser.add_argument("--structure-only", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "validate-plan":
            result = validate_plan(args.plan, args.root.resolve(), args.structure_only)
        elif args.command == "validate-manifest":
            manifest = _load_json(args.manifest, "Feature Manifest")
            result = validate_manifest_declaration(
                manifest, args.manifest, args.root.resolve(), args.structure_only
            ) or {"featureId": manifest.get("featureId"), "uiChange": False}
        else:
            result = validate_manifests(args.directory, args.root.resolve(), args.structure_only)
    except ScreenshotValidationError as error:
        print(f"Screenshot validation failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
