#!/bin/bash
# Render one video in N parts side by side (each part in its own hidden Chrome), then join them with the voice.
#   tools/render/render_parallel.sh PROJECT_DIR VIDEO [N=3]
# Needs PROJECT_DIR/build/VIDEO/timeline.json and narration.wav first (make_story.py, make_audio.py).
# Every part uses the same build folder (PROJECT_DIR/build/VIDEO), so two videos never mix.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
P="$(cd "$1" && pwd)"; V="$2"; N="${3:-3}"
B="$P/build/$V"
TOTAL=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['total'])" "$B/timeline.json")
EDGES=$(python3 -c "import sys;t=float(sys.argv[1]);n=int(sys.argv[2]);print(' '.join(str(x) for x in [0]+[int(t*i/n) for i in range(1,n)]+[t]))" "$TOTAL" "$N")
LIST="$B/parts_list.txt"; : > "$LIST"
PIDS=(); i=0; prev=""
for e in $EDGES; do
  if [ -n "$prev" ]; then
    node "$HERE/render.mjs" "$P" "$V" --from "$prev" --to "$e" --profile "chrome-profile-p$i" > "$B/render_part$i.log" 2>&1 &
    PIDS+=($!)
    echo "file '$B/part_${prev}_${e}.mp4'" >> "$LIST"
    i=$((i+1))
  fi
  prev="$e"
done
for p in "${PIDS[@]}"; do wait "$p" || true; done
while read -r line; do f=${line#file \'}; f=${f%\'}; [ -s "$f" ] || { echo "missing part: $f (see $B/render_part*.log)"; exit 1; }; done < "$LIST"
mkdir -p "$P/out"
ffmpeg -v error -y -f concat -safe 0 -i "$LIST" -c copy "$B/joined.mp4"
ffmpeg -v error -y -i "$B/joined.mp4" -i "$B/narration.wav" -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart "$P/out/$V.mp4"
echo "done: $P/out/$V.mp4 $(date +%H:%M)"
