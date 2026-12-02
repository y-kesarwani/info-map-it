#!/usr/bin/env python3
"""Give a 3D copy its real place on the map (run with tools/splat/venv/bin/python; set SPLAT_DIR=projects/NAME/3d).

  georef.py frame NAME K
      Saves out/NAME/georef_frame_K.jpg: frame K with a grid (0.0 to 1.0 across and down) and a green dot
      wherever the 3D copy has a point. Pick spots ON or beside a green dot.
  georef.py sat LAT LNG ZOOM OUT.jpg
      Saves a satellite picture (Esri) around a point, with a grid of latitude and longitude.
      ZOOM 19 shows about 210 m, 18 about 420 m, 17 about 840 m. A file OUT.jpg.json keeps its edges.
  georef.py solve NAME  "K:x,y=LAT,LNG[,H]"  "K:x,y=@SAT.jpg:sx,sy[,H]"  ...
      Three or more matching points (four or more is better). K:x,y = frame number and the spot in it (parts of the
      picture). After "=" the same spot on the ground: latitude,longitude, or a spot in a saved satellite picture
      (parts of that picture). H = height of the spot above the ground in metres (0 if left out).
      Writes out/NAME/georef.json (the camera's path as latitude, longitude, height, direction) and prints the fit error.
  georef.py overview OUT.jpg
      Draws the camera path of every placed copy on one satellite picture.
"""
import io
import os
import json
import math
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(os.environ.get("SPLAT_DIR") or sys.exit("Set SPLAT_DIR to the project's 3d folder, e.g. projects/NAME/3d")).resolve()
LAT0, LNG0 = json.loads((ROOT.parent / 'project.json').read_text())['centre']   # the project's centre; metres are counted from here
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574
TILES = ROOT / "work" / "tiles"
URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"


def to_m(lat, lng):
    return (lng - LNG0) * KX, (lat - LAT0) * KY


def to_ll(x, y):
    return LAT0 + y / KY, LNG0 + x / KX


def ll2t(lat, lng, z):
    n = 2 ** z
    return (lng + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def t2ll(x, y, z):
    n = 2 ** z
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n)))), x / n * 360 - 180


def tile(z, x, y):
    TILES.mkdir(parents=True, exist_ok=True)
    f = TILES / f"{z}_{x}_{y}.jpg"
    if not f.exists():
        req = urllib.request.Request(URL.format(z=z, x=x, y=y), headers={"User-Agent": "Mozilla/5.0"})
        f.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    return Image.open(f).convert("RGB")


def mosaic(z, x0, y0, x1, y1):
    """Tiles x0..x1, y0..y1 (inclusive) as one picture."""
    im = Image.new("RGB", ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256))
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            im.paste(tile(z, x, y), ((x - x0) * 256, (y - y0) * 256))
    return im


def dataset(name):
    d = ROOT / "frames" / name / "undist"
    return d if d.exists() else ROOT / "frames" / name


def poses(name):
    return json.loads((dataset(name) / "poses.json").read_text())


def points_in_frame(name, k):
    """(x, y, xyz) for every spot of frame k that has a 3D point."""
    import pycolmap
    d = dataset(name)
    rec = pycolmap.Reconstruction(str(d / "sparse" / "0"))
    want = poses(name)[k]["name"]
    for im in rec.images.values():
        if im.name == want:
            out = []
            for p in im.points2D:
                if p.has_point3D():
                    out.append((float(p.xy[0]), float(p.xy[1]), np.array(rec.points3D[p.point3D_id].xyz)))
            return out
    raise SystemExit(f"frame {k} ({want}) is not in the 3D model")


