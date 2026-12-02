#!/usr/bin/env python3
"""DIGIPIN: India Post's open grid code (about 4 m by 4 m squares). Works only inside India's box
(latitude 2.5 to 38.5, longitude 63.5 to 99.5).

    python3 tools/digipin.py 13.11179621 80.20264269     ->  4T396F42L7
    python3 tools/digipin.py 4T3-96F-42L7                ->  13.111796 80.202642  (centre of the square)
    python3 tools/digipin.py --test

Written from the official open code: github.com/INDIAPOST-gov/digipin (src/digipin.js).
Tested against the example in that code (13.11179621, 80.20264269 = 4T396F42L7).
"""
import sys

GRID = [["F", "C", "9", "8"],
        ["J", "3", "2", "7"],
        ["K", "4", "5", "6"],
        ["L", "M", "P", "T"]]
MIN_LAT, MAX_LAT, MIN_LON, MAX_LON = 2.5, 38.5, 63.5, 99.5
ALLOWED = set("23456789CJKLMPFT")


def encode(lat, lon):
    if not (MIN_LAT <= lat <= MAX_LAT and MIN_LON <= lon <= MAX_LON):
        raise ValueError("DIGIPIN works only inside India's box (lat 2.5-38.5, lon 63.5-99.5)")
    min_lat, max_lat, min_lon, max_lon = MIN_LAT, MAX_LAT, MIN_LON, MAX_LON
    out = ""
    for _ in range(10):
        lat_div = (max_lat - min_lat) / 4
        lon_div = (max_lon - min_lon) / 4
        row = 3 - int((lat - min_lat) // lat_div)
        col = int((lon - min_lon) // lon_div)
        row, col = max(0, min(row, 3)), max(0, min(col, 3))
        out += GRID[row][col]
        max_lat = min_lat + lat_div * (4 - row)
        min_lat = min_lat + lat_div * (3 - row)
        min_lon = min_lon + lon_div * col
        max_lon = min_lon + lon_div
    return out


def decode(code):
    """Centre (lat, lon) of a DIGIPIN square. Dashes and spaces are allowed and ignored."""
    pin = code.strip().upper().replace("-", "").replace(" ", "")
    if len(pin) != 10 or not set(pin) <= ALLOWED:
        raise ValueError("A DIGIPIN is 10 characters from 2-9, C, J, K, L, M, P, F, T")
    min_lat, max_lat, min_lon, max_lon = MIN_LAT, MAX_LAT, MIN_LON, MAX_LON
    for ch in pin:
        ri, ci = next((r, c) for r in range(4) for c in range(4) if GRID[r][c] == ch)
        lat_div = (max_lat - min_lat) / 4
        lon_div = (max_lon - min_lon) / 4
        min_lat, max_lat = max_lat - lat_div * (ri + 1), max_lat - lat_div * ri
        min_lon, max_lon = min_lon + lon_div * ci, min_lon + lon_div * (ci + 1)
    return round((min_lat + max_lat) / 2, 6), round((min_lon + max_lon) / 2, 6)


def looks_like(text):
    t = text.strip().upper().replace("-", "").replace(" ", "")
    return len(t) == 10 and set(t) <= ALLOWED


def _test():
    assert encode(13.11179621, 80.20264269) == "4T396F42L7", encode(13.11179621, 80.20264269)
    lat, lon = decode("4T3-96F-42L7")
    assert abs(lat - 13.11179621) < 0.0001 and abs(lon - 80.20264269) < 0.0001, (lat, lon)
    for lat, lon in [(12.0, 88.0), (28.6, 77.2), (8.5, 76.9), (34.1, 74.8)]:
        assert encode(*decode(encode(lat, lon))) == encode(lat, lon)
    print("digipin: all tests passed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
    elif a[0] == "--test":
        _test()
    elif len(a) == 2:
        print(encode(float(a[0]), float(a[1])))
    else:
        print(*decode(a[0]))
