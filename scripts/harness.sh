#!/usr/bin/env bash
set -euo pipefail

TASK="${1:-unit}"
ANDROID_STUDIO_JBR="/Applications/Android Studio.app/Contents/jbr/Contents/Home"

if [[ -z "${JAVA_HOME:-}" && -x "$ANDROID_STUDIO_JBR/bin/java" ]]; then
  export JAVA_HOME="$ANDROID_STUDIO_JBR"
fi

run_protocol() {
  local required_files=(
    "HARNESS.md"
    "docs/harness/workflow.md"
    "docs/harness/roles.md"
    "docs/harness/contracts.md"
    "docs/harness/artifacts.md"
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

  python3 - <<'PY'
import json
from pathlib import Path

required_keys = {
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
feature_paths = sorted(Path("docs/harness/features").glob("*.json"))
if not feature_paths:
    raise SystemExit("No Feature Manifest found")

for path in feature_paths:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"Invalid Feature Manifest {path}: {error}")

    missing = sorted(required_keys.difference(manifest))
    if missing:
        raise SystemExit(
            f"Feature Manifest {path} is missing required keys: {', '.join(missing)}"
        )
PY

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

case "$TASK" in
  protocol)
    run_protocol
    ;;
  unit)
    ./gradlew testDebugUnitTest
    ;;
  android)
    ./gradlew connectedDebugAndroidTest
    ;;
  build)
    ./gradlew assembleDebug
    ;;
  all)
    ./gradlew testDebugUnitTest assembleDebug connectedDebugAndroidTest
    ;;
  *)
    echo "Usage: scripts/harness.sh [protocol|unit|android|build|all]"
    exit 1
    ;;
esac
