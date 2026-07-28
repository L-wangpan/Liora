#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

SCRIPT_DIRECTORY="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
REPOSITORY_ROOT="$(cd -- "$SCRIPT_DIRECTORY/.." && pwd -P)"
cd "$REPOSITORY_ROOT"

TASK="${1:-unit}"
ANDROID_STUDIO_JBR="/Applications/Android Studio.app/Contents/jbr/Contents/Home"

if [[ -z "${JAVA_HOME:-}" && -x "$ANDROID_STUDIO_JBR/bin/java" ]]; then
  export JAVA_HOME="$ANDROID_STUDIO_JBR"
fi

resolve_manifest_path() {
  local feature_id="$1"
  python3 - "$feature_id" <<'PY'
import sys
from pathlib import Path
from scripts.harness_scheduler import HarnessError, find_manifest_path

try:
    print(find_manifest_path(Path("docs/harness/features"), sys.argv[1]))
except HarnessError as error:
    raise SystemExit(str(error))
PY
}

run_protocol() {
  local required_files=(
    "HARNESS.md"
    "docs/harness/workflow.md"
    "docs/harness/roles.md"
    "docs/harness/contracts.md"
    "docs/harness/artifacts.md"
    "docs/harness/policy.json"
    "docs/harness/architecture/android-architecture.md"
    "docs/harness/review-checklist.md"
  )
  local required_file
  for required_file in "${required_files[@]}"; do
    if [[ ! -f "$required_file" ]]; then
      echo "Missing Harness file: $required_file" >&2
      return 1
    fi
  done

  python3 scripts/harness_control.py validate-policy --root "$REPOSITORY_ROOT"

  python3 scripts/harness_scheduler.py validate-all docs/harness/features
  python3 scripts/screenshot_validator.py validate-manifests \
    docs/harness/features --structure-only

  local baseline="docs/harness/architecture/android-architecture.md"
  local checklist="docs/harness/review-checklist.md"
  local rule_pattern='`(ANDROID|RES|CONST|KOTLIN|MVI|FLOW|COROUTINE)-[0-9]{3}`'
  local rule

  while IFS= read -r rule; do
    if ! grep -Fq "\`$rule\`" "$baseline"; then
      echo "Review Checklist references missing Baseline rule: $rule" >&2
      return 1
    fi
  done < <(grep -Eo "$rule_pattern" "$checklist" | tr -d '`' | sort -u)

  while IFS= read -r rule; do
    if ! grep -Fq "\`$rule\`" "$checklist"; then
      echo "Architecture Baseline rule is missing from Review Checklist: $rule" >&2
      return 1
    fi
  done < <(grep -Eo "$rule_pattern" "$baseline" | tr -d '`' | sort -u)

  echo "Harness protocol checks passed."
}

