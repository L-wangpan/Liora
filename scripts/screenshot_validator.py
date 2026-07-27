#!/usr/bin/env python3
"""Validate Harness screenshot plans and captured Android UI evidence."""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from itertools import combinations
from pathlib import Path, PurePosixPath
from typing import Any


FEATURE_ID = re.compile(r"^[a-z0-9]+(?:[a-z0-9-]*[a-z0-9])?$")
RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
COMMIT_ID = re.compile(r"^[0-9a-f]{40}$")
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
MISSING_SCREENSHOT_BINDING_PREFIX = "MISSING_SCREENSHOT_BINDING:"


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
    lexical = root / pure
    current = root.resolve()
    for part in pure.parts:
        current /= part
        if current.is_symlink():
            raise ScreenshotValidationError(f"{label} must not use symlinks: {raw}")
    resolved = lexical.resolve()
    allowed = (root / PurePosixPath(prefix)).resolve()
    try:
        resolved.relative_to(root.resolve())
        resolved.relative_to(allowed)
    except ValueError as error:
        raise ScreenshotValidationError(f"{label} escapes allowed directory: {raw}") from error
    return resolved


def _evidence_filename(value: Any, label: str, suffix: str) -> str:
    raw = _non_empty_string(value, label)
    pure = PurePosixPath(raw)
    if len(pure.parts) != 1 or pure.name in {".", ".."} or pure.suffix.lower() != suffix:
        raise ScreenshotValidationError(f"{label} must be a {suffix} filename without directories")
    return raw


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


def _has_missing_screenshot_binding_blocker(manifest: dict[str, Any]) -> bool:
    blockers = manifest.get("blockers")
    if not isinstance(blockers, list):
        return False
    return any(
        isinstance(blocker, str)
        and blocker.startswith(MISSING_SCREENSHOT_BINDING_PREFIX)
        for blocker in blockers
    )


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
        if verification.get("screenshotRunId") is not None:
            raise ScreenshotValidationError(
                f"{manifest_path}: non-UI feature must set screenshotRunId to null"
            )
        return None

    blocked_structure_only_declaration = (
        manifest.get("schemaVersion") == 3
        and structure_only
        and manifest.get("status") == "BLOCKED"
        and "screenshot-test" not in required_tasks
    )
    if blocked_structure_only_declaration and (
        "screenshotPlan" not in verification or "screenshotRunId" not in verification
    ):
        raise ScreenshotValidationError(
            f"{manifest_path}: BLOCKED UI exception must explicitly set "
            "screenshotPlan and screenshotRunId to null"
        )
    blocked_missing_declaration = (
        blocked_structure_only_declaration
        and plan_value is None
        and verification["screenshotRunId"] is None
    )
    if blocked_missing_declaration:
        if not _has_missing_screenshot_binding_blocker(manifest):
            raise ScreenshotValidationError(
                f"{manifest_path}: BLOCKED UI feature requires an explicit screenshot blocker "
                f"with exact prefix {MISSING_SCREENSHOT_BINDING_PREFIX}"
            )
        feature_id = _non_empty_string(manifest.get("featureId"), "featureId")
        return {
            "featureId": feature_id,
            "uiChange": True,
            "blockedScreenshotDeclaration": True,
        }

    if "screenshot-test" not in required_tasks:
        raise ScreenshotValidationError(
            f"{manifest_path}: UI feature must require screenshot-test"
        )

    feature_id = _non_empty_string(manifest.get("featureId"), "featureId")
    schema_version = manifest.get("schemaVersion")
    if schema_version == 3:
        expected = f"docs/harness/features/{feature_id}/screenshot-plan.json"
        plan_prefix = f"docs/harness/features/{feature_id}/"
    else:
        expected = f"docs/harness/screenshot-plans/{feature_id}.json"
        plan_prefix = "docs/harness/screenshot-plans/"
    if plan_value != expected:
        raise ScreenshotValidationError(
            f"{manifest_path}: UI feature screenshotPlan must be {expected}"
        )
    plan_path = _repo_path(root, plan_value, "verification.screenshotPlan", plan_prefix)
    if not plan_path.is_file():
        raise ScreenshotValidationError(f"Screenshot Plan not found: {plan_value}")
    run_id = verification.get("screenshotRunId")
    if structure_only:
        if run_id is not None and (not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id)):
            raise ScreenshotValidationError(
                f"{manifest_path}: verification.screenshotRunId is invalid"
            )
    elif not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise ScreenshotValidationError(
            f"{manifest_path}: UI feature requires a valid screenshotRunId"
        )
    source_commit = manifest.get("provenance", {}).get("implementationCommit")
    if not structure_only and (
        not isinstance(source_commit, str) or not COMMIT_ID.fullmatch(source_commit)
    ):
        raise ScreenshotValidationError(
            f"{manifest_path}: UI evidence requires a full implementationCommit"
        )
    return validate_plan(
        plan_path,
        root=root,
        structure_only=structure_only,
        expected_feature=feature_id,
        evidence_run_id=run_id,
        source_commit=source_commit,
        bundle_evidence=schema_version == 3,
    )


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
    width_dp = profile["widthPx"] * 160 / profile["densityDpi"]
    if "compact" in tags and width_dp > 600:
        raise ScreenshotValidationError(
            f"profile {profile_id} tagged compact is {width_dp:g}dp wide"
        )
    if "large-font" in tags and font_scale < 1.3:
        raise ScreenshotValidationError(
            f"profile {profile_id} tagged large-font must use fontScale >= 1.3"
        )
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


