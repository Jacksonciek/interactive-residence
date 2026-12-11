"""Download CC0 assets from Poly Haven (polyhaven.com) into blender/downloads.

Textures: 2k JPG maps (diffuse, normal GL, roughness, ao/disp where present).
Models:   2k .blend file + its referenced textures (kept at their relative paths).
"""
import json, os, sys, urllib.request, concurrent.futures as cf

ROOT = os.path.join(os.path.dirname(__file__), "..", "downloads")
UA = {"User-Agent": "interactive-residence-build/1.0"}
RES = "2k"

TEXTURES = [
    "wood_floor", "wood_floor_deck", "fine_grained_wood", "marble_01", "large_floor_tiles_02",
    "painted_plaster_wall", "rectangular_paving", "marble_mosaic_tiles", "leafy_grass",
    "asphalt_02", "fabric_pattern_05", "granite_tile_02", "concrete_floor_02",
]
MODELS = [
    # vegetation
    "island_tree_01", "island_tree_02", "island_tree_03", "jacaranda_tree", "tree_small_02",
    "shrub_01", "shrub_02", "shrub_04", "pachira_aquatica_01", "calathea_orbifolia_01",
    "potted_plant_01", "potted_plant_04", "fern_02", "grass_medium_01",
    # furniture & decor
    "sofa_03", "modern_arm_chair_01", "modern_coffee_table_01", "coffee_table_round_01",
    "side_table_01", "dining_chair_02", "bar_chair_round_01", "ceramic_vase_01", "ceramic_vase_03",
    "throw_pillows_01", "decorative_book_set_01", "standing_picture_frame_01",
    "outdoor_table_chair_set_01", "modern_ceiling_lamp_01",
]


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        data = r.read()
    with open(dest + ".part", "wb") as f:
        f.write(data)
    os.replace(dest + ".part", dest)


def plan_texture(tid):
    files = get_json(f"https://api.polyhaven.com/files/{tid}")
    jobs = []
    wanted = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "AO": "ao", "Displacement": "disp"}
    for key, short in wanted.items():
        if key in files and RES in files[key]:
            fmt = files[key][RES].get("jpg") or files[key][RES].get("png")
            if fmt:
                ext = fmt["url"].rsplit(".", 1)[-1]
                jobs.append((fmt["url"], os.path.join(ROOT, "textures", tid, f"{short}.{ext}")))
    return jobs


def plan_model(mid):
    files = get_json(f"https://api.polyhaven.com/files/{mid}")
    b = files["blend"][RES]["blend"]
    base = os.path.join(ROOT, "models", mid)
    jobs = [(b["url"], os.path.join(base, f"{mid}.blend"))]
    for rel, info in b.get("include", {}).items():
        jobs.append((info["url"], os.path.join(base, rel)))
    return jobs


def main():
    jobs = []
    with cf.ThreadPoolExecutor(6) as ex:
        for js in ex.map(plan_texture, TEXTURES):
            jobs += js
        for js in ex.map(plan_model, MODELS):
            jobs += js
    print("files:", len(jobs))
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda j: fetch(*j), jobs))
    total = sum(os.path.getsize(d) for _, d in jobs)
    print(f"done, {total/1e6:.0f} MB")


if __name__ == "__main__":
    main()
