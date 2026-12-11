"""Build a single unit and render quick preview stills.
blender -b --factory-startup --python test_unit.py -- <outdir> [shots]
"""
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J
import unit as U

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[0] if argv else os.path.join(J.ROOT, "previews")
shots = argv[1].split(",") if len(argv) > 1 else None
os.makedirs(out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
core, LF1, LF2, LEXT = U.build()
J.hide_library()
# neighbours for context
for i in (-1, 1):
    for c in (core, LF1, LF2):
        e = bpy.data.objects.new(f"nb_{i}_{c.name}", None)
        e.instance_type = "COLLECTION"; e.instance_collection = c
        e.location = (i * U.W, 0, 0)
        sc.collection.objects.link(e)
# ground
gm = J.principled("ground", (0.2, 0.25, 0.15), 0.9)
J.plane("ground", -40, -30, 50, 60, U.GND - 0.06, gm, sc.collection)
sc.world = J.sky_world(elevation=9, rotation=215, strength=0.6, sun_strength=0.5)
J.cycles(sc, samples=48, res=(1280, 720), adaptive=0.05)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(J.ROOT, "scenes", "unit_test.blend"))

CAMS = {
    "rear": ((4.2 - 2, 21.6 + 22, 4.0), (4.2, 21.6, 3.8), 26),
    "front": ((4.2 + 6, -18, 3.2), (4.2, 0, 3.4), 26),
    "living": ((3.8, 12.6, 1.45), (1.5, 18.5, 1.1), 16),
    "dining": ((1.2, 19.4, 1.55), (3.2, 12.4, 1.0), 16),
    "mbr": ((3.9, 21.0, 5.15), (1.5, 17.6, 4.4), 16),
    "hall": ((3.4, 6.0, 5.2), (5.6, 12.4, 4.4), 16),
    "court": ((7.6, 13.4, 1.6), (7.4, 4.0, 1.8), 16),
    "bath": ((2.7, 14.6, 5.2), (0.8, 11.6, 4.0), 16),
}
for name, (loc, tgt, lens) in CAMS.items():
    if shots and name not in shots:
        continue
    cam = J.camera("cam_" + name, loc, tgt, lens=lens, col=sc.collection)
    sc.camera = cam
    sc.render.filepath = os.path.join(out, f"{name}.jpg")
    sc.render.image_settings.file_format = "JPEG"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {name} {time.time()-t:.1f}s", flush=True)
