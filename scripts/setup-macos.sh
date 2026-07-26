#!/usr/bin/env bash
set -euo pipefail

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
readonly VERSION_CATALOG="$PROJECT_ROOT/gradle/libs.versions.toml"
readonly LOCAL_PROPERTIES="$PROJECT_ROOT/local.properties"

CHECK_ONLY=false
SKIP_BUILD=false
ASSUME_YES=false

usage() {
  cat <<'EOF'
用法：./scripts/setup-macos.sh [选项]

为 Liora 配置 macOS 命令行开发环境，并默认执行一次 Debug 构建。

选项：
  --check       只检查环境；不安装、不写文件、不构建
  --skip-build  完成环境配置，但不执行 Gradle 构建
  --yes         自动同意工具安装和 Android SDK License
  -h, --help    显示帮助
EOF
}

info() {
  printf '\n==> %s\n' "$1"
}

warn() {
  printf '警告：%s\n' "$1" >&2
}

fail() {
  printf '错误：%s\n' "$1" >&2
  exit 1
}

confirm() {
  local prompt="$1"
  if [[ "$ASSUME_YES" == true ]]; then
    return 0
  fi
  if [[ ! -t 0 ]]; then
    fail "$prompt；非交互运行时请追加 --yes。"
  fi
  local answer
  read -r -p "$prompt [Y/n] " answer
  [[ -z "$answer" || "$answer" == "y" || "$answer" == "Y" ]]
}

catalog_version() {
  local key="$1"
  local fallback="$2"
  local value
  value="$(awk -F '"' -v key="$key" '$1 ~ "^[[:space:]]*" key "[[:space:]]*=" { print $2; exit }' "$VERSION_CATALOG")"
  printf '%s\n' "${value:-$fallback}"
}

java_major_version() {
  local java_command="$1"
  "$java_command" -version 2>&1 \
    | awk -F '"' '/version/ { split($2, parts, "."); if (parts[1] == "1") print parts[2]; else print parts[1]; exit }'
}

