#!/bin/bash
# usage: review.sh out.jpg shot:dir [shot:dir...]
out=$1; shift
U=/mnt/user-data/uploads/mcp
sheets=()
for a in "$@"; do s=${a%%:*}; d=${a#*:}; python3 /home/claude/ep01/ingest.py $s $U/$d 6 >/dev/null && sheets+=(/home/claude/ep01/review/shot$(printf %02d $s).jpg); done
python3 - "$out" "${sheets[@]}" <<'PY'
import sys
from PIL import Image
ims=[Image.open(p) for p in sys.argv[2:]]
w=ims[0].width; h=sum(i.height for i in ims)
s=Image.new('RGB',(w,h)); y=0
for i in ims: s.paste(i,(0,y)); y+=i.height
s.save(sys.argv[1],quality=80)
PY
for a in "$@"; do s=${a%%:*}; ffprobe -v error -show_entries format=duration -of csv=p=0 /home/claude/ep01/clips/shot$(printf %02d $s).mp4 | sed "s/^/shot $s: /"; done
