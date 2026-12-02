#!/usr/bin/env python3
"""Write the camera positions COLMAP found as poses.json, for the viewer:  tools/splat/venv/bin/python tools/splat/poses.py DATASET_DIR"""
import json
import sys
from pathlib import Path

import numpy as np
import pycolmap

root = Path(sys.argv[1]).resolve()
rec = pycolmap.Reconstruction(root / "sparse" / "0")
out = []
for image in sorted(rec.images.values(), key=lambda im: im.name):
    if not image.has_pose:
        continue
    cam = rec.cameras[image.camera_id]
    c2w = np.linalg.inv(np.vstack([image.cam_from_world().matrix(), [0, 0, 0, 1]]))
    out.append({"name": image.name, "c2w": [round(float(v), 6) for v in c2w.flatten()],
                "f": float(cam.params[0]), "w": int(cam.width), "h": int(cam.height)})
(root / "poses.json").write_text(json.dumps(out))
print(len(out), "poses written")
