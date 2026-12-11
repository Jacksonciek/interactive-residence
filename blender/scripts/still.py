"""Render one still from an existing .blend.
blender -b scene.blend --python still.py -- out.jpg "x,y,z" "tx,ty,tz" lens [w h samples]
"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J

a = sys.argv[sys.argv.index("--") + 1:]
out, loc, tgt, lens = a[0], eval(a[1]), eval(a[2]), float(a[3])
sc = bpy.context.scene
w, h, s = (int(a[4]), int(a[5]), int(a[6])) if len(a) > 6 else (1280, 720, 32)
J.cycles(sc, samples=s, res=(w, h), adaptive=0.05)
sc.camera = J.camera("still_cam", loc, tgt, lens=lens, col=sc.collection)
sc.render.filepath = out
sc.render.image_settings.file_format = "JPEG"
bpy.ops.render.render(write_still=True)