def cmd_frame(name, k):
    k = int(k)
    p = poses(name)[k]
    im = Image.open(dataset(name) / "images" / p["name"]).convert("RGB")
    w, h = im.size
    pts = points_in_frame(name, k)
    sc = min(1.0, 1600 / max(w, h))
    im = im.resize((int(w * sc), int(h * sc)))
    d = ImageDraw.Draw(im)
    for x, y, _ in pts:
        d.ellipse([x * sc - 2, y * sc - 2, x * sc + 2, y * sc + 2], fill=(0, 255, 60))
    for i in range(1, 10):
        X, Y = im.width * i / 10, im.height * i / 10
        d.line([X, 0, X, im.height], fill=(255, 255, 0), width=1)
        d.line([0, Y, im.width, Y], fill=(255, 255, 0), width=1)
        d.rectangle([X + 2, 2, X + 30, 16], fill=(0, 0, 0)); d.text((X + 4, 3), f"{i / 10:.1f}", fill=(255, 255, 0))
        d.rectangle([2, Y + 2, 30, Y + 16], fill=(0, 0, 0)); d.text((4, Y + 3), f"{i / 10:.1f}", fill=(255, 255, 0))
    out = ROOT / "out" / name / f"georef_frame_{k}.jpg"
    im.save(out, quality=88)
    print(f"{out}  ({len(poses(name))} frames in this copy, {len(pts)} green dots in frame {k})")
    for x, y, _ in pts[:: max(1, len(pts) // 5)][:5]:
        print(f"  a dot at {x / w:.3f},{y / h:.3f}")


def cmd_sat(lat, lng, z, out):
    lat, lng, z = float(lat), float(lng), int(z)
    cx, cy = ll2t(lat, lng, z)
    x0, y0 = int(cx) - 1, int(cy) - 1
    im = mosaic(z, x0, y0, x0 + 2, y0 + 2).resize((1536, 1536))
    top, left = t2ll(x0, y0, z)
    bottom, right = t2ll(x0 + 3, y0 + 3, z)
    d = ImageDraw.Draw(im)
    step = {19: 0.0002, 18: 0.0005, 17: 0.001, 16: 0.002}.get(z, 0.005)

    def px(la, ln):
        tx, ty = ll2t(la, ln, z)
        return (tx - x0) / 3 * 1536, (ty - y0) / 3 * 1536

    v = math.ceil(left / step) * step
    while v < right:
        X = px(lat, v)[0]
        d.line([X, 0, X, 1536], fill=(255, 255, 0), width=1)
        d.rectangle([X + 2, 2, X + 58, 16], fill=(0, 0, 0)); d.text((X + 4, 3), f"{v:.4f}", fill=(255, 255, 0))
        v += step
    v = math.ceil(bottom / step) * step
    while v < top:
        Y = px(v, lng)[1]
        d.line([0, Y, 1536, Y], fill=(255, 255, 0), width=1)
        d.rectangle([2, Y + 2, 58, Y + 16], fill=(0, 0, 0)); d.text((4, Y + 3), f"{v:.4f}", fill=(255, 255, 0))
        v += step
    im.save(out, quality=88)
    Path(out + ".json").write_text(json.dumps({"z": z, "x0": x0, "y0": y0, "n": 3}))
    print(f"{out}: north {top:.5f}, south {bottom:.5f}, west {left:.5f}, east {right:.5f}; grid lines every {step}")


def umeyama(a, b):
    """Scale s, turn r and shift t so that b is about s * r @ a + t."""
    ma, mb = a.mean(0), b.mean(0)
    a0, b0 = a - ma, b - mb
    u, s, vt = np.linalg.svd(a0.T @ b0 / len(a))
    dm = np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))])
    r = vt.T @ dm @ u.T
    sc = (s * np.diag(dm)).sum() / ((a0 ** 2).sum() / len(a))
    return sc, r, mb - sc * r @ ma


