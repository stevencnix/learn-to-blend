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
# Regenerate the lesson/step code index (L2S4 = lesson 2, step 4)
{
  echo "# Lesson & step codes"
  echo
  echo "Report problems by code, e.g. **L2S4** = lesson 2, step 4 (shown in the viewport overlay and Learn panel)."
  echo
  echo '```'
  $BLENDER -b --factory-startup --python "$HERE/tests/run_curriculum.py" -- --list 2>/dev/null | grep -E '^(L[0-9]|      L[0-9])'
  echo '```'
} > "$HERE/LESSONS.md"
find "$HERE/learn_to_blender" -name __pycache__ -type d -prune -exec rm -rf {} +
$BLENDER --command extension build --source-dir "$HERE/learn_to_blender" --output-dir "$HERE/dist"
ZIP="$(ls -t "$HERE"/dist/learn_to_blender-*.zip | head -1)"
echo "Built $ZIP"
if [ "${1:-}" = "install" ]; then
  $BLENDER --command extension install-file -r user_default -e "$ZIP"
  echo "Installed. Restart Blender, then: 3D Viewport > N sidebar > Learn tab."
fi
