#!/usr/bin/env bash
# Build the extension zip into dist/ and (optionally) install it into Blender.
#   ./build.sh           build only
#   ./build.sh install   build and install + enable in Blender's user_default repo
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BLENDER="${BLENDER:-}"
if [ -z "$BLENDER" ]; then
  if command -v blender >/dev/null; then BLENDER=blender; else BLENDER="flatpak run org.blender.Blender"; fi
fi
mkdir -p "$HERE/dist"
find "$HERE/learn_to_blender" -name __pycache__ -type d -prune -exec rm -rf {} +
$BLENDER --command extension build --source-dir "$HERE/learn_to_blender" --output-dir "$HERE/dist"
ZIP="$(ls -t "$HERE"/dist/learn_to_blender-*.zip | head -1)"
echo "Built $ZIP"
if [ "${1:-}" = "install" ]; then
  $BLENDER --command extension install-file -r user_default -e "$ZIP"
  echo "Installed. Restart Blender, then: 3D Viewport > N sidebar > Learn tab."
fi
