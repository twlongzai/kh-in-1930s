#!/bin/zsh
set -eo pipefail
cd "${0:A:h}/.."
mkdir -p logs outputs
"${BLENDER:-$PWD/src/queued_blender.py}" -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/build.py -- "$@" | tee logs/build.log
