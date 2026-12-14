#!/bin/zsh
set -eo pipefail
cd "${0:A:h}/.."
mkdir -p work logs
.venv/bin/python src/camera.py > logs/shots.txt
.venv/bin/python -u src/takao.py | tee logs/model.log
