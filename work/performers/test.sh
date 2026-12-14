#!/bin/zsh
set -eo pipefail
base="${0:A:h}"
root="${base:h:h}"
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b --factory-startup --disable-autoexec \
    "$root/outputs/Takao-1930.blend" --python-exit-code 1 -P "$base/test.py" -- "$@" 2>&1 | tee "$base/log"
