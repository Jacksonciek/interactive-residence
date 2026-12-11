"""Time two consecutive frames in one session (persistent data on), so frame 2 = per-frame video cost.
blender -b scene.blend --python bench.py -- "x,y,z" "tx,ty,tz" lens w h samples
"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J

a = sys.argv[sys.argv.index("--") + 1:]
loc, tgt, lens, w, h, s = eval(a[0]), eval(a[1]), float(a[2]), int(a[3]), int(a[4]), int(a[5])
sc = bpy.context.scene
J.cycles(sc, samples=s, res=(w, h), adaptive=0.05)
cam = J.camera("bench_cam", loc, tgt, lens=lens, col=sc.collection)
sc.camera = cam
for i in range(2):
    cam.location.x += 0.3 * i  # move slightly, like an animated camera
    t = time.time()
    bpy.ops.render.render()
    print(f"BENCH frame {i + 1}: {time.time() - t:.1f}s", flush=True)
if len(a) > 6:
    sc.render.filepath = a[6]
    bpy.data.images["Render Result"].save_render(a[6])
