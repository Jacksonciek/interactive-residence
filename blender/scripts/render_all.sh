#!/usr/bin/env bash
# Final render of every media file for the website, in order of importance.
# Resumable: animation frames that already exist are skipped, so it can be rerun after a stop.
# bash render_all.sh   (from blender/scripts)
set -e
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
S=../scenes/site.blend
log() { echo "[$(date +%H:%M:%S)] $*"; }

log "build";     "$B" -b --factory-startup --python site.py > /dev/null
log "data";      "$B" -b $S --python shots.py -- data > /dev/null
log "hero";      "$B" -b $S --python shots.py -- hero 64 > /dev/null
log "interior";  "$B" -b $S --python shots.py -- interior 64 > /dev/null
log "plan";      "$B" -b $S --python shots.py -- plan 64 > /dev/null
log "panos";     "$B" -b $S --python shots.py -- panos 16 75 > /dev/null   # 3072x1536
log "map";       "$B" -b ../scenes/map.blend --python anim.py -- ../frames/map 1 144 1280 720 24 > /dev/null
log "descend";   "$B" -b $S --python shots.py -- anim:descend 24 > /dev/null
log "enter_f1";  "$B" -b $S --python shots.py -- anim:enter_f1 24 > /dev/null
log "enter_f2";  "$B" -b $S --python shots.py -- anim:enter_f2 24 > /dev/null
log "encode";    python encode.py
log "done"
