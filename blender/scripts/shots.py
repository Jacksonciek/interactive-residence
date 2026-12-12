"""All cameras/renders for the website, run against scenes/site.blend.

blender -b ../scenes/site.blend --python shots.py -- <job> [samples] [resolution %] [frame step]
jobs: hero | interior | plan | pano:<id> | panos | anim:<intro|enter_f1|enter_f2> | data
Outputs go to web/public/media (stills) and blender/frames/<clip> (animation frames).
"""
import bpy, json, math, os, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J

HX = bpy.context.scene.get("hero_x", 4 * 8.4)  # hero unit origin x, stored by site.py
D, C1, F2, C2 = 21.6, 3.2, 3.6, 6.6
HERO_CAM = (HX + 4.2, 51.275 - 1.1, 4.6)
HERO_TGT = (HX + 4.2, 21.6, 4.2)
SITE_C = (bpy.context.scene.get("site_cx", 89.8), 38.3)  # middle of the pool spine, stored by site.py
MEDIA = os.path.normpath(os.path.join(J.ROOT, "..", "public", "media"))
FRAMES = os.path.join(J.ROOT, "frames")
W, H = 1920, 1080
VW, VH = W, H  # camera moves are shown frame by frame next to the stills: same resolution, or the cut shows
PCT, STEP = 100, 1  # test overrides from the command line


def L(x, y, z):
    """Hero-unit local -> world."""
    return (HX + x, y, z)


# 360° rooms: id -> local position (eye height 1.5 m above that floor)
ROOMS = {
    "living": (2.2, 17.2, 1.5), "dining": (3.9, 14.3, 1.5), "bedroom_g": (6.0, 16.9, 1.5),  # clear of the wardrobe
    "courtyard": (7.4, 12.0, 1.5), "patio": (2.4, 21.9, 1.35),
    "hall": (3.6, 11.9, 5.1), "master": (3.0, 20.6, 5.1), "master_bath": (2.0, 13.9, 5.1),
    "bedroom_2": (5.6, 18.8, 5.1), "bedroom_4": (4.4, 2.8, 5.1),
}
FLOOR_OF = {k: (1 if v[2] < 3 else 2) for k, v in ROOMS.items()}

FPS = 30
# intro: clouds part over Penang -> drop towards the complex -> once around it -> over row B down to the hero still.
# (frame, bearing of the camera seen from the target, distance on plan, height above the target, target)
_C = (*SITE_C, 0)
INTRO = [(1, -170, 60, 3300, _C), (55, -165, 330, 1500, _C), (100, -150, 330, 330, _C), (135, -125, 230, 120, _C),
         (190, -60, 190, 80, _C), (245, 5, 165, 62, _C), (290, 55, 110, 44, (SITE_C[0], 34, 2)),
         (325, 84, 58, 17, (HERO_TGT[0], 24, 4)), (345, 90, 38, 10.5, HERO_TGT), (360, 90, HERO_CAM[1] - HERO_TGT[1], HERO_CAM[2] - HERO_TGT[2], HERO_TGT)]


