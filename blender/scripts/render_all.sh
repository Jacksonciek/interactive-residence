#!/usr/bin/env bash
# Final render of every media file for the website, in order of importance.
# Resumable: animation frames that already exist are skipped, so it can be rerun after a stop.
# bash render_all.sh [resume]   (from blender/scripts; resume = keep the scene as built)
# The clouds are rendered separately, once: cloud.py
set -e
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
S=../scenes/site.blend
log() { echo "[$(date +%H:%M:%S)] $*"; }

find ../frames -name "f_*" -size 0 -delete   # placeholders left by an interrupted render
python encode.py clouds
[ "$1" = resume ] || "$B" -b --factory-startup --python site.py > /dev/null
shot() { log "$*"; "$B" -b $S --python shots.py -- "$@" | grep -E "WARNING: NO GPU|Traceback|Error:" || true; }
shot data
shot hero 96
shot interior 96
shot anim:enter_f1 12; python encode.py enter_f1
shot anim:enter_f2 12; python encode.py enter_f2
shot anim:intro 12;    python encode.py intro
shot plan 64
shot panos 24 75       # 3072x1536
log "done"
