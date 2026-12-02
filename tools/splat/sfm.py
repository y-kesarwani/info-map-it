#!/usr/bin/env python3
"""Work out the camera positions for a folder of video frames with COLMAP (pycolmap), on this laptop.

    tools/splat/venv/bin/python tools/splat/sfm.py DATASET_DIR [--overlap 12] [--mapper incremental|global] [--masks] [--camera OPENCV --undistort]

DATASET_DIR must hold images/ (frames in time order). Writes DATASET_DIR/sparse/0 (the format Brush reads) and prints
how many frames were placed. With --masks it uses DATASET_DIR/masks/NAME.jpg.png (black = ignore this part of the picture).
"""
import shutil
import sys
import time
from pathlib import Path

import pycolmap

args = sys.argv[1:]
root = Path(args[0]).resolve()
overlap = int(args[args.index("--overlap") + 1]) if "--overlap" in args else 12
mapper = args[args.index("--mapper") + 1] if "--mapper" in args else "incremental"
images = root / "images"
db = root / "database.db"
sparse = root / "sparse"
for p in (db, sparse):
    if p.is_dir():
        shutil.rmtree(p)
    elif p.exists():
        p.unlink()
sparse.mkdir()
t0 = time.time()
reader = pycolmap.ImageReaderOptions()
model = args[args.index("--camera") + 1] if "--camera" in args else "SIMPLE_PINHOLE"
reader.camera_model = model                      # SIMPLE_PINHOLE = no lens bending; OPENCV = let COLMAP measure the lens bending (use with --undistort)
if "--masks" in args:
    reader.mask_path = str(root / "masks_colmap")
pycolmap.extract_features(db, images, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=reader)
print(f"features: {time.time() - t0:.0f}s", flush=True)
pairing = pycolmap.SequentialPairingOptions()
pairing.overlap = overlap
pycolmap.match_sequential(db, pairing_options=pairing)
print(f"matching: {time.time() - t0:.0f}s", flush=True)
if mapper == "global":
    recs = pycolmap.global_mapping(db, images, sparse)
else:
    recs = pycolmap.incremental_mapping(db, images, sparse)
n_images = len(list(images.iterdir()))
if not recs:
    print(f"RESULT: no model. 0 of {n_images} frames placed. {time.time() - t0:.0f}s")
    sys.exit(1)
best = max(recs.values(), key=lambda r: r.num_reg_images())
out = sparse / "0"
if not (out / "images.bin").exists() or len(recs) > 1:      # keep only the biggest model, as model 0
    tmp = sparse / "best"
    tmp.mkdir(exist_ok=True)
    best.write(tmp)
    for d in list(sparse.iterdir()):
        if d.name != "best":
            shutil.rmtree(d)
    tmp.rename(out)
if "--undistort" in args:                        # write straightened pictures and a matching model into DATASET_DIR/undist (Brush trains on that)
    und = root / "undist"
    if und.exists():
        shutil.rmtree(und)
    pycolmap.undistort_images(und, out, images)
    sp = und / "sparse"
    (sp / "0").mkdir()
    for f in list(sp.iterdir()):
        if f.is_file():
            f.rename(sp / "0" / f.name)
    cam = list(best.cameras.values())[0]
    print("lens:", cam.model.name, [round(float(v), 4) for v in cam.params], "| undistorted pictures:", len(list((und / "images").iterdir())), flush=True)
print(f"RESULT: {best.num_reg_images()} of {n_images} frames placed, {best.num_points3D()} points, "
      f"{len(recs)} model(s), mean error {best.compute_mean_reprojection_error():.2f} px, {time.time() - t0:.0f}s")
