"""Shared helpers for the Jesselton Courtyard Blender build (Blender 5.3).

Geometry is built from axis-aligned boxes with real-world box-projected UVs so PBR
textures tile at physical scale; materials come from Poly Haven CC0 downloads.
"""
import re, bpy, bmesh, math, os, glob
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
DL = os.path.join(ROOT, "downloads")
TEX = os.path.join(DL, "textures")
MODELS = os.path.join(DL, "models")


# ---------------------------------------------------------------- collections
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


_CUR = {"col": None}


def set_coll(c):
    _CUR["col"] = c


def link(obj, col=None):
    (col or _CUR["col"] or bpy.context.scene.collection).objects.link(obj)
    return obj


# ---------------------------------------------------------------- geometry
def _box_uv(bm, uv_scale=1.0):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            if ax == 0:
                u, v = co.y, co.z
            elif ax == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            l[uv].uv = (u * uv_scale, v * uv_scale)


def mesh_from_bm(name, bm, mat=None, col=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return link(ob, col)


def box(name, x0, y0, z0, x1, y1, z1, mat=None, col=None, bevel=0.0, seg=2):
    """Axis-aligned box between two corners (any order)."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0)
        v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
        v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    bm.normal_update()
    _box_uv(bm)
    ob = mesh_from_bm(name, bm, mat, col)
    if bevel > 0:
        m = ob.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = seg
        m.limit_method = "ANGLE"
        m.harden_normals = False
        for p in ob.data.polygons:
            p.use_smooth = True
        ob.data.set_sharp_from_angle(angle=math.radians(35)) if hasattr(ob.data, "set_sharp_from_angle") else None
    return ob


def plane(name, x0, y0, x1, y1, z, mat=None, col=None):
    bm = bmesh.new()
    vs = [bm.verts.new((x0, y0, z)), bm.verts.new((x1, y0, z)), bm.verts.new((x1, y1, z)), bm.verts.new((x0, y1, z))]
    bm.faces.new(vs)
    bm.normal_update()
    _box_uv(bm)
    return mesh_from_bm(name, bm, mat, col)


def vplane(name, p0, p1, z0, z1, mat=None, col=None):
    """Vertical quad from p0 (x,y) to p1 (x,y) between z0 and z1."""
    bm = bmesh.new()
    vs = [bm.verts.new((p0[0], p0[1], z0)), bm.verts.new((p1[0], p1[1], z0)),
          bm.verts.new((p1[0], p1[1], z1)), bm.verts.new((p0[0], p0[1], z1))]
    bm.faces.new(vs)
    bm.normal_update()
    _box_uv(bm)
    return mesh_from_bm(name, bm, mat, col)


def cylinder(name, x, y, z0, z1, r, mat=None, col=None, seg=32, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=(z1 - z0))
    for v in bm.verts:
        v.co += Vector((x, y, (z0 + z1) / 2))
    bm.normal_update()
    _box_uv(bm)
    return mesh_from_bm(name, bm, mat, col, smooth=True)


def poly_prism(name, pts, z0, z1, mat=None, col=None, bevel=0.0):
    """Extrude a 2D polygon (list of (x,y)) between z0 and z1."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in pts]
    f = bm.faces.new(vs)
    bm.normal_update()
    if f.normal.z > 0:
        f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    top = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    for v in top:
        v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    _box_uv(bm)
    ob = mesh_from_bm(name, bm, mat, col)
    if bevel:
        m = ob.modifiers.new("bevel", "BEVEL"); m.width = bevel; m.segments = 2; m.limit_method = "ANGLE"
    return ob


def ellipse_pts(cx, cy, rx, ry, n=64):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rounded_rect_pts(x0, y0, x1, y1, r, n=8):
    pts = []
    corners = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
    for cx, cy, a0 in corners:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def wall_x(name, x0, x1, y, t, z0, z1, mat, openings=(), col=None):
    """Wall running along X at centre-line y with thickness t. openings=[(xa,xb,za,zb)]."""
    _wall(name, x0, x1, z0, z1, openings, lambda a, b, c, d: box(name, a, y - t / 2, c, b, y + t / 2, d, mat, col))


def wall_y(name, y0, y1, x, t, z0, z1, mat, openings=(), col=None):
    _wall(name, y0, y1, z0, z1, openings, lambda a, b, c, d: box(name, x - t / 2, a, c, x + t / 2, b, d, mat, col))


def _wall(name, s0, s1, z0, z1, openings, mk):
    ops = sorted(openings)
    cur = s0
    for a, b, za, zb in ops:
        if a > cur:
            mk(cur, a, z0, z1)
        if za > z0:
            mk(a, b, z0, za)
        if zb < z1:
            mk(a, b, zb, z1)
        cur = max(cur, b)
    if cur < s1:
        mk(cur, s1, z0, z1)


def join(objs, name):
    objs = [o for o in objs if o]
    if not objs:
        return None
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, object=objs[0]):
        bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


