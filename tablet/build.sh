#!/usr/bin/env bash
# Run in a new directory after city.py. Requires an Android SDK, JDK and key.
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
tools="$ANDROID_HOME/build-tools/${BUILD_TOOLS:-35.0.0}"
jar="$ANDROID_HOME/platforms/android-35/android.jar"
mkdir -p assets classes
curl -fsSL https://registry.npmjs.org/three/-/three-0.160.0.tgz | tar xz package/build/three.min.js package/LICENSE
cp package/build/three.min.js package/LICENSE city.js "$src"/{index.html,drive.js} assets/
javac -source 8 -target 8 -cp "$jar" -d classes "$src/MainActivity.java"
"$tools/d8" --min-api 26 --lib "$jar" classes/at/wiensued/tablet/MainActivity.class
"$tools/aapt2" link -I "$jar" --manifest "$src/AndroidManifest.xml" -A assets -o unsigned.apk
zip -q unsigned.apk classes.dex
"$tools/zipalign" -f 4 unsigned.apk aligned.apk
"$tools/apksigner" sign --ks "$KEYSTORE" --out Wien-Sued-Tablet.apk aligned.apk
"$tools/apksigner" verify Wien-Sued-Tablet.apk