run_verify() {
  local feature_id="${1:-}"
  if (( $# > 0 )); then
    shift
  fi
  if [[ -z "$feature_id" ]]; then
    echo "Usage: scripts/harness.sh verify <feature> [--run-id <run-id>]" >&2
    return 1
  fi
  if [[ ! "$feature_id" =~ ^[a-z0-9]+([a-z0-9-]*[a-z0-9])?$ ]]; then
    echo "Invalid Feature ID: $feature_id" >&2
    return 1
  fi

  local flat_manifest="docs/harness/features/$feature_id.json"
  local bundle_manifest="docs/harness/features/$feature_id/manifest.json"
  local manifest_path=""
  if [[ -f "$flat_manifest" && -f "$bundle_manifest" ]]; then
    resolve_manifest_path "$feature_id" >/dev/null
    return 1
  elif [[ -f "$bundle_manifest" ]]; then
    manifest_path="$bundle_manifest"
  elif [[ -f "$flat_manifest" ]]; then
    manifest_path="$flat_manifest"
  fi

  local schema_version=""
  if [[ -n "$manifest_path" ]]; then
    schema_version="$(
      python3 - "$manifest_path" <<'PY'
import json
import sys
from pathlib import Path

manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
schema_version = manifest.get("schemaVersion")
if type(schema_version) is not int or schema_version not in {1, 2, 3}:
    raise SystemExit("schemaVersion must be integer 1, 2, or 3")
print(schema_version)
PY
    )"
  fi

  if [[ -z "$manifest_path" || "$schema_version" == "3" ]]; then
    if [[ ! -f "scripts/harness_control.py" ]]; then
      echo "schemaVersion 3 Verify requires scripts/harness_control.py" >&2
      return 1
    fi
    local control_args=(verify "$feature_id")
    if (( $# > 0 )); then
      control_args+=("$@")
    fi
    python3 scripts/harness_control.py "${control_args[@]}"
    return
  fi

  if [[ -z "$manifest_path" ]]; then
    manifest_path="$(resolve_manifest_path "$feature_id")" || return 1
  fi

  local manifest_data
  manifest_data="$(
    python3 - "$manifest_path" <<'PY'
import json
import sys
from pathlib import Path
from scripts.harness_scheduler import required_artifacts_for_manifest, validate_plan_document

path = Path(sys.argv[1])
manifest = json.loads(path.read_text(encoding="utf-8"))

expected_feature = path.parent.name if path.name == "manifest.json" else path.stem
if manifest.get("featureId") != expected_feature:
    raise SystemExit(
        f"Feature ID mismatch: expected {expected_feature}, found {manifest.get('featureId')}"
    )
if manifest.get("status") != "IMPLEMENTED":
    raise SystemExit(
        f"Feature {path.stem} must be IMPLEMENTED, found {manifest.get('status')}"
    )

implementation_commit = manifest.get("provenance", {}).get("implementationCommit")
if not implementation_commit:
    raise SystemExit(f"Feature {path.stem} has no implementationCommit")

try:
    required_artifacts = required_artifacts_for_manifest(manifest)
except ValueError as error:
    raise SystemExit(
        f"Feature {expected_feature} has invalid workflowProfile: {manifest.get('workflowProfile')}"
    ) from error

for artifact_name in required_artifacts:
    artifact_path = manifest.get("artifacts", {}).get(artifact_name)
    if not artifact_path or not Path(artifact_path).is_file():
        raise SystemExit(
            f"Feature {expected_feature} has missing {artifact_name} artifact: {artifact_path}"
        )
    if artifact_name == "plan":
        validate_plan_document(Path(artifact_path), Path("docs/harness/features"))

print(f"COMMIT\t{implementation_commit.lower()}")
for task in manifest.get("verification", {}).get("requiredHarnessTasks", []):
    print(f"TASK\t{task}")
for test_class in manifest.get("verification", {}).get("requiredTestClasses", []):
    print(f"TEST\t{test_class}")
PY
  )"

  local implementation_commit
  implementation_commit="$(printf '%s\n' "$manifest_data" | awk -F '\t' '$1 == "COMMIT" { print $2 }')"
  local current_commit
  current_commit="$(git rev-parse HEAD)"
  if [[ "$current_commit" != "$implementation_commit" ]]; then
    echo "Current HEAD $current_commit does not match implementationCommit $implementation_commit" >&2
    return 1
  fi

  # Do not trust a Feature-controlled task list before validating whether the
  # Feature is a UI change and therefore must run the screenshot Gate.
  python3 scripts/screenshot_validator.py validate-manifest "$manifest_path"

  local test_class
  while IFS= read -r test_class; do
    [[ -z "$test_class" ]] && continue
    local relative_test_path="${test_class//.//}.kt"
    if ! find . \
      \( -path "*/src/test/java/$relative_test_path" -o \
         -path "*/src/test/kotlin/$relative_test_path" -o \
         -path "*/src/androidTest/java/$relative_test_path" -o \
         -path "*/src/androidTest/kotlin/$relative_test_path" \) \
      -print -quit | grep -q .; then
      echo "Required test class source not found: $test_class" >&2
      return 1
    fi
  done < <(printf '%s\n' "$manifest_data" | awk -F '\t' '$1 == "TEST" { print $2 }')

  local required_task
  while IFS= read -r required_task; do
    [[ -z "$required_task" ]] && continue
    case "$required_task" in
      screenshot-test)
        "$0" screenshot-test "$feature_id"
        ;;
      protocol|unit|build|android|scheduler-test|screenshot-validator-test)
        "$0" "$required_task"
        ;;
      *)
        echo "Unsupported required Harness task: $required_task" >&2
        return 1
        ;;
    esac
  done < <(printf '%s\n' "$manifest_data" | awk -F '\t' '$1 == "TASK" { print $2 }')

  while IFS= read -r test_class; do
    [[ -z "$test_class" ]] && continue
    if ! find . -path "*/build/test-results/*/TEST-*.xml" -type f -print0 \
      | xargs -0 grep -Fq "classname=\"$test_class\""; then
      echo "Required test class has no execution evidence: $test_class" >&2
      return 1
    fi
  done < <(printf '%s\n' "$manifest_data" | awk -F '\t' '$1 == "TEST" { print $2 }')

  echo "Feature verification passed: $feature_id @ $implementation_commit"
}

