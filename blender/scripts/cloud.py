"""Render a few cumulus clouds seen from above, as transparent PNGs; src/clouds.js flies through them (encode.py makes the WebP).
blender -b --factory-startup --python cloud.py -- [samples size]   ->  blender/frames_clouds/cloud_#.png
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
samples, size = (int(a[0]), int(a[1])) if len(a) > 1 else (160, 1280)
ONLY = int(a[2]) if len(a) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
ob = J.box("cloud", -5, -5, -2.2, 5, 5, 2.2)
mat = bpy.data.materials.new("cloud"); mat.use_nodes = True
ob.data.materials.append(mat)
nt = mat.node_tree; N, L = nt.nodes, nt.links
N.remove(N["Principled BSDF"])


def math_node(op, x, y=None, clamp=False):
    n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((x, y)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]


tc = N.new("ShaderNodeTexCoord")
def noise(scale, detail, rough=0.55):
    n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
    L.new(tc.outputs["Object"], n.inputs["Vector"])
    return n


big, small = noise(0.42, 3), noise(1.5, 9, 0.62)
sq = N.new("ShaderNodeMapping"); sq.inputs["Scale"].default_value = (0.215, 0.215, 0.5)
ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
L.new(tc.outputs["Object"], sq.inputs[0]); L.new(sq.outputs[0], ln.inputs[0])
shape = math_node("SUBTRACT", math_node("MULTIPLY", big.outputs["Fac"], 2.0), math_node("MULTIPLY", ln.outputs["Value"], 1.0))
shape = math_node("ADD", shape, math_node("MULTIPLY", math_node("SUBTRACT", small.outputs["Fac"], 0.5), 1.5))
dens = math_node("MULTIPLY", math_node("MULTIPLY", math_node("SUBTRACT", shape, 0.42), 5.0, clamp=True), 7.0)
vol = N.new("ShaderNodeVolumePrincipled")
vol.inputs["Color"].default_value = (0.98, 0.98, 0.98, 1)
vol.inputs["Anisotropy"].default_value = 0.35
L.new(dens, vol.inputs["Density"]); L.new(vol.outputs[0], N["Material Output"].inputs["Volume"])

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.56, 0.78, 1)   # lilac evening sky
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 14.0, math.radians(2), (1.0, 0.68, 0.5)
sun.rotation_euler = J.look_rot((-0.8, 0.45, 0.42), (0, 0, 0))
J.link(sun, sc.collection)
sc.camera = J.camera("cam", (0, 0, 16), (0, 0, 0), lens=50, col=sc.collection)
J.cycles(sc, samples=samples, res=(size, size), adaptive=0.02, bounces=12)
sc.cycles.volume_bounces = 10
sc.cycles.volume_step_rate = 0.4
sc.render.film_transparent = True
sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
for k in range(6) if ONLY is None else [ONLY]:
    big.inputs["W"].default_value = small.inputs["W"].default_value = 3.7 * k
    sc.render.filepath = os.path.join(J.ROOT, "frames_clouds", f"cloud_{k}.png")
    bpy.ops.render.render(write_still=True)
