#!/bin/bash
# One 3D try from one video, with the recipe that works (see docs/3d_recipe.md). EXPERIMENTAL.
#   SPLAT_DIR=$PWD/projects/PROJECT/3d tools/splat/build_one.sh NAME /full/path/VIDEO.mp4 START SECONDS FPS "x0,y0,x1,y1;..."   (boxes = logos and captions to hide, as parts of the picture)
# Stops before the long build when fewer than half of the frames were placed.
T="$(cd "$(dirname "$0")" && pwd)"
: "${SPLAT_DIR:?Set SPLAT_DIR to the project 3d folder, e.g. projects/NAME/3d}"
mkdir -p "$SPLAT_DIR" && cd "$SPLAT_DIR" || exit 1
NAME=$1; V=$2; START=$3; SECS=$4; FPS=$5; BOX=$6
rm -rf "frames/$NAME"; mkdir -p "out/$NAME"
"$T/venv/bin/python" "$T/prep.py" "$V" "frames/$NAME" --start "$START" --seconds "$SECS" --fps "$FPS" --maskbox "$BOX" | tail -1
# Optional: MAPPER=global (fast method; best for walks, where the slow one can get stuck), SFM_TIMEOUT=seconds
R=$(${SFM_TIMEOUT:+timeout $SFM_TIMEOUT} "$T/venv/bin/python" "$T/sfm.py" "frames/$NAME" --masks --overlap 14 --camera SIMPLE_RADIAL --undistort ${MAPPER:+--mapper $MAPPER} 2>&1 | grep -E "RESULT" | tail -1)
echo "$NAME $R"
N=$(echo "$R" | sed -E 's/.*RESULT: ([0-9]+) of ([0-9]+).*/\1/'); M=$(echo "$R" | sed -E 's/.*RESULT: ([0-9]+) of ([0-9]+).*/\2/')
if [ -z "$N" ] || [ $((N * 2)) -lt "${M:-1}" ]; then echo "$NAME: too few frames placed, build skipped"; exit 2; fi
D="frames/$NAME/undist"
python3 "$T/boxmask.py" "$D" "$BOX" >/dev/null && "$T/venv/bin/python" "$T/poses.py" "$D" >/dev/null
# STEPS=7000 for a quick build inside a normal run (about 6 min); 15000 (default) for full quality (about 25 min)
"$T/brush/brush_app" "$D" --total-steps "${STEPS:-15000}" --max-resolution 1280 --max-splats 2500000 --eval-every 100000 --export-every "${STEPS:-15000}" --export-path "out/$NAME" --export-name "${NAME}_{iter}.ply" > "out/$NAME/train.log" 2>&1
ls -la "out/$NAME" | grep ply | awk '{print int($5/1e6)" MB", $9}'; date "+%H:%M"
