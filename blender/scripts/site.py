"""Jesselton Courtyard site: rows of villas around a lagoon pool, set in real terrain.

Row A (hero row) faces north (+Y) onto the lagoon; Row B faces it across the lagoon.
Hero = middle unit of row A. Builds and saves blender/scenes/site.blend.
"""
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J
import unit as U
import terrain as T
import city
import plants

BLOCKS = (6, 7, 6)            # units per block along the pool spine (komplek.png)
GAP = 10.0                    # cross walkway between blocks
W, D, GARDEN, GND = U.W, U.D, U.GARDEN, U.GND
SETBACK = 1.2                 # every other unit steps back, as in building.png
LAG_Y0 = D + GARDEN          # 25.275 : end of row A gardens
LAG_W = 26.0
LAG_Y1 = LAG_Y0 + LAG_W      # start of row B gardens
ROW_B_OY = LAG_Y1 + D + GARDEN
LEN = sum(BLOCKS) * W + GAP * (len(BLOCKS) - 1)
# (block, index in block, x origin) for every unit position along a row
SLOTS = []
for _b, _n in enumerate(BLOCKS):
    for _k in range(_n):
        SLOTS.append((_b, _k, sum(BLOCKS[:_b]) * W + _b * GAP + _k * W))
HERO_SLOT = (1, 3)            # middle unit of the middle block
HERO_X = next(x for b, k, x in SLOTS if (b, k) == HERO_SLOT)
HERO_CX = HERO_X + W / 2
HERO_CAM = (HERO_CX, LAG_Y1 - 1.1, 4.6)  # on the far walkway, looking at the hero facade
CLUB_X = (HERO_X + 2.5 * W + 4.0, HERO_X + 2.5 * W + 18.0)  # clubhouse deck across the pool, right of the hero view


SITE_PAD = (-24, -62, LEN + 24, ROW_B_OY + 62)  # x0, y0, x1, y1 of the complex; the real city starts outside it
NORTH_TURN = -90.0            # pool spine runs north-south (komplek.png): site +X = north, +Y = west
SKY = os.path.join(J.ROOT, "downloads", "hdri", "the_sky_is_on_fire_8k.hdr")  # Poly Haven, CC0
SKY_TURN = 44.0               # puts the burning clouds behind the hero unit
SUN_FROM = (-0.62, 0.70, 0.42)  # warm sun, just high enough to clear row B, raking across the hero facade from behind the camera


def set_back(k):
    return SETBACK if k % 2 == 0 else 0.0  # hero (k=3) stays forward
rnd = random.Random(11)


def inst(name, c, loc, rot=0.0, col=None):
    e = bpy.data.objects.new(name, None)
    e.instance_type = "COLLECTION"
    e.instance_collection = c
    e.location = loc
    e.rotation_euler = (0, 0, math.radians(rot))
    return J.link(e, col)


def rows(core, LF1, LF2, LEXT, col):
    """Every unit: core + exterior lights; neighbours get random interior lights.
    The hero's own interior lights are separate empties named HERO_L1 / HERO_L2."""
    specs = []
    for b, k, x in SLOTS:
        sb = set_back(k)
        i = (b, k)
        specs.append(("A", i, (x, -sb, 0), 0))                      # row A, garden north
        specs.append(("B", i, (x + W, ROW_B_OY + sb, 0), 180))      # row B, garden south
        specs.append(("C", i, (x + W, -17.0 - SETBACK - sb, 0), 180))  # back row, behind road
        specs.append(("D", i, (x, ROW_B_OY + 17.0 + SETBACK + sb, 0), 0))
    for r, i, loc, rot in specs:
        tag = f"{r}{i[0]}_{i[1]}"
        inst("u_" + tag, core, loc, rot, col)
        inst("ue_" + tag, LEXT, loc, rot, col)
        if (r, i) != ("A", HERO_SLOT):  # garden tree, left out in front of the hero (user request)
            gx, gy = (7.3, D + 2.2) if rot == 0 else (-7.3, -(D + 2.2))
            J.place("tree_small_02", loc[0] + gx, loc[1] + gy, GND, rot=40, fit=(2, 4.5), col=col)
        if (r, i) == ("A", HERO_SLOT):
            inst("HERO_L1", LF1, loc, rot, col)
            inst("HERO_L2", LF2, loc, rot, col)
            continue
        if rnd.random() < 0.55:
            inst("ul1_" + tag, LF1, loc, rot, col)
        if rnd.random() < 0.45:
            inst("ul2_" + tag, LF2, loc, rot, col)


