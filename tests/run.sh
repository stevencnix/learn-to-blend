#!/usr/bin/env bash
# Run the headless curriculum test. Extra args: lesson ids, -v
HERE="$(cd "$(dirname "$0")" && pwd)"
BLENDER="${BLENDER:-}"
if [ -z "$BLENDER" ]; then
  if command -v blender >/dev/null; then BLENDER=blender; else BLENDER="flatpak run org.blender.Blender"; fi
fi
$BLENDER -b --factory-startup --python "$HERE/run_curriculum.py" -- "$@" 2>&1 | grep -v "^\s*$\|\[INFO \]"