def _validate_scenario(raw: Any, index: int, profiles: set[str]) -> dict[str, Any]:
    scenario = _object(raw, f"scenarios[{index}]")
    _reject_unknown(scenario, SCENARIO_KEYS, f"scenarios[{index}]")
    scenario_id = _non_empty_string(scenario.get("id"), f"scenarios[{index}].id")
    if not FEATURE_ID.fullmatch(scenario_id):
        raise ScreenshotValidationError(f"Invalid Scenario ID: {scenario_id}")
    _non_empty_string(scenario.get("description"), f"scenario {scenario_id} description")
    profile = _non_empty_string(scenario.get("deviceProfile"), f"scenario {scenario_id} deviceProfile")
    if profile not in profiles:
        raise ScreenshotValidationError(f"scenario {scenario_id} references unknown profile: {profile}")
    _evidence_filename(scenario.get("screenshot"), f"scenario {scenario_id} screenshot", ".png")
    _evidence_filename(scenario.get("hierarchy"), f"scenario {scenario_id} hierarchy", ".xml")
    checks = scenario.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ScreenshotValidationError(f"scenario {scenario_id} checks must not be empty")
    for check_index, check in enumerate(checks):
        _validate_check(check, f"scenario {scenario_id} checks[{check_index}]")
    return scenario


