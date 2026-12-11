"""Real Penang terrain mesh (AWS Terrain Tiles heights + Sentinel-2 cloudless colour).

World axes: +X east, +Y north, metres. The site (lat/lon in penang_height.json) maps to
`site_xy`; heights are shifted so the site sits at z = site_z.
"""
import bpy, json, math, os
import numpy as np
import jlib as J

DATA = os.path.join(J.ROOT, "data")


def load():
    meta = json.load(open(os.path.join(DATA, "penang_height.json")))
    h = np.load(os.path.join(DATA, "penang_height.npy")).astype(np.float64) / 65535.0 * meta["hmax"]
    return meta, h


def build(name="terrain", half_size=None, step=1, site_xy=(0.0, 0.0), site_z=-0.3,
          flat_r0=0.0, flat_r1=0.0, sea_drop=4.0, vscale=1.0, col=None):
    meta, h = load()
    H, W = h.shape
    mx = meta["width_m"] / W   # metres per pixel
    my = meta["height_m"] / H
    spx = (meta["site"]["lon"] - meta["lon0"]) / (meta["lon1"] - meta["lon0"]) * W
    spy = (meta["lat1"] - meta["site"]["lat"]) / (meta["lat1"] - meta["lat0"]) * H
    h_site = h[int(spy), int(spx)]
    if half_size:
        rx, ry = int(half_size / mx), int(half_size / my)
        x0, x1 = max(0, int(spx) - rx), min(W, int(spx) + rx)
        y0, y1 = max(0, int(spy) - ry), min(H, int(spy) + ry)
    else:
        x0, x1, y0, y1 = 0, W, 0, H
    xs = np.arange(x0, x1, step)
    ys = np.arange(y0, y1, step)
    sub = h[np.ix_(ys, xs)]
    gx, gy = np.meshgrid(xs, ys)
    X = (gx - spx) * mx + site_xy[0]
    Y = -(gy - spy) * my + site_xy[1]
    Z = (sub - h_site) * vscale + site_z
    Z[sub <= 0.5] = -sea_drop
    if flat_r1 > 0:
        d = np.hypot(X - site_xy[0], Y - site_xy[1])
        t = np.clip((d - flat_r0) / (flat_r1 - flat_r0), 0, 1)
        t = t * t * (3 - 2 * t)
        Z = site_z - 0.05 + (Z - site_z + 0.05) * t
    ny, nx = Z.shape
    verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
    idx = np.arange(nx * ny).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    uv = me.uv_layers.new(name="UVMap")
    U = (gx / W).reshape(-1)
    V = 1.0 - (gy / H).reshape(-1)
    loop_v = np.zeros(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", loop_v)
    uv.data.foreach_set("uv", np.stack([U[loop_v], V[loop_v]], -1).reshape(-1))
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    me.materials.append(material())
    J.link(ob, col)
    return ob


def material():
    mat = bpy.data.materials.get("terrain_sat")
    if mat:
        return mat
    mat = bpy.data.materials.new("terrain_sat")
    mat.use_nodes = True
    nt = mat.node_tree
    p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(DATA, "penang_sat.jpg"), check_existing=True)
    t.interpolation = "Cubic"
    # Sentinel-2 colour is flat/dark: lift exposure + saturation a little
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value = 1.15
    hs.inputs["Value"].default_value = 1.35
    nt.links.new(t.outputs["Color"], hs.inputs["Color"])
    nt.links.new(hs.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.9
    return mat


def sea(name="sea", size=60000.0, z=-1.0, col=None):
    mat = bpy.data.materials.get("sea") or J.principled("sea", (0.03, 0.12, 0.13), 0.08, spec=0.6)
    return J.plane(name, -size, -size, size, size, z, mat, col)
