#!/usr/bin/env bash
# Installs the whole toolchain on a clean Ubuntu 24.04 machine. Safe to re-run.
#   Godot editor + Android export templates, Android SDK (sign/align/install), Blender as a Python module.
set -euo pipefail

GODOT_VERSION=4.7.2
BPY_VERSION=4.5.18
GODOT_DIR=${GODOT_DIR:-/opt/godot}
ANDROID_HOME=${ANDROID_HOME:-/opt/android-sdk}
BPY_ENV=${BPY_ENV:-/opt/bpy}
CACHE=${CACHE:-/tmp/setup-cache}
mkdir -p "$CACHE" "$GODOT_DIR" "$ANDROID_HOME"

GH=https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}-stable
if [ ! -x "$GODOT_DIR/godot" ]; then
	curl -fsSL --retry 4 "$GH/Godot_v${GODOT_VERSION}-stable_linux.x86_64.zip" -o "$CACHE/godot.zip"
	unzip -oq "$CACHE/godot.zip" -d "$GODOT_DIR"
	mv "$GODOT_DIR/Godot_v${GODOT_VERSION}-stable_linux.x86_64" "$GODOT_DIR/godot"
fi
ln -sf "$GODOT_DIR/godot" /usr/local/bin/godot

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

if [ ! -x "$BPY_ENV/bin/python" ]; then
	uv venv --python 3.11 "$BPY_ENV"
fi
uv pip install --python "$BPY_ENV/bin/python" "bpy==${BPY_VERSION}" numpy scipy pillow meshoptimizer
echo "toolchain ready: $(godot --version) / sdk $ANDROID_HOME / bpy $BPY_VERSION"