def _png_size(path: Path) -> tuple[int, int]:
    try:
        content = path.read_bytes()
    except OSError as error:
        raise ScreenshotValidationError(f"Cannot read screenshot {path}: {error}") from error
    if len(content) < 8 or content[:8] != b"\x89PNG\r\n\x1a\n":
        raise ScreenshotValidationError(f"Invalid PNG header: {path}")
    offset = 8
    ihdr: tuple[int, int, int, int, int, int, int] | None = None
    idat_parts: list[bytes] = []
    has_iend = False
    chunk_index = 0
    while offset < len(content):
        if offset + 12 > len(content):
            raise ScreenshotValidationError(f"Truncated PNG chunk: {path}")
        length = struct.unpack(">I", content[offset : offset + 4])[0]
        chunk_type = content[offset + 4 : offset + 8]
        end = offset + 12 + length
        if end > len(content):
            raise ScreenshotValidationError(f"Truncated PNG chunk data: {path}")
        data = content[offset + 8 : offset + 8 + length]
        expected_crc = struct.unpack(">I", content[offset + 8 + length : end])[0]
        actual_crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise ScreenshotValidationError(f"Invalid PNG CRC: {path}")
        if chunk_index == 0 and (chunk_type != b"IHDR" or length != 13):
            raise ScreenshotValidationError(f"PNG must start with one IHDR chunk: {path}")
        if chunk_type == b"IHDR":
            if ihdr is not None or length != 13:
                raise ScreenshotValidationError(f"PNG has invalid duplicate IHDR: {path}")
            ihdr = struct.unpack(">IIBBBBB", data)
        elif chunk_type == b"IDAT":
            idat_parts.append(data)
        elif chunk_type == b"IEND":
            if length != 0 or end != len(content):
                raise ScreenshotValidationError(f"PNG has invalid IEND or trailing data: {path}")
            has_iend = True
            offset = end
            break
        offset = end
        chunk_index += 1
    if ihdr is None or not idat_parts or not has_iend:
        raise ScreenshotValidationError(f"PNG is incomplete (IHDR/IDAT/IEND required): {path}")
    width, height, bit_depth, color_type, compression, filter_method, interlace = ihdr
    valid_depths = {
        0: {1, 2, 4, 8, 16},
        2: {8, 16},
        3: {1, 2, 4, 8},
        4: {8, 16},
        6: {8, 16},
    }
    if (
        width <= 0
        or height <= 0
        or width > 16384
        or height > 16384
        or color_type not in valid_depths
        or bit_depth not in valid_depths[color_type]
        or compression != 0
        or filter_method != 0
        or interlace != 0
    ):
        raise ScreenshotValidationError(f"PNG has unsupported or invalid IHDR values: {path}")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    row_bytes = (width * channels * bit_depth + 7) // 8
    expected_decoded_size = height * (row_bytes + 1)
    try:
        decompressor = zlib.decompressobj()
        decoded = decompressor.decompress(
            b"".join(idat_parts), expected_decoded_size + 1
        )
    except zlib.error as error:
        raise ScreenshotValidationError(f"PNG has invalid compressed image data: {path}") from error
    if (
        len(decoded) != expected_decoded_size
        or not decompressor.eof
        or decompressor.unconsumed_tail
        or decompressor.unused_data
    ):
        raise ScreenshotValidationError(f"PNG scanline data length is invalid: {path}")
    for row in range(height):
        filter_byte = decoded[row * (row_bytes + 1)]
        if filter_byte > 4:
            raise ScreenshotValidationError(f"PNG row has invalid filter byte: {path}")
    return width, height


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


def _validate_evidence(
    scenario: dict[str, Any], profile: dict[str, Any], evidence_dir: Path
) -> None:
    scenario_id = scenario["id"]
    screenshot = evidence_dir / scenario["screenshot"]
    hierarchy = evidence_dir / scenario["hierarchy"]
    for path, label in ((screenshot, "screenshot"), (hierarchy, "hierarchy")):
        if path.is_symlink():
            raise ScreenshotValidationError(
                f"scenario {scenario_id} {label} must not be a symlink: {path.name}"
            )
        try:
            path.resolve().relative_to(evidence_dir.resolve())
        except ValueError as error:
            raise ScreenshotValidationError(
                f"scenario {scenario_id} {label} escapes evidence directory"
            ) from error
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


def _validate_evidence_binding(
    root: Path,
    feature_id: str,
    run_id: str,
    source_commit: str,
    bundle_evidence: bool = False,
) -> Path:
    if bundle_evidence:
        evidence_root = f"docs/harness/features/{feature_id}/evidence/screenshots"
    else:
        evidence_root = f"docs/harness/screenshots/{feature_id}"
    relative_dir = f"{evidence_root}/{run_id}"
    evidence_dir = _repo_path(
        root, relative_dir, "Screenshot evidence directory", f"{evidence_root}/"
    )
    if not evidence_dir.is_dir():
        raise ScreenshotValidationError(f"Screenshot evidence directory not found: {relative_dir}")
    metadata_path = _repo_path(
        root,
        f"{relative_dir}/evidence.json",
        "Screenshot evidence metadata",
        f"{evidence_root}/",
    )
    metadata = _load_json(metadata_path, "Screenshot evidence metadata")
    _reject_unknown(metadata, {"schemaVersion", "featureId", "runId", "sourceCommit"}, "Screenshot evidence metadata")
    expected = {
        "schemaVersion": 1,
        "featureId": feature_id,
        "runId": run_id,
        "sourceCommit": source_commit,
    }
    if metadata != expected:
        raise ScreenshotValidationError("Screenshot evidence metadata does not match Feature run/commit")
    return evidence_dir


