"""Jesselton Courtyard villa: 2 storeys, 8.4 m x 21.6 m, from assets/floor-plan.png.

Local coordinates: X 0..8.4 (left->right looking from the front), Y 0 (front building
line) .. 21.6 (rear building line), garden Y 21.6..25.275, car porch Y -5..0.
FFL ground = 0.0, upper FFL = 3.6.

Collections produced:
  UNIT_CORE : architecture, finishes, furniture (no lights)
  L_F1      : lower-floor lamps + emissive fixtures
  L_F2      : upper-floor lamps + emissive fixtures
  L_EXT     : facade / garden lights
"""
import bpy, math, random
from mathutils import Vector
import jlib as J
from jlib import box, wall_x, wall_y, plane
import plants

W, D = 8.4, 21.6
GARDEN = 3.675
PORCH = 5.0
G, C1, F2, C2, R, P = 0.0, 3.2, 3.6, 6.6, 7.0, 7.9
GND = -0.15
EXT_T = 0.2
INT_T = 0.12
HW = 0.1  # half party wall

random.seed(7)
M = {}


def materials():
    M["wall"] = J.pbr("int_wall", "painted_plaster_wall", size=2.0, tint=(0.93, 0.9, 0.85), sat=0.0, val=1.2, bump=0.08, rough_override=0.75)
    M["ceil"] = J.principled("ceiling", (0.9, 0.89, 0.86), 0.85)
    M["ext_white"] = J.pbr("ext_white", "painted_plaster_wall", size=3.0, tint=(0.92, 0.91, 0.89), sat=0.0, val=1.25, bump=0.15, rough_override=0.8)
    M["ext_dark"] = J.pbr("ext_dark", "painted_plaster_wall", size=3.0, tint=(0.055, 0.075, 0.13), sat=0.0, val=1.0, bump=0.15, rough_override=0.7)  # navy, as building.png
    M["ext_grey"] = J.pbr("ext_grey", "painted_plaster_wall", size=3.0, tint=(0.42, 0.43, 0.44), sat=0.0, val=1.1, bump=0.15, rough_override=0.75)
    M["timber"] = J.pbr("timber", "fine_grained_wood", size=1.2, tint=(0.95, 0.7, 0.48), sat=1.15, coat=0.15, rough_add=0.05, rot=90)
    M["timber_int"] = J.pbr("timber_int", "fine_grained_wood", size=1.0, tint=(1.0, 0.82, 0.62), coat=0.25)
    M["tile"] = J.pbr("floor_tile", "large_floor_tiles_02", size=2.4, tint=(0.95, 0.93, 0.9), sat=0.3, val=1.15, coat=0.35, bump=0.15, rough_mul=0.6)
    M["wood_floor"] = J.pbr("wood_floor", "wood_floor", size=2.5, tint=(0.9, 0.62, 0.42), sat=1.2, coat=0.2, bump=0.25)
    M["marble"] = J.pbr("marble", "marble_01", size=1.6, coat=0.6, rough_mul=0.4, val=1.05, sat=0.3)
    M["stone"] = J.pbr("stone_grey", "marble_01", size=2.0, tint=(0.62, 0.61, 0.6), sat=0.2, coat=0.2, rough_mul=0.7)
    M["pavers"] = J.pbr("pavers", "rectangular_paving", size=2.5, sat=0.25, val=1.05)
    M["deck"] = J.pbr("deck", "wood_floor_deck", size=2.5, tint=(0.9, 0.7, 0.55), sat=0.9)
    M["lawn"] = J.pbr("lawn", "leafy_grass", size=2.5, tint=(0.42, 0.75, 0.3), sat=1.1, val=0.5, bump=0.8)  # soil and thatch under the real blades
    M["alu"] = J.principled("alu_dark", (0.035, 0.035, 0.037), 0.35, 1.0)
    M["gold"] = J.principled("brass", (0.95, 0.72, 0.42), 0.22, 1.0)
    M["chrome"] = J.principled("chrome", (0.9, 0.9, 0.9), 0.08, 1.0)
    M["black"] = J.principled("black_matte", (0.02, 0.02, 0.02), 0.5)
    M["screen"] = J.principled("tv_glass", (0.005, 0.005, 0.006), 0.05, coat=1.0)
    M["glass"] = J.glass("glass_clear", (0.93, 0.97, 0.96))
    M["glass_frost"] = J.glass("glass_frost", (0.95, 0.97, 0.97), rough=0.35)
    M["mirror"] = J.principled("mirror", (0.95, 0.95, 0.95), 0.02, 1.0)
    M["ceramic"] = J.principled("ceramic_white", (0.92, 0.92, 0.9), 0.08, coat=1.0)
    M["lacquer"] = J.principled("lacquer_cream", (0.83, 0.79, 0.72), 0.35, coat=0.3)
    M["lacquer_white"] = J.principled("lacquer_white", (0.88, 0.87, 0.84), 0.3, coat=0.3)
    M["sage"] = J.principled("sage_panel", (0.36, 0.42, 0.36), 0.7)
    M["linen"] = J.fabric("linen_beige", (0.78, 0.72, 0.62))
    M["linen_white"] = J.fabric("linen_white", (0.9, 0.89, 0.86))
    M["velvet_grey"] = J.fabric("velvet_grey", (0.28, 0.27, 0.27), rough=0.9, sheen=1.0)
    M["velvet_taupe"] = J.fabric("velvet_taupe", (0.45, 0.4, 0.36), rough=0.9, sheen=1.0)
    M["sheer"] = J.principled("sheer", (0.95, 0.94, 0.9), 0.9, transmission=0.6, thin=True, sheen=0.5)
    M["drape"] = J.fabric("drape_grey", (0.42, 0.4, 0.38), rough=0.9, sheen=0.8)
    M["soil"] = J.principled("soil", (0.06, 0.04, 0.03), 0.95)
    M["pebble"] = J.pbr("pebbles", "concrete_floor_02", size=1.2, tint=(0.85, 0.85, 0.82), sat=0.2)
    M["rug"] = rug_material()
    M["art"] = art_material()
    return M


