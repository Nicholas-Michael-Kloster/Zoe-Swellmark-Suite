#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
DIST_DIR="$REPO_DIR/dist"
OUT_APK="$DIST_DIR/ZoeAZA.apk"
SHARED_APK="/mnt/shared/Download/ZoeAZA.apk"
KEYSTORE="$SCRIPT_DIR/zoe-aza.keystore"

cd "$SCRIPT_DIR"

for tool in javac keytool aapt zipalign apksigner python3; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "ERROR: Missing required tool: $tool" >&2
    exit 1
  fi
done

if [[ ! -s ".sdk/android-34/android.jar" || ! -s ".sdk/r8.jar" ]]; then
  bash "$SCRIPT_DIR/fetch_sdk.sh"
fi

rm -rf build
mkdir -p build/gen build/classes build/dex "$DIST_DIR"

rm -rf assets/www
mkdir -p assets/www
cp -a "$REPO_DIR/static/." assets/www/

python3 "$SCRIPT_DIR/gen_icons.py"

aapt package -f -m \
  -J build/gen \
  -M AndroidManifest.xml \
  -S res \
  -A assets \
  -I .sdk/android-34/android.jar \
  -F build/app.unaligned.apk

javac -source 8 -target 8 -Xlint:-options -encoding UTF-8 \
  -bootclasspath .sdk/android-34/android.jar \
  -d build/classes \
  build/gen/com/zoe/aza/terminal/R.java \
  src/com/zoe/aza/terminal/MainActivity.java

java -cp .sdk/r8.jar com.android.tools.r8.D8 \
  --min-api 26 \
  --lib .sdk/android-34/android.jar \
  --output build/dex \
  $(find build/classes -name '*.class')

(cd build/dex && aapt add ../app.unaligned.apk classes.dex)

zipalign -f -p 4 build/app.unaligned.apk build/app.aligned.apk

if [[ ! -f "$KEYSTORE" ]]; then
  keytool -genkeypair -v \
    -keystore "$KEYSTORE" \
    -alias zoeaza \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000 \
    -storepass ZoeAzaTerminal2026 \
    -keypass ZoeAzaTerminal2026 \
    -dname "CN=Zoe AZA Terminal, OU=Creative Intelligence, O=NextOS, L=Local, ST=Android, C=US"
fi

apksigner sign \
  --ks "$KEYSTORE" \
  --ks-key-alias zoeaza \
  --ks-pass pass:ZoeAzaTerminal2026 \
  --key-pass pass:ZoeAzaTerminal2026 \
  --v1-signing-enabled true \
  --v2-signing-enabled true \
  --v3-signing-enabled true \
  --out "$OUT_APK" \
  build/app.aligned.apk

apksigner verify --verbose "$OUT_APK"

BADGING_OUT="$(aapt dump badging "$OUT_APK")"
echo "$BADGING_OUT" | grep -q "versionCode='3'" || { echo "ERROR: expected versionCode='3' in APK" >&2; exit 1; }
echo "$BADGING_OUT" | grep -q "versionName='2.2.0'" || { echo "ERROR: expected versionName='2.2.0' in APK" >&2; exit 1; }
aapt list "$OUT_APK" | grep -q "^res/xml/shortcuts.xml$" || { echo "ERROR: missing res/xml/shortcuts.xml in APK" >&2; exit 1; }

if [[ "$(id -u)" -eq 0 ]]; then
  /usr/bin/setpriv --reuid=droid --regid=users --init-groups /bin/bash -c "cp -f '$OUT_APK' '$SHARED_APK'"
else
  cp -f "$OUT_APK" "$SHARED_APK"
fi

echo "Built and distributed:"
sha256sum "$OUT_APK"
if [[ "$(id -u)" -eq 0 ]]; then
  /usr/bin/setpriv --reuid=droid --regid=users --init-groups /bin/bash -c "sha256sum '$SHARED_APK'"
else
  sha256sum "$SHARED_APK"
fi
