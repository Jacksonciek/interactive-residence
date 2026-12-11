"""Render a scene's animation to a JPG sequence (resumable: existing frames are skipped).
blender -b scene.blend --python anim.py -- outdir start end w h samples [step]
"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J

a = sys.argv[sys.argv.index("--") + 1:]
out = os.path.abspath(a[0])  # Blender resolves a relative render path against the drive root, not the cwd
_, f0, f1, w, h, s = a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), int(a[5])
sc = bpy.context.scene
J.cycles(sc, samples=s, res=(w, h), adaptive=0.04)
sc.frame_start, sc.frame_end = f0, f1
sc.frame_step = int(a[6]) if len(a) > 6 else 1
sc.render.filepath = os.path.join(out, "f_")
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 92
sc.render.use_overwrite = False
sc.render.use_placeholder = True
os.makedirs(out, exist_ok=True)
bpy.ops.render.render(animation=True)