def pool_edge(x):
    """Centre line and half width of the pool at x: a long, gently meandering channel."""
    cy = (LAG_Y0 + LAG_Y1) / 2 + 1.4 * math.sin(2 * math.pi * x / 61 + 0.4)
    h = 5.6 + 1.9 * math.sin(2 * math.pi * x / 37 + 1.1) + 0.9 * math.sin(2 * math.pi * x / 13 + 0.3)
    t = min(1.0, (x - 3.0) / 9.0, (LEN - 3.0 - x) / 9.0)        # round the two ends
    return cy, max(0.4, h * math.sqrt(max(t, 0.0)))


def lagoon_outline(n=420):
    """Closed CCW outline: south edge west->east, then north edge east->west."""
    xs = [3.0 + (LEN - 6.0) * k / (n // 2 - 1) for k in range(n // 2)]
    south = [(x, pool_edge(x)[0] - pool_edge(x)[1]) for x in xs]
    north = [(x, pool_edge(x)[0] + pool_edge(x)[1]) for x in reversed(xs)]
    return south + north


ISLANDS = [(0.12, 1.0, 3.2, 1.8), (0.27, -1.4, 4.2, 2.1), (0.37, 1.2, 3.0, 1.6), (0.71, -1.0, 3.6, 1.9),
           (0.86, 1.3, 4.0, 2.0), (0.95, 0.0, 2.6, 1.4)]  # (fraction of LEN, y offset, rx, ry), none in the hero view


def landscape(col):
    J.set_coll(col)
    lawn = U.M["lawn"]
    pav = U.M["pavers"]
    tiles = J.pbr("pool_mosaic", "marble_mosaic_tiles", size=0.6, tint=(0.18, 0.66, 0.85), sat=1.0, val=1.3, coat=0.5)  # turquoise, as pool-view-1/2
    p = tiles.node_tree.nodes["Principled BSDF"]                   # underwater lighting: the whole basin glows softly
    tiles.node_tree.links.new(p.inputs["Base Color"].links[0].from_socket, p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 0.9
    coping = J.pbr("coping", "marble_01", size=2.0, tint=(0.9, 0.89, 0.86), sat=0.2, val=1.1)
    # ground slab for the whole lagoon strip with the pool cut out
    gnd = J.box("lagoon_ground", -6, LAG_Y0, GND - 1.5, LEN + 6, LAG_Y1, GND, lawn)
    pts = lagoon_outline()
    def wider(d):  # outline pushed d metres outwards (it is counter-clockwise)
        out = []
        for k, (x, y) in enumerate(pts):
            tx, ty = pts[(k + 1) % len(pts)][0] - pts[k - 1][0], pts[(k + 1) % len(pts)][1] - pts[k - 1][1]
            L = math.hypot(tx, ty) or 1
            out.append((x + ty / L * d, y - tx / L * d))
        return out

    cut = J.poly_prism("pool_cut", wider(0.06), GND - 1.2, GND + 0.5)  # a little wider than the tiles, or lawn shows on the pool wall
    cut.hide_render = True
    cut.hide_viewport = True
    b = gnd.modifiers.new("pool", "BOOLEAN")
    b.object = cut
    b.operation = "DIFFERENCE"
    b.solver = "EXACT"
    # pool basin, water, coping ring
    J.poly_prism("pool_floor", pts, GND - 1.25, GND - 1.0, tiles)
    J.poly_prism("pool_water", pts, GND - 1.0, GND - 0.18, J.water("pool_water")).visible_shadow = False  # else the basin sits in shadow and the water reads black
    # walls of basin (mosaic) = outline extruded as thin skin
    import bmesh
    bm = bmesh.new()
    vs0 = [bm.verts.new((x, y, GND - 1.0)) for x, y in pts]
    vs1 = [bm.verts.new((x, y, GND)) for x, y in pts]
    n = len(pts)
    for k in range(n):
        bm.faces.new((vs0[k], vs0[(k + 1) % n], vs1[(k + 1) % n], vs1[k]))
    bm.normal_update()
    J._box_uv(bm)
    J.mesh_from_bm("pool_wall", bm, tiles)
    # stone coping as a 0.45 m band, offset along the outline's outward normal (outline is CCW)
    cx, cy = LEN / 2, (LAG_Y0 + LAG_Y1) / 2
    bm = bmesh.new()
    inner = [bm.verts.new((x, y, GND + 0.02)) for x, y in pts]
    outer = [bm.verts.new((x, y, GND + 0.02)) for x, y in wider(0.45)]
    for k in range(n):
        bm.faces.new((inner[k], inner[(k + 1) % n], outer[(k + 1) % n], outer[k]))
    bm.normal_update(); J._box_uv(bm)
    J.mesh_from_bm("pool_coping", bm, coping)
    # planting islands in the lagoon
    for k, (f, dy, rx, ry) in enumerate(ISLANDS):
        ix = LEN * f
        iy = pool_edge(ix)[0] + dy
        ry = min(ry, pool_edge(ix)[1] - abs(dy) - 0.8)
        if ry < 0.8:
            continue
        isl = J.ellipse_pts(ix, iy, rx, ry, 48)
        J.poly_prism(f"island_{k}", isl, GND - 1.0, GND + 0.35, coping)
        J.poly_prism(f"island_soil_{k}", J.ellipse_pts(ix, iy, rx - 0.2, ry - 0.2, 48), GND + 0.3, GND + 0.37, U.M["soil"])
        for j in range(int(rx * ry)):
            a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(0, 0.75)
            J.place(rnd.choice(["shrub_01", "shrub_04", "calathea_orbifolia_01", "fern_02"]),
                    ix + math.cos(a) * rx * rr, iy + math.sin(a) * ry * rr, GND + 0.37,
                    rot=rnd.uniform(0, 360), fit=(2, rnd.uniform(0.6, 1.1)))
        J.place("jacaranda_tree" if k % 2 else "island_tree_02", ix, iy, GND + 0.37, rot=rnd.uniform(0, 360),
                fit=(2, 8.5 if k % 2 else 9.5))
    # walkways in front of both garden lines
    for y0, y1 in ((LAG_Y0, LAG_Y0 + 2.2), (LAG_Y1 - 2.2, LAG_Y1)):
        J.box("walk", -6, y0, GND - 0.02, LEN + 6, y1, GND + 0.02, pav)
    # trees along the walkways at unit boundaries, shrubs at the pool edge
    for b, k, x in SLOTS:
        for y in (LAG_Y0 + 3.4, LAG_Y1 - 3.4):
            if abs(x - HERO_CX) < 9 or CLUB_X[0] - 3 < x < CLUB_X[1] + 3:
                continue  # keep the hero facade, the hero camera's view and the clubhouse clear
            J.place(rnd.choice(["island_tree_01", "island_tree_03", "tree_small_02"]), x - 0.3 + rnd.uniform(-0.4, 0.4), y,
                    GND, rot=rnd.uniform(0, 360), fit=(2, rnd.uniform(8.0, 11.0)))
    for k in range(0, len(pts), 5):
        x, y = pts[k]
        dy = 1.3 if y > pool_edge(x)[0] else -1.3   # just outside the coping
        if math.hypot(x - HERO_CAM[0], y - HERO_CAM[1]) < 12 or CLUB_X[0] < x < CLUB_X[1] or rnd.random() < 0.45:
            continue  # keep the hero camera's foreground and the clubhouse deck clear
        plants.put(plants.bush(), x, y + dy, GND, rnd.uniform(0, 360), rnd.uniform(0.6, 1.15))
    def on_lawn(x, y, half):
        if CLUB_X[0] - half < x < CLUB_X[1] + half:
            return False
        if x < 2.5 - half or x > LEN - 2.5 + half:
            return True
        return all(abs(y - c) > h + 0.5 + half for c, h in (pool_edge(min(max(x + d, 3), LEN - 3)) for d in (-half, half)))

    # grass between the walkways and the pool, hedge along the garden walls (building.png)
    for y0, y1 in ((LAG_Y0 + 2.2, (LAG_Y0 + LAG_Y1) / 2), ((LAG_Y0 + LAG_Y1) / 2, LAG_Y1 - 2.2)):
        plants.lawn(-6, y0, LEN + 6, y1, GND, on_lawn)
    for b, k, x in SLOTS:
        for m in range(8):
            xx = x + (m + 0.5) * W / 8
            plants.put(plants.hedge(), xx, LAG_Y0 - set_back(k) + 0.3, GND, rnd.choice((0, 180)), 1.06)
            plants.put(plants.hedge(), xx, LAG_Y1 + set_back(k) - 0.3, GND, rnd.choice((0, 180)), 1.06)
    # roads + verges
    asphalt = J.pbr("asphalt", "asphalt_02", size=4.0, val=0.9)
    for y0, y1 in ((-12.0 - SETBACK, -5.0 - SETBACK), (ROW_B_OY + 5.0 + SETBACK, ROW_B_OY + 12.0 + SETBACK)):
        J.box("road", SITE_PAD[0], y0, GND - 0.2, SITE_PAD[2], y1, GND - 0.05, asphalt)
    for x0 in (-14.0, LEN + 7.0):  # ring road ends
        J.box("road_end", x0, -12.0 - SETBACK, GND - 0.2, x0 + 7.0, ROW_B_OY + 12.0 + SETBACK, GND - 0.05, asphalt)
    # paving in front of set-back gardens, cross walkways between blocks
    for b, k, x in SLOTS:
        if set_back(k):
            J.box("walk_sb", x, LAG_Y0 - SETBACK, GND - 0.02, x + W, LAG_Y0, GND + 0.02, pav)
            J.box("walk_sb", x, LAG_Y1, GND - 0.02, x + W, LAG_Y1 + SETBACK, GND + 0.02, pav)
    for b in range(1, len(BLOCKS)):
        x0 = sum(BLOCKS[:b]) * W + (b - 1) * GAP
        J.box("cross_walk", x0 + 2.0, -5.0 - SETBACK, GND - 0.02, x0 + GAP - 2.0, ROW_B_OY + 5.0 + SETBACK, GND + 0.02, pav)
        for y in (-2.0, 8.0, 18.0, ROW_B_OY - 2.0, ROW_B_OY - 12.0, ROW_B_OY - 22.0):
            for xx in (x0 + 0.9, x0 + GAP - 0.9):
                J.place(rnd.choice(["island_tree_01", "island_tree_03"]), xx, y, GND, rot=rnd.uniform(0, 360),
                        fit=(2, rnd.uniform(8.0, 10.0)))
    clubhouse(coping)
    px0, py0, px1, py1 = SITE_PAD
    for x0, y0, x1, y1 in ((px0, py0, px1, LAG_Y0), (px0, LAG_Y1, px1, py1), (px0, LAG_Y0, 0, LAG_Y1), (LEN, LAG_Y0, px1, LAG_Y1)):
        J.box("site_pad", x0, y0, GND - 1.2, x1, y1, GND - 0.21, lawn)  # around the pool strip, never under its water
    # pool lights
    for k in range(0, len(pts), 8):
        x, y = pts[k]
        lt = J.point_light(f"pool_lt_{k}", (x + (LEN / 2 - x) * 0.02, y + (cy - y) * 0.06, GND - 0.75), 120, (0.55, 0.92, 1.0), radius=0.15)
        lt.visible_camera = lt.visible_transmission = lt.visible_glossy = False  # glow only, no visible bulb
    J.set_coll(None)


def clubhouse(stone):
    """Glass pavilion on a timber deck spanning the pool (komplek.png 'K')."""
    x0, x1 = CLUB_X
    cy = (LAG_Y0 + LAG_Y1) / 2
    deck = U.M["deck"]
    J.box("club_deck", x0, LAG_Y0 + 2.2, GND - 0.1, x1, LAG_Y1 - 2.2, GND + 0.12, deck)
    J.box("club_floor", x0 + 2.0, cy - 4.0, GND + 0.12, x1 - 2.0, cy + 4.0, GND + 0.2, stone)
    J.box("club_glass", x0 + 2.4, cy - 3.6, GND + 0.2, x1 - 2.4, cy + 3.6, GND + 3.4, J.glass("club_glass_m"))
    J.box("club_roof", x0 + 0.8, cy - 5.2, GND + 3.4, x1 - 0.8, cy + 5.2, GND + 3.85, U.M["ext_white"])
    for xx in (x0 + 2.2, x1 - 2.4):
        for yy in (cy - 3.8, cy + 3.6):
            J.box("club_col", xx, yy, GND + 0.2, xx + 0.2, yy + 0.2, GND + 3.4, U.M["ext_white"])
    J.area_light("club_glow", ((x0 + x1) / 2, cy, GND + 3.3), x1 - x0 - 6, 2500, J.kelvin(3200), shape="RECTANGLE", size_y=6.0)


def surroundings(col):
    """Real terrain and city around the site + a belt of detailed trees just outside the complex."""
    centre = (LEN / 2, (LAG_Y0 + LAG_Y1) / 2)
    t = T.build("terrain_site", half_size=4500, step=1, site_xy=centre, site_z=GND - 0.6,
                flat_r0=170, flat_r1=330, col=col, turn=NORTH_TURN)
    for v in t.data.vertices:  # sink the ground under the complex, or it fills the pool basin
        if SITE_PAD[0] < v.co.x < SITE_PAD[2] and SITE_PAD[1] < v.co.y < SITE_PAD[3]:
            v.co.z -= 2.0
    t.visible_shadow = False  # Penang Hill would hide the sunset sun from the site; keep the warm light
    if os.path.exists(city.EXTRA):  # real Penang around it (fetch_osm.py, ground.py); our own model replaces the real site
        meta, _ = T.load()
        city.build((meta["site"]["lat"], meta["site"]["lon"]), centre, NORTH_TURN,
                   SITE_PAD, col, terrain=t)
    J.set_coll(col)
    trees = ["island_tree_01", "island_tree_02", "island_tree_03", "tree_small_02"]
    k = 0
    while k < 110:
        x, y = rnd.uniform(SITE_PAD[0], SITE_PAD[2]), rnd.uniform(SITE_PAD[1], SITE_PAD[3])
        if SITE_PAD[0] + 12 < x < SITE_PAD[2] - 12 and SITE_PAD[1] + 12 < y < SITE_PAD[3] - 12:
            continue
        J.place(rnd.choice(trees), x, y, GND - 0.6, rot=rnd.uniform(0, 360), fit=(2, rnd.uniform(9, 16)))
        k += 1
    J.set_coll(None)


def build(save=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    core, LF1, LF2, LEXT = U.build()
    for c in (core, LF1, LF2, LEXT):        # unit collections become instance sources only
        bpy.context.scene.collection.children.unlink(c)
        J.coll("_unit_sources").children.link(c)
    site = J.coll("SITE")
    rows(core, LF1, LF2, LEXT, site)
    landscape(site)
    surroundings(J.coll("SURROUNDINGS"))
    for name in ("_asset_library", "_unit_sources"):
        lc = bpy.context.view_layer.layer_collection.children.get(name)
        if lc:
            lc.exclude = True
    sc["hero_x"], sc["site_cx"] = HERO_X, LEN / 2  # read by shots.py
    sc.world = J.hdri_world(SKY, SKY_TURN, 1.1, sat=1.15)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 7.0, math.radians(1.0), (1.0, 0.6, 0.33)
    sun.rotation_euler = J.look_rot(SUN_FROM, (0, 0, 0))
    J.link(sun, sc.collection)
    J.cycles(sc, samples=64, res=(1920, 1080), adaptive=0.03)
    sc.view_settings.exposure = -0.4
    J.haze(sc)
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(J.ROOT, "scenes", "site.blend"))
    return sc


if __name__ == "__main__":
    build()
