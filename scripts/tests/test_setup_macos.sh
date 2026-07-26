#!/usr/bin/env bash
set -euo pipefail

readonly SOURCE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly TEMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/liora-setup-test.XXXXXX")"
trap 'rm -rf "$TEMP_ROOT"' EXIT

readonly TEST_REPO="$TEMP_ROOT/repo"
readonly TEST_HOME="$TEMP_ROOT/home"
readonly FAKE_BIN="$TEMP_ROOT/bin"
readonly FAKE_JAVA_HOME="$TEMP_ROOT/jdk17"
readonly FAKE_JAVA_PREFIX="$TEMP_ROOT/java-prefix"
readonly FAKE_BREW_PREFIX="$TEMP_ROOT/homebrew"
readonly COMMAND_LOG="$TEMP_ROOT/commands.log"

mkdir -p "$TEST_REPO/scripts" "$TEST_REPO/gradle" "$TEST_HOME" "$FAKE_BIN" \
  "$FAKE_JAVA_HOME/bin" "$FAKE_JAVA_PREFIX/libexec/openjdk.jdk/Contents/Home/bin" \
  "$FAKE_BREW_PREFIX/share/android-commandlinetools/cmdline-tools/latest/bin"
cp "$SOURCE_ROOT/scripts/setup-macos.sh" "$TEST_REPO/scripts/setup-macos.sh"
chmod +x "$TEST_REPO/scripts/setup-macos.sh"

cat > "$TEST_REPO/gradle/libs.versions.toml" <<'EOF'
[versions]
androidCompileSdk = "35"
androidMinSdk = "23"
androidTargetSdk = "35"
EOF

cat > "$TEST_REPO/local.properties" <<'EOF'
KEEP_ME=unchanged
sdk.dir=/old/sdk
EOF

cat > "$FAKE_JAVA_HOME/bin/java" <<'EOF'
#!/usr/bin/env bash
echo 'openjdk version "17.0.12"' >&2
EOF
chmod +x "$FAKE_JAVA_HOME/bin/java"
cp "$FAKE_JAVA_HOME/bin/java" \
  "$FAKE_JAVA_PREFIX/libexec/openjdk.jdk/Contents/Home/bin/java"

cat > "$FAKE_BIN/brew" <<'EOF'
#!/usr/bin/env bash
case "${1:-}" in
  shellenv) exit 0 ;;
  --prefix)
    if [[ "${2:-}" == "openjdk@17" ]]; then
      printf '%s\n' "${FAKE_JAVA_PREFIX:?}"
    else
      printf '%s\n' "${FAKE_BREW_PREFIX:?}"
    fi
    ;;
  install)
    printf 'brew %s\n' "$*" >> "${COMMAND_LOG:?}"
    ;;
  *) exit 0 ;;
esac
EOF
chmod +x "$FAKE_BIN/brew"

cat > "$FAKE_BIN/sdkmanager" <<'EOF'
#!/usr/bin/env bash
printf 'sdkmanager %s\n' "$*" >> "${COMMAND_LOG:?}"
sdk_root=""
for argument in "$@"; do
  case "$argument" in
    --sdk_root=*) sdk_root="${argument#--sdk_root=}" ;;
  esac
done
if [[ "$*" != *"--licenses"* ]]; then
  mkdir -p "$sdk_root/platforms/android-35" "$sdk_root/build-tools/35.0.0" \
    "$sdk_root/platform-tools"
  cp "${FAKE_ADB_SOURCE:?}" "$sdk_root/platform-tools/adb"
  chmod +x "$sdk_root/platform-tools/adb"
fi
EOF
chmod +x "$FAKE_BIN/sdkmanager"
cp "$FAKE_BIN/sdkmanager" \
  "$FAKE_BREW_PREFIX/share/android-commandlinetools/cmdline-tools/latest/bin/sdkmanager"