def cmd_solve(name, specs):
    a, b, notes = [], [], []
    cache = {}
    for spec in specs:
        left, right = spec.split("=")
        k, xy = left.split(":")
        k = int(k)
        fx, fy = [float(v) for v in xy.split(",")]
        p = poses(name)[k]
        if k not in cache:
            cache[k] = points_in_frame(name, k)
        best = min(cache[k], key=lambda q: (q[0] / p["w"] - fx) ** 2 + ((q[1] / p["h"] - fy) * p["h"] / p["w"]) ** 2)
        miss = math.hypot(best[0] / p["w"] - fx, (best[1] / p["h"] - fy) * p["h"] / p["w"])
        if miss > 0.03:
            raise SystemExit(f"{spec}: no green dot near that spot (nearest is {miss:.2f} of the picture width away). Pick a spot on a dot.")
        hgt = 0.0
        if right.startswith("@"):
            f, rest = right[1:].rsplit(":", 1)
            v = [float(t) for t in rest.split(",")]
            meta = json.loads(Path(f + ".json").read_text())
            lat, lng = t2ll(meta["x0"] + v[0] * meta["n"], meta["y0"] + v[1] * meta["n"], meta["z"])
            hgt = v[2] if len(v) > 2 else 0.0
        else:
            v = [float(t) for t in right.split(",")]
            lat, lng = v[0], v[1]
            hgt = v[2] if len(v) > 2 else 0.0
        x, y = to_m(lat, lng)
        a.append(best[2]); b.append([x, y, hgt]); notes.append((spec, lat, lng, hgt))
    if len(a) < 3:
        raise SystemExit("give three or more matching points")
    a, b = np.array(a), np.array(b)
    sc, r, t = umeyama(a, b)
    err = np.linalg.norm((sc * (r @ a.T)).T + t - b, axis=1)
    path = []
    for p in poses(name):
        m = np.array(p["c2w"]).reshape(4, 4)
        c = sc * r @ m[:3, 3] + t
        f = r @ m[:3, 2]
        lat, lng = to_ll(c[0], c[1])
        path.append([round(float(lat), 6), round(float(lng), 6), round(float(c[2]), 1), round(math.degrees(math.atan2(f[0], f[1])) % 360, 1)])
    length = sum(math.hypot(*(np.array(to_m(*path[i][:2])) - np.array(to_m(*path[i - 1][:2])))) for i in range(1, len(path)))
    hs = [q[2] for q in path]
    out = ROOT / "out" / name / "georef.json"
    out.write_text(json.dumps({"name": name, "ref": [LAT0, LNG0], "scale": sc, "turn": r.tolist(), "shift": t.tolist(),
                               "fit_error_m": [round(float(e), 2) for e in err], "points": [list(n) for n in notes],
                               "path": path, "path_note": "latitude, longitude, height above ground (m), direction the camera looks (degrees from north)"}, indent=1))
    print(f"{name}: {len(a)} points, fit error per point (m): {[round(float(e), 1) for e in err]}, worst {err.max():.1f} m")
    print(f"  1 unit of the copy = {sc:.2f} m; path {length:.0f} m long; camera height {min(hs):.0f} to {max(hs):.0f} m above ground")
    print(f"  start {path[0][:2]} looking {path[0][3]:.0f} deg; end {path[-1][:2]} looking {path[-1][3]:.0f} deg; wrote {out}")
    if len(a) == 3:
        print("  NOTE: with only three points the fit error is always near 0 and proves nothing. Add a fourth point.")


def cmd_overview(out):
    done = sorted((ROOT / "out").glob("*/georef.json"))
    if not done:
        raise SystemExit("no copy has been placed yet")
    data = [json.loads(f.read_text()) for f in done]
    lats = [q[0] for g in data for q in g["path"]]
    lngs = [q[1] for g in data for q in g["path"]]
    z = 17
    while z > 13:
        ax, ay = ll2t(max(lats), min(lngs), z)
        bx, by = ll2t(min(lats), max(lngs), z)
        if (int(bx) - int(ax) + 3) * (int(by) - int(ay) + 3) <= 80:
            break
        z -= 1
    x0, y0, x1, y1 = int(ax) - 1, int(ay) - 1, int(bx) + 1, int(by) + 1
    im = mosaic(z, x0, y0, x1, y1)
    d = ImageDraw.Draw(im)
    cols = [(255, 230, 0), (0, 255, 255), (255, 120, 0), (255, 0, 255), (120, 255, 0), (255, 255, 255), (255, 80, 80), (80, 160, 255)]
    for i, g in enumerate(data):
        pts = [((ll2t(q[0], q[1], z)[0] - x0) * 256, (ll2t(q[0], q[1], z)[1] - y0) * 256) for q in g["path"]]
        c = cols[i % len(cols)]
        d.line(pts, fill=c, width=4)
        d.ellipse([pts[0][0] - 7, pts[0][1] - 7, pts[0][0] + 7, pts[0][1] + 7], outline=c, width=3)
        h = math.radians(g["path"][0][3])
        d.line([pts[0], (pts[0][0] + 40 * math.sin(h), pts[0][1] - 40 * math.cos(h))], fill=c, width=2)
        d.rectangle([pts[0][0] + 10, pts[0][1] - 8, pts[0][0] + 16 + 7 * len(g["name"]), pts[0][1] + 8], fill=(0, 0, 0))
        d.text((pts[0][0] + 13, pts[0][1] - 6), g["name"], fill=c)
    if im.width > 2400:
        im = im.resize((2400, int(im.height * 2400 / im.width)))
    im.save(out, quality=88)
    print(f"{out}: {len(data)} copies drawn (circle = start, short line = where the camera looks at the start)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == "frame":
        cmd_frame(a[1], a[2])
    elif a[0] == "sat":
        cmd_sat(*a[1:5])
    elif a[0] == "solve":
        cmd_solve(a[1], a[2:])
    elif a[0] == "overview":
        cmd_overview(a[1])
    else:
        raise SystemExit(__doc__)
