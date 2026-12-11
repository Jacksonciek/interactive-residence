"""Jesselton Courtyard site: rows of villas around a lagoon pool, set in real terrain.

Row A (hero row) faces north (+Y) onto the lagoon; Row B faces it across the lagoon.
Hero = middle unit of row A. Builds and saves blender/scenes/site.blend.
"""
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J
import unit as U
import terrain as T

N = 9
HERO = 4
W, D, GARDEN, GND = U.W, U.D, U.GARDEN, U.GND
LAG_Y0 = D + GARDEN          # 25.275 : end of row A gardens
LAG_W = 26.0
LAG_Y1 = LAG_Y0 + LAG_W      # start of row B gardens
ROW_B_OY = LAG_Y1 + D + GARDEN
LEN = N * W
HERO_X = HERO * W            # hero unit origin x
HERO_CX = HERO_X + W / 2
HERO_CAM = (HERO_CX, LAG_Y1 - 1.1, 4.6)  # on the far walkway, looking at the hero facade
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
    for i in range(N):
        specs.append(("A", i, (i * W, 0, 0), 0))                         # row A, garden north
        specs.append(("B", i, ((i + 1) * W, ROW_B_OY, 0), 180))          # row B, garden south
        specs.append(("C", i, ((i + 1) * W, -17.0, 0), 180))             # back row, behind road
        specs.append(("D", i, (i * W, ROW_B_OY + 17.0, 0), 0))
    for r, i, loc, rot in specs:
        tag = f"{r}{i}"
        inst("u_" + tag, core, loc, rot, col)
        inst("ue_" + tag, LEXT, loc, rot, col)
        if (r, i) == ("A", HERO):
            inst("HERO_L1", LF1, loc, rot, col)
            inst("HERO_L2", LF2, loc, rot, col)
            continue
        if rnd.random() < 0.55:
            inst("ul1_" + tag, LF1, loc, rot, col)
        if rnd.random() < 0.45:
            inst("ul2_" + tag, LF2, loc, rot, col)


def lagoon_outline(n=160):
    """Organic closed outline inside the lagoon strip (between the two garden lines)."""
    cx, cy = LEN / 2, (LAG_Y0 + LAG_Y1) / 2
    rx, ry = LEN / 2 - 3.0, LAG_W / 2 - 4.2
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        # superellipse (squarish, long) + gentle wobble
        c, s = math.cos(a), math.sin(a)
        e = 0.35
        x = cx + rx * math.copysign(abs(c) ** e, c)
        wob = 1.0 + 0.16 * math.sin(3 * a + 0.6) + 0.1 * math.sin(7 * a + 1.3)
        y = cy + ry * math.copysign(abs(s) ** 0.9, s) * wob
        pts.append((x, y))
    return pts