# ---------------------------------------------------------------- materials
def _nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    return nt, out


def principled(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, **kw):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        key = {"transmission": "Transmission Weight", "ior": "IOR", "coat": "Coat Weight",
               "sheen": "Sheen Weight", "emission": "Emission Color", "strength": "Emission Strength",
               "thin": "Thin Wall", "alpha": "Alpha", "spec": "Specular IOR Level",
               "sss": "Subsurface Weight", "coat_rough": "Coat Roughness"}[k]
        sock = p.inputs[key]
        sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    mat.diffuse_color = (*color, 1)
    return mat


def emission(name, color=(1, 0.8, 0.6), strength=10.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs["Surface"])
    return mat


def glass(name="glass", tint=(0.92, 0.96, 0.95), rough=0.0, thin=True):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*tint, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["IOR"].default_value = 1.5
    if thin:
        p.inputs["Thin Wall"].default_value = True
    nt.links.new(p.outputs[0], out.inputs["Surface"])
    mat.diffuse_color = (*tint, 0.2)
    return mat


def kelvin(k):
    """Approximate RGB for a colour temperature (linear-ish)."""
    t = k / 100.0
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    c = [max(0, min(255, x)) / 255 for x in (r, g, b)]
    return tuple(x ** 2.2 for x in c)


def _img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    return im


def tex_files(tid):
    d = os.path.join(TEX, tid)
    f = {}
    for k in ("diff", "nor", "rough", "ao", "disp"):
        g = glob.glob(os.path.join(d, k + ".*"))
        if g:
            f[k] = g[0]
    return f


