"""Penang around the site: OpenStreetMap building footprints (ODbL, (c) OpenStreetMap contributors)
extruded onto the terrain, in site coordinates. Data: blender/data/penang_osm.json from fetch_osm.py.
"""
import bmesh, bpy, json, math, os, random
from mathutils import Matrix, Vector
import jlib as J
import plants

DATA = os.path.join(J.ROOT, "data", "penang_osm.json")
EXTRA = os.path.join(J.ROOT, "data", "city_extra.json")  # filled-in houses and trees from ground.py
M_PER_DEG_LAT = 110574.0


def to_site(lat, lon, site_ll, site_xy, turn):
    """lat/lon -> site metres, rotated like the terrain (turn degrees, counter-clockwise)."""
    dx = (lon - site_ll[1]) * 111320.0 * math.cos(math.radians(site_ll[0]))
    dy = (lat - site_ll[0]) * M_PER_DEG_LAT
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return site_xy[0] + c * dx - s * dy, site_xy[1] + s * dx + c * dy


def guess_height(area, rnd):
    """Most Penang footprints have no height tag: houses low, big footprints taller (condos, blocks)."""
    if area < 150:
        return rnd.uniform(5.5, 8.0)
    if area < 600:
        return rnd.uniform(7.0, 12.0)
    if area < 2000:
        return rnd.uniform(10.0, 22.0) if rnd.random() < 0.7 else rnd.uniform(30.0, 60.0)
    return rnd.uniform(12.0, 30.0) if rnd.random() < 0.6 else rnd.uniform(40.0, 90.0)


def hip_roof(bm, tint, pts, z, colour):
    """Hip roof with the ridge along the longer side and 0.6 m eaves."""
    p = [Vector((x, y, 0)) for x, y in pts]
    c = sum(p, Vector()) / 4
    if (p[1] - p[0]).length < (p[2] - p[1]).length:
        p = p[1:] + p[:1]                       # p0-p1 is now a long side
    long, short = (p[1] - p[0]).length, (p[2] - p[1]).length
    m0, m1 = (p[3] + p[0]) / 2, (p[1] + p[2]) / 2
    k = min(0.45, short / 2 / max(long, 0.1))
    up = Vector((0, 0, z + short * 0.22))
    eave = [bm.verts.new(v + (v - c).normalized() * 0.8 + Vector((0, 0, z - 0.1))) for v in p]
    r0, r1 = bm.verts.new(m0.lerp(m1, k) + up), bm.verts.new(m0.lerp(m1, 1 - k) + up)
    for f in ((eave[0], eave[1], r1, r0), (eave[1], eave[2], r1), (eave[2], eave[3], r0, r1), (eave[3], eave[0], r0)):
        bm.faces.new(f)[tint] = colour