find_java_17_home() {
  local candidate=""
  local brew_command=""
  if [[ -n "${JAVA_HOME:-}" && -x "$JAVA_HOME/bin/java" ]] \
      && [[ "$(java_major_version "$JAVA_HOME/bin/java")" == "17" ]]; then
    printf '%s\n' "$JAVA_HOME"
    return 0
  fi

  if [[ -x /usr/libexec/java_home ]]; then
    candidate="$(/usr/libexec/java_home -v 17 2>/dev/null || true)"
    if [[ -n "$candidate" && -x "$candidate/bin/java" ]] \
        && [[ "$(java_major_version "$candidate/bin/java")" == "17" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  fi

  brew_command="$(find_brew || true)"
  if [[ -n "$brew_command" ]]; then
    candidate="$("$brew_command" --prefix openjdk@17 2>/dev/null || true)"
    if [[ -x "$candidate/libexec/openjdk.jdk/Contents/Home/bin/java" ]]; then
      printf '%s\n' "$candidate/libexec/openjdk.jdk/Contents/Home"
      return 0
    fi
  fi
  return 1
}

find_brew() {
  if [[ -n "${LIORA_SETUP_BREW:-}" && -x "$LIORA_SETUP_BREW" ]]; then
    printf '%s\n' "$LIORA_SETUP_BREW"
    return 0
  fi
  if command -v brew >/dev/null 2>&1; then
    command -v brew
    return 0
  fi
  local candidate
  for candidate in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [[ -x "$candidate" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

ensure_brew() {
  local brew_command
  brew_command="$(find_brew || true)"
  if [[ -n "$brew_command" ]]; then
    eval "$("$brew_command" shellenv)"
    return 0
  fi
  [[ "$CHECK_ONLY" == false ]] || return 1
  confirm "未找到 Homebrew，是否运行 Homebrew 官方安装器？" \
    || fail "用户取消安装 Homebrew。"
  command -v curl >/dev/null 2>&1 || fail "安装 Homebrew 需要 curl。"
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  brew_command="$(find_brew || true)"
  [[ -n "$brew_command" ]] || fail "Homebrew 已运行安装，但当前进程仍无法找到 brew。"
  eval "$("$brew_command" shellenv)"
}

sdk_root_from_local_properties() {
  [[ -f "$LOCAL_PROPERTIES" ]] || return 1
  sed -n 's/^sdk\.dir=//p' "$LOCAL_PROPERTIES" | tail -1
}

resolve_sdk_root() {
  local local_sdk=""
  local_sdk="$(sdk_root_from_local_properties || true)"
  if [[ -n "${ANDROID_SDK_ROOT:-}" ]]; then
    printf '%s\n' "$ANDROID_SDK_ROOT"
  elif [[ -n "${ANDROID_HOME:-}" ]]; then
    printf '%s\n' "$ANDROID_HOME"
  elif [[ -n "$local_sdk" ]]; then
    printf '%s\n' "$local_sdk"
  else
    printf '%s\n' "$HOME/Library/Android/sdk"
  fi
}

find_sdkmanager() {
  local sdk_root="$1"
  local candidate
  local brew_command=""
  if command -v sdkmanager >/dev/null 2>&1; then
    command -v sdkmanager
    return 0
  fi
  for candidate in \
    "$sdk_root/cmdline-tools/latest/bin/sdkmanager" \
    "$sdk_root/cmdline-tools/bin/sdkmanager"; do
    if [[ -x "$candidate" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  brew_command="$(find_brew || true)"
  if [[ -n "$brew_command" ]]; then
    local brew_prefix
    brew_prefix="$("$brew_command" --prefix 2>/dev/null || true)"
    candidate="$brew_prefix/share/android-commandlinetools/cmdline-tools/latest/bin/sdkmanager"
    if [[ -x "$candidate" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  fi
  return 1
}

write_sdk_dir() {
  local sdk_root="$1"
  local temp_file
  temp_file="$(mktemp "${LOCAL_PROPERTIES}.tmp.XXXXXX")"
  if [[ -f "$LOCAL_PROPERTIES" ]]; then
    awk '!/^sdk\.dir=/' "$LOCAL_PROPERTIES" > "$temp_file"
  fi
  printf 'sdk.dir=%s\n' "$sdk_root" >> "$temp_file"
  mv "$temp_file" "$LOCAL_PROPERTIES"
}

property_is_set() {
  local property="$1"
  local file="$2"
  [[ -f "$file" ]] && awk -F '=' -v key="$property" \
    '$1 == key { sub(/^[^=]*=/, ""); if (length($0) > 0) found=1 } END { exit(found ? 0 : 1) }' "$file"
}

report_api_key() {
  local property="$1"
  local gradle_properties="$HOME/.gradle/gradle.properties"
  if [[ -n "${!property:-}" ]] \
      || property_is_set "$property" "$LOCAL_PROPERTIES" \
      || property_is_set "$property" "$gradle_properties"; then
    printf '✓ %s 已在本机配置（不会显示值）。\n' "$property"
    return 0
  fi

  warn "$property 尚未配置。请向仓库维护人索取 API Key。"
  printf '  获得后只写入本机文件：%s\n' "$LOCAL_PROPERTIES"
  printf '  示例：%s=<向仓库维护人索取的值>\n' "$property"
  printf '  不要把 API Key 写入源码、资源文件或提交到 Git。\n'
}

check_environment() {
  local compile_sdk="$1"
  local build_tools="$2"
  local sdk_root="$3"
  local failures=0
  local java_home=""

  info "检查 Liora macOS 开发环境"
  java_home="$(find_java_17_home || true)"
  if [[ -n "$java_home" ]]; then
    printf '✓ JDK 17: %s\n' "$java_home"
  else
    warn "未找到 JDK 17。"
    failures=$((failures + 1))
  fi
  if find_sdkmanager "$sdk_root" >/dev/null 2>&1; then
    printf '✓ Android Command-line Tools\n'
  else
    warn "未找到 sdkmanager。"
    failures=$((failures + 1))
  fi
  if [[ -d "$sdk_root/platforms/android-$compile_sdk" ]]; then
    printf '✓ Android Platform %s\n' "$compile_sdk"
  else
    warn "缺少 Android Platform $compile_sdk。"
    failures=$((failures + 1))
  fi
  if [[ -d "$sdk_root/build-tools/$build_tools" ]]; then
    printf '✓ Android Build Tools %s\n' "$build_tools"
  else
    warn "缺少 Android Build Tools $build_tools。"
    failures=$((failures + 1))
  fi
  if [[ -x "$sdk_root/platform-tools/adb" ]]; then
    printf '✓ Android Platform Tools\n'
  else
    warn "缺少 Android Platform Tools。"
    failures=$((failures + 1))
  fi
  report_api_key "DEEPSEEK_API_KEY"
  report_api_key "NANOBANANA_API_KEY"
  [[ "$failures" -eq 0 ]] || fail "环境检查发现 $failures 项缺失，请运行 ./scripts/setup-macos.sh。"
  printf '\n环境检查通过。\n'
}

for argument in "$@"; do
  case "$argument" in
    --check) CHECK_ONLY=true ;;
    --skip-build) SKIP_BUILD=true ;;
    --yes) ASSUME_YES=true ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; fail "未知参数：$argument" ;;
  esac
done

[[ "${LIORA_SETUP_OS:-$(uname -s)}" == "Darwin" ]] \
  || fail "此脚本仅支持 macOS。"
[[ -f "$VERSION_CATALOG" ]] || fail "找不到版本目录：$VERSION_CATALOG"

readonly COMPILE_SDK="$(catalog_version androidCompileSdk 35)"
readonly BUILD_TOOLS="$(catalog_version androidBuildTools "$COMPILE_SDK.0.0")"
readonly SDK_ROOT="$(resolve_sdk_root)"

if [[ "$CHECK_ONLY" == true ]]; then
  check_environment "$COMPILE_SDK" "$BUILD_TOOLS" "$SDK_ROOT"
  exit 0
fi

info "准备 Homebrew"
ensure_brew

JAVA_17_HOME="$(find_java_17_home || true)"
if [[ -z "$JAVA_17_HOME" ]]; then
  info "安装 JDK 17"
  confirm "将通过 Homebrew 安装 openjdk@17，是否继续？" \
    || fail "用户取消安装 JDK 17。"
  brew install openjdk@17
  JAVA_17_HOME="$(find_java_17_home || true)"
fi
[[ -n "$JAVA_17_HOME" ]] || fail "openjdk@17 安装后仍无法定位 JDK 17。"
export JAVA_HOME="$JAVA_17_HOME"
export PATH="$JAVA_HOME/bin:$PATH"

SDKMANAGER="$(find_sdkmanager "$SDK_ROOT" || true)"
if [[ -z "$SDKMANAGER" ]]; then
  info "安装 Android Command-line Tools"
  confirm "将通过 Homebrew 安装 Android Command-line Tools，是否继续？" \
    || fail "用户取消安装 Android Command-line Tools。"
  brew install --cask android-commandlinetools
  SDKMANAGER="$(find_sdkmanager "$SDK_ROOT" || true)"
fi
[[ -n "$SDKMANAGER" ]] || fail "安装后仍无法定位 sdkmanager。"

mkdir -p "$SDK_ROOT"
info "接受 Android SDK License"
if [[ "$ASSUME_YES" == false ]]; then
  printf 'Android SDK License 将由 sdkmanager 逐项显示，请按提示确认。\n'
  "$SDKMANAGER" --sdk_root="$SDK_ROOT" --licenses
else
  set +o pipefail
  yes | "$SDKMANAGER" --sdk_root="$SDK_ROOT" --licenses >/dev/null
  license_status="${PIPESTATUS[1]}"
  set -o pipefail
  [[ "$license_status" -eq 0 ]] || fail "Android SDK License 接受失败。"
fi

info "安装 Android SDK $COMPILE_SDK"
"$SDKMANAGER" --sdk_root="$SDK_ROOT" \
  "platform-tools" \
  "platforms;android-$COMPILE_SDK" \
  "build-tools;$BUILD_TOOLS"

write_sdk_dir "$SDK_ROOT"
export ANDROID_SDK_ROOT="$SDK_ROOT"
export ANDROID_HOME="$SDK_ROOT"
export PATH="$SDK_ROOT/platform-tools:$PATH"

info "检查 API Key"
report_api_key "DEEPSEEK_API_KEY"
report_api_key "NANOBANANA_API_KEY"

if [[ "$SKIP_BUILD" == false ]]; then
  info "构建 Debug APK"
  (cd "$PROJECT_ROOT" && ./gradlew :app:assembleDebug)
else
  info "已按要求跳过 Gradle 构建"
fi

cat <<EOF

配置完成。
- Android SDK: $SDK_ROOT
- JDK 17: $JAVA_HOME
- 构建命令: ./gradlew :app:assembleDebug
- APK: app/build/outputs/apk/debug/app-debug.apk

以后可运行 ./scripts/setup-macos.sh --check 检查环境。
EOF