def pbr(name, tid, size=1.0, tint=None, rough_add=0.0, rough_mul=1.0, bump=0.4, sat=1.0, val=1.0,
        coat=0.0, metal=0.0, rot=0.0, hue=0.5, rough_override=None):
    """Image based PBR material. size = real world metres covered by one texture tile."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    f = tex_files(tid)
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); tc.location = (-1200, 0)
    mp = N.new("ShaderNodeMapping"); mp.location = (-1000, 0)
    mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1 / size)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    L.new(tc.outputs["UV"], mp.inputs["Vector"])
    p = N.new("ShaderNodeBsdfPrincipled"); p.location = (200, 0)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    L.new(p.outputs[0], out.inputs["Surface"])

    def T(key, nc, y):
        t = N.new("ShaderNodeTexImage"); t.location = (-700, y)
        t.image = _img(f[key], nc)
        L.new(mp.outputs[0], t.inputs["Vector"])
        return t

    if "diff" in f:
        d = T("diff", False, 300)
        col = d.outputs["Color"]
        if sat != 1.0 or val != 1.0 or hue != 0.5:
            h = N.new("ShaderNodeHueSaturation"); h.location = (-350, 300)
            h.inputs["Saturation"].default_value = sat
            h.inputs["Value"].default_value = val
            h.inputs["Hue"].default_value = hue
            L.new(col, h.inputs["Color"]); col = h.outputs[0]
        if tint:
            m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = "MULTIPLY"; m.location = (-150, 300)
            m.inputs["Factor"].default_value = 1.0
            m.inputs[7].default_value = (*tint, 1)
            L.new(col, m.inputs[6]); col = m.outputs[2]
        L.new(col, p.inputs["Base Color"])
    if rough_override is not None:
        p.inputs["Roughness"].default_value = rough_override
    elif "rough" in f:
        r = T("rough", True, 0)
        mr = N.new("ShaderNodeMath"); mr.operation = "MULTIPLY_ADD"; mr.location = (-350, 0)
        mr.inputs[1].default_value = rough_mul; mr.inputs[2].default_value = rough_add
        mr.use_clamp = True
        L.new(r.outputs["Color"], mr.inputs[0]); L.new(mr.outputs[0], p.inputs["Roughness"])
    if "nor" in f and bump > 0:
        n = T("nor", True, -300)
        nm = N.new("ShaderNodeNormalMap"); nm.location = (-350, -300)
        nm.inputs["Strength"].default_value = bump
        L.new(n.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs[0], p.inputs["Normal"])
    mat.diffuse_color = (*(tint or (0.7, 0.7, 0.7)), 1)
    return mat


def fabric(name, color, rough=0.85, sheen=0.6, tid="fabric_pattern_05", size=0.35):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = pbr(name, tid, size=size, tint=color, sat=0.0, val=1.6, bump=0.6, rough_override=rough)
    p = [n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Sheen Tint"].default_value = (1, 1, 1, 1)
    return mat


def water(name="pool_water", deep=(0.15, 0.62, 0.72)):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nt, out = _nodes(mat)
    N, L = nt.nodes, nt.links
    p = N.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (1, 1, 1, 1)
    p.inputs["Roughness"].default_value = 0.02
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["IOR"].default_value = 1.333
    # ripples
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; bp.inputs["Distance"].default_value = 0.05
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], p.inputs["Normal"])
    L.new(p.outputs[0], out.inputs["Surface"])
    vol = N.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (*deep, 1)
    vol.inputs["Density"].default_value = 0.12
    L.new(vol.outputs[0], out.inputs["Volume"])
    return mat


def leaf_override(mat):
    """Make Poly Haven foliage translucent-friendly (keeps their maps)."""
    return mat


# ---------------------------------------------------------------- lights
def area_light(name, loc, size, power, color=(1, 1, 1), rot=(0, 0, 0), shape="DISK", size_y=None, spread=180, col=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = shape
    ld.size = size
    if size_y is not None:
        ld.size_y = size_y
    ld.energy = power
    ld.color = color
    ld.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = rot
    return link(ob, col)


def point_light(name, loc, power, color=(1, 1, 1), radius=0.05, col=None):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = power
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    return link(ob, col)


def spot_light(name, loc, power, color=(1, 1, 1), angle=60, blend=0.6, radius=0.03, rot=(0, 0, 0), col=None):
    ld = bpy.data.lights.new(name, "SPOT")
    ld.energy = power
    ld.color = color
    ld.spot_size = math.radians(angle)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = rot
    return link(ob, col)


# ---------------------------------------------------------------- assets
_ASSET_CACHE = {}


def asset(mid):
    """Append a Poly Haven model once; returns a collection holding its objects (not linked to scene)."""
    if mid in _ASSET_CACHE:
        return _ASSET_CACHE[mid]
    path = os.path.join(MODELS, mid, f"{mid}.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    c = bpy.data.collections.new("asset_" + mid)
    objs = [o for o in dst.objects if o is not None and o.type in ("MESH", "EMPTY", "CURVE")]
    # The files hold every level of detail in one spot, plus the loose leaf/branch kit the tree was built from.
    # Keep one level only: with all of them the scene needed 20 GB and each tree was rendered three times over.
    lod = "LOD1" if any("_LOD1" in o.name for o in objs) else "LOD0"
    keep = [o for o in objs if ("_LOD" not in o.name or "_" + lod in o.name)
            and not ("tree" in mid and re.search(r"_(leaves|branches)_[a-e]|geometry_nodes", o.name))]
    for o in set(objs) - set(keep):
        bpy.data.objects.remove(o)
    objs = keep
    for o in objs:
        c.objects.link(o)
    # normalise: put asset base at origin
    meshes = [o for o in objs if o.type == "MESH"]
    if meshes:
        bpy.context.view_layer.update()
        mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
        for o in meshes:
            for corner in o.bound_box:
                w = o.matrix_world @ Vector(corner)
                mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
        c.instance_offset = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
        c["dims"] = list(mx - mn)
    # hide library collection from scene but keep it alive
    lib = coll("_asset_library")
    lib.children.link(c)
    _ASSET_CACHE[mid] = c
    return c


def place(mid, x, y, z=0.0, rot=0.0, scale=1.0, col=None, name=None, fit=None):
    """Instance a Poly Haven asset. fit=(axis, metres) rescales to a target dimension."""
    c = asset(mid)
    s = scale
    if fit:
        ax, m = fit
        d = c.get("dims", [1, 1, 1])
        s = m / max(d[ax], 1e-4)
    ob = bpy.data.objects.new(name or ("inst_" + mid), None)
    ob.instance_type = "COLLECTION"
    ob.instance_collection = c
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rot))
    ob.scale = (s, s, s)
    return link(ob, col)


def hide_library():
    lib = bpy.data.collections.get("_asset_library")
    if lib:
        lc = bpy.context.view_layer.layer_collection.children.get("_asset_library")
        if lc:
            lc.exclude = True


# ---------------------------------------------------------------- render setup
def cycles(scene=None, samples=128, res=(1920, 1080), denoise=True, adaptive=0.02, bounces=8, pct=100):
    sc = scene or bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"
    if not prefs.has_active_device():  # Cycles would silently use the CPU, many times slower
        print("WARNING: NO GPU RENDERING - Blender 5.3 needs NVIDIA driver 580 or newer. Rendering on the CPU.", flush=True)
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = adaptive
    sc.cycles.use_denoising = denoise
    sc.cycles.denoiser = "OPTIX"
    sc.cycles.max_bounces = bounces
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 8  # alpha-card foliage dominates render time
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.cycles.sample_clamp_indirect = 8.0
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = pct
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return sc


def sky_world(name="sky", elevation=8.0, rotation=250.0, strength=1.0, sun_strength=1.0, air=1.0, dust=1.5,
              sky_type="MULTIPLE_SCATTERING"):
    w = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    s = nt.nodes.new("ShaderNodeTexSky")
    s.sky_type = sky_type
    s.sun_elevation = math.radians(elevation)
    s.sun_rotation = math.radians(rotation)
    s.sun_intensity = sun_strength
    s.air_density = air
    s.aerosol_density = dust
    s.sun_disc = True
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(s.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


def hdri_world(path, turn=0.0, strength=1.0, sat=1.0, name="sky_photo"):
    """Photographed sky (equirect HDR) as the world; turn = degrees about Z."""
    w = bpy.data.worlds.new(name)
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    tc, mp, env = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(path, check_existing=True)
    mp.inputs["Rotation"].default_value[2] = math.radians(turn)
    L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs[0], env.inputs[0])
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat
    L.new(env.outputs[0], hs.inputs["Color"]); L.new(hs.outputs[0], N["Background"].inputs["Color"])
    N["Background"].inputs["Strength"].default_value = strength
    return w


def haze(sc, colour=(0.62, 0.42, 0.42), start=150.0, density=1 / 9000, most=0.35):
    """Evening air: distant things fade towards the colour of the sky. Done on the depth pass, so it costs no render time."""
    sc.view_layers[0].use_pass_z = True
    nt = bpy.data.node_groups.new("haze", "CompositorNodeTree")
    nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = nt.nodes, nt.links
    rl, out = N.new("CompositorNodeRLayers"), N.new("NodeGroupOutput")

    def m(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    z = rl.outputs["Depth"]
    far = m("MAXIMUM", m("SUBTRACT", z, start), 0.0)
    fac = m("MULTIPLY", m("SUBTRACT", 1.0, m("EXPONENT", m("MULTIPLY", far, -density), 0.0)), most * 2)
    fac = m("MULTIPLY", m("MINIMUM", fac, most), m("LESS_THAN", z, 50000.0))      # the sky photo has its own haze
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(fac, mix.inputs["Factor"]); L.new(rl.outputs["Image"], mix.inputs[6]); mix.inputs[7].default_value = (*colour, 1)
    L.new(mix.outputs[2], out.inputs[0])
    sc.compositing_node_group = nt


def camera(name, loc, look_at=None, lens=24, rot=None, col=None, sensor=36):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = sensor
    cd.clip_start = 0.05
    cd.clip_end = 60000
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    if look_at is not None:
        d = Vector(look_at) - Vector(loc)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    elif rot is not None:
        ob.rotation_euler = [math.radians(a) for a in rot]
    return link(ob, col)


def look_rot(loc, target):
    d = Vector(target) - Vector(loc)
    return d.to_track_quat("-Z", "Y").to_euler()
