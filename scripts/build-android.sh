#!/bin/sh
# Build openOMSI for Android (arm64) as dist/android/openOMSI-<version>.apk: the game and
# its launcher in one app (NativeActivity + libopenomsi_game.so, see
# crates/omsi-app/src/android.rs). Needs Rust with the aarch64-linux-android target
# (rustup target add aarch64-linux-android), the Android SDK (platform 34+, build-tools,
# the NDK) and a JDK 17; see android/env.sh for where they are looked for.
#
#   scripts/build-android.sh            build the APK
#   scripts/build-android.sh install    ... and install it on the phone attached by USB (adb)
#   scripts/build-android.sh play       dist/android/openOMSI-<version>.aab for Google Play: no
#                                       updates of its own, no access to all files. Needs
#                                       BUNDLETOOL (bundletool's .jar) and the Android 16 platform
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
export PATH="$HOME/.cargo/bin:$PATH"
. android/env.sh
[ -x "$CC_aarch64_linux_android" ] || { echo "The Android NDK was not found (set ANDROID_NDK_HOME)." >&2; exit 1; }
[ -f "$ANDROID_JAR" ] || { echo "No Android platform in $ANDROID_HOME/platforms (sdkmanager \"platforms;android-35\")." >&2; exit 1; }
[ -x "$BUILD_TOOLS/aapt" ] || { echo "No build-tools in $ANDROID_HOME (sdkmanager \"build-tools;35.0.0\")." >&2; exit 1; }
version="${OPENOMSI_VERSION:-$(sh scripts/version.sh 2>/dev/null || echo 0.0.0)}"
export OPENOMSI_VERSION="$version"
# the version code: the commit count (each release one higher)
code=$(git rev-list --count HEAD 2>/dev/null || echo 1)
play=
if [ "${1:-}" = play ]; then
    play=1
    export OPENOMSI_STORE=1
    [ -f "${BUNDLETOOL:-}" ] || { echo "Set BUNDLETOOL to bundletool's .jar (https://github.com/google/bundletool/releases)." >&2; exit 1; }
fi
# a pull request's test build (OPENOMSI_PR=<number>) is an app of its own, "openOMSI PR #N":
# it installs beside the release without replacing it or being refused for its signing key,
# and shares the openOMSI folder (settings, content) with it
package=org.openomsi.game
label=openOMSI
if [ -n "${OPENOMSI_PR:-}" ]; then package=org.openomsi.game.pr; label="openOMSI PR #$OPENOMSI_PR"; fi
# Separate experimental package: it does not replace the ordinary Android build.
quest_probe=${OPENOMSI_QUEST_PROBE:-0}
quest_graphics=${OPENOMSI_QUEST_GRAPHICS:-0}
quest_interop=${OPENOMSI_QUEST_INTEROP:-0}
quest_present=${OPENOMSI_QUEST_PRESENT:-0}
if [ "$quest_present" = 1 ]; then quest_interop=1; fi
if [ "$quest_interop" = 1 ]; then quest_graphics=1; fi
quest_feature=quest-probe
quest_apk_prefix=openOMSI-Quest-Probe
if [ "$quest_graphics" = 1 ]; then
    quest_probe=1
    quest_feature=quest-graphics
    quest_apk_prefix=openOMSI-Quest-Graphics
fi
if [ "$quest_interop" = 1 ]; then
    quest_feature=quest-interop
    quest_apk_prefix=openOMSI-Quest-Interop
fi
if [ "$quest_present" = 1 ]; then
    quest_feature=quest-present
    quest_apk_prefix=openOMSI-Quest-Present