def trees(spots, site_ll, site_xy, turn, keep_out, col, terrain, near):
    """Leafy crowns, instanced on tiny faces (one per tree): thousands cost almost nothing to render."""
    rnd = random.Random(8)
    mat = J.principled("city_leaf", (0.05, 0.085, 0.025), 0.9)
    nt = mat.node_tree
    info, ramp = nt.nodes.new("ShaderNodeObjectInfo"), nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.028, 0.055, 0.016, 1)
    ramp.color_ramp.elements[1].color = (0.085, 0.115, 0.035, 1)
    nt.links.new(info.outputs["Random"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    quads = [[], [], []]
    for lat, lon, crown in spots:
        x, y = to_site(lat, lon, site_ll, site_xy, turn)
        if keep_out[0] < x < keep_out[2] and keep_out[1] < y < keep_out[3] or math.hypot(x - site_xy[0], y - site_xy[1]) < near:
            continue
        ok, loc, *_ = terrain.ray_cast(Vector((x, y, 2000)), Vector((0, 0, -1)))
        if ok:
            quads[rnd.randrange(3)].append((x, y, loc.z, crown, rnd.uniform(0, 6.283)))
    for k, spots_k in enumerate(quads):
        bm = bmesh.new()                        # crown about 1 m wide, scaled by the face it sits on
        blobs = [(Vector((rnd.uniform(-0.27, 0.27), rnd.uniform(-0.27, 0.27), rnd.uniform(0.38, 0.78))), rnd.uniform(0.13, 0.25)) for _ in range(11)]
        for o, r in blobs:                      # dark inside, so no light shows through the foliage
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r * 0.8, matrix=Matrix.Translation(o))
        bmesh.ops.create_cone(bm, segments=6, radius1=0.035, radius2=0.025, depth=0.5, matrix=Matrix.Translation((0, 0, 0.2)))
        pts = []
        for _ in range(5200):                   # leaf sprays over the billows
            o, r = rnd.choice(blobs)
            n = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0.25, 1))).normalized()
            p = o + n * r * rnd.gauss(1, 0.09)
            if not any((p - o2).length < r2 * 0.85 for o2, r2 in blobs):
                pts.append((p, n))
        V, F = plants._leaves(rnd, pts, 0.021)
        vs = [bm.verts.new(v) for v in V]
        for f in F:
            bm.faces.new([vs[i] for i in f])
        crown_ob = J.mesh_from_bm(f"city_tree_{k}", bm, mat, col)
        verts, faces = [], []
        for x, y, z, crown, a in spots_k:
            h = crown / 2                       # face area = crown^2 -> instance scale = crown
            i = len(verts)
            for q in range(4):
                t = a + q * math.pi / 2 + math.pi / 4
                verts.append((x + h * math.sqrt(2) * math.cos(t), y + h * math.sqrt(2) * math.sin(t), z - 0.3))
            faces.append((i, i + 1, i + 2, i + 3))
        me = bpy.data.meshes.new(f"city_tree_spots_{k}")
        me.from_pydata(verts, [], faces)
        em = bpy.data.objects.new(me.name, me)
        J.link(em, col)
        em.instance_type = "FACES"
        em.use_instance_faces_scale = True
        em.show_instancer_for_render = em.show_instancer_for_viewport = False
        crown_ob.parent = em
    print("city:", sum(map(len, quads)), "trees")


