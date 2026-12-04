#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SDK_DIR="$SCRIPT_DIR/.sdk"
ANDROID_DIR="$SDK_DIR/android-34"
ANDROID_JAR="$ANDROID_DIR/android.jar"
R8_JAR="$SDK_DIR/r8.jar"

PLATFORM_URL="https://dl.google.com/android/repository/platform-34-ext12_r01.zip"
R8_URL="https://dl.google.com/dl/android/maven2/com/android/tools/r8/8.7.18/r8-8.7.18.jar"

mkdir -p "$ANDROID_DIR"

is_valid_zip() {
  local f="$1"
  [[ -s "$f" ]] && python3 -m zipfile -t "$f" >/dev/null 2>&1
}

if ! is_valid_zip "$ANDROID_JAR"; then
  echo "Fetching Android API 34 platform SDK..."
  TMP_ZIP="$SDK_DIR/platform-34.zip.tmp"
  rm -f "$TMP_ZIP" "${ANDROID_JAR}.tmp"
  curl -fSL --retry 3 --retry-delay 2 -o "$TMP_ZIP" "$PLATFORM_URL"

  python3 - "$TMP_ZIP" "${ANDROID_JAR}.tmp" <<'PY'
import sys
import zipfile

zip_path, out_path = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(zip_path, "r") as zf:
    candidates = [
        name for name in zf.namelist()
        if name.endswith("/android.jar") or name == "android.jar"
    ]
    if not candidates:
        raise RuntimeError("No android.jar found inside platform archive")
    target = candidates[0]
    with zf.open(target, "r") as src, open(out_path, "wb") as dst:
        while True:
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            dst.write(chunk)
print(f"Extracted {target} -> {out_path}")
PY

  rm -f "$TMP_ZIP"
  if ! is_valid_zip "${ANDROID_JAR}.tmp"; then
    rm -f "${ANDROID_JAR}.tmp"
    echo "ERROR: Extracted android.jar failed ZIP validation" >&2
    exit 1
  fi
  mv -f "${ANDROID_JAR}.tmp" "$ANDROID_JAR"
else
  echo "Using cached $ANDROID_JAR"
fi

if ! is_valid_zip "$R8_JAR"; then
  echo "Fetching R8/D8 compiler..."
  rm -f "${R8_JAR}.tmp"
  curl -fSL --retry 3 --retry-delay 2 -o "${R8_JAR}.tmp" "$R8_URL"
  if ! is_valid_zip "${R8_JAR}.tmp"; then
    rm -f "${R8_JAR}.tmp"
    echo "ERROR: Downloaded r8.jar failed ZIP validation" >&2
    exit 1
  fi
  mv -f "${R8_JAR}.tmp" "$R8_JAR"
else
  echo "Using cached $R8_JAR"
fi

if ! is_valid_zip "$ANDROID_JAR" || ! is_valid_zip "$R8_JAR"; then
  echo "ERROR: SDK artifacts failed final validation" >&2
  exit 1
fi

echo "SDK ready: $ANDROID_JAR ($(wc -c < "$ANDROID_JAR") bytes), $R8_JAR ($(wc -c < "$R8_JAR") bytes)"