def rug_material():
    mat = bpy.data.materials.get("rug_abstract")
    if mat:
        return mat
    mat = bpy.data.materials.new("rug_abstract")
    mat.use_nodes = True
    nt = mat.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.2; nz.inputs["Detail"].default_value = 12; nz.inputs["Distortion"].default_value = 0.8
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (0.62, 0.62, 0.62, 1)
    ramp.color_ramp.elements[1].position = 0.7; ramp.color_ramp.elements[1].color = (0.22, 0.24, 0.27, 1)
    e = ramp.color_ramp.elements.new(0.5); e.color = (0.82, 0.8, 0.77, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.95
    p.inputs["Sheen Weight"].default_value = 0.8
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 300; w.wave_type = "BANDS"
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.25
    nt.links.new(w.outputs["Fac"], b.inputs["Height"]); nt.links.new(b.outputs[0], p.inputs["Normal"])
    return mat


def art_material():
    mat = bpy.data.materials.get("art_canvas")
    if mat:
        return mat
    mat = bpy.data.materials.new("art_canvas")
    mat.use_nodes = True
    nt = mat.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 4; nz.inputs["Distortion"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position = 0.3; els[0].color = (0.85, 0.82, 0.76, 1)
    els[1].position = 0.75; els[1].color = (0.42, 0.36, 0.28, 1)
    e = els.new(0.55); e.color = (0.72, 0.6, 0.42, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.8
    return mat


# ======================================================================= helpers
def glazing_x(name, x0, x1, y, z0, z1, n=2, fw=0.05, fd=0.08, mat_glass=None, transom=None):
    """Framed glazing in a plane of constant y, spanning x0..x1."""
    a = M["alu"]
    box(name + "_fb", x0, y - fd / 2, z0, x1, y + fd / 2, z0 + fw, a)
    box(name + "_ft", x0, y - fd / 2, z1 - fw, x1, y + fd / 2, z1, a)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        xa = min(max(x - fw / 2, x0), x1 - fw)
        box(name + f"_fm{i}", xa, y - fd / 2, z0, xa + fw, y + fd / 2, z1, a)
    if transom:
        box(name + "_tr", x0, y - fd / 2, transom - fw / 2, x1, y + fd / 2, transom + fw / 2, a)
    J.vplane(name + "_glass", (x0, y), (x1, y), z0, z1, mat_glass or M["glass"])


def glazing_y(name, y0, y1, x, z0, z1, n=2, fw=0.05, fd=0.08, mat_glass=None, transom=None):
    a = M["alu"]
    box(name + "_fb", x - fd / 2, y0, z0, x + fd / 2, y1, z0 + fw, a)
    box(name + "_ft", x - fd / 2, y0, z1 - fw, x + fd / 2, y1, z1, a)
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        ya = min(max(y - fw / 2, y0), y1 - fw)
        box(name + f"_fm{i}", x - fd / 2, ya, z0, x + fd / 2, ya + fw, z1, a)
    if transom:
        box(name + "_tr", x - fd / 2, y0, transom - fw / 2, x + fd / 2, y1, transom + fw / 2, a)
    J.vplane(name + "_glass", (x, y0), (x, y1), z0, z1, mat_glass or M["glass"])


def door(name, hinge, width, height, angle, z=0.0, axis="x", t=0.045, mat=None, handle=True):
    """Door leaf hinged at `hinge` (x,y). axis='x' leaf along +x when closed; angle deg CCW."""
    leaf = box(name, 0, -t / 2, 0, width, t / 2, height, mat or M["lacquer_white"], bevel=0.003)
    leaf.location = (hinge[0], hinge[1], z)
    base = 0 if axis == "x" else 90
    leaf.rotation_euler = (0, 0, math.radians(base + angle))
    if handle:
        h = box(name + "_h", width - 0.12, -t / 2 - 0.05, 1.0, width - 0.1, t / 2 + 0.05, 1.25, M["gold"])
        h.parent = leaf
    return leaf


def stud_grid(name, x0, y0, x1, y1, z, nx, ny, col_obj=None):
    pass


def curtain(name, x0, x1, y, z0, z1, mat, amp=0.045, period=0.16, axis="x"):
    import bmesh
    bm = bmesh.new()
    L = abs(x1 - x0)
    nu = max(8, int(L / period * 6))
    nv = 2
    verts = []
    for j in range(nv):
        zz = z0 + (z1 - z0) * j / (nv - 1)
        row = []
        for i in range(nu + 1):
            s = x0 + (x1 - x0) * i / nu
            off = amp * math.sin(2 * math.pi * (s - x0) / period)
            if axis == "x":
                row.append(bm.verts.new((s, y + off, zz)))
            else:
                row.append(bm.verts.new((y + off, s, zz)))
        verts.append(row)
    for j in range(nv - 1):
        for i in range(nu):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    bm.normal_update()
    J._box_uv(bm)
    ob = J.mesh_from_bm(name, bm, mat, smooth=True)
    return ob


def rug(name, x0, y0, x1, y1, z=0.0):
    return box(name, x0, y0, z, x1, y1, z + 0.012, M["rug"], bevel=0.004)


def art(name, cx, cy, z, w, h, facing):
    """Framed artwork centred at (cx,cy) on a wall facing direction facing in {'+x','-x','+y','-y'}."""
    d = 0.035
    if facing in ("+y", "-y"):
        s = 1 if facing == "+y" else -1
        box(name + "_frame", cx - w / 2, cy, z - h / 2, cx + w / 2, cy + s * d, z + h / 2, M["gold"], bevel=0.004)
        box(name + "_canvas", cx - w / 2 + 0.04, cy, z - h / 2 + 0.04, cx + w / 2 - 0.04, cy + s * (d + 0.004), z + h / 2 - 0.04, M["art"])
    else:
        s = 1 if facing == "+x" else -1
        box(name + "_frame", cx, cy - w / 2, z - h / 2, cx + s * d, cy + w / 2, z + h / 2, M["gold"], bevel=0.004)
        box(name + "_canvas", cx, cy - w / 2 + 0.04, z - h / 2 + 0.04, cx + s * (d + 0.004), cy + w / 2 - 0.04, z + h / 2 - 0.04, M["art"])


# ======================================================================= shell
def slabs():
    w = M["ceil"]
    # ground slab (structure) and upper slab pieces avoiding voids
    box("slab_g", 0, -0.0, -0.45, W, D, -0.02, M["ext_grey"])
    up = [(0, 13.64, W, D), (0, 0, W, 4.02), (3.05, 4.02, 6.41, 13.64), (1.16, 9.67, 3.05, 13.64),
          (0, 10.82, 1.16, 13.64), (0, 4.02, 3.05, 5.69)]
    for i, (a, b, c, d) in enumerate(up):
        box(f"slab_1_{i}", a, b, C1, c, d, F2 - 0.02, w)
    roof = [(0, 13.64, W, D), (0, 0, W, 4.02), (0, 4.02, 6.41, 13.64)]
    for i, (a, b, c, d) in enumerate(roof):
        box(f"slab_r_{i}", a, b, C2, c, d, R, w)
    # car porch roof + rear canopy
    box("porch_roof", 0, -PORCH, C1 + 0.05, W, 0, C1 + 0.3, M["ext_white"])
    for i in range(13):  # open timber pergola over the patio (building.png), not a solid slab
        y = D + 0.1 + i * 0.12
        box(f"pergola_slat_{i}", HW, y, C1 + 0.12, W - HW, y + 0.05, C1 + 0.27, M["timber"])


def finishes():
    # ground floor interior tiles (everything inside except courtyard + patio + entrance recess)
    zt = G + 0.0
    tiles = [(HW, 1.38, 6.51, 20.15), (HW, 1.38, 3.15, 1.38), (3.15, HW, 8.4 - HW, 1.38), (6.51, 1.38, 8.4 - HW, 3.06),
             (6.51, 14.9, 8.4 - HW, 20.67), (6.51, 3.06, 6.51, 3.06),
             (4.62, 20.15, 6.51, 20.67)]  # pieces must not overlap: coplanar overlaps render black
    for i, (a, b, c, d) in enumerate(tiles):
        if c > a and d > b:
            box(f"fin_tile_{i}", a, b, zt - 0.02, c, d, zt, M["tile"])
    box("fin_patio", HW, 20.15, zt - 0.03, 4.62, D, zt - 0.01, M["stone"])
    box("fin_entrance", HW, 0, zt - 0.03, 3.15, 1.38, zt - 0.01, M["stone"])
    box("fin_porch", 0, -PORCH, GND - 0.02, W, 0, GND, M["pavers"])
    # courtyard: deck walkway + pebble bed
    box("court_pebble", 6.51, 3.06, -0.2, 8.4 - HW, 14.9, -0.06, M["pebble"])
    box("court_deck", 6.51, 9.0, -0.1, 8.4 - HW, 12.6, -0.02, M["deck"])
    # upper timber floor; bathrooms stone
    zf = F2
    for i, (a, b, c, d) in enumerate([(HW, 13.64, 8.4 - HW, D), (HW, 0, 8.4 - HW, 4.02), (3.05, 4.02, 6.41, 13.64),
                                       (1.16, 9.67, 3.05, 13.64), (HW, 10.82, 1.16, 13.64), (HW, 4.02, 3.05, 5.69)]):
        box(f"fin_wood_{i}", a, b, zf - 0.02, c, d, zf, M["wood_floor"])
    for i, (a, b, c, d) in enumerate([(HW, 10.92, 3.05, 15.0), (6.41, 13.64, 8.4 - HW, 16.15), (4.73, 4.33, 6.41, 7.99)]):
        box(f"fin_bath_{i}", a, b, zf, c, d, zf + 0.005, M["stone"])
    for i, (a, b, c, d) in enumerate([(6.51, 14.9, 8.4 - HW, 16.9), (3.15, 3.17, 6.51, 5.68)]):
        box(f"fin_bathg_{i}", a, b, G, c, d, G + 0.005, M["stone"])
    box("fin_balcony", 6.09, 20.65, zf - 0.03, 8.4 - HW, D, zf - 0.01, M["deck"])


def party_walls():
    ew = M["ext_white"]
    for x0, x1 in ((0, HW), (W - HW, W)):
        box("party", x0, 0, -0.45, x1, D, P, ew)
        # blade fins (taller) at front and rear, as in building.png
        box("fin_r", x0, D - 1.2, R, x1, D + 0.9, P + 1.3, ew)  # tall blade above the roof line
        box("fin_r_low", x0, D, -0.15, x1, D + 1.6, C1 + 0.3, ew)
        box("porch_wall", x0, -PORCH, GND, x1, 0, C1 + 0.3, ew)
    # parapets
    box("parapet_f", 0, 0, R, W, 0.2, P, ew)
    # what stands on every real roof here: gravel-grey waterproofing, air-con units and a water tank
    felt, unit_m, fan = J.principled("roof_felt", (0.20, 0.19, 0.18), 0.95), J.principled("ac_body", (0.62, 0.62, 0.6), 0.5), J.principled("ac_fan", (0.03, 0.03, 0.03), 0.6)
    for a, b, c, d in ((0.15, 13.7, W - 0.15, D - 0.2), (0.15, 0.2, W - 0.15, 3.9), (0.15, 3.9, 6.35, 13.7)):
        box("roof_felt", a, b, R, c, d, R + 0.01, felt)
    for y in (8.2, 9.5, 10.8):
        box("ac", 4.9, y, R + 0.12, 5.75, y + 0.36, R + 0.78, unit_m, bevel=0.015)
        fan_ob = J.cylinder("ac_fan", 0, 0, -0.01, 0.01, 0.25, fan)
        fan_ob.rotation_euler, fan_ob.location = (math.pi / 2, 0, 0), (5.22, y + 0.365, R + 0.45)
    J.cylinder("water_tank", 1.6, 2.0, R + 0.1, R + 1.15, 0.55, unit_m)
    box("parapet_b", 0, D - 0.2, R, W, D, P, ew)
    box("parapet_c1", 6.41, 4.02, R, 6.61, 13.64, P, ew)
    for i, (a, b, c, d) in enumerate([(HW, 13.64, W - HW, D - 0.2), (HW, 0.2, W - HW, 4.02), (HW, 4.02, 6.41, 13.64)]):
        box(f"roof_finish_{i}", a, b, R, c, d, R + 0.03, M["ext_grey"])  # leaves the courtyard open to the sky


def rear_facade():
    ew, ed, tb = M["ext_white"], M["ext_dark"], M["timber"]
    # --- ground floor: living sliding doors at Y=20.15 (behind patio)
    box("col_patio", 4.2, 20.15, G, 4.62, D, C1, ew)
    glazing_x("liv_slide", HW, 4.2, 20.15, G, C1, n=4, transom=2.75)
    box("liv_head", HW, 20.05, C1 - 0.05, 4.2, 20.25, C1, ew)
    # bedroom glazing at Y=20.67, planter box outside
    glazing_x("bed1_win", 4.62, W - HW, 20.67, G, C1, n=3, transom=2.75)
    box("planter_box", 5.99, 20.75, G, W - HW, D, 0.55, ew)
    box("planter_soil", 6.04, 20.8, 0.5, W - HW - 0.05, D - 0.05, 0.53, M["soil"])
    box("wall_bed1_side", 4.62, 20.67, G, 4.74, D, C1, ew)
    # beam line over patio
    box("beam_rear", HW, D - 0.25, C1 - 0.45, W - HW, D, C1, ew)
    # --- upper floor
    # big white picture frame around master bedroom (X 0..4.41), projecting 0.7
    fx0, fx1, fz0, fz1, fy = 0.0, 6.09, C1 + 0.15, P + 0.2, D + 0.9
    box("frame_L", fx0, D, fz0, fx0 + 0.4, fy, fz1, ew)
    box("frame_R", fx1 - 0.4, D, fz0, fx1, fy, fz1, ew)
    box("frame_T", fx0, D, fz1 - 0.45, fx1, fy, fz1, ew)
    box("frame_B", fx0, D, fz0, fx1, fy, fz0 + 0.35, ew)
    # glazing + timber louvre sliding screens
    glazing_x("mbr_glass", HW + 0.2, 4.25, D, F2, C2, n=4, transom=5.9)
    box("mbr_wall_top", HW, D - 0.2, C2, 4.41, D, R, ew)
    rail_y = D + 0.45
    # horizontal timber louvre screens either side of the balcony (building.png)
    for i, px0 in enumerate((0.4, 3.35)):
        louvre_panel(f"mbr_louvre_{i}", px0, px0 + 1.15, rail_y, fz0 + 0.35, fz1 - 0.45, horizontal=True)
    # tall vertical timber slat panel filling the right of the frame
    for i in range(12):
        x = 4.62 + i * 0.09
        box(f"frame_slat_{i}", x, D + 0.35, fz0 + 0.35, x + 0.045, D + 0.45, fz1 - 0.45, tb)
    # glass balustrade inside frame
    box("mbr_bal_glass", fx0 + 0.4, D + 0.82, fz0 + 0.35, 4.55, D + 0.84, fz0 + 1.35, M["glass"])
    box("mbr_ledge", fx0 + 0.4, D, fz0 + 0.3, 4.55, D + 0.88, fz0 + 0.35, M["stone"])
    # dark cladding volume X 4.55..6.09 with slot window
    wall_x("dark_vol", 4.55, 6.09, D + 0.025, 0.45, C1 + 0.15, R + 0.25, ew, openings=[(5.0, 5.5, F2 + 0.4, C2 - 0.3)])
    glazing_x("slot_win", 5.0, 5.5, D, F2 + 0.4, C2 - 0.3, n=1)
    box("fill_up_l", HW, D - 0.2, F2, 0.3, D, R, ew)
    box("fill_up_m", 4.25, D - 0.2, F2, 4.55, D, R, ew)
    # balcony X 6.09..8.4 recessed to Y=20.65
    glazing_x("bal_door", 6.09, W - HW, 20.65, F2, C2, n=2, transom=5.9)
    box("bal_wall_top", 6.09, 20.55, C2, W - HW, 20.75, R, ew)
    box("bal_side", 6.09, 20.65, F2, 6.29, D + 0.25, R + 0.25, ed)
    box("bal_slab_edge", 6.09, D - 0.05, C1 + 0.15, W, D + 0.25, F2, ed)
    box("bal_top_frame", 6.09, D - 0.05, R - 0.1, W, D + 0.25, P + 0.6, ed)  # navy volume, taller than the roof
    box("bal_glass", 6.29, D + 0.1, F2, W - HW, D + 0.12, F2 + 1.1, M["glass"])
    box("bal_handrail", 6.29, D + 0.08, F2 + 1.1, W - HW, D + 0.14, F2 + 1.13, M["alu"])
    # vertical timber slats on the balcony's right
    for i in range(9):
        x = 7.45 + i * 0.105
        box(f"bal_slat_{i}", x, D + 0.15, F2 + 1.13, x + 0.045, D + 0.24, R - 0.1, tb)
    # rear canopy fascia with horizontal timber louvres (ground floor pergola band)
    for i in range(4):
        z = C1 - 0.55 + i * 0.16
        box(f"canopy_louvre_{i}", 0, D + 1.55, z, W, D + 1.62, z + 0.08, tb, bevel=0.005)
    box("canopy_fascia", 0, D + 1.5, C1 + 0.05, W, D + 1.62, C1 + 0.32, ew)


def louvre_panel(name, x0, x1, y, z0, z1, pitch=0.11, slat=0.05, horizontal=False):
    tb = M["timber"]
    box(name + "_fr_l", x0, y - 0.03, z0, x0 + 0.04, y + 0.03, z1, M["alu"])
    box(name + "_fr_r", x1 - 0.04, y - 0.03, z0, x1, y + 0.03, z1, M["alu"])
    box(name + "_fr_t", x0, y - 0.03, z1 - 0.04, x1, y + 0.03, z1, M["alu"])
    box(name + "_fr_b", x0, y - 0.03, z0, x1, y + 0.03, z0 + 0.04, M["alu"])
    if horizontal:
        for i in range(int((z1 - z0 - 0.08) / pitch)):
            z = z0 + 0.06 + i * pitch
            box(f"{name}_s{i}", x0 + 0.04, y - 0.025, z, x1 - 0.04, y + 0.025, z + slat, tb)
        return
    n = int((x1 - x0 - 0.08) / pitch)
    for i in range(n):
        x = x0 + 0.06 + i * pitch
        box(f"{name}_s{i}", x, y - 0.025, z0 + 0.04, x + slat, y + 0.025, z1 - 0.04, tb)


def front_facade():
    ew, ed, tb = M["ext_white"], M["ext_dark"], M["timber"]
    # --- ground: entrance recess (X 0.1..3.15, Y 0..1.38) with timber pivot door at Y=1.38
    wall_x("front_foyer", HW, 3.15, 1.38, EXT_T, G, C1, ew, openings=[(0.7, 2.5, G, 2.9)])
    door("front_door", (0.72, 1.38), 1.2, 2.88, 0, mat=M["timber"])
    box("front_door_side", 2.0, 1.32, G, 2.5, 1.44, 2.9, M["glass_frost"])
    wall_y("entr_side", 0, 1.38, 3.15, EXT_T, G, C1, ew)
    # bedroom G2 front window at Y=0 (X 3.15..8.3) with vertical timber screen
    wall_x("front_g2", 3.15, W - HW, 0.1, EXT_T, -0.3, C1, ew, openings=[(3.6, 7.9, 0.5, 2.9)])
    glazing_x("g2_win", 3.6, 7.9, 0.1, 0.5, 2.9, n=3)
    for i in range(30):
        x = 3.55 + i * 0.148
        box(f"g2_slat_{i}", x, -0.35, 0.45, x + 0.05, -0.25, 2.95, tb)
    box("g2_screen_top", 3.5, -0.38, 2.95, 8.0, -0.2, 3.05, M["alu"])
    # --- upper: bed3 X 0.1..2.94, bed4 X 3.05..8.3
    wall_x("front_up", HW, W - HW, 0.1, EXT_T, F2 - 0.4, R, ew,
           openings=[(0.6, 2.5, F2 + 0.5, C2 - 0.15), (3.9, 7.8, F2, C2 - 0.15)])
    glazing_x("bed3_win", 0.6, 2.5, 0.1, F2 + 0.5, C2 - 0.15, n=2)
    glazing_x("bed4_win", 3.9, 7.8, 0.1, F2, C2 - 0.15, n=3, transom=F2 + 1.05)
    # projecting white frame around bed4 window with timber louvres (like rear)
    fx0, fx1 = 3.6, 8.1
    box("ff_L", fx0, -0.7, F2 - 0.2, fx0 + 0.3, 0.0, R + 0.2, ew)
    box("ff_R", fx1 - 0.3, -0.7, F2 - 0.2, fx1, 0.0, R + 0.2, ew)
    box("ff_T", fx0, -0.7, R - 0.15, fx1, 0.0, R + 0.2, ew)
    box("ff_B", fx0, -0.7, F2 - 0.2, fx1, 0.0, F2 + 0.1, ew)
    for i, px0 in enumerate([3.95, 6.6]):
        louvre_panel(f"ff_louvre_{i}", px0, px0 + 1.15, -0.45, F2 + 0.1, R - 0.15)
    # dark recessed band at bed3
    box("ff_dark", 0.0, -0.25, F2 - 0.4, 3.6, 0.0, F2 + 0.3, ed)
    # porch columns + gate
    for x in (0.0, W - 0.35):
        box("porch_col", x, -PORCH, GND, x + 0.35, -PORCH + 0.35, C1 + 0.05, ed)
    for i in range(36):
        x = 0.4 + i * 0.21
        box(f"gate_slat_{i}", x, -PORCH + 0.05, GND + 0.1, x + 0.1, -PORCH + 0.1, 1.8, M["alu"])
    box("gate_rail", 0.35, -PORCH + 0.04, 1.78, W - 0.35, -PORCH + 0.11, 1.85, M["alu"])


def courtyard_and_inner():
    ew = M["wall"]
    # house wall facing courtyard at X=6.51 (lower) with big glazing
    wall_y("court_w", 3.06, 14.9, 6.51, EXT_T, G, C1, M["ext_white"],
           openings=[(11.75, 14.8, G, C1 - 0.05), (8.1, 11.4, 1.0, 2.6), (5.9, 7.8, G, 2.4), (3.3, 5.5, 1.6, 2.4)])
    glazing_y("court_dry", 11.75, 14.8, 6.51, G, C1 - 0.05, n=3)
    glazing_y("court_wet", 8.1, 11.4, 6.51, 1.0, 2.6, n=3)
    glazing_y("court_yard", 5.9, 7.8, 6.51, G, 2.4, n=1)
    glazing_y("court_bath", 3.3, 5.5, 6.51, 1.6, 2.4, n=2, mat_glass=M["glass_frost"])
    box("court_beam", 6.41, 3.06, C1, 6.61, 14.9, F2, M["ext_white"])
    # courtyard end walls
    wall_x("court_end_r", 6.51, W - HW, 14.9, EXT_T, G, C1, M["ext_white"])
    wall_x("court_end_f", 6.51, W - HW, 3.06, EXT_T, G, C1, M["ext_white"])
    # upper: glass balustrade along the void edge X=6.41 (family hall) and bath wall
    box("void_bal", 6.38, 7.99, F2, 6.4, 13.64, F2 + 1.1, M["glass"])
    box("void_bal_rail", 6.35, 7.99, F2 + 1.08, 6.43, 13.64, F2 + 1.12, M["timber_int"])
    wall_y("up_court_bath", 4.02, 7.99, 6.41, EXT_T, F2, C2, M["ext_white"], openings=[(5.0, 7.0, F2 + 1.5, F2 + 2.3)])
    glazing_y("up_cb_win", 5.0, 7.0, 6.41, F2 + 1.5, F2 + 2.3, n=2, mat_glass=M["glass_frost"])
    wall_x("up_court_end_r", 6.41, W - HW, 13.64, EXT_T, F2, C2, M["ext_white"])
    wall_x("up_court_end_f", 6.41, W - HW, 4.02, EXT_T, F2, C2, M["ext_white"])
    # void glazing above balustrade (clerestory) to keep hall conditioned
    glazing_y("void_glass", 7.99, 13.64, 6.41, F2 + 1.12, C2, n=4)
    # courtyard planting + seats
    box("court_planter", 7.0, 4.0, -0.2, W - HW - 0.1, 8.5, 0.45, M["stone"])
    box("court_planter_soil", 7.05, 4.05, 0.4, W - HW - 0.15, 8.45, 0.43, M["soil"])
    J.place("pachira_aquatica_01", 7.65, 6.2, 0.43, rot=30, fit=(2, 3.6))
    J.place("calathea_orbifolia_01", 7.3, 4.8, 0.43, rot=10, fit=(2, 0.8))
    J.place("fern_02", 7.9, 7.6, 0.43, rot=80, fit=(2, 0.7))
    J.place("outdoor_table_chair_set_01", 7.45, 10.8, -0.02, rot=90, fit=(2, 0.9))
    J.place("potted_plant_04", 7.9, 13.9, -0.06, rot=0, fit=(2, 1.4))


def interior_walls():
    w = M["wall"]
    t = INT_T
    # ---------------- ground floor
    box("liv_feature", 4.2, 15.85, G, 4.62, 20.67, C1, w)          # thick wall living | bedroom
    wall_x("bed1_s", 4.62, 6.51, 14.9, t, G, C1, w, openings=[(4.7, 5.55, G, 2.4)])
    wall_y("bed1_w", 14.9, 15.85, 4.62, t, G, C1, w)
    door("bed1_door", (4.7, 14.9), 0.85, 2.4, 75)
    wall_y("bed1_bath_w", 14.9, 16.9, 6.51, t, G, C1, w)
    wall_x("bed1_bath_n", 6.51, W - HW, 16.9, t, G, C1, w, openings=[(7.45, 8.25, G, 2.4)])
    door("bed1_bath_door", (7.45, 16.9), 0.8, 2.4, 100)
    # wet kitchen enclosure with glass partition to dry kitchen
    wall_y("wet_w", 7.88, 11.55, 3.15, t, G, C1, w)
    glazing_x("wet_glass", 3.21, 6.45, 11.55, G, C1, n=4, fd=0.05, transom=2.4)
    # powder room
    wall_x("pw_n", HW, 1.47, 11.55, t, G, C1, w)
    wall_y("pw_e", 9.14, 11.55, 1.47, t, G, C1, w, openings=[(9.5, 10.3, G, 2.4)])
    wall_x("pw_s", HW, 1.47, 9.14, t, G, C1, w)
    # walkway | rear rooms
    wall_y("walk_e", 1.38, 7.88, 3.15, t, G, C1, w, openings=[(2.1, 3.0, G, 2.4), (6.1, 6.9, G, 2.4)])
    door("g2_door", (3.15, 2.1), 0.9, 2.4, 90, axis="y")
    wall_x("maid_s", 3.15, 6.51, 5.73, t, G, C1, w, openings=[(3.4, 4.2, G, 2.4)])
    wall_x("maid_n", 3.15, 6.51, 7.88, t, G, C1, w, openings=[(5.4, 6.2, G, 2.4)])
    wall_y("maid_yard", 5.79, 7.88, 5.15, t, G, C1, w)
    wall_y("bath_split", 3.17, 5.68, 4.83, t, G, C1, w)
    wall_x("g2_n", 3.15, 6.51, 3.06, t, G, C1, w, openings=[(5.0, 5.8, G, 2.4)])
    # ---------------- upper floor
    zf, zc = F2, C2
    wall_y("up_mbr_e", 12.9, D - 0.1, 4.41, 0.25, zf, zc, w, openings=[(12.95, 13.6, zf, zf + 2.4)])
    wall_x("up_mbr_hall", 3.05, 4.41, 12.9, t, zf, zc, w, openings=[(3.25, 4.25, zf, zf + 2.4)])
    door("mbr_door", (3.25, 12.9), 1.0, 2.4, 110, z=zf)
    wall_x("up_mbath_n", HW, 3.05, 15.0, t, zf, zc, w, openings=[(0.85, 1.75, zf, zf + 2.4)])
    door("mbath_door", (0.85, 15.0), 0.9, 2.4, 80, z=zf)
    wall_y("up_mbath_e", 10.92, 15.0, 3.05, t, zf, zc, w)
    wall_x("up_mbath_s", HW, 3.05, 10.92, t, zf, zc, w)
    wall_x("up_bed2_s", 4.41, 6.41, 13.64, t, zf, zc, w, openings=[(4.9, 5.9, zf, zf + 2.4)])
    door("bed2_door", (4.9, 13.64), 1.0, 2.4, 70, z=zf)
    wall_y("up_bath2_w", 13.64, 16.15, 6.41, t, zf, zc, w, openings=[(14.5, 15.3, zf, zf + 2.4)])
    door("bath2_door", (6.41, 14.5), 0.8, 2.4, 80, z=zf, axis="y")
    wall_x("up_bath2_n", 6.41, W - HW, 16.15, t, zf, zc, w)
    # common bath
    wall_y("up_cbath_w", 4.33, 7.99, 4.73, t, zf, zc, w, openings=[(4.6, 5.4, zf, zf + 2.4)])
    wall_x("up_cbath_n", 4.73, 6.41, 7.99, t, zf, zc, w)
    wall_x("up_cbath_s", 4.73, 6.41, 4.33, t, zf, zc, w)
    # bed3 / bed4
    wall_x("up_bed3_n", HW, 2.94, 5.59, t, zf, zc, w, openings=[(1.95, 2.85, zf, zf + 2.4)])
    door("bed3_door", (1.95, 5.59), 0.9, 2.4, 70, z=zf)
    wall_y("up_bed3_e", HW, 5.59, 3.0, t, zf, zc, w)
    wall_x("up_bed4_n", 3.05, W - HW, 4.23, t, zf, zc, w, openings=[(3.25, 4.15, zf, zf + 2.4)])
    door("bed4_door", (3.25, 4.23), 0.9, 2.4, -70, z=zf)
    # stair void glass balustrade
    box("sv_bal_e", 3.03, 5.69, zf, 3.05, 9.67, zf + 1.1, M["glass"])
    box("sv_bal_n", 1.16, 9.65, zf, 3.05, 9.67, zf + 1.1, M["glass"])
    box("sv_bal_s", 1.16, 5.69, zf, 3.05, 5.71, zf + 1.1, M["glass"])
    for nm, a in (("sv_rail_e", (3.0, 5.69, 3.08, 9.67)), ("sv_rail_n", (1.16, 9.62, 3.08, 9.7)), ("sv_rail_s", (1.16, 5.66, 3.08, 5.74))):
        box(nm, a[0], a[1], zf + 1.08, a[2], a[3], zf + 1.12, M["timber_int"])


def stairs():
    rise = F2 / 20
    going = 0.27
    y0 = 5.5
    for i in range(20):
        y = y0 + i * going
        z = (i + 1) * rise
        box(f"tread_{i}", HW, y, z - 0.05, 1.32, y + going + 0.02, z, M["timber_int"], bevel=0.004)
    # stringer wall side is party wall; glass balustrade on open side
    import bmesh
    zt = 1.0
    pts = [(1.33, y0, 0.0), (1.33, y0 + 20 * going, F2), (1.33, y0 + 20 * going, F2 + zt), (1.33, y0, zt)]
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs); bm.normal_update(); J._box_uv(bm)
    J.mesh_from_bm("stair_glass", bm, M["glass"])
    # handrail
    rl = J.cylinder("stair_rail", 0, 0, 0, 20 * going * 1.0 / math.cos(math.atan(rise / going)), 0.025, M["timber_int"], seg=16)
    rl.rotation_euler = (-(math.pi / 2 - math.atan(rise / going)), 0, 0)
    rl.location = (1.33, y0, zt)
    # walkway glass separating stair from walkway (under-stair storage wall)
    box("stair_under", 0.2, 9.14, G, 1.37, 9.2, 2.4, M["wall"])


def exterior_garden():
    # lawn + steps + deck; low wall and hedge toward the lagoon walkway
    box("lawn", HW, D, GND - 0.05, W - HW, D + GARDEN, GND, M["lawn"])
    box("garden_path", 4.9, D, GND - 0.04, 5.9, D + GARDEN, GND + 0.01, M["stone"])
    box("garden_step", 0.3, D, GND, 4.62, D + 0.45, -0.03, M["stone"])
    box("deck_patio", 0.3, D + 0.45, GND, 3.6, D + 2.6, GND + 0.08, M["deck"])
    ew = M["ext_white"]
    # continuous low wall + hedge along the walkway, no gate portal (building.png)
    box("bound_wall", 0, D + GARDEN - 0.3, GND, W, D + GARDEN, 0.45, M["ext_white"])
    # real grass on the lawn (hedge outside the wall: site.py)
    plants.lawn(6.0, D, W - HW, D + GARDEN - 0.35, GND)
    plants.lawn(3.7, D + 0.5, 4.9, D + GARDEN - 0.35, GND)
    for x, y, s in ((7.6, D + 2.6, 0.75), (6.7, D + 3.0, 0.5), (0.6, D + 3.0, 0.6)):
        plants.put(plants.bush(), x, y, GND, rot=x * 50, scale=s)
    J.place("outdoor_table_chair_set_01", 1.9, D + 1.5, GND + 0.08, rot=0, fit=(2, 0.9))
    J.place("potted_plant_01", 3.9, 20.5, G, fit=(2, 1.2))
    J.place("shrub_04", 7.2, 21.1, 0.53, fit=(2, 0.6))


# ======================================================================= furniture
def sofa_l(name, x0, y0, length, depth, ret=None, rot=0.0):
    """Modular low sofa built at origin then moved: seat along +x, back on +y side (local)."""
    parts = []
    m = M["linen"]
    h_base, h_seat, h_back = 0.12, 0.42, 0.78
    parts.append(box(name + "_base", 0.02, 0.02, 0.0, length - 0.02, depth - 0.02, h_base, M["black"]))
    parts.append(box(name + "_plinth", 0, 0, h_base, length, depth, 0.3, m, bevel=0.03, seg=4))
    n = max(2, int(round(length / 0.95)))
    for i in range(n):
        a = i * length / n
        parts.append(box(f"{name}_cush{i}", a + 0.01, 0.02, 0.3, a + length / n - 0.01, depth - 0.22, h_seat, m, bevel=0.05, seg=5))
        parts.append(box(f"{name}_back{i}", a + 0.03, depth - 0.24, 0.3, a + length / n - 0.03, depth - 0.02, h_back, m, bevel=0.06, seg=5))
    for i, px in enumerate([0.25, length * 0.5 - 0.25, length - 0.7]):
        parts.append(box(f"{name}_pil{i}", px, depth - 0.42, 0.4, px + 0.45, depth - 0.24, 0.82, M["velvet_grey"] if i % 2 else M["linen_white"], bevel=0.07, seg=5))
    parts.append(box(name + "_arm_l", -0.18, 0, 0.12, 0.0, depth, 0.62, m, bevel=0.04, seg=4))
    parts.append(box(name + "_arm_r", length, 0, 0.12, length + 0.18, depth, 0.62, m, bevel=0.04, seg=4))
    piv = bpy.data.objects.new(name, None)
    J.link(piv)
    for p in parts:
        p.parent = piv
    piv.location = (x0, y0, 0)
    piv.rotation_euler = (0, 0, math.radians(rot))
    return piv


def group(name, parts, loc, rot=0.0):
    piv = bpy.data.objects.new(name, None)
    J.link(piv)
    for p in parts:
        p.parent = piv
    piv.location = loc
    piv.rotation_euler = (0, 0, math.radians(rot))
    return piv


def bed(name, loc, rot, w=1.83, l=2.0, headboard="channel"):
    """Bed built in local coords: width along x centred at 0, head at y=l (headboard), foot at y=0."""
    P = []
    loc = tuple(loc) + (0.0,) * (3 - len(loc))
    hx = w / 2
    P.append(box(name + "_base", -hx - 0.05, 0, 0.05, hx + 0.05, l, 0.35, M["velvet_taupe"], bevel=0.02, seg=3))
    P.append(box(name + "_mat", -hx, 0.02, 0.35, hx, l - 0.02, 0.55, M["linen_white"], bevel=0.05, seg=5))
    duvet = box(name + "_duvet", -hx - 0.06, -0.04, 0.42, hx + 0.06, l - 0.45, 0.62, M["linen_white"], bevel=0.07, seg=6)
    P.append(duvet)
    P.append(box(name + "_throw", -hx - 0.07, 0.25, 0.42, hx + 0.07, 0.75, 0.635, M["velvet_grey"], bevel=0.04, seg=4))
    for i, px in enumerate([-hx / 2, hx / 2]):
        P.append(box(f"{name}_pil{i}", px - 0.36, l - 0.42, 0.56, px + 0.36, l - 0.12, 0.78, M["linen_white"], bevel=0.08, seg=6))
        P.append(box(f"{name}_pilf{i}", px - 0.3, l - 0.55, 0.56, px + 0.3, l - 0.4, 0.72, M["linen"], bevel=0.06, seg=5))
    hb = M["velvet_taupe"] if headboard == "channel" else M["linen"]
    hh = 1.35
    nch = 7
    for i in range(nch):
        a = -hx - 0.25 + i * (w + 0.5) / nch
        P.append(box(f"{name}_hb{i}", a + 0.01, l, 0.3, a + (w + 0.5) / nch - 0.01, l + 0.12, 0.3 + hh, hb, bevel=0.04, seg=4))
    # bench
    P.append(box(name + "_bench", -hx + 0.1, -0.6, 0.0, hx - 0.1, -0.15, 0.45, M["velvet_grey"], bevel=0.04, seg=4))
    return group(name, P, loc, rot)


def nightstand(name, loc, rot, lamp=True):
    P = [box(name + "_body", -0.28, -0.22, 0.0, 0.28, 0.22, 0.55, M["lacquer_white"], bevel=0.008),
         box(name + "_top", -0.29, -0.23, 0.55, 0.29, 0.23, 0.57, M["marble"], bevel=0.004),
         box(name + "_pull", -0.1, -0.235, 0.38, 0.1, -0.225, 0.4, M["gold"])]
    if lamp:
        P.append(J.cylinder(name + "_lbase", 0, 0.05, 0.57, 0.62, 0.07, M["gold"]))
        P.append(J.cylinder(name + "_lstem", 0, 0.05, 0.62, 0.95, 0.012, M["gold"]))
        P.append(J.cylinder(name + "_lshade", 0, 0.05, 0.92, 1.12, 0.17, M["linen_white"], r2=0.13))
    return group(name, P, loc, rot)


def wardrobe(name, x0, y0, x1, y1, z0, h, mat=None, face="+y"):
    mat = mat or M["lacquer_white"]
    ob = [box(name, x0, y0, z0, x1, y1, z0 + h, mat, bevel=0.004)]
    # door grooves + handles
    if face in ("+y", "-y"):
        n = max(2, int(round((x1 - x0) / 0.5)))
        yy = y1 if face == "+y" else y0
        s = 1 if face == "+y" else -1
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n
            ob.append(box(f"{name}_g{i}", x - 0.004, yy - 0.002 * s, z0 + 0.05, x + 0.004, yy + 0.001 * s, z0 + h - 0.05, M["black"]))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            ob.append(box(f"{name}_hd{i}", x - 0.01, yy, z0 + 0.9, x + 0.01, yy + 0.025 * s, z0 + 1.6, M["gold"]))
    else:
        n = max(2, int(round((y1 - y0) / 0.5)))
        xx = x1 if face == "+x" else x0
        s = 1 if face == "+x" else -1
        for i in range(1, n):
            y = y0 + (y1 - y0) * i / n
            ob.append(box(f"{name}_g{i}", xx - 0.002 * s, y - 0.004, z0 + 0.05, xx + 0.001 * s, y + 0.004, z0 + h - 0.05, M["black"]))
        for i in range(n):
            y = y0 + (y1 - y0) * (i + 0.5) / n
            ob.append(box(f"{name}_hd{i}", xx, y - 0.01, z0 + 0.9, xx + 0.025 * s, y + 0.01, z0 + 1.6, M["gold"]))
    return ob


def chandelier(name, cx, cy, ztop, drop=0.9, r=0.45, n=70, lights_col=None):
    gl = J.glass("crystal", (1, 1, 1), rough=0.0, thin=False)
    P = [J.cylinder(name + "_canopy", cx, cy, ztop - 0.04, ztop, 0.15, M["gold"]),
         J.cylinder(name + "_ring", cx, cy, ztop - 0.32, ztop - 0.28, r + 0.02, M["gold"], r2=r + 0.02)]
    import zlib
    rnd = random.Random(zlib.crc32(name.encode()))
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        rr = r * math.sqrt(rnd.uniform(0.15, 1.0))
        L = drop * (0.55 + 0.45 * (1 - rr / r)) * rnd.uniform(0.8, 1.05)
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        P.append(J.cylinder(f"{name}_c{i}", x, y, ztop - 0.3 - L, ztop - 0.3, 0.012, gl, seg=6))
    return P


def downlights(prefix, pts, z, col, power=14, temp=3600, rim=True):
    em = J.emission("downlight_em", J.kelvin(temp), 30.0)
    for i, (x, y) in enumerate(pts):
        J.area_light(f"{prefix}_{i}", (x, y, z - 0.02), 0.07, power, J.kelvin(temp), col=col, spread=110)
        J.cylinder(f"{prefix}_em{i}", x, y, z - 0.012, z - 0.002, 0.04, em, seg=16)


def led_strip(name, x0, y0, x1, y1, z, col, strength=6.0, temp=2900, thick=0.02):
    em = J.emission(f"led_{temp}_{int(strength)}", J.kelvin(temp), strength)
    ob = box(name, x0, y0, z, x1, y1, z + thick, em)
    return ob


def furnish_lower():
    zc = C1
    # ---------------- living (X 0.1..4.2, Y 15.4..20.15): sofa faces TV on the feature wall (X=4.2)
    sofa_l("liv_sofa", 1.15, 16.4, 3.0, 1.0, rot=90)  # back against party wall, seat facing +x
    rug("liv_rug", 0.9, 15.9, 3.9, 19.9)
    J.place("modern_coffee_table_01", 2.2, 17.9, 0.012, rot=90, fit=(0, 1.2))
    J.place("modern_arm_chair_01", 3.4, 16.6, 0.012, rot=150, fit=(2, 0.8))
    J.place("ceramic_vase_01", 2.2, 17.9, 0.42, fit=(2, 0.35))
    # TV wall on the thick feature wall (faces -x)
    box("tv", 4.17, 16.9, 1.1, 4.2, 18.7, 2.12, M["screen"])
    box("tv_console", 3.75, 16.4, 0.0, 4.2, 19.2, 0.45, M["timber_int"], bevel=0.005)
    box("tv_console_top", 3.74, 16.38, 0.45, 4.2, 19.22, 0.47, M["marble"])
    # brass inlay strips on feature wall
    for y in (16.25, 19.35):
        box(f"liv_brass_{y}", 4.18, y, 0.0, 4.2, y + 0.03, zc, M["gold"])
    J.place("potted_plant_04", 3.95, 19.85, 0.0, fit=(2, 1.5))
    # sheer + drape curtains at the sliding doors
    curtain("liv_sheer", 0.2, 1.4, 19.95, 0.02, zc - 0.05, M["sheer"])
    curtain("liv_drape", 3.4, 4.15, 19.98, 0.02, zc - 0.05, M["drape"], amp=0.06)
    box("liv_curtain_box", HW, 19.85, zc - 0.15, 4.2, 20.1, zc, M["ceil"])
    # floor lamp
    J.cylinder("flamp_base", 0.75, 16.0, 0, 0.03, 0.16, M["gold"])
    J.cylinder("flamp_stem", 0.75, 16.0, 0.03, 1.45, 0.012, M["gold"])
    J.cylinder("flamp_shade", 0.75, 16.0, 1.35, 1.65, 0.22, M["linen_white"], r2=0.16)
    art("liv_art", 0.12, 18.0, 1.85, 1.2, 0.8, "+x") if False else None

    # ---------------- dining (X 0.1..4.2, Y 11.7..15.4)
    J.poly_prism("dining_top", J.ellipse_pts(2.1, 13.5, 1.25, 0.6), 0.73, 0.76, M["marble"], bevel=0.008)
    J.poly_prism("dining_ped", J.ellipse_pts(2.1, 13.5, 0.55, 0.22, 32), 0.0, 0.73, M["marble"])
    for i, (x, y, r) in enumerate([(1.2, 12.65, 0), (2.1, 12.6, 0), (3.0, 12.65, 0), (1.2, 14.35, 180), (2.1, 14.4, 180), (3.0, 14.35, 180),
                                   (0.6, 13.5, -90), (3.6, 13.5, 90)]):
        J.place("dining_chair_02", x, y, 0, rot=r, fit=(2, 0.82))
    chandelier("din_chand", 2.1, 13.5, zc, drop=0.75, r=0.5, n=90)
    J.place("ceramic_vase_03", 2.1, 13.5, 0.76, fit=(2, 0.4))
    # sideboard with display shelves on party wall (x=0.1)
    box("din_side", HW, 11.9, 0, 0.55, 15.2, 0.85, M["timber_int"], bevel=0.005)
    box("din_side_top", HW, 11.88, 0.85, 0.57, 15.22, 0.88, M["marble"])
    box("din_back_panel", HW, 11.9, 0.88, 0.14, 15.2, zc, M["lacquer"])
    art("din_art", 0.15, 13.55, 1.85, 1.4, 0.95, "+x")

    # ---------------- dry kitchen (X 4.2..6.51, Y 11.7..14.8)
    box("dk_island", 4.5, 12.2, 0, 6.2, 13.2, 0.88, M["lacquer"], bevel=0.006)
    box("dk_island_top", 4.4, 12.15, 0.88, 6.3, 13.4, 0.92, M["marble"], bevel=0.004)
    for i, y in enumerate([12.0, 12.0]):
        pass
    for i, x in enumerate([4.75, 5.35, 5.95]):
        J.place("bar_chair_round_01", x, 13.75, 0, rot=180, fit=(2, 0.95))
    # tall cabinetry + glass display on wall Y=14.8 (bedroom wall)
    box("dk_tall", 5.65, 14.25, 0, 6.45, 14.84, zc - 0.1, M["lacquer"], bevel=0.004)
    box("dk_niche", 5.75, 14.24, 0.95, 6.35, 14.26, 2.3, M["marble"])
    box("dk_niche_shelf", 5.75, 14.23, 1.6, 6.35, 14.26, 1.62, M["gold"])

    # ---------------- wet kitchen (X 3.15..6.51, Y 7.88..11.55): L-shaped counter along x=3.2 and y=8.0
    box("wk_base_w", 3.21, 8.0, 0, 3.81, 11.45, 0.88, M["lacquer_white"], bevel=0.004)
    box("wk_top_w", 3.21, 8.0, 0.88, 3.86, 11.45, 0.92, M["marble"])
    box("wk_upper_w", 3.21, 8.0, 1.55, 3.56, 11.45, 2.4, M["lacquer_white"], bevel=0.004)
    box("wk_backsplash", 3.21, 8.0, 0.92, 3.23, 11.45, 1.55, M["marble"])
    box("wk_hood", 3.25, 9.3, 1.45, 3.75, 10.2, 1.55, M["chrome"])
    box("wk_hob", 3.3, 9.4, 0.921, 3.75, 10.1, 0.93, M["screen"])
    box("wk_oven", 3.8, 9.45, 0.15, 3.82, 10.05, 0.75, M["screen"])
    box("wk_sink", 3.35, 10.7, 0.85, 3.75, 11.25, 0.921, M["chrome"])
    box("wk_fridge", 5.6, 8.0, 0, 6.4, 8.75, 1.9, M["chrome"], bevel=0.01)
    led_strip("wk_led", 3.56, 8.0, 3.58, 11.45, 1.53, None, strength=4)

    # ---------------- bedroom G1 (X 4.62..8.3, Y 16.9..20.67) + G2 front
    bed("bedg1", (6.15, 18.75), -90, w=1.55)
    nightstand("bedg1_ns1", (8.0, 17.6, 0), -90)
    nightstand("bedg1_ns2", (8.0, 19.9, 0), -90, lamp=False)
    wardrobe("bedg1_wr", 4.74, 17.0, 5.36, 19.6, 0, 2.6, face="+x")
    rug("bedg1_rug", 5.6, 17.4, 7.6, 20.0)
    curtain("bedg1_sheer", 4.8, 8.25, 20.5, 0.02, zc - 0.05, M["sheer"])
    bed("bedg2", (6.15, 1.6), -90, w=1.55)
    wardrobe("bedg2_wr", 3.27, 0.3, 3.85, 2.0, 0, 2.6, face="+x")
    nightstand("bedg2_ns", (8.0, 2.75, 0), -90)
    # foyer console + art
    box("foyer_console", 0.12, 2.0, 0.75, 0.5, 3.6, 0.85, M["timber_int"], bevel=0.004)
    art("foyer_art", 0.12, 2.8, 1.7, 1.0, 1.1, "+x")
    J.place("ceramic_vase_03", 0.32, 2.5, 0.85, fit=(2, 0.45))
    # powder room
    box("pw_vanity", HW, 10.2, 0.75, 0.6, 11.4, 0.85, M["marble"])
    box("pw_mirror", HW, 10.4, 1.15, 0.12, 11.2, 2.1, M["mirror"])
    J.cylinder("pw_wc", 0.95, 9.45, 0.3, 0.42, 0.2, M["ceramic"])
    # bathroom G1
    box("g1b_vanity", 6.6, 16.25, 0.55, 7.35, 16.84, 0.88, M["timber_int"], bevel=0.004)
    box("g1b_top", 6.58, 16.23, 0.88, 7.37, 16.84, 0.91, M["marble"])
    box("g1b_mirror", 6.7, 16.82, 1.1, 7.25, 16.84, 2.1, M["mirror"])
    box("g1b_shower_glass", 7.3, 14.95, 0, 7.32, 15.9, 2.2, M["glass"])


def furnish_upper():
    zf, zc = F2, C2
    # ---------------- master bedroom (X 0.1..4.41, Y 17.5..21.6): bed head against wardrobe wall (Y 17.5), faces rear glazing
    bed("mbr_bed", (2.1, 19.67, zf), 180, w=1.93)
    nightstand("mbr_ns1", (0.75, 17.9, zf), 180)
    nightstand("mbr_ns2", (3.45, 17.9, zf), 180)
    rug("mbr_rug", 0.4, 18.3, 3.8, 21.0, zf)
    # walk-in wardrobe L
    wardrobe("mbr_wr_a", 0.15, 15.15, 2.9, 15.75, zf, 2.6, face="+y")
    wardrobe("mbr_wr_b", 0.15, 15.75, 0.75, 17.4, zf, 2.6, face="+x")
    box("mbr_hb_wall", 0.1, 17.4, zf, 4.31, 17.55, zc, M["lacquer"])
    for i, x in enumerate((0.42, 3.78)):  # brass mirror strips beside headboard
        box(f"mbr_brass_{i}", x, 17.55, zf, x + 0.08, 17.57, zc, M["gold"])
    curtain("mbr_sheer", 0.35, 1.6, D - 0.18, zf + 0.02, zc - 0.05, M["sheer"])
    curtain("mbr_drape", 0.15, 0.6, D - 0.15, zf + 0.02, zc - 0.05, M["drape"], amp=0.05)
    J.place("modern_arm_chair_01", 0.8, 20.9, zf, rot=140, fit=(2, 0.8))
    J.place("side_table_01", 1.35, 21.15, zf, fit=(2, 0.5))
    # vanity desk + oval mirror
    box("mbr_vanity", 3.9, 15.2, zf + 0.72, 4.33, 16.6, zf + 0.76, M["lacquer_white"])
    mo = J.poly_prism("mbr_oval_mirror", J.ellipse_pts(0, 0, 0.5, 0.3, 48), 0, 0.02, M["mirror"])
    mo.rotation_euler = (0, math.radians(90), 0)
    mo.location = (4.26, 15.9, zf + 1.45)

    # ---------------- master bath (X 0.1..3.05, Y 10.92..15.0)
    box("mb_wall_cladding", HW, 10.92, zf, 0.13, 15.0, zc, M["stone"])
    J.poly_prism("mb_tub", J.ellipse_pts(1.05, 11.9, 0.85, 0.42), zf, zf + 0.55, M["ceramic"], bevel=0.04)
    J.poly_prism("mb_tub_in", J.ellipse_pts(1.05, 11.9, 0.76, 0.33), zf + 0.4, zf + 0.552, J.water("bath_water", (0.75, 0.85, 0.85))).visible_shadow = False
    box("mb_vanity", 2.45, 12.6, zf + 0.5, 3.0, 14.8, zf + 0.85, M["timber_int"], bevel=0.004)
    box("mb_vtop", 2.42, 12.58, zf + 0.85, 3.0, 14.82, zf + 0.88, M["marble"])
    box("mb_mirror", 2.97, 12.8, zf + 1.05, 2.99, 14.6, zf + 2.2, M["mirror"])
    led_strip("mb_mirror_led", 2.95, 12.8, 2.97, 14.6, zf + 2.2, None, strength=8, thick=0.01)
    box("mb_shower_glass", 0.12, 13.4, zf, 1.6, 13.42, zf + 2.2, M["glass"])
    J.cylinder("mb_rain", 0.8, 14.2, zf + 2.25, zf + 2.27, 0.15, M["chrome"])
    J.cylinder("mb_wc", 2.7, 11.4, zf + 0.3, zf + 0.42, 0.2, M["ceramic"])
    J.place("potted_plant_01", 2.75, 11.05, zf, fit=(2, 0.9))

    # ---------------- bedroom 2 (X 4.41..8.3, Y 16.15..20.65)
    bed("bed2_bed", (6.95, 18.35, zf), 180, w=1.55)
    nightstand("bed2_ns1", (5.75, 16.5, zf), 180)
    box("bed2_hb_wall", 6.47, 16.21, zf, 8.3, 16.23, zc, M["sage"])
    wardrobe("bed2_wr", 4.56, 14.0, 5.15, 16.1, zf, 2.6, face="+x")
    rug("bed2_rug", 5.4, 15.6, 7.8, 18.0, zf)
    J.place("modern_arm_chair_01", 5.0, 20.0, zf, rot=-45, fit=(2, 0.8))
    # bath 2
    box("b2_vanity", 7.6, 13.75, zf + 0.5, 8.28, 15.2, zf + 0.85, M["timber_int"], bevel=0.004)
    box("b2_top", 7.6, 13.73, zf + 0.85, 8.3, 15.22, zf + 0.88, M["marble"])
    box("b2_mirror", 8.28, 13.9, zf + 1.05, 8.3, 15.0, zf + 2.1, M["mirror"])

    # ---------------- family hall (X 3.05..6.41, Y 5.5..12.9)
    rug("fh_rug", 3.4, 8.6, 6.1, 11.6, zf)
    J.place("modern_arm_chair_01", 4.0, 10.7, zf, rot=200, fit=(2, 0.82))
    J.place("modern_arm_chair_01", 5.4, 10.8, zf, rot=160, fit=(2, 0.82))
    J.place("coffee_table_round_01", 4.75, 9.9, zf, fit=(0, 0.8))
    sofa_l("fh_sofa", 3.55, 8.65, 2.3, 0.95, rot=0)  # faces +y (towards rear), back towards stair void edge? keep
    bpy.data.objects["fh_sofa"].rotation_euler = (0, 0, math.radians(180))
    bpy.data.objects["fh_sofa"].location = (5.85, 9.05, zf)
    # TV / feature wall on Y=12.9 side (between doors) and console
    box("fh_tv", 3.95, 12.82, zf + 1.0, 5.35, 12.85, zf + 1.8, M["screen"])
    J.place("potted_plant_04", 6.1, 12.5, zf, fit=(2, 1.4))
    chandelier("stair_chand", 2.1, 7.7, C2, drop=2.2, r=0.55, n=120)
    art("fh_art", 3.08, 7.0, zf + 1.6, 0.9, 1.1, "+x") if False else None

    # ---------------- bedroom 3 / 4 (front)
    bed("bed3_bed", (1.5, 2.5, zf), 0, w=1.2, headboard="plain")
    wardrobe("bed3_wr", 0.15, 4.75, 2.2, 5.45, zf, 2.6, face="-y")
    bed("bed4_bed", (6.15, 2.1, zf), -90, w=1.55)
    box("bed4_desk", 3.2, 0.25, zf + 0.72, 4.6, 0.85, zf + 0.76, M["timber_int"])
    J.place("dining_chair_02", 3.9, 1.15, zf, rot=180, fit=(2, 0.8))
    wardrobe("bed4_wr", 3.2, 3.55, 5.4, 4.15, zf, 2.6, face="-y")


# ======================================================================= lights
def grid(x0, y0, x1, y1, nx, ny):
    return [(x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny) for i in range(nx) for j in range(ny)]


def lights(LF1, LF2, LEXT):
    def into(c, objs):
        for o in objs:
            for uc in list(o.users_collection):
                uc.objects.unlink(o)
            c.objects.link(o)

    before = set(bpy.data.objects)

    def new_since():
        nonlocal before
        n = [o for o in bpy.data.objects if o not in before]
        before = set(bpy.data.objects)
        return n

    # ---------- F1
    pts = grid(0.4, 15.6, 3.9, 19.9, 2, 3) + grid(0.5, 11.9, 3.8, 15.2, 2, 2) + grid(4.6, 11.9, 6.3, 14.6, 2, 2) \
        + grid(3.4, 8.1, 6.3, 11.3, 2, 2) + grid(0.4, 1.6, 2.9, 7.6, 1, 4) + grid(5.0, 17.2, 8.1, 20.3, 2, 2) \
        + grid(3.4, 0.4, 8.1, 2.8, 2, 1) + [(0.8, 10.3), (7.4, 15.9), (4.0, 4.4), (5.7, 4.4), (4.2, 6.8), (5.8, 6.8)]
    downlights("dl1", pts, C1, LF1, power=16)
    # linear slot lights in living/dining ceiling (black trough with emissive)
    for i, x in enumerate((1.3, 3.0)):
        led_strip(f"slot1_{i}", x, 11.9, x + 0.03, 19.9, C1 - 0.012, LF1, strength=18, thick=0.01)
        box(f"slot1_trough_{i}", x - 0.02, 11.85, C1 - 0.004, x + 0.05, 19.95, C1, M["black"])
    J.point_light("chand1_pt", (2.1, 13.5, C1 - 0.6), 60, J.kelvin(2700), radius=0.25)
    # chandelier glow + table lamp + feature lights
    J.point_light("flamp_pt", (0.75, 16.0, 1.5), 25, J.kelvin(2700), radius=0.12)
    J.point_light("bedg1_lamp", (8.0, 17.3, 1.0), 15, J.kelvin(2700), radius=0.1)
    led_strip("dk_niche_led", 5.75, 14.22, 6.35, 14.24, 2.29, LF1, strength=12, thick=0.01)
    led_strip("din_cove", 0.15, 11.95, 0.17, 15.15, 0.9, LF1, strength=8, thick=0.01)
    # interior fill so the rooms read from outside / panos aren't contrasty
    J.area_light("fill1_liv", (2.2, 17.8, C1 - 0.05), 2.5, 120, J.kelvin(4300), shape="RECTANGLE", size_y=3.5, spread=150)
    J.area_light("fill1_din", (3.0, 13.2, C1 - 0.05), 3.0, 120, J.kelvin(4300), shape="RECTANGLE", size_y=2.5, spread=150)
    into(LF1, new_since())

    # ---------- F2
    pts2 = grid(0.4, 17.9, 4.1, 21.2, 2, 2) + grid(0.4, 11.2, 2.8, 14.7, 1, 2) + grid(4.8, 16.6, 8.0, 20.3, 2, 2) \
        + grid(3.3, 6.0, 6.1, 12.5, 2, 3) + grid(0.4, 0.4, 2.7, 5.2, 1, 2) + grid(3.4, 0.4, 8.0, 3.9, 2, 1) \
        + [(5.6, 6.1), (7.4, 14.9), (1.5, 16.3)]
    downlights("dl2", pts2, C2, LF2, power=14)
    # cove around master bedroom ceiling
    for i, (a, b, c, d) in enumerate([(0.25, 17.7, 4.25, 17.72), (0.25, 21.3, 4.25, 21.32), (0.25, 17.7, 0.27, 21.32), (4.23, 17.7, 4.25, 21.32)]):
        led_strip(f"mbr_cove_{i}", a, b, c, d, C2 - 0.25, LF2, strength=10, thick=0.012)
    box("mbr_coffer", 0.25, 17.7, C2 - 0.25, 4.25, 21.32, C2 - 0.22, M["ceil"])
    J.point_light("mbr_lamp1", (0.75, 17.95, F2 + 1.0), 15, J.kelvin(2700), radius=0.1)
    J.point_light("mbr_lamp2", (3.45, 17.95, F2 + 1.0), 15, J.kelvin(2700), radius=0.1)
    J.point_light("chand2_pt", (2.1, 7.7, C2 - 1.5), 120, J.kelvin(2700), radius=0.35)
    J.point_light("bed2_lamp", (5.5, 18.8, F2 + 1.0), 15, J.kelvin(2700), radius=0.1)
    J.area_light("fill2_hall", (4.7, 9.5, C2 - 0.05), 2.5, 120, J.kelvin(4300), shape="RECTANGLE", size_y=4.0, spread=150)
    J.area_light("fill2_mbr", (2.2, 19.6, C2 - 0.3), 2.5, 90, J.kelvin(4300), shape="RECTANGLE", size_y=2.5, spread=150)
    into(LF2, new_since())

    # ---------- exterior
    for i, x in enumerate((0.6, 3.9)):
        J.spot_light(f"wallwash_{i}", (x, D + 0.2, C1 - 0.02), 30, J.kelvin(2800), angle=70, rot=(0, 0, 0))
    for i, x in enumerate((1.2, 3.2, 5.2, 7.2)):
        J.spot_light(f"canopy_dl_{i}", (x, D + 0.9, C1 + 0.03), 25, J.kelvin(2800), angle=80)
    J.spot_light("tree_up", (7.3, D + 2.0, GND + 0.05), 60, J.kelvin(3000), angle=50, rot=(math.radians(180), 0, 0))
    J.spot_light("portal_lt", (5.4, D + GARDEN - 0.2, 2.28), 20, J.kelvin(2800), angle=90)
    J.spot_light("court_up", (7.65, 6.2, 0.5), 50, J.kelvin(3000), angle=60, rot=(math.radians(180), 0, 0))
    J.spot_light("porch_dl", (4.2, -2.5, C1 + 0.03), 40, J.kelvin(2800), angle=90)
    J.spot_light("entr_dl", (1.6, 0.7, C1 - 0.02), 20, J.kelvin(2800), angle=90)
    into(LEXT, new_since())


# ======================================================================= build
def build():
    materials()
    core = J.coll("UNIT_CORE")
    LF1, LF2, LEXT = J.coll("L_F1"), J.coll("L_F2"), J.coll("L_EXT")
    J.set_coll(core)
    slabs(); finishes(); party_walls(); rear_facade(); front_facade(); courtyard_and_inner()
    interior_walls(); stairs(); exterior_garden()
    furnish_lower(); furnish_upper()
    lights(LF1, LF2, LEXT)
    J.set_coll(None)
    return core, LF1, LF2, LEXT


if __name__ == "__main__":
    build()