cat > "$FAKE_BIN/adb-source" <<'EOF'
#!/usr/bin/env bash
exit 0
EOF
chmod +x "$FAKE_BIN/adb-source"

cat > "$TEST_REPO/gradlew" <<'EOF'
#!/usr/bin/env bash
printf 'gradlew %s\n' "$*" >> "${COMMAND_LOG:?}"
EOF
chmod +x "$TEST_REPO/gradlew"

export HOME="$TEST_HOME"
export PATH="$FAKE_BIN:/usr/bin:/bin:/usr/sbin:/sbin"
export JAVA_HOME="$FAKE_JAVA_HOME"
export FAKE_JAVA_PREFIX
export FAKE_BREW_PREFIX
export FAKE_ADB_SOURCE="$FAKE_BIN/adb-source"
export COMMAND_LOG
export LIORA_SETUP_OS=Darwin
export ANDROID_SDK_ROOT="$TEST_HOME/Library/Android/sdk"
export ANDROID_HOME="$ANDROID_SDK_ROOT"
unset DEEPSEEK_API_KEY NANOBANANA_API_KEY

output="$($TEST_REPO/scripts/setup-macos.sh --yes 2>&1)"

grep -Fq 'KEEP_ME=unchanged' "$TEST_REPO/local.properties"
grep -Fq "sdk.dir=$TEST_HOME/Library/Android/sdk" "$TEST_REPO/local.properties"
[[ "$(grep -c '^sdk.dir=' "$TEST_REPO/local.properties")" -eq 1 ]]
grep -Fq 'sdkmanager --sdk_root=' "$COMMAND_LOG"
grep -Fq 'platform-tools platforms;android-35 build-tools;35.0.0' "$COMMAND_LOG"
grep -Fq 'gradlew :app:assembleDebug' "$COMMAND_LOG"
grep -Fq '请向仓库维护人索取 API Key' <<< "$output"
! grep -Fq 'KEEP_ME=unchanged' <<< "$output"

before_properties="$(cksum "$TEST_REPO/local.properties")"
: > "$COMMAND_LOG"
readonly SENTINEL_API_KEY='sentinel-key-must-not-appear'
export DEEPSEEK_API_KEY="$SENTINEL_API_KEY"
check_output="$(env \
  PATH="/usr/bin:/bin:/usr/sbin:/sbin" \
  JAVA_HOME= \
  LIORA_SETUP_BREW="$FAKE_BIN/brew" \
  "$TEST_REPO/scripts/setup-macos.sh" --check 2>&1)"
after_properties="$(cksum "$TEST_REPO/local.properties")"
[[ "$before_properties" == "$after_properties" ]]
[[ ! -s "$COMMAND_LOG" ]]
grep -Fq '环境检查通过' <<< "$check_output"
grep -Fq 'DEEPSEEK_API_KEY 已在本机配置' <<< "$check_output"
! grep -Fq "$SENTINEL_API_KEY" <<< "$check_output"

: > "$COMMAND_LOG"
skip_output="$($TEST_REPO/scripts/setup-macos.sh --yes --skip-build 2>&1)"
! grep -Fq 'gradlew ' "$COMMAND_LOG"
grep -Fq '已按要求跳过 Gradle 构建' <<< "$skip_output"

if LIORA_SETUP_OS=Linux "$TEST_REPO/scripts/setup-macos.sh" --check > "$TEMP_ROOT/linux.out" 2>&1; then
  echo 'Expected non-macOS check to fail.' >&2
  exit 1
fi
grep -Fq '此脚本仅支持 macOS' "$TEMP_ROOT/linux.out"

if "$TEST_REPO/scripts/setup-macos.sh" --unknown > "$TEMP_ROOT/unknown.out" 2>&1; then
  echo 'Expected unknown option to fail.' >&2
  exit 1
fi
grep -Fq '未知参数' "$TEMP_ROOT/unknown.out"

printf 'setup-macos tests passed.\n'
