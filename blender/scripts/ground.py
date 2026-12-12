"""Draw the city ground seen from the air: the free satellite photo is only 10 m/pixel, so OpenStreetMap roads, parks and
water are painted over it at ~0.8 m/pixel. Where OSM has streets but no mapped houses, plausible rows are filled in,
and trees are scattered clear of roads and buildings.
python ground.py  (after fetch_tiles.py and fetch_osm.py)
  -> blender/data/city_ground.jpg, city_near.jpg (0.2 m/pixel around the site), city_extra.json {"bbox": [...], "houses": [{"pts", "h"}], "trees": [[lat, lon, crown_m]]}
"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from fetch_osm import BBOX

Image.MAX_IMAGE_PIXELS = None
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
S0, W0, N0, E0 = BBOX
P = 8192
MX = (E0 - W0) * 111320.0 * math.cos(math.radians((S0 + N0) / 2)) / P  # metres per pixel
MY = (N0 - S0) * 110574.0 / P
rnd, rng = random.Random(3), np.random.default_rng(3)
load = lambda f: json.load(open(os.path.join(DATA, f)))
px = lambda pts: [((lon - W0) / (E0 - W0) * P, (N0 - lat) / (N0 - S0) * P) for lat, lon in pts]
ll = lambda x, y: [round(N0 - y / P * (N0 - S0), 7), round(W0 + x / P * (E0 - W0), 7)]


def noise(cells, amp):
    """Smooth random field, `cells` blobs across the map."""
    a = Image.fromarray(rng.normal(0, 1, (cells, cells)).astype(np.float32)).resize((P, P), Image.BICUBIC)
    return np.asarray(a) * amp


land, buildings = load("penang_land.json"), load("penang_osm.json")
meta = load("penang_height.json")


def crop(im, mode):
    w, h = im.size
    fx, fy = w / (meta["lon1"] - meta["lon0"]), h / (meta["lat1"] - meta["lat0"])
    box = ((W0 - meta["lon0"]) * fx, (meta["lat1"] - N0) * fy, (E0 - meta["lon0"]) * fx, (meta["lat1"] - S0) * fy)
    return im.resize((P, P), mode, box=box)


sat = crop(Image.open(os.path.join(DATA, "penang_sat.jpg")).convert("RGB"), Image.BICUBIC)
elev = np.load(os.path.join(DATA, "penang_height.npy")).astype(np.float32) / 65535 * meta["hmax"]
sea = np.asarray(crop(Image.fromarray(elev), Image.BILINEAR)) <= 0.5
s = np.asarray(sat).astype(np.float32)
s = s * (1 + 0.9 * np.exp(-s.mean(-1, keepdims=True) / 45))         # lift the near-black jungle
sat = Image.fromarray(np.clip(s, 0, 255).astype(np.uint8))
green = (s[..., 1] - np.maximum(s[..., 0], s[..., 2])) > 4          # vegetation in the satellite photo

def gardens(g, n):
    """Bare orange soil in the photo -> lived-in green with worn patches; mown grass a little less blue. n = noise field."""
    r, gr, b = g[..., 0], g[..., 1], g[..., 2]
    bare = np.clip((r - gr + 8) / 24, 0, 1) * np.clip(0.72 + n * 3, 0.25, 0.9)
    g = g * (1 - bare[..., None]) + np.array([90, 100, 60], np.float32) * bare[..., None]
    lawn = (gr > r) & (gr > b) & (gr > 75)
    g[..., 2] = np.where(lawn, g[..., 2] * 0.78, g[..., 2])
    return g


# ---- colours
img = sat.copy()
d = ImageDraw.Draw(img)
AREA = {"residential": (102, 106, 84), "commercial": (126, 124, 120), "retail": (126, 124, 120), "industrial": (120, 120, 118),
        "construction": (124, 112, 90), "cemetery": (104, 118, 74), "grass": (88, 108, 52), "recreation_ground": (88, 108, 52),
        "park": (84, 106, 50), "garden": (84, 106, 50), "pitch": (92, 120, 54), "golf_course": (90, 118, 54), "playground": (130, 116, 88),
        "forest": (46, 66, 32), "wood": (46, 66, 32), "scrub": (70, 88, 44), "water": (52, 74, 74), "swimming_pool": (70, 160, 178)}
WATER, PARK = {"water", "swimming_pool"}, {"park", "garden", "pitch", "golf_course", "forest", "wood", "cemetery", "recreation_ground", "grass", "scrub"}
ROAD = {"motorway": 18, "trunk": 17, "primary": 15, "secondary": 12, "tertiary": 9.5, "unclassified": 7, "residential": 7,
        "living_street": 6, "motorway_link": 8, "trunk_link": 8, "primary_link": 7, "secondary_link": 7, "service": 4.5}
kind = lambda t: t.get("leisure") or t.get("natural") or t.get("landuse")
busy, park = Image.new("L", (P, P)), Image.new("L", (P, P))          # busy = nothing may be built or planted here
db, dp = ImageDraw.Draw(busy), ImageDraw.Draw(park)
areas = [(kind(w["tags"]), px(w["pts"])) for w in land if kind(w["tags"]) in AREA and len(w["pts"]) >= 4]
for k, p in sorted(areas, key=lambda a: -abs(sum(a[1][i][0] * a[1][i - 1][1] - a[1][i - 1][0] * a[1][i][1] for i in range(len(a[1]))))):
    d.polygon(p, fill=AREA[k])                                       # biggest first, so parks sit on top of districts
    dp.polygon(p, fill=255 if k in PARK else 0)
    if k in WATER:
        db.polygon(p, fill=255)
img = Image.blend(sat.filter(ImageFilter.GaussianBlur(6)), img.filter(ImageFilter.GaussianBlur(1.2)), 0.7)
g = gardens(np.asarray(img).astype(np.float32), noise(400, 0.08))
g *= (1 + noise(160, 0.05) + noise(1400, 0.07) + rng.normal(0, 0.05, (P, P)).astype(np.float32))[..., None]
img = Image.fromarray(np.clip(np.where(sea[..., None], s, g), 0, 255).astype(np.uint8))
d = ImageDraw.Draw(img)

roads = sorted((ROAD[w["tags"]["highway"]], w["tags"]["highway"], px(w["pts"])) for w in land if w["tags"].get("highway") in ROAD)


def stroke(dr, p, width_m, fill):
    w = max(1, round(width_m / MX))
    dr.line(p, fill=fill, width=w, joint="curve")
    for x, y in (p[0], p[-1]):
        dr.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=fill)


for w, k, p in roads:
    stroke(d, p, w + 3.5, (142, 138, 130))                            # kerb and pavement
for w, k, p in roads:
    stroke(d, p, w, (70, 70, 72))
    stroke(db, p, w + 4, 255)
for w, k, p in roads:
    if w >= 12:
        stroke(d, p, 0.9, (176, 172, 158))                            # centre line
for b in buildings:
    db.polygon(px(b["pts"]), fill=255)
    d.polygon(px(b["pts"]), fill=(110, 106, 100))
for w in land:
    if w["tags"].get("waterway") in ("river", "canal", "stream", "drain"):
        ww = 14 if w["tags"]["waterway"] == "river" else 4
        stroke(d, px(w["pts"]), ww, (62, 78, 70)); stroke(db, px(w["pts"]), ww, 255)
img.save(os.path.join(DATA, "city_ground.jpg"), quality=93)

# ---- the same map again, sharp, for the part the camera circles over: 1.6 km around the site at 0.2 m/pixel
HALF = 800.0
cxp, cyp = px([(meta["site"]["lat"], meta["site"]["lon"])])[0]
kx, ky = P / (2 * HALF / MX), P / (2 * HALF / MY)                     # zoom
near = lambda p: [((x - cxp) * kx + P / 2, (y - cyp) * ky + P / 2) for x, y in p]
NM = 2 * HALF / P                                                    # metres per pixel here
seen = lambda q: any(-P * .3 < x < P * 1.3 and -P * .3 < y < P * 1.3 for x, y in q)


def nstroke(dr, p, width_m, fill):
    w = max(1, round(width_m / NM))
    dr.line(p, fill=fill, width=w, joint="curve")
    for x, y in p:
        dr.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=fill)


box = (cxp - HALF / MX, cyp - HALF / MY, cxp + HALF / MX, cyp + HALF / MY)
soft = sat.filter(ImageFilter.GaussianBlur(6)).resize((P, P), Image.BICUBIC, box=box)
n_im = soft.copy(); nd = ImageDraw.Draw(n_im)
for k, p in sorted(areas, key=lambda a: -abs(sum(a[1][i][0] * a[1][i - 1][1] - a[1][i - 1][0] * a[1][i][1] for i in range(len(a[1]))))):
    if seen(near(p)):
        nd.polygon(near(p), fill=AREA[k])
g = np.asarray(Image.blend(soft, n_im.filter(ImageFilter.GaussianBlur(5)), 0.62)).astype(np.float32)
fine = noise(90, 0.06) + noise(500, 0.07) + noise(2400, 0.08) + rng.normal(0, 0.07, (P, P)).astype(np.float32)
g = gardens(g, noise(120, 0.07) + noise(700, 0.05))
dry = np.clip(noise(45, 0.5) + noise(260, 0.35), 0, 1)[..., None]     # worn, drier patches in the grass
g = g * (1 - 0.22 * dry) + np.array([118, 108, 78], np.float32) * 0.22 * dry
n_im = Image.fromarray(np.clip(g * (1 + fine)[..., None], 0, 255).astype(np.uint8)); nd = ImageDraw.Draw(n_im)
nroads = [(w, k, near(p)) for w, k, p in roads if seen(near(p))]
for w, k, p in nroads:
    nstroke(nd, p, w + 3.0, (132, 129, 122))
for w, k, p in nroads:
    nstroke(nd, p, w, (66, 66, 68))
for w, k, p in nroads:
    if w >= 7:
        for (xa, ya), (xb, yb) in zip(p, p[1:]):                     # dashed centre line
            n = math.hypot(xb - xa, yb - ya) * NM
            for t in np.arange(0, n, 6.0):
                q = [(xa + (xb - xa) * min(u, n) / max(n, .1), ya + (yb - ya) * min(u, n) / max(n, .1)) for u in (t, t + 2.5)]
                nd.line(q, fill=(190, 188, 178), width=max(1, round(.18 / NM)))
for b in buildings:
    q = near(px(b["pts"]))
    if seen(q):
        nd.polygon(q, fill=(108, 105, 99))
n_im = np.asarray(n_im.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) * (1 + rng.normal(0, 0.035, (P, P, 1)).astype(np.float32))
Image.fromarray(np.clip(n_im, 0, 255).astype(np.uint8)).save(os.path.join(DATA, "city_near.jpg"), quality=93)
a, b = ll(box[0], box[3]), ll(box[2], box[1])
near_bbox = [a[0], a[1], b[0], b[1]]                                  # south, west, north, east

# ---- houses along streets that OSM has not mapped
occ = np.asarray(busy).astype(bool) | np.asarray(park).astype(bool) | sea
occ = np.array(occ)
forest = np.asarray(Image.fromarray((green * 255).astype(np.uint8)).resize((512, 512), Image.BOX).resize((P, P))) > 190
houses = []


def cells(cx, cy, ux, uy, L, D):
    """Pixel indices covered by a rectangle of L x D metres (u = direction along the street)."""
    a, b = np.meshgrid(np.arange(-L / 2, L / 2 + .1, 0.8), np.arange(-D / 2, D / 2 + .1, 0.8))
    x, y = cx + (a * ux - b * uy) / MX, cy + (a * uy + b * ux) / MY
    return np.clip(y, 0, P - 1).astype(int), np.clip(x, 0, P - 1).astype(int)


for w, k, p in roads:
    if k not in ("residential", "living_street", "unclassified", "tertiary", "secondary"):
        continue
    terrace = rnd.random() < 0.65
    for (xa, ya), (xb, yb) in zip(p, p[1:]):
        dx, dy = (xb - xa) * MX, (yb - ya) * MY
        n = math.hypot(dx, dy)
        if n < 10:
            continue
        ux, uy = dx / n, dy / n
        for side in (-1, 1):
            t = 4.0
            while True:
                L, D = (rnd.uniform(24, 54), rnd.uniform(13, 17)) if terrace else (rnd.uniform(10, 15), rnd.uniform(11, 15))
                L = min(L, n - t - 2)
                if L < 9:
                    break
                off = side * (w / 2 + 5 + D / 2)
                cx, cy = xa + ((t + L / 2) * ux - off * uy) / MX, ya + ((t + L / 2) * uy + off * ux) / MY
                if 0 < cx < P and 0 < cy < P and not forest[int(cy), int(cx)]:
                    c = cells(cx, cy, ux, uy, L + 2, D + 2)
                    if not occ[c].any():
                        occ[c] = True
                        q = [(cx + (a * ux - b * uy) / MX, cy + (a * uy + b * ux) / MY)
                             for a, b in ((-L / 2, -D / 2), (L / 2, -D / 2), (L / 2, D / 2), (-L / 2, D / 2))]
                        houses.append({"pts": [ll(*v) for v in q], "h": round(rnd.uniform(6.2, 8.5), 1)})
                t += L + (6 if terrace else 4)

# ---- trees: dense where the photo is green, sparse in gardens and along streets
hard = np.asarray(busy).astype(bool) | sea
built = occ & ~np.asarray(park).astype(bool)
grn = np.asarray(Image.fromarray((green * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8))) / 255.0
# jungle = green over a wide area; the turf club infield is green but mown
wood = np.asarray(Image.fromarray((green * 255).astype(np.uint8)).resize((200, 200), Image.BOX).resize((P, P), Image.BILINEAR)) > 215
wood &= ~np.asarray(park).astype(bool)
turf = Image.new("L", (P, P)); dt = ImageDraw.Draw(turf)
for w in land:
    if "Turf" in w["tags"].get("name", "") or w["tags"].get("leisure") in ("track", "horse_riding", "pitch", "golf_course"):
        if len(w["pts"]) > 3:
            dt.polygon(px(w["pts"]), fill=255)
for w, k, p in roads:                                                # closed oval tracks mapped as roads
    if p[0] == p[-1] and math.hypot(max(v[0] for v in p) - min(v[0] for v in p), max(v[1] for v in p) - min(v[1] for v in p)) * MX > 500 \
            and 5.412 < N0 - p[0][1] / P * (N0 - S0) < 5.421:
        dt.polygon(p, fill=255)
mown = np.asarray(turf).astype(bool)
wood &= ~mown
trees = []
for x, y in rng.uniform(0, P, (420000, 2)):
    i, j = int(y), int(x)
    if hard[i, j] or built[i, j] or mown[i, j]:
        continue
    wild = wood[i, j]
    if rng.random() < (1.0 if wild else 0.05 + 0.35 * grn[i, j]):
        trees.append(ll(x, y) + [round(float(rng.uniform(11, 18) if wild else rng.uniform(5, 11)), 1)])
json.dump({"bbox": BBOX, "near": near_bbox, "houses": houses, "trees": trees}, open(os.path.join(DATA, "city_extra.json"), "w"))
print(len(roads), "roads,", len(areas), "areas,", len(houses), "filled-in house blocks,", len(trees), "trees")