def landscape(col):
    J.set_coll(col)
    lawn = U.M["lawn"]
    pav = U.M["pavers"]
    tiles = J.pbr("pool_mosaic", "marble_mosaic_tiles", size=0.6, tint=(0.25, 0.62, 0.85), sat=0.4, val=1.1, coat=0.5)
    coping = J.pbr("coping", "marble_01", size=2.0, tint=(0.9, 0.89, 0.86), sat=0.2, val=1.1)
    # ground slab for the whole lagoon strip with the pool cut out
    gnd = J.box("lagoon_ground", -6, LAG_Y0, GND - 1.5, LEN + 6, LAG_Y1, GND, lawn)
    pts = lagoon_outline()
    cut = J.poly_prism("pool_cut", pts, GND - 1.2, GND + 0.5)
    cut.hide_render = True
    cut.hide_viewport = True
    b = gnd.modifiers.new("pool", "BOOLEAN")
    b.object = cut
    b.operation = "DIFFERENCE"
    b.solver = "EXACT"
    # pool basin, water, coping ring
    J.poly_prism("pool_floor", pts, GND - 1.25, GND - 1.0, tiles)
    J.poly_prism("pool_water", pts, GND - 1.0, GND - 0.18, J.water("pool_water"))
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
    outer = []
    for k, (x, y) in enumerate(pts):
        tx = pts[(k + 1) % n][0] - pts[k - 1][0]
        ty = pts[(k + 1) % n][1] - pts[k - 1][1]
        L = math.hypot(tx, ty) or 1
        outer.append(bm.verts.new((x + ty / L * 0.45, y - tx / L * 0.45, GND + 0.02)))
    for k in range(n):
        bm.faces.new((inner[k], inner[(k + 1) % n], outer[(k + 1) % n], outer[k]))
    bm.normal_update(); J._box_uv(bm)
    J.mesh_from_bm("pool_coping", bm, coping)
    # planting islands in the lagoon
    for k, (ix, iy, rx, ry) in enumerate([(LEN * 0.22, cy + 1.5, 3.2, 1.8), (LEN * 0.64, cy - 1.2, 4.0, 2.0), (LEN * 0.78, cy + 1.0, 3.0, 1.7)]):
        isl = J.ellipse_pts(ix, iy, rx, ry, 48)
        J.poly_prism(f"island_{k}", isl, GND - 1.0, GND + 0.35, coping)
        J.poly_prism(f"island_soil_{k}", J.ellipse_pts(ix, iy, rx - 0.2, ry - 0.2, 48), GND + 0.3, GND + 0.37, U.M["soil"])
        for j in range(int(rx * ry)):
            a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(0, 0.75)
            J.place(rnd.choice(["shrub_01", "shrub_04", "calathea_orbifolia_01", "fern_02"]),
                    ix + math.cos(a) * rx * rr, iy + math.sin(a) * ry * rr, GND + 0.37,
                    rot=rnd.uniform(0, 360), fit=(2, rnd.uniform(0.6, 1.1)))
        J.place("jacaranda_tree" if k == 1 else "island_tree_02", ix, iy, GND + 0.37, rot=rnd.uniform(0, 360),
                fit=(2, 8.5 if k == 1 else 9.5))
    # walkways in front of both garden lines
    for y0, y1 in ((LAG_Y0, LAG_Y0 + 2.2), (LAG_Y1 - 2.2, LAG_Y1)):
        J.box("walk", -6, y0, GND - 0.02, LEN + 6, y1, GND + 0.02, pav)
    # trees along the walkways (between portals), shrubs at the pool edge
    for i in range(N + 1):
        x = i * W - 0.3
        for y, rot in ((LAG_Y0 + 3.4, 0), (LAG_Y1 - 3.4, 0)):
            if i in (HERO, HERO + 1) or abs(x - HERO_CAM[0]) < 9 and y > LAG_Y1 - 5:
                continue  # keep the hero facade and the hero camera's view clear
            J.place(rnd.choice(["island_tree_01", "island_tree_03", "tree_small_02"]), x + rnd.uniform(-0.4, 0.4), y,
                    GND, rot=rnd.uniform(0, 360), fit=(2, rnd.uniform(8.0, 11.0)))
    for k in range(0, len(pts), 3):
        x, y = pts[k]
        dx, dy = x - LEN / 2, y - cy
        L = math.hypot(dx, dy) or 1
        if math.hypot(x - HERO_CAM[0], y - HERO_CAM[1]) < 12:
            continue  # keep the hero camera's foreground clear
        J.place(rnd.choice(["shrub_01", "shrub_02", "shrub_04"]), x + dx / L * 1.2, y + dy / L * 1.2, GND,
                rot=rnd.uniform(0, 360), fit=(2, rnd.uniform(0.5, 0.9)))
    # roads + verges
    asphalt = J.pbr("asphalt", "asphalt_02", size=4.0, val=0.9)
    for y0, y1 in ((-12.0, -5.0), (ROW_B_OY + 5.0, ROW_B_OY + 12.0)):
        J.box("road", -60, y0, GND - 0.2, LEN + 60, y1, GND - 0.05, asphalt)
    J.box("site_pad", -200, -200, GND - 0.5, LEN + 200, ROW_B_OY + 200, GND - 0.21, lawn)  # covers the flattened terrain seen in the descend
    # pool lights
    for k in range(0, len(pts), 8):
        x, y = pts[k]
        J.point_light(f"pool_lt_{k}", (x + (LEN / 2 - x) * 0.02, y + (cy - y) * 0.06, GND - 0.9), 40, J.kelvin(5500), radius=0.1)
    J.set_coll(None)


def surroundings(col):
    """Real terrain around the site + a ring of scattered trees to hide low-res imagery near camera."""
    centre = (LEN / 2, (LAG_Y0 + LAG_Y1) / 2)
    T.build("terrain_site", half_size=4500, step=1, site_xy=centre, site_z=GND - 0.6,
            flat_r0=110, flat_r1=260, col=col)
    J.set_coll(col)
    trees = ["island_tree_01", "island_tree_02", "island_tree_03", "tree_small_02"]
    k = 0
    while k < 700:
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(95, 330)
        x, y = centre[0] + r * math.cos(a), centre[1] + r * math.sin(a) * 0.9
        if -8 < x < LEN + 8 and -50 < y < ROW_B_OY + 50:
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
    sc.world = J.sky_world(elevation=12, rotation=340, strength=0.6, sun_strength=0.5, dust=2.0)
    J.cycles(sc, samples=64, res=(1920, 1080), adaptive=0.03)
    sc.view_settings.exposure = -0.4
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(J.ROOT, "scenes", "site.blend"))
    return sc


if __name__ == "__main__":
    build()
