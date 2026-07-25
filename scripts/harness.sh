#!/usr/bin/env bash
set -euo pipefail

TASK="${1:-unit}"
ANDROID_STUDIO_JBR="/Applications/Android Studio.app/Contents/jbr/Contents/Home"

if [[ -z "${JAVA_HOME:-}" && -x "$ANDROID_STUDIO_JBR/bin/java" ]]; then
  export JAVA_HOME="$ANDROID_STUDIO_JBR"
fi

case "$TASK" in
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
    echo "Usage: scripts/harness.sh [unit|android|build|all]"
    exit 1
    ;;
esac