fi
if [ "$quest_probe" = 1 ]; then
    [ -z "$play" ] || { echo "Quest probe is not a Play build." >&2; exit 1; }
    command -v cmake >/dev/null || { echo "CMake is required for the OpenXR loader." >&2; exit 1; }
    # openxr-sys 0.14's CMake install target can resolve an empty Android
    # include directory to /openxr under CMake 4.5. Keep all installs local.
    OPENOMSI_REAL_CMAKE=$(command -v cmake)
    export OPENOMSI_REAL_CMAKE
    export CMAKE_aarch64_linux_android="$PWD/scripts/quest-cmake.sh"
    package=org.openomsi.questprobe
    label="openOMSI Quest Probe"
    if [ "$quest_graphics" = 1 ]; then
        package=org.openomsi.questgraphics
        label="openOMSI Quest Graphics"
    fi
    if [ "$quest_interop" = 1 ]; then
        package=org.openomsi.questinterop
        label="openOMSI Quest Interop"
    fi
    if [ "$quest_present" = 1 ]; then
        package=org.openomsi.questpresent
        label="openOMSI Quest VR Test"
    fi
fi
target=aarch64-linux-android
build=android/build
rm -rf "$build"
mkdir -p "$build/classes" "$build/apk/lib/arm64-v8a" dist/android

# --- generate the manifest before compiling Rust
sed -e "s/@VERSION_CODE@/$code/" -e "s/@VERSION_NAME@/$version/" -e "s/android:label=\"openOMSI\"/android:label=\"$label\"/"     android/AndroidManifest.xml > "$build/AndroidManifest.xml"
if [ "$quest_probe" = 1 ]; then
    # The static loader has no AAR manifest merger. Add standard Android loader visibility.
    # The projection diagnostic additionally declares an immersive activity.
    python3 - "$build/AndroidManifest.xml" "$package" "$quest_present" <<'QUEST_MANIFEST'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
s = p.read_text()
needle = "    <application"
assert s.count(needle) == 1
# A distinct application ID, but the compiled Java activity and receiver keep
# their original fully qualified names (no implicit package-relative classes).
assert sys.argv[2] in ("org.openomsi.questprobe", "org.openomsi.questgraphics", "org.openomsi.questinterop", "org.openomsi.questpresent")
s = s.replace('package="org.openomsi.game"', f'package="{sys.argv[2]}"', 1)
s = s.replace('android:name=".OmsiActivity"', 'android:name="org.openomsi.game.OmsiActivity"')
s = s.replace('android:name=".OmsiActivity$Updated"', 'android:name="org.openomsi.game.OmsiActivity$Updated"')
s = s.replace(needle, """    <uses-permission android:name="org.khronos.openxr.permission.OPENXR_SYSTEM" />
    <uses-permission android:name="org.khronos.openxr.permission.OPENXR" />
    <queries>
        <provider android:authorities="org.khronos.openxr.runtime_broker;org.khronos.openxr.system_runtime_broker" />
        <intent><action android:name="org.khronos.openxr.OpenXRRuntimeService" /></intent>
    </queries>
    <application""", 1)
if sys.argv[3] == "1":
    s = s.replace('android:minSdkVersion="26"', 'android:minSdkVersion="29"')
    s = s.replace('    <application', '    <uses-feature android:name="android.hardware.vr.headtracking" android:required="true" android:version="1" />\n    <application', 1)
    s = s.replace('        <activity', '        <meta-data android:name="com.oculus.supportedDevices" android:value="quest3|quest3s" />\n        <activity', 1)
    s = s.replace('android:screenOrientation="sensorLandscape"', 'android:screenOrientation="landscape"')
    s = s.replace('android:theme="@style/OmsiTheme"', 'android:theme="@android:style/Theme.Black.NoTitleBar.Fullscreen"')
    s = s.replace('<category android:name="android.intent.category.LAUNCHER" />', '<category android:name="android.intent.category.LAUNCHER" />\n                <category android:name="com.oculus.intent.category.VR" />', 1)
