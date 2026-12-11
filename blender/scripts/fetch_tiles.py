"""Download open elevation (AWS Terrain Tiles, terrarium) and Sentinel-2 cloudless
imagery (EOX, CC BY 4.0) for Penang and stitch them into single images.

Outputs (blender/data):
  penang_height.png   16-bit grayscale heightmap (metres, 0..HMAX mapped to 0..65535)
  penang_height.json  bbox + scale metadata
  penang_sat.jpg      stitched satellite texture covering the same bbox
"""
import io, json, math, os, sys, concurrent.futures as cf, urllib.request
from PIL import Image
import numpy as np

ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(ROOT, exist_ok=True)

# Penang island + strait + Butterworth edge
LON0, LON1 = 100.150, 100.420
LAT0, LAT1 = 5.220, 5.500
UA = {"User-Agent": "interactive-residence-build/1.0"}
HMAX = 900.0  # Penang Hill ~833 m


def tile_xy(lat, lon, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return dest
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                data = r.read()
            with open(dest, "wb") as f:
                f.write(data)
            return dest
        except Exception as e:  # noqa
            err = e
    raise RuntimeError(f"{url}: {err}")


def mosaic(kind, z, url_fmt, ext):
    fx0, fy0 = tile_xy(LAT1, LON0, z)
    fx1, fy1 = tile_xy(LAT0, LON1, z)
    x0, y0, x1, y1 = int(fx0), int(fy0), int(fx1), int(fy1)
    cache = os.path.join(ROOT, f"tiles_{kind}_{z}")
    os.makedirs(cache, exist_ok=True)
    jobs = {}
    with cf.ThreadPoolExecutor(8) as ex:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                dest = os.path.join(cache, f"{x}_{y}.{ext}")
                jobs[(x, y)] = ex.submit(fetch, url_fmt.format(z=z, x=x, y=y), dest)
        for k, j in jobs.items():
            j.result()
    W, H = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
    mode = "RGB"
    canvas = Image.new(mode, (W, H))
    for (x, y), j in jobs.items():
        canvas.paste(Image.open(j.result()).convert(mode), ((x - x0) * 256, (y - y0) * 256))
    # crop to exact bbox
    crop = (round((fx0 - x0) * 256), round((fy0 - y0) * 256), round((fx1 - x0) * 256), round((fy1 - y0) * 256))
    print(kind, z, "tiles", len(jobs), "crop", crop)
    return canvas.crop(crop)


def main():
    elev = mosaic("elev", 13, "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png", "png")
    a = np.asarray(elev).astype(np.float64)
    h = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    h = np.clip(h, 0, HMAX)
    h16 = (h / HMAX * 65535).astype(np.uint16)
    Image.fromarray(h16).save(os.path.join(ROOT, "penang_height.png"))
    np.save(os.path.join(ROOT, "penang_height.npy"), h16)  # Blender's Python has numpy but no PIL

    sat = mosaic("sat", 15, "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg", "jpg")
    sat.save(os.path.join(ROOT, "penang_sat.jpg"), quality=92)

    # metric size of bbox (approx, local)
    lat_c = math.radians((LAT0 + LAT1) / 2)
    w_m = (LON1 - LON0) * 111320 * math.cos(lat_c)
    h_m = (LAT1 - LAT0) * 110574
    meta = dict(lon0=LON0, lon1=LON1, lat0=LAT0, lat1=LAT1, width_m=w_m, height_m=h_m, hmax=HMAX,
                site=dict(lat=5.4185778, lon=100.2968653), height_px=list(elev.size), sat_px=list(sat.size))
    json.dump(meta, open(os.path.join(ROOT, "penang_height.json"), "w"), indent=2)
    print(meta)


if __name__ == "__main__":
    main()
