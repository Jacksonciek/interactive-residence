"""Download OpenStreetMap building footprints, roads and land areas around the site (data (c) OpenStreetMap contributors, ODbL).
python fetch_osm.py  ->  blender/data/penang_osm.json   ([{"pts": [[lat, lon], ...], "h": metres or null}, ...])
                         blender/data/penang_land.json  ([{"pts": [[lat, lon], ...], "tags": {...}}, ...])
"""
import json, os, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "penang_osm.json")
SITE = (5.4185778, 100.2968653)
R = 0.03  # degrees, ~3.3 km each way
BBOX = (SITE[0] - R, SITE[1] - R, SITE[0] + R, SITE[1] + R)  # south, west, north, east
TILE = 0.005  # degrees: big queries time out on the busy public servers, small tiles get through
CACHE = os.path.join(HERE, "..", "data", "osm_tiles")  # one file per finished tile, so a rerun resumes


def height(tags):
    for k in ("height", "building:height"):
        try:
            return float(tags[k].replace("m", "").strip())
        except (KeyError, ValueError):
            pass
    try:
        return float(tags["building:levels"]) * 3.2
    except (KeyError, ValueError):
        return None


MIRRORS = ("https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter")


def fetch(bbox, what):
    q = f'[out:json][timeout:120];way[{what}]({",".join(f"{v:.5f}" for v in bbox)});out geom tags;'
    for attempt in range(40):  # the public servers go down for minutes at a time
        url = MIRRORS[attempt % len(MIRRORS)]
        req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                     headers={"User-Agent": "interactive-residence-build/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)["elements"]
        except Exception as e:  # busy server, dropped connection, timeout: wait, then try the other mirror
            print("  retry", url, e)
            time.sleep(45)
    raise SystemExit(f"tile {bbox} failed on every mirror")


def collect(what, tile, cache):
    """Every way matching the tag filter, tile by tile; finished tiles are cached."""
    ways = {}
    n = round(2 * R / tile)
    os.makedirs(cache, exist_ok=True)
    for iy in range(n):
        for ix in range(n):
            f = os.path.join(cache, f"{iy}_{ix}.json")
            if not os.path.exists(f):
                s0, w0 = BBOX[0] + iy * tile, BBOX[1] + ix * tile
                els = fetch((s0, w0, s0 + tile, w0 + tile), what)
                json.dump(els, open(f, "w"))
                time.sleep(2)  # be gentle with the shared servers
            for w in json.load(open(f)):
                if w.get("type") == "way" and len(w.get("geometry", [])) >= 2:
                    ways[w["id"]] = w
            print(f"{what} tile {iy * n + ix + 1}/{n * n}: {len(ways)} so far", flush=True)
    return ways.values()


def pts(w):
    return [[g["lat"], g["lon"]] for g in w["geometry"]]


if __name__ == "__main__":
    out = [{"pts": pts(w), "h": height(w.get("tags", {}))} for w in collect('"building"', TILE, CACHE) if len(w["geometry"]) >= 4]
    json.dump(out, open(OUT, "w"))
    print(len(out), "buildings,", sum(1 for b in out if b["h"]), "with a height tag ->", OUT)
    land = [{"pts": pts(w), "tags": w.get("tags", {})}
            for w in collect('~"^(highway|landuse|leisure|natural|waterway)$"~"."', 2 * TILE, CACHE + "_land")]
    json.dump(land, open(OUT.replace("_osm", "_land"), "w"))
    print(len(land), "roads and areas")