p.write_text(s)
QUEST_MANIFEST
fi
# Stage the launcher resources and link the Quest manifest first. AAPT1 cannot
# parse Android 11's <queries><provider>; AAPT2 can. Failing here saves a long
# native rebuild when a manifest is invalid.
mkdir -p "$build/assets/launcher"
cp -R launcher/ui "$build/assets/launcher/ui"
python3 scripts/stage-notices.py "$build/assets/notices"
if [ "$quest_probe" = 1 ]; then
    [ -x "$BUILD_TOOLS/aapt2" ] || { echo "AAPT2 is required for the Quest package." >&2; exit 1; }
    "$BUILD_TOOLS/aapt2" compile --dir android/res -o "$build/res.zip"
    "$BUILD_TOOLS/aapt2" link --auto-add-overlay --manifest "$build/AndroidManifest.xml" -I "$ANDROID_JAR" \
        -A "$build/assets" -o "$build/unsigned.apk" "$build/res.zip"
    "$BUILD_TOOLS/aapt2" dump badging "$build/unsigned.apk" | grep "package: name='$package'"
fi

# --- the native code
if [ "$quest_probe" = 1 ]; then
    cargo rustc --locked --profile android --target "$target" -p omsi-app --features "$quest_feature" --lib --crate-type cdylib
else
    cargo rustc --locked --profile android --target "$target" -p omsi-app --lib --crate-type cdylib
fi
so="target/$target/android/libopenomsi_game.so"
cp "$so" "$build/apk/lib/arm64-v8a/"
# every symbol the library needs must be in the system's libraries (Android loads it with
# BIND_NOW: one missing symbol and the app closes before its window opens)
sysroot="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/$HOST_TAG/sysroot/usr/lib/aarch64-linux-android/$ANDROID_API"
"$NDK_BIN/llvm-nm" -D "$so" | awk '$1 == "U" {print $2}' | sed 's/@.*//' | sort -u > "$build/needed.txt"
for l in libc libm libdl liblog libandroid libOpenSLES libaaudio libvulkan; do
    [ -f "$sysroot/$l.so" ] && "$NDK_BIN/llvm-nm" -D --defined-only "$sysroot/$l.so" | awk '{print $3}'
done | sed 's/@.*//' | sort -u > "$build/provided.txt"
missing=$(comm -23 "$build/needed.txt" "$build/provided.txt")
if [ -n "$missing" ]; then
    echo "libopenomsi_game.so needs symbols no system library of API $ANDROID_API has:" >&2
    echo "$missing" >&2
    exit 1
fi
# (a C++ dependency linked against the shared C++ library needs it beside it)
if "$NDK_BIN/llvm-readelf" -d "$so" | grep -q 'libc++_shared.so'; then
    cp "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/$HOST_TAG/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so" "$build/apk/lib/arm64-v8a/"
fi

# --- the activity (Java)
"$JAVA_HOME/bin/javac" -source 8 -target 8 -nowarn -Xlint:-options -encoding UTF-8 \
    -classpath "$ANDROID_JAR" -d "$build/classes" android/java/org/openomsi/game/OmsiActivity.java android/java/org/openomsi/game/LauncherBridge.java
"$BUILD_TOOLS/d8" --release --min-api 26 --lib "$ANDROID_JAR" --output "$build/apk" \
    $(find "$build/classes" -name '*.class')

key=android/debug.keystore
# (the CI signs with the same key every time when it is given as a secret: an update then
# installs over the last release)
if [ ! -f "$key" ] && [ -n "${ANDROID_KEYSTORE_B64:-}" ]; then
    printf '%s' "$ANDROID_KEYSTORE_B64" | base64 -d > "$key"
fi
if [ ! -f "$key" ]; then
    "$JAVA_HOME/bin/keytool" -genkeypair -keystore "$key" -storepass android -keypass android \
        -alias openomsi -keyalg RSA -keysize 2048 -validity 10000 \
        -dname "CN=openOMSI, O=openOMSI, C=DE" >/dev/null 2>&1
