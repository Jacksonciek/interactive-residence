"""Real lawn and hedge geometry: one patch of grass blades, one length of hedge and one round bush, instanced everywhere.
(A flat grass photo reads as a green floor as soon as the camera comes down to eye level.)"""
import bpy, math, random
from mathutils import Matrix, Vector
import jlib as J

_C = {}


def leaf_mat(name, dark, light, rough=0.45):
    """Leaf that glows a little when the sun is behind it, each one a slightly different green."""
    mat = bpy.data.materials.new(name)
    nt, out = J._nodes(mat)
    N, L = nt.nodes, nt.links
    geo, ramp = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMix")
    ramp.data_type = "RGBA"
    ramp.inputs[6].default_value, ramp.inputs[7].default_value = (*dark, 1), (*light, 1)
    L.new(geo.outputs["Random Per Island"], ramp.inputs["Factor"])
    p, tr, mix = N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeMixShader")
    p.inputs["Roughness"].default_value = rough
    mix.inputs[0].default_value = 0.3
    L.new(ramp.outputs[2], p.inputs["Base Color"]); L.new(ramp.outputs[2], tr.inputs["Color"])
    L.new(p.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def _coll(name, verts, faces, mat, core=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    c = bpy.data.collections.new("asset_" + name)
    J.coll("_asset_library").children.link(c)
    c.objects.link(bpy.data.objects.new(name, me))
    if core:
        for old in list(core.users_collection):
            old.objects.unlink(core)
        c.objects.link(core)
    return c


def grass():
    """1 x 1 m of mown lawn."""
    if "grass" not in _C:
        r, V, F = random.Random(3), [], []
        for _ in range(3600):
            x, y, a, h = r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 6.283), r.uniform(.035, .085)
            w, b, d = r.uniform(.0025, .0045), r.uniform(0, .04), r.uniform(0, 6.283)
            dx, dy, bx, by = math.cos(a) * w, math.sin(a) * w, math.cos(d) * b, math.sin(d) * b
            k = len(V)
            V += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + dx * .8 + bx * .35, y + dy * .8 + by * .35, h * .6),
                  (x - dx * .8 + bx * .35, y - dy * .8 + by * .35, h * .6), (x + bx, y + by, h)]
            F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
        _C["grass"] = _coll("grass_patch", V, F, leaf_mat("grass_blade", (.035, .085, .012), (.12, .22, .035)))
    return _C["grass"]


def _leaves(r, pts, size):
    V, F = [], []
    for p, n in pts:
        n = (n + Vector((r.gauss(0, .55), r.gauss(0, .55), r.gauss(.25, .5)))).normalized()
        m = Matrix.Translation(p) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(r.uniform(0, 6.283), 4, "Z")
        s = size * r.uniform(.7, 1.25); k = len(V)
        V += [tuple(m @ Vector(q)) for q in ((0, -s, 0), (s * .45, -s * .2, s * .12), (s * .36, s * .5, s * .12), (0, s, 0),
                                             (-s * .36, s * .5, s * .12), (-s * .45, -s * .2, s * .12))]
        F += [(k, k + 1, k + 2, k + 3), (k, k + 3, k + 4, k + 5)]
    return V, F


def _leafmat():
    return bpy.data.materials.get("hedge_leaf") or leaf_mat("hedge_leaf", (.02, .06, .012), (.09, .19, .03), .35)


def hedge():
    """1 m (x) of clipped hedge, 0.5 m deep, 0.62 m high."""
    if "hedge" not in _C:
        r, pts = random.Random(5), []
        for _ in range(5200):
            x, u = r.uniform(-.5, .5), r.uniform(0, 1.74)     # walk round the profile: front, top, back
            if u < .62: y, z, n = -.25, u, Vector((0, -1, 0))
            elif u < 1.12: y, z, n = u - .87, .62, Vector((0, 0, 1))
            else: y, z, n = .25, 1.74 - u, Vector((0, 1, 0))
            lump = .035 * math.sin(x * 12.566 + z * 9) + r.gauss(-.02, .03)
            pts.append((Vector((x, y, z)) + n * lump, n))
        V, F = _leaves(r, pts, .026)
        core = J.box("hedge_core", -.5, -.2, 0, .5, .2, .56, J.principled("hedge_dark", (.008, .015, .005), .9))
        _C["hedge"] = _coll("hedge_run", V, F, _leafmat(), core)
    return _C["hedge"]


def bush():
    """Round bush, 1 m across."""
    if "bush" not in _C:
        r, pts = random.Random(6), []
        for _ in range(5200):
            n = Vector((r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(0, 1)) - .15)).normalized()
            lump = 1 + .1 * math.sin(n.x * 9) * math.sin(n.y * 8 + 1) + r.gauss(-.04, .06)
            pts.append((Vector((n.x * .5, n.y * .5, n.z * .46 + .3)) * lump, n))
        V, F = _leaves(r, pts, .036)
        _C["bush"] = _coll("bush_round", V, F, _leafmat())
    return _C["bush"]


def put(c, x, y, z, rot=0.0, scale=1.0, col=None):
    e = bpy.data.objects.new("pl_" + c.name[6:], None)
    e.instance_type, e.instance_collection = "COLLECTION", c
    e.location, e.rotation_euler, e.scale = (x, y, z), (0, 0, math.radians(rot)), (scale,) * 3
    return J.link(e, col)


def lawn(x0, y0, x1, y1, z, ok=lambda x, y, half: True, rnd=random.Random(9)):
    """Fill a rectangle with grass patches where ok(x, y, half size); along edges smaller pieces fill what 1 m ones cannot."""
    nx, ny = max(1, round(x1 - x0)), max(1, round(y1 - y0))

    def cell(x, y, sx, sy, depth):
        if ok(x, y, sy / 2):
            e = put(grass(), x, y, z, rnd.choice((0, 180)))
            e.scale = (sx * 1.06, sy * 1.06, rnd.uniform(.9, 1.15))
        elif depth:
            for i in (-.25, .25):
                for j in (-.25, .25):
                    cell(x + i * sx, y + j * sy, sx / 2, sy / 2, depth - 1)

    for i in range(nx):
        for j in range(ny):
            cell(x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny, (x1 - x0) / nx, (y1 - y0) / ny, 2)