def smooth_path(keys):
    """Monotone cubic (PCHIP) through every column: eased, never overshoots. Distance and height run on a log scale."""
    import numpy as np
    k = np.array([[f, b, math.log(d), math.log(h + 5), *t] for f, b, d, h, t in keys], float)
    x, y = k[:, 0], k[:, 1:]
    h, s = np.diff(x)[:, None], np.diff(y, axis=0) / np.diff(x)[:, None]
    m = np.zeros_like(y)                                        # zero speed at both ends: starts and stops on stills
    with np.errstate(divide="ignore", invalid="ignore"):
        w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        m[1:-1] = np.where(s[1:] * s[:-1] > 0, (w1 + w2) / (w1 / s[:-1] + w2 / s[1:]), 0)
    out = []
    for f in range(int(x[0]), int(x[-1]) + 1):
        i = min(np.searchsorted(x, f, "right") - 1, len(x) - 2)
        t, hh = (f - x[i]) / h[i, 0], h[i, 0]
        v = (y[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * hh * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * hh * t * t * (t - 1))
        a, d, z = math.radians(v[0]), math.exp(v[1]), math.exp(v[2]) - 5
        out.append((f, (v[3] + d * math.cos(a), v[4] + d * math.sin(a), v[5] + z), tuple(v[3:6])))
    return out


# animation keys: (frame, camera, look-at)
ANIMS = {
    "intro": smooth_path(INTRO),   # 12 s
    "enter_f1": [(1, HERO_CAM, HERO_TGT), (55, L(2.65, 27.0, 1.8), L(2.65, 18.0, 1.4)),   # 3.5 s
                 (105, L(2.4, 19.3, 1.5), L(2.8, 12.0, 1.1))],
    "enter_f2": [(1, HERO_CAM, HERO_TGT), (55, L(2.55, 24.5, 5.0), L(2.55, 18.0, 4.8)),
                 (105, L(3.8, 20.7, 5.15), L(1.5, 17.6, 4.4))],
}

# where each 360 opens: horizontal position (0..1) of the view centre in the equirect image, picked by eye
PANO_VIEW = {"living": 0.0, "dining": 0.15, "bedroom_g": 0.58, "courtyard": 0.32, "patio": 0.5,
             "hall": 0.6, "master": 0.42, "master_bath": 0.75, "bedroom_2": 0.82, "bedroom_4": 0.8}
PANO_EXPOSURE = {"master_bath": 0.6, "bedroom_g": 0.2}  # rooms lit only by downlights


# ---------------------------------------------------------------- scene state
def hero_lights(f1, f2):
    bpy.data.objects["HERO_L1"].hide_render = not f1
    bpy.data.objects["HERO_L2"].hide_render = not f2


def cam_obj(name="shot_cam"):
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = J.camera(name, (0, 0, 0), lens=24, col=bpy.context.scene.collection)
    bpy.context.scene.camera = ob
    return ob


def aim(cam, loc, tgt, lens):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = J.look_rot(loc, tgt)


def render_to(path, samples, w=W, h=H, exposure=-0.4):
    sc = bpy.context.scene
    J.cycles(sc, samples=samples, res=(w, h), adaptive=0.02, pct=PCT)
    sc.view_settings.exposure = exposure
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.filepath = path
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    bpy.ops.render.render(write_still=True)
    print("WROTE", path, flush=True)


def project(cam, p):
    co = world_to_camera_view(bpy.context.scene, cam, Vector(p))
    return co  # x,y in 0..1 from bottom-left, z = depth


# ---------------------------------------------------------------- jobs
def job_hero(q):
    cam = cam_obj()
    aim(cam, HERO_CAM, HERO_TGT, 26)
    for name, f1, f2 in (("hero", False, False), ("hero_f1", True, False), ("hero_f2", False, True)):
        hero_lights(f1, f2)
        render_to(os.path.join(MEDIA, f"{name}.jpg"), q)


def job_interior(q):
    cam = cam_obj()
    for clip in ("enter_f1", "enter_f2"):
        hero_lights(clip == "enter_f1", clip == "enter_f2")  # same lights as the end of the enter clip
        _, loc, tgt = ANIMS[clip][-1]
        aim(cam, loc, tgt, 22)  # same lens as the enter clip, so the cut from video to still is seamless
        render_to(os.path.join(MEDIA, f"interior_{clip[-2:]}.jpg"), q)


def plan_setup(n):
    """Top-down cut-away of the hero unit: ortho camera, everything above the cut hidden."""
    cut = C1 - 0.05 if n == 1 else C2 - 0.05
    core = bpy.data.collections["UNIT_CORE"]
    for ob in core.all_objects:
        if ob is None:  # seen in 5.3 for collections excluded from the view layer, after view_layer.update()
            continue
        zmin = min((ob.matrix_world @ Vector(c)).z for c in ob.bound_box) if ob.type == "MESH" else ob.location.z
        ob.hide_render = zmin >= cut
    cam = cam_obj()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 33.0
    cam.location = (HX + 4.2, 10.1, 60)
    cam.rotation_euler = (0, 0, math.radians(-90))  # front (car porch) on the left, garden on the right
    cam.data.clip_start = 60 - (F2 - 0.6 if n == 1 else C2 - 0.6)
    cam.data.clip_end = 200
    return cam


def job_plan(q):
    for n in (1, 2):
        hero_lights(True, n == 2)  # with the slab hidden, upper lights would spill onto level 1
        plan_setup(n)
        render_to(os.path.join(MEDIA, f"plan_f{n}.jpg"), q)


def pano_setup(rid):
    cam = cam_obj("pano_cam")
    cam.data.type = "PANO"
    cam.data.panorama_type = "EQUIRECTANGULAR"
    cam.data.clip_start = 0.05
    cam.location = L(*ROOMS[rid])
    cam.rotation_euler = (math.radians(90), 0, 0)  # horizon level, image centre looks +Y (towards the garden)
    return cam


def job_pano(rid, q):
    hero_lights(True, True)
    pano_setup(rid)
    render_to(os.path.join(MEDIA, "pano", f"{rid}.jpg"), q, 4096, 2048, PANO_EXPOSURE.get(rid, -0.4))


def job_anim(clip, q):
    sc = bpy.context.scene
    # lights match the stills the clip starts/ends on: intro -> hero.jpg, enter_fN -> hero_fN.jpg / interior_fN.jpg
    hero_lights(clip == "enter_f1", clip == "enter_f2")
    cam = cam_obj("anim_cam_" + clip)
    cam.data.lens = 26
    cam.data.keyframe_insert("lens", frame=1)
    if clip != "intro":  # hero still is 26 mm, the interior still 22 mm: zoom between them during the move
        cam.data.lens = 22
        cam.data.keyframe_insert("lens", frame=ANIMS[clip][-1][0])
    tgt = bpy.data.objects.new("anim_tgt_" + clip, None)
    sc.collection.objects.link(tgt)
    cam.constraints.clear()
    tc = cam.constraints.new("TRACK_TO")
    tc.target, tc.track_axis, tc.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    keys = ANIMS[clip]
    for f, cl, tl in keys:
        cam.location, tgt.location = cl, tl
        cam.keyframe_insert("location", frame=f)
        tgt.keyframe_insert("location", frame=f)
    sc.frame_start, sc.frame_end = 1, keys[-1][0]
    sc.render.fps = FPS
    J.cycles(sc, samples=q, res=(VW, VH), adaptive=0.04, pct=PCT)
    sc.frame_step = STEP
    sc.render.use_motion_blur = True          # what makes movement read as smooth; none at the ends, where the camera rests
    sc.render.motion_blur_shutter = 0.4
    sc.view_settings.exposure = -0.4
    out = os.path.join(FRAMES, clip)
    os.makedirs(out, exist_ok=True)
    sc.render.filepath = os.path.join(out, "f_")
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    bpy.ops.render.render(animation=True)


def job_data():
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = W, H
    cam = cam_obj()
    out = {"floors": {},
           "panoYaw": {k: round(u * 360, 1) for k, u in PANO_VIEW.items()}}  # pano.js: lon 0 = left edge
    aim(cam, HERO_CAM, HERO_TGT, 26)
    bpy.context.view_layer.update()

    def uv(p):
        c = project(cam, p)
        return [round(c.x, 4), round(1 - c.y, 4)]

    for n, (z0, z1, y) in {1: (-0.15, C1 + 0.3, D), 2: (C1 + 0.3, 7.9, D + 0.7)}.items():
        out["floors"][n] = {
            "poly": [uv(L(0, y, z0)), uv(L(8.4, y, z0)), uv(L(8.4, y, z1)), uv(L(0, y, z1))],
            "tag": uv(L(-0.3, y, (z0 + z1) / 2)),  # camera looks -Y: local -x is screen-right
        }
    # interior + plan hotspots: project each room point, keep those in view
    for n, clip in ((1, "enter_f1"), (2, "enter_f2")):
        _, loc, tgt = ANIMS[clip][-1]
        aim(cam, loc, tgt, 22)  # same lens as the enter clip, so the cut from video to still is seamless
        bpy.context.view_layer.update()
        spots = []
        for rid, p in ROOMS.items():
            if FLOOR_OF[rid] != n:
                continue
            c = project(cam, L(p[0], p[1], p[2] - 0.3))
            if c.z > 3.0 and 0.06 < c.x < 0.94 and 0.08 < c.y < 0.92:  # z > 3: skip the room the camera stands in
                spots.append({"id": rid, "u": round(c.x, 4), "v": round(1 - c.y, 4)})
        out["floors"][n]["interior"] = spots
    for n in (1, 2):
        cam = plan_setup(n)
        bpy.context.view_layer.update()
        out["floors"][n]["plan"] = [
            {"id": rid, "u": round(project(cam, L(*p)).x, 4), "v": round(1 - project(cam, L(*p)).y, 4)}
            for rid, p in ROOMS.items() if FLOOR_OF[rid] == n]
    os.makedirs(MEDIA, exist_ok=True)
    json.dump(out, open(os.path.join(MEDIA, "data.json"), "w"), indent=1)
    print("WROTE data.json", json.dumps(out)[:400])


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    job, q = a[0], int(a[1]) if len(a) > 1 else 128
    PCT = int(a[2]) if len(a) > 2 else 100
    STEP = int(a[3]) if len(a) > 3 else 1
    if job == "hero":
        job_hero(q)
    elif job == "interior":
        job_interior(q)
    elif job == "plan":
        job_plan(q)
    elif job == "panos":
        for rid in ROOMS:
            job_pano(rid, q)
    elif job.startswith("pano:"):
        job_pano(job[5:], q)
    elif job.startswith("anim:"):
        job_anim(job[5:], q)
    elif job == "data":
        job_data()
