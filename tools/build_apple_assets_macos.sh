#!/usr/bin/env bash
# Compile the Apple-proprietary assets that cannot be produced on Linux or
# Windows, then link them from game.project:
#   assets/ios/Assets.car                 (actool, contains the 1024 icon)
#   assets/ios/LaunchScreen.storyboardc   (ibtool)
#   assets/macos/AppIcon.icns             (iconutil)
# Run once on a Mac with Xcode installed, review the diff, and commit the
# generated files together with the game.project changes.
set -euo pipefail

if [ "$(uname -s)" != "Darwin" ]; then
  echo "error: this script requires macOS with Xcode" >&2
  exit 1
fi
for tool in actool ibtool; do
  if ! xcrun --find "$tool" >/dev/null 2>&1; then
    echo "error: xcrun cannot find $tool; install Xcode and select it with xcode-select" >&2
    exit 1
  fi
done
command -v iconutil >/dev/null || { echo "error: iconutil not found" >&2; exit 1; }
command -v python3 >/dev/null || { echo "error: python3 not found" >&2; exit 1; }

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PARTIAL_PLIST="$(mktemp -t coinrunner3d-actool).plist"
trap 'rm -f "$PARTIAL_PLIST"' EXIT

xcrun actool assets/ios/Assets.xcassets \
  --compile assets/ios \
  --platform iphoneos \
  --minimum-deployment-target 15.0 \
  --app-icon AppIcon \
  --target-device iphone \
  --target-device ipad \
  --output-partial-info-plist "$PARTIAL_PLIST"

rm -rf assets/ios/LaunchScreen.storyboardc
xcrun ibtool --compile assets/ios/LaunchScreen.storyboardc \
  assets/ios/LaunchScreen.storyboard

iconutil -c icns -o assets/macos/AppIcon.icns assets/macos/AppIcon.iconset

test -f assets/ios/Assets.car
test -d assets/ios/LaunchScreen.storyboardc
test -f assets/macos/AppIcon.icns

python3 - <<'PY'
import pathlib
import re

path = pathlib.Path("game.project")
text = path.read_text(encoding="utf-8")

def set_key(section, key, value):
    global text
    pattern = re.compile(
        rf"(^\[{re.escape(section)}\]\n(?:(?!^\[).)*?^){re.escape(key)}\s*=.*$",
        flags=re.MULTILINE | re.DOTALL)
    if pattern.search(text):
        text = pattern.sub(lambda m: m.group(1) + f"{key} = {value}", text, count=1)
        return
    header = re.compile(rf"^\[{re.escape(section)}\]\n", flags=re.MULTILINE)
    if header.search(text):
        text = header.sub(f"[{section}]\n{key} = {value}\n", text, count=1)
    else:
        text = text.rstrip() + f"\n\n[{section}]\n{key} = {value}\n"

set_key("ios", "icons_asset", "/assets/ios/Assets.car")
set_key("ios", "launch_screen", "/assets/ios/LaunchScreen.storyboardc")
set_key("osx", "app_icon", "/assets/macos/AppIcon.icns")
path.write_text(text, encoding="utf-8")
print("game.project now links Assets.car, LaunchScreen.storyboardc and AppIcon.icns")
PY

echo "Apple assets compiled. Run: python3 tools/validate_project.py"