fi
if [ -n "$play" ]; then
    # (the Back key still comes as a key with target 36 only when the new callback is refused)
    sed -e '/permission\.\(REQUEST_INSTALL_PACKAGES\|POST_NOTIFICATIONS\|READ_EXTERNAL_STORAGE\|WRITE_EXTERNAL_STORAGE\|MANAGE_EXTERNAL_STORAGE\)"/d' \
        -e 's/android:targetSdkVersion="[0-9]*"/android:targetSdkVersion="36"/' \
        -e 's/android:allowBackup="false"/& android:enableOnBackInvokedCallback="false"/' \
        "$build/AndroidManifest.xml" > "$build/PlayManifest.xml"
    "$BUILD_TOOLS/aapt2" compile --dir android/res -o "$build/res.zip"
    "$BUILD_TOOLS/aapt2" link --proto-format --auto-add-overlay --manifest "$build/PlayManifest.xml" -I "$ANDROID_JAR" \
        -A "$build/assets" -o "$build/base.apk" "$build/res.zip"
    base="$build/base"
    mkdir -p "$base/manifest" "$base/dex"
    ( cd "$base" && "$JAVA_HOME/bin/jar" xf ../base.apk )
    mv "$base/AndroidManifest.xml" "$base/manifest/"
    cp "$build/apk/classes.dex" "$base/dex/"
    cp -R "$build/apk/lib" "$base/lib"
    "$JAVA_HOME/bin/jar" cMf "$build/base.zip" -C "$base" .
    aab="dist/android/openOMSI-$version.aab"
    rm -f "$aab"
    "$JAVA_HOME/bin/java" -jar "$BUNDLETOOL" build-bundle --modules="$build/base.zip" --output="$aab"
    "$JAVA_HOME/bin/jarsigner" -keystore "$key" -storepass android -keypass android "$aab" openomsi >/dev/null
    printf '\nopenOMSI %s for Google Play: %s (%s)\n' "$version" "$PWD/$aab" "$(du -h "$aab" | cut -f1)"
    exit 0
fi
if [ "$quest_probe" = 1 ]; then
    # Append only the code and native libraries to AAPT2's already linked APK.
    python3 - "$build/unsigned.apk" "$build/apk" <<'QUEST_PACKAGE'
from pathlib import Path
import sys
import zipfile
apk, root = Path(sys.argv[1]), Path(sys.argv[2])
files = [root / "classes.dex", *sorted((root / "lib" / "arm64-v8a").glob("*.so"))]
assert (root / "lib" / "arm64-v8a" / "libopenomsi_game.so").is_file()
with zipfile.ZipFile(apk, "a", compression=zipfile.ZIP_DEFLATED) as out:
    for file in files:
        assert file.is_file()
        name = file.relative_to(root).as_posix()
        assert name not in out.namelist(), name
        out.write(file, name)
QUEST_PACKAGE
else
    "$BUILD_TOOLS/aapt" package -f --rename-manifest-package "$package" -M "$build/AndroidManifest.xml" -S android/res -A "$build/assets" -I "$ANDROID_JAR" -F "$build/unsigned.apk"
    ( cd "$build/apk" && "$BUILD_TOOLS/aapt" add ../unsigned.apk classes.dex lib/arm64-v8a/* >/dev/null )
fi
"$BUILD_TOOLS/zipalign" -f -p 4 "$build/unsigned.apk" "$build/aligned.apk"
apk="dist/android/openOMSI-$version.apk"
if [ "$quest_probe" = 1 ]; then apk="dist/android/$quest_apk_prefix-$version.apk"; fi
"$BUILD_TOOLS/apksigner" sign --ks "$key" --ks-pass pass:android --key-pass pass:android \
    --ks-key-alias openomsi --out "$apk" "$build/aligned.apk"
rm -f "$apk.idsig"
printf '\nopenOMSI %s for Android: %s (%s)\n' "$version" "$PWD/$apk" "$(du -h "$apk" | cut -f1)"
if [ "${1:-}" = install ]; then
    "$ANDROID_HOME/platform-tools/adb" install -r "$apk"
fi
