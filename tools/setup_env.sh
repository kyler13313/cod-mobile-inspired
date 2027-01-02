#!/usr/bin/env bash
# Installs the toolchain on a clean Ubuntu 24.04 machine. Safe to run again.
#   tools/setup_env.sh        Godot, export templates, Android SDK, test signing key: enough to run, test and export the game
#   tools/setup_env.sh art    also Blender as a Python module, the body and animation sources, and the sound tools
set -euo pipefail

GODOT_VERSION=4.7.2
BPY_VERSION=4.5.18
MPFB=113dd36d0fc07068651ce4a9b12e9afd437e0f8e    # MakeHuman for Blender: base body and skins
M2M=342da14956893dab0d2a4687588c2ce09f423e01     # Mesh2Motion: animation clips
OPT=${OPT:-/opt}
BIN=${BIN:-/usr/local/bin}
ANDROID_HOME=${ANDROID_HOME:-$OPT/android-sdk}
CACHE=${CACHE:-/tmp/setup-cache}
mkdir -p "$CACHE" "$OPT/godot" "$ANDROID_HOME" "$BIN"

missing=()
for p in curl unzip git python3-pip python3-pil python3-numpy openjdk-21-jdk-headless; do
	dpkg -s "$p" >/dev/null 2>&1 || missing+=("$p")
done
if [ ${#missing[@]} -gt 0 ]; then
	apt-get update -qq && apt-get install -y -qq "${missing[@]}"
fi

GH=https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}-stable
if [ ! -x "$OPT/godot/godot" ]; then
	curl -fsSL --retry 4 "$GH/Godot_v${GODOT_VERSION}-stable_linux.x86_64.zip" -o "$CACHE/godot.zip"
	unzip -oq "$CACHE/godot.zip" -d "$OPT/godot"
	mv "$OPT/godot/Godot_v${GODOT_VERSION}-stable_linux.x86_64" "$OPT/godot/godot"
fi
ln -sf "$OPT/godot/godot" "$BIN/godot"

TPL="$HOME/.local/share/godot/export_templates/${GODOT_VERSION}.stable"
if [ ! -f "$TPL/android_release.apk" ]; then
	curl -fsSL --retry 4 "$GH/Godot_v${GODOT_VERSION}-stable_export_templates.tpz" -o "$CACHE/templates.tpz"
	mkdir -p "$TPL"
	# Only what this project exports to: Android, plus the Linux server used for online hosting.
	unzip -ojq "$CACHE/templates.tpz" 'templates/android_*' 'templates/linux_*.x86_64' 'templates/version.txt' -d "$TPL"
	rm "$CACHE/templates.tpz"
fi

if [ ! -x "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" ]; then
	curl -fsSL --retry 4 https://dl.google.com/android/repository/commandlinetools-linux-13114758_latest.zip -o "$CACHE/clt.zip"
	mkdir -p "$ANDROID_HOME/cmdline-tools"
	unzip -oq "$CACHE/clt.zip" -d "$ANDROID_HOME/cmdline-tools"
	rm -rf "$ANDROID_HOME/cmdline-tools/latest"
	mv "$ANDROID_HOME/cmdline-tools/cmdline-tools" "$ANDROID_HOME/cmdline-tools/latest"
fi
SDKM="$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager"
yes 2>/dev/null | "$SDKM" --licenses >/dev/null 2>&1 || true
"$SDKM" "platform-tools" "build-tools;36.1.0" "platforms;android-36" >/dev/null

# The editor signs test builds with this well-known key. A release needs a key of its own, see docs/RELEASE.md.
KEY="$HOME/.android/debug.keystore"
if [ ! -f "$KEY" ]; then
	mkdir -p "$HOME/.android"
	keytool -genkeypair -keystore "$KEY" -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US" 2>/dev/null
fi
SETTINGS="$HOME/.config/godot/editor_settings-${GODOT_VERSION%.*}.tres"
if [ ! -f "$SETTINGS" ]; then
	mkdir -p "${SETTINGS%/*}"
	cat > "$SETTINGS" <<EOF
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/java_sdk_path = "$(dirname "$(dirname "$(readlink -f "$(command -v keytool)")")")"
export/android/android_sdk_path = "$ANDROID_HOME"
export/android/debug_keystore = "$KEY"
export/android/debug_keystore_user = "androiddebugkey"
export/android/debug_keystore_pass = "android"
EOF
fi
echo "ready to build: $("$BIN/godot" --version), Android SDK in $ANDROID_HOME"
[ "${1:-}" = art ] || exit 0

command -v uv >/dev/null || python3 -m pip install -q --break-system-packages uv
[ -x "$OPT/bpy/bin/python" ] || uv venv -q --python 3.11 "$OPT/bpy"
uv pip install -q --python "$OPT/bpy/bin/python" "bpy==${BPY_VERSION}" numpy scipy pillow meshoptimizer
[ -x "$OPT/audio/bin/python" ] || uv venv -q --python 3.11 "$OPT/audio"
uv pip install -q --python "$OPT/audio/bin/python" numpy scipy soundfile kokoro-onnx pillow

source_at() {  # folder, repository, commit
	[ -d "$1/.git" ] && return
	git init -q "$1"
	git -C "$1" fetch -q --depth 1 "https://github.com/$2.git" "$3"
	git -C "$1" checkout -q FETCH_HEAD
}
source_at "$OPT/mpfb2" makehumancommunity/mpfb2 "$MPFB"
source_at "$OPT/mesh2motion" Mesh2Motion/mesh2motion-app "$M2M"
for f in special-elite-6.0.0 caveat-6.0.3 permanent-marker-6.0.0 courier-prime-6.0.2; do  # handwriting and typewriter for art/papers.py
	n="${f%-*}"
	[ -d "$OPT/fonts/$n/files" ] && continue
	mkdir -p "$OPT/fonts/$n"
	curl -fsSL --retry 4 "https://registry.npmjs.org/@fontsource/$n/-/$f.tgz" | tar -xz -C "$OPT/fonts/$n" --strip-components=1
done
mkdir -p "$OPT/kokoro"
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
	[ -f "$OPT/kokoro/$f" ] || curl -fsSL --retry 4 "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f" -o "$OPT/kokoro/$f"
done
echo "ready to make art: Blender $BPY_VERSION in $OPT/bpy, sound tools in $OPT/audio"
