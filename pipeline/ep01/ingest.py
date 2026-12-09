"""Ingest one slow-motion shot recording.

usage: python3 ingest.py <shot_no> <staged_dir> [slow=6] [part=a]
- copies the raw capture to raw/
- finds the end of the white sync flash (frame brightness)
- rebuilds a constant-fps clip from the real frame timestamps (pts.json),
  speeds it up by SLOW and writes clips/shotNN[part].mp4 at 30 fps
- writes a contact sheet review/shotNN[part].jpg
"""
import json, sys, os, subprocess, glob
import numpy as np
from PIL import Image

shot = int(sys.argv[1]); src = sys.argv[2]
slow = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
part = sys.argv[4] if len(sys.argv) > 4 else ""
base = "/home/claude/ep01"
os.makedirs(f"{base}/raw", exist_ok=True); os.makedirs(f"{base}/clips", exist_ok=True); os.makedirs(f"{base}/review", exist_ok=True)
mp4 = glob.glob(f"{src}/*.mp4")[0]
pts = json.load(open(f"{src}/pts.json"))
tag = f"shot{shot:02d}{part}"
raw = f"{base}/raw/{tag}.mp4"
subprocess.run(["cp", mp4, raw], check=True)

# decode all frames small to measure brightness
W, H = 2256, 1280
probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", raw], capture_output=True, text=True).stdout.strip().split(",")
W, H = int(probe[0]), int(probe[1])
sw, sh = 64, 36
p = subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-vsync", "0", "-vf", f"scale={sw}:{sh}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                   capture_output=True)
frames = np.frombuffer(p.stdout, dtype=np.uint8).reshape(-1, sh, sw)
bright = frames.mean(axis=(1, 2))
n = min(len(frames), len(pts))
times = np.array([pts[i]["pts"] / 90000.0 for i in range(n)])
white = np.where(bright[:n] > 235)[0]
if len(white) == 0:
    print("WARNING: no flash found; starting at first non-black frame")
    start_idx = int(np.argmax(bright[:n] > 8))
else:
    start_idx = int(white[-1]) + 1
t0 = times[start_idx]
# end: first fully black frame after start (cover shown when Done), else last frame
D=[float(x) for x in open(f"{base}/durations.txt").read().split(",")]
limit = t0 + D[shot-1]*slow + 0.6*slow
end_idx = n
for i in range(start_idx, n):
    if times[i] > limit: end_idx = i; break
black_after = np.where(bright[start_idx:end_idx] < 1.0)[0]
if len(black_after) and black_after[0] > 5: end_idx = start_idx + int(black_after[0])
print(f"{tag}: frames={n} flash_end_idx={start_idx} t0={t0:.2f}s end_idx={end_idx} real_len={times[end_idx-1]-t0:.2f}s -> {(times[end_idx-1]-t0)/slow:.2f}s")

# build a concat list using real timestamps, each frame shown until the next one (sped up by slow)
os.makedirs(f"/tmp/{tag}", exist_ok=True)
for f in glob.glob(f"/tmp/{tag}/*.png"): os.remove(f)
subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-vsync", "0", "-start_number", "0", f"/tmp/{tag}/f%05d.png"], check=True)
lst = []
for i in range(start_idx, end_idx):
    dur = ((times[i + 1] if i + 1 < n else times[i] + 0.2) - times[i]) / slow
    lst.append(f"file '/tmp/{tag}/f{i:05d}.png'\nduration {dur:.5f}")
lst.append(f"file '/tmp/{tag}/f{end_idx-1:05d}.png'")
open(f"/tmp/{tag}/list.txt", "w").write("\n".join(lst) + "\n")
out = f"{base}/clips/{tag}.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"/tmp/{tag}/list.txt",
                "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", out], check=True)
# contact sheet: 8 frames across the shot, with the 9:16 centre crop marked
idxs = np.linspace(start_idx, end_idx - 1, 8).astype(int)
thumbs = []
for i in idxs:
    im = Image.open(f"/tmp/{tag}/f{i:05d}.png").convert("RGB")
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    cw = int(H * 9 / 16); x0 = (W - cw) // 2
    d.rectangle([x0, 0, x0 + cw, H - 1], outline=(255, 255, 0), width=6)
    thumbs.append(im.resize((480, int(480 * H / W))))
tw, th = thumbs[0].size
sheet = Image.new("RGB", (tw * 4, th * 2))
for k, t in enumerate(thumbs):
    sheet.paste(t, ((k % 4) * tw, (k // 4) * th))
sheet.save(f"{base}/review/{tag}.jpg", quality=85)
dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
print("clip", out, dur)
