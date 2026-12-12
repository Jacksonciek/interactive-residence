"""Convert rendered frame folders (blender/frames/<clip>/f_####.jpg) to web frames: public/media/<clip>/####.webp,
and list every clip's frame count in public/media/clips.json. The site plays them on a canvas, frame by frame,
at the same resolution as the stills (the user did not want anything that looks like a compressed video).
python encode.py [clip ...]   (default: all three; "clouds" makes the cloud pictures of the opening, see src/clouds.js)
"""
import glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "..", "frames")
MEDIA = os.path.join(HERE, "..", "..", "public", "media")
INDEX = os.path.join(MEDIA, "clips.json")



def clouds():
    """frames_clouds/*.png -> media/clouds/*.webp, sunset graded: lilac shadows, peach highlights."""
    import numpy as np
    from PIL import Image
    os.makedirs(os.path.join(MEDIA, "clouds"), exist_ok=True)
    for k, p in enumerate(sorted(glob.glob(os.path.join(HERE, "..", "frames_clouds", "cloud_*.png")))):
        a = np.asarray(Image.open(p)).astype(np.float32)
        t = np.clip((a[..., :3].mean(-1, keepdims=True) - 120) / 105, 0, 1)
        a[..., :3] = (1 - t) * np.array([146, 120, 160]) + t * np.array([255, 240, 228])
        Image.fromarray(a.astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(os.path.join(MEDIA, "clouds", f"{k}.webp"), quality=88)


if sys.argv[1:] == ["clouds"]:
    clouds()
    sys.exit()
clips = sys.argv[1:] or ["intro", "enter_f1", "enter_f2"]
index = json.load(open(INDEX)) if os.path.exists(INDEX) else {}
for clip in clips:
    dst = os.path.join(MEDIA, clip)
    os.makedirs(dst, exist_ok=True)
    for old in glob.glob(os.path.join(dst, "*.webp")):
        os.remove(old)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(FRAMES, clip, "f_%04d.jpg"),
                    "-c:v", "libwebp", "-quality", "85", "-start_number", "1", os.path.join(dst, "%04d.webp")], check=True)
    files = glob.glob(os.path.join(dst, "*.webp"))
    index[clip] = len(files)
    print(clip, len(files), "frames,", f"{sum(map(os.path.getsize, files)) / 1e6:.1f} MB")
json.dump(index, open(INDEX, "w"), indent=1)
