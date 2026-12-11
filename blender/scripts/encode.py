"""Encode rendered frame folders (blender/frames/<clip>/f_####.jpg) to web MP4s.
python encode.py [clip ...]   (default: every folder in blender/frames)
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "..", "frames")
MEDIA = os.path.join(HERE, "..", "..", "public", "media")
NAMES = {"descend": "site_descend", "map": "map_zoom"}  # folder -> media name

clips = sys.argv[1:] or sorted(os.listdir(FRAMES))
for clip in clips:
    src = os.path.join(FRAMES, clip, "f_%04d.jpg")
    dst = os.path.join(MEDIA, NAMES.get(clip, clip) + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", src,
                    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", dst], check=True)
    print("encoded", dst, f"{os.path.getsize(dst) / 1e6:.1f} MB")