def materials():
    """One material for all buildings: per-building colours come from face attributes 'wall' / 'roof'."""
    mat = bpy.data.materials.new("city")
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    col = N.new("ShaderNodeAttribute"); col.attribute_name = "tint"; col.attribute_type = "GEOMETRY"
    # window grid on walls: rows every 3.2 m, bays every 2.6 m (object coords), darker glass
    tc = N.new("ShaderNodeTexCoord")
    brick = N.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 2.6
    brick.inputs["Row Height"].default_value = 3.2
    brick.inputs["Mortar Size"].default_value = 0.7
    brick.offset = 0.0
    brick.inputs["Color1"].default_value = (0.10, 0.11, 0.13, 1)  # glass, every pane a little different
    brick.inputs["Color2"].default_value = (0.42, 0.40, 0.38, 1)
    brick.inputs["Mortar"].default_value = (1, 1, 1, 1)           # wall
    sep = N.new("ShaderNodeSeparateXYZ")
    geo = N.new("ShaderNodeNewGeometry")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    wall = N.new("ShaderNodeMath"); wall.operation = "LESS_THAN"; wall.inputs[1].default_value = 0.5  # |nz| small = wall
    absn = N.new("ShaderNodeMath"); absn.operation = "ABSOLUTE"
    L.new(sep.outputs["Z"], absn.inputs[0]); L.new(absn.outputs[0], wall.inputs[0])
    # walls are vertical: feed (x + y, z) to the 2D brick pattern so rows follow the height
    pos = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], pos.inputs[0])
    along = N.new("ShaderNodeMath"); along.operation = "ADD"
    L.new(pos.outputs["X"], along.inputs[0]); L.new(pos.outputs["Y"], along.inputs[1])
    uv = N.new("ShaderNodeCombineXYZ")
    L.new(along.outputs[0], uv.inputs["X"]); L.new(pos.outputs["Z"], uv.inputs["Y"])
    L.new(uv.outputs[0], brick.inputs["Vector"])
    win = N.new("ShaderNodeMix"); win.data_type = "RGBA"; win.blend_type = "MULTIPLY"
    L.new(wall.outputs[0], win.inputs["Factor"])
    L.new(col.outputs["Color"], win.inputs[6])
    L.new(brick.outputs["Color"], win.inputs[7])
    L.new(win.outputs[2], bsdf.inputs["Base Color"])
    # about one window in eight already has its lamps on
    grey, pane, on = N.new("ShaderNodeRGBToBW"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath")
    pane.operation, pane.inputs[1].default_value, pane.inputs[2].default_value = "COMPARE", 0.385, 0.018
    L.new(brick.outputs["Color"], grey.inputs[0]); L.new(grey.outputs[0], pane.inputs[0])
    on.operation = "MULTIPLY"; L.new(pane.outputs[0], on.inputs[0]); L.new(wall.outputs[0], on.inputs[1])
    glow = N.new("ShaderNodeMath"); glow.operation = "MULTIPLY"; glow.inputs[1].default_value = 1.6
    L.new(on.outputs[0], glow.inputs[0]); L.new(glow.outputs[0], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.62, 0.3, 1)
    return mat


def build(site_ll, site_xy, turn, keep_out, col, terrain=None, seed=5):
    """keep_out = (x0, y0, x1, y1) in site metres: no OSM building there (our own model stands there)."""
    rnd = random.Random(seed)
    extra = json.load(open(EXTRA))
    data = json.load(open(DATA)) + extra["houses"]
    walls = [(0.42, 0.39, 0.34), (0.50, 0.48, 0.44), (0.36, 0.30, 0.23), (0.30, 0.32, 0.34), (0.40, 0.33, 0.26)]
    tiles = [(0.30, 0.11, 0.06), (0.36, 0.15, 0.08), (0.25, 0.10, 0.07), (0.22, 0.17, 0.14), (0.17, 0.17, 0.18)]   # pitched
    flats = [(0.15, 0.15, 0.15), (0.24, 0.23, 0.22), (0.11, 0.115, 0.12), (0.19, 0.17, 0.145)]
    bm = bmesh.new()
    tint = bm.faces.layers.float_color.new("tint")
    down = Vector((0, 0, -1))
    made = 0
    for b in data:
        pts = [to_site(lat, lon, site_ll, site_xy, turn) for lat, lon in b["pts"]]
        if pts[0] == pts[-1]:
            pts = pts[:-1]
        if len(pts) < 3:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        if keep_out[0] < cx < keep_out[2] and keep_out[1] < cy < keep_out[3]:
            continue
        area2 = sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts)))
        if area2 < 0:  # make it counter-clockwise so the walls face out
            pts.reverse()
        area = abs(area2) / 2
        if area < 12:
            continue
        h = b["h"] or guess_height(area, rnd)
        z0 = 0.0
        if terrain:
            ok, loc, *_ = terrain.ray_cast(Vector((cx, cy, 2000)), down)
            z0 = loc.z if ok else 0.0
        base = [bm.verts.new((x, y, z0 - 1.0)) for x, y in pts]   # sink 1 m: no gaps on slopes
        top = [bm.verts.new((x, y, z0 + h)) for x, y in pts]
        pitched = len(pts) == 4 and h < 12 and area < 1100
        wc, rc = rnd.choice(walls), rnd.choice(tiles if pitched else flats)
        n = len(pts)
        for i in range(n):
            f = bm.faces.new((base[i], base[(i + 1) % n], top[(i + 1) % n], top[i]))
            f[tint] = (*wc, 1)
        if pitched:
            hip_roof(bm, tint, pts, z0 + h, (*rc, 1))
        else:
            f = bm.faces.new(top)
            f[tint] = (*rc, 1)
        made += 1
    me = bpy.data.meshes.new("city")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(materials())
    ob = bpy.data.objects.new("city", me)
    J.link(ob, col)
    print("city:", made, "buildings")
    trees(extra["trees"], site_ll, site_xy, turn, keep_out, col, terrain, near=110)
    return ob