case "$TASK" in
  protocol)
    run_protocol
    ;;
  unit)
    fresh_args=()
    if [[ "${HARNESS_FRESH_TESTS:-0}" == "1" ]]; then
      fresh_args+=(--rerun-tasks)
    fi
    if [[ -n "${HARNESS_TEST_FILTER:-}" ]]; then
      for test_class in ${HARNESS_TEST_FILTER}; do
        fresh_args+=(--tests "$test_class")
      done
    fi
    ./gradlew testDebugUnitTest "${fresh_args[@]}"
    ;;
  android)
    fresh_args=()
    if [[ "${HARNESS_FRESH_TESTS:-0}" == "1" ]]; then
      fresh_args+=(--rerun-tasks)
    fi
    if [[ -n "${HARNESS_TEST_FILTER:-}" ]]; then
      for test_class in ${HARNESS_TEST_FILTER}; do
        fresh_args+=(--tests "$test_class")
      done
    fi
    ./gradlew connectedDebugAndroidTest "${fresh_args[@]}"
    ;;
  build)
    ./gradlew assembleDebug
    ;;
  all)
    ./gradlew testDebugUnitTest assembleDebug connectedDebugAndroidTest
    ;;
  verify)
    run_verify "${@:2}"
    ;;
  scheduler-test)
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.tests.test_harness_scheduler
    ;;
  screenshot-validator-test)
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.tests.test_screenshot_validator
    ;;
  control-test)
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.tests.test_harness_control
    ;;
  validate-feature|transition|complete|doctor|validate-policy)
    control_args=("$TASK")
    if (( $# > 1 )); then
      control_args+=("${@:2}")
    fi
    control_args+=(--root "$REPOSITORY_ROOT")
    python3 scripts/harness_control.py "${control_args[@]}"
    ;;
  ci-validate)
    base_commit="${2:-}"
    head_commit="${3:-}"
    if [[ -z "$base_commit" || -z "$head_commit" ]]; then
      echo "Usage: scripts/harness.sh ci-validate <base-commit> <head-commit>" >&2
      exit 1
    fi
    control_args=(
      ci-validate
      --base "$base_commit"
      --head "$head_commit"
      --root "$REPOSITORY_ROOT"
    )
    python3 scripts/harness_control.py "${control_args[@]}"
    ;;
  verify-changed)
    base_commit="${2:-}"
    head_commit="${3:-}"
    if [[ -z "$base_commit" || -z "$head_commit" ]]; then
      echo "Usage: scripts/harness.sh verify-changed <base-commit> <head-commit>" >&2
      exit 1
    fi
    control_args=(
      verify-changed
      --base "$base_commit"
      --head "$head_commit"
      --root "$REPOSITORY_ROOT"
    )
    python3 scripts/harness_control.py "${control_args[@]}"
    ;;
  screenshot-test)
    feature_id="${2:-}"
    if [[ -z "$feature_id" ]]; then
      echo "Usage: scripts/harness.sh screenshot-test <feature>" >&2
      exit 1
    fi
    if [[ ! "$feature_id" =~ ^[a-z0-9]+([a-z0-9-]*[a-z0-9])?$ ]]; then
      echo "Invalid Feature ID: $feature_id" >&2
      exit 1
    fi
    manifest_path="$(resolve_manifest_path "$feature_id")"
    python3 scripts/screenshot_validator.py validate-manifest "$manifest_path"
    ;;
  schedule)
    feature_id="${2:-}"
    if [[ -z "$feature_id" ]]; then
      echo "Usage: scripts/harness.sh schedule <feature>" >&2
      exit 1
    fi
    if [[ ! "$feature_id" =~ ^[a-z0-9]+([a-z0-9-]*[a-z0-9])?$ ]]; then
      echo "Invalid Feature ID: $feature_id" >&2
      exit 1
    fi
    manifest_path="$(resolve_manifest_path "$feature_id")"
    python3 scripts/harness_scheduler.py schedule "$manifest_path"
    ;;
  quick-fix)
    feature_id="${2:-}"
    if [[ -z "$feature_id" ]]; then
      echo "Usage: scripts/harness.sh quick-fix <feature>" >&2
      echo "  Requires a FAST feature at CHANGE_READY with the code change committed as HEAD." >&2
      exit 1
    fi
    if [[ ! "$feature_id" =~ ^[a-z0-9]+([a-z0-9-]*[a-z0-9])?$ ]]; then
      echo "Invalid Feature ID: $feature_id" >&2
      exit 1
    fi
    manifest_path="$(resolve_manifest_path "$feature_id")"
    read -r qf_profile qf_status qf_review qf_revision < <(
      python3 - "$manifest_path" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
print(
    m.get("workflowProfile"),
    m.get("status"),
    str(m.get("control", {}).get("reviewRequired")).lower(),
    m.get("revision"),
)
PY
    )
    if [[ "$qf_profile" != "FAST" ]]; then
      echo "quick-fix only supports FAST features (found $qf_profile)" >&2
      exit 1
    fi
    if [[ "$qf_status" != "CHANGE_READY" ]]; then
      echo "quick-fix requires status CHANGE_READY (found $qf_status); commit the code change first" >&2
      exit 1
    fi
    qf_head="$(git rev-parse HEAD)"
    echo "[quick-fix] $feature_id: bind implementation @ ${qf_head:0:10}"
    python3 scripts/harness_control.py transition "$feature_id" IMPLEMENTED \
      --expected-status CHANGE_READY --expected-revision "$qf_revision" \
      --role harness-runner --implementation-commit "$qf_head" \
      --root "$REPOSITORY_ROOT" >/dev/null
    git add "$manifest_path"
    git commit -q -m "harness(quick-fix): bind $feature_id implementation"
    qf_run_id="$(date -u +%Y%m%dT%H%M%S)-quickfix"
    echo "[quick-fix] $feature_id: verify ($qf_run_id)"
    qf_out="$(python3 scripts/harness_control.py verify "$feature_id" --run-id "$qf_run_id" --root "$REPOSITORY_ROOT")"
    qf_verify_status="$(printf '%s' "$qf_out" | python3 -c 'import json,sys;print(json.load(sys.stdin)["status"])')"
    qf_evidence="docs/harness/features/$feature_id/evidence/runs/$qf_run_id.meta.json"
    git add "docs/harness/features/$feature_id/evidence/runs/$qf_run_id.md" "$qf_evidence"
    git commit -q -m "harness(quick-fix): record $feature_id verify"
    if [[ "$qf_verify_status" != "PASSED" ]]; then
      echo "[quick-fix] verify FAILED; feature left at IMPLEMENTED" >&2
      exit 1
    fi
    python3 scripts/harness_control.py transition "$feature_id" VERIFIED \
      --expected-status IMPLEMENTED --expected-revision "$qf_revision" \
      --role review --evidence "$qf_evidence" --root "$REPOSITORY_ROOT" >/dev/null
    git add "$manifest_path"
    git commit -q -m "harness(quick-fix): record $feature_id verify result"
    if [[ "$qf_review" == "true" ]]; then
      echo "[quick-fix] $feature_id at VERIFIED — reviewRequired=true, run an independent review before completing."
      exit 0
    fi
    python3 scripts/harness_control.py complete "$feature_id" \
      --expected-status VERIFIED --expected-revision "$qf_revision" \
      --root "$REPOSITORY_ROOT" >/dev/null
    git add "$manifest_path"
    git commit -q -m "harness(quick-fix): complete $feature_id"
    echo "[quick-fix] $feature_id -> DONE"
    ;;
  *)
    echo "Usage: scripts/harness.sh [protocol|unit|android|build|all|scheduler-test|screenshot-validator-test|control-test|screenshot-test <feature>|schedule <feature>|verify <feature> [--run-id RUN_ID]|validate-feature <feature> [--phase PHASE]|transition <feature> <target> ...|complete <feature> ...|doctor|ci-validate <base-commit> <head-commit>|verify-changed <base-commit> <head-commit>|quick-fix <feature>]"
    exit 1
    ;;
esac
