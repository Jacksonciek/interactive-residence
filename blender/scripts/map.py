"""Penang island 3D map with a 6 s camera zoom from orbit to the Jesselton site.
Saves blender/scenes/map.blend (site at world origin, +X east, +Y north).
The final framing approximates assets/surrounding-view-2.png (from the hills SW of the
site, looking ENE over the racecourse to George Town and the strait), so the web page can
cross-fade into that photo.
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J
import terrain as T

FPS, FRAMES = 24, 144

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
T.build("penang", step=2, site_xy=(0, 0), site_z=0.0, vscale=1.6, sea_drop=2.0, col=sc.collection)
sc.world = J.sky_world(elevation=14, rotation=340, strength=0.8, sun_strength=0.6, dust=2.5)
J.cycles(sc, samples=32, res=(1920, 1080), adaptive=0.04)
sc.view_settings.exposure = -0.2
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, FRAMES

# camera + moving look-at target
cam = J.camera("map_cam", (0, 0, 0), lens=35, col=sc.collection)
tgt = bpy.data.objects.new("map_target", None)
sc.collection.objects.link(tgt)
tc = cam.constraints.new("TRACK_TO")
tc.target = tgt
tc.track_axis = "TRACK_NEGATIVE_Z"
tc.up_axis = "UP_Y"
sc.camera = cam

ISLAND = (-4100.0, -4300.0, 0.0)   # rough centre of Penang island relative to the site
keys = [  # frame, camera location, target location
    (1, (-4100, -14000, 40000), ISLAND),
    (70, (-3000, -7000, 9000), (-600, -800, 0)),
    (FRAMES, (-1500, -900, 650), (350, 250, 0)),
]
for f, cl, tl in keys:
    cam.location = cl
    tgt.location = tl
    cam.keyframe_insert("location", frame=f)
    tgt.keyframe_insert("location", frame=f)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(J.ROOT, "scenes", "map.blend"))
