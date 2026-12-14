#!/bin/zsh
set -eo pipefail
cd "${0:A:h}/.."
mkdir -p logs outputs
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/build.py -- "$@" | tee logs/build.log