def validate_plan(
    path: Path,
    root: Path,
    structure_only: bool = False,
    expected_feature: str | None = None,
    evidence_run_id: str | None = None,
    source_commit: str | None = None,
    bundle_evidence: bool = False,
) -> dict[str, Any]:
    root = root.resolve()
    lexical_path = path if path.is_absolute() else root / path
    try:
        relative_path = lexical_path.relative_to(root).as_posix()
    except ValueError as error:
        # macOS exposes /var through /private/var. Canonicalize only the parent
        # so the final Plan symlink remains visible to _repo_path.
        canonical_parent_path = lexical_path.parent.resolve() / lexical_path.name
        try:
            relative_path = canonical_parent_path.relative_to(root).as_posix()
        except ValueError:
            raise ScreenshotValidationError(
                f"Screenshot Plan escapes repository: {path}"
            ) from error
    bundle_match = re.fullmatch(
        r"docs/harness/features/([a-z0-9][a-z0-9-]*)/screenshot-plan\.json",
        relative_path,
    )
    plan_prefix = (
        f"docs/harness/features/{bundle_match.group(1)}/"
        if bundle_match
        else "docs/harness/screenshot-plans/"
    )
    path = _repo_path(root, relative_path, "Screenshot Plan", plan_prefix)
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
    screenshot_names: set[str] = set()
    hierarchy_names: set[str] = set()
    for index, raw in enumerate(raw_scenarios):
        scenario = _validate_scenario(raw, index, set(profiles))
        if scenario["id"] in scenario_ids:
            raise ScreenshotValidationError(f"Duplicate Scenario ID: {scenario['id']}")
        scenario_ids.add(scenario["id"])
        used_profiles.add(scenario["deviceProfile"])
        if scenario["screenshot"] in screenshot_names:
            raise ScreenshotValidationError(
                f"Screenshot filename is reused across Scenarios: {scenario['screenshot']}"
            )
        if scenario["hierarchy"] in hierarchy_names:
            raise ScreenshotValidationError(
                f"Hierarchy filename is reused across Scenarios: {scenario['hierarchy']}"
            )
        screenshot_names.add(scenario["screenshot"])
        hierarchy_names.add(scenario["hierarchy"])
        scenarios.append(scenario)
    unused = sorted(set(profiles).difference(used_profiles))
    if unused:
        raise ScreenshotValidationError(f"Device Profile has no Scenario: {unused[0]}")
    if not structure_only:
        if evidence_run_id is None or source_commit is None:
            raise ScreenshotValidationError(
                "Evidence validation requires run ID and source commit binding"
            )
        evidence_dir = _validate_evidence_binding(
            root,
            feature_id,
            evidence_run_id,
            source_commit,
            bundle_evidence or bundle_match is not None,
        )
        for scenario in scenarios:
            _validate_evidence(
                scenario, profiles[scenario["deviceProfile"]], evidence_dir
            )
    return {
        "featureId": feature_id,
        "profilesValidated": len(profiles),
        "scenariosValidated": len(scenarios),
        "mode": "structure" if structure_only else "evidence",
    }


def validate_manifests(directory: Path, root: Path, structure_only: bool) -> dict[str, Any]:
    validated = 0
    ui_features = 0
    paths = sorted(directory.glob("*.json")) + sorted(directory.glob("*/manifest.json"))
    feature_paths: dict[str, Path] = {}
    for path in paths:
        feature_id = path.stem if path.name != "manifest.json" else path.parent.name
        if feature_id in feature_paths:
            raise ScreenshotValidationError(
                f"Duplicate Feature Manifest for {feature_id}: "
                f"{feature_paths[feature_id]} and {path}"
            )
        feature_paths[feature_id] = path
    for path in paths:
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
    plan_parser.add_argument("--run-id")
    plan_parser.add_argument("--source-commit")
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
            result = validate_plan(
                args.plan,
                args.root.resolve(),
                args.structure_only,
                evidence_run_id=args.run_id,
                source_commit=args.source_commit,
            )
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
