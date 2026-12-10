"""Ingest one rotated slow-motion take for EP01 v3.

usage: python3 ingest3.py <shot_no> <staged_dir> <slow>
The camera was rolled -90 deg in Studio, so each frame is rotated back (transpose=1),
centre-cropped to 9:16 and scaled to 1080x1920. Frame times come from pts.json;
the clip starts right after the white sync flash and is sped up by SLOW.
"""
import json, sys, os, subprocess, glob
import numpy as np
from PIL import Image

shot = int(sys.argv[1]); src = sys.argv[2]; slow = float(sys.argv[3])
base = "/home/claude/ep01v3"
for d in ("raw", "clips", "review"): os.makedirs(f"{base}/{d}", exist_ok=True)
mp4 = glob.glob(f"{src}/*.mp4")[0]
pts = json.load(open(f"{src}/pts.json"))
tag = f"shot{shot:02d}"
raw = f"{base}/raw/{tag}.mp4"
subprocess.run(["cp", mp4, raw], check=True)

p = subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-vsync", "0", "-vf", "scale=64:36", "-f", "rawvideo",
                    "-pix_fmt", "gray", "-"], capture_output=True)
frames = np.frombuffer(p.stdout, dtype=np.uint8).reshape(-1, 36, 64)
bright = frames.mean(axis=(1, 2))
flat = frames.reshape(len(frames), -1).std(axis=1)
n = min(len(frames), len(pts))
times = np.array([pts[i]["pts"] / 90000.0 for i in range(n)])
white = np.where(bright[:n] > 235)[0]
if len(white) == 0:
    sys.exit("ERROR: no sync flash found")
start_idx = int(white[-1]) + 1
t0 = times[start_idx]
D = [float(x) for x in open(f"{base}/durations_rec.txt").read().split(",")]
limit = t0 + D[shot - 1] * slow + 0.1 * slow
end_idx = n
for i in range(start_idx, n):
    if times[i] > limit: end_idx = i; break
# the director shows a black cover when the take ends
blk = np.where((bright[start_idx:end_idx] < 14) & (flat[start_idx:end_idx] < 1.0))[0]
blk = blk[blk > 3]
if len(blk): end_idx = start_idx + int(blk[0])
real = times[end_idx - 1] - t0
print(f"{tag}: frames={n} start={start_idx} end={end_idx} fps~{(end_idx-start_idx)/max(real,0.01):.1f} -> {real/slow:.2f}s story")

tmp = f"/tmp/v3_{tag}"; os.makedirs(tmp, exist_ok=True)
for f in glob.glob(f"{tmp}/*.png"): os.remove(f)
subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-vsync", "0", "-start_number", "0", f"{tmp}/f%05d.png"], check=True)
lst = []
for i in range(start_idx, end_idx):
    dur = ((times[i + 1] if i + 1 < n else times[i] + 0.1) - times[i]) / slow
    lst.append(f"file '{tmp}/f{i:05d}.png'\nduration {dur:.5f}")
lst.append(f"file '{tmp}/f{end_idx-1:05d}.png'")
open(f"{tmp}/list.txt", "w").write("\n".join(lst) + "\n")
out = f"{base}/clips/{tag}.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt",
                "-vf", "transpose=1,crop=min(iw\,trunc(ih*9/16/2)*2):ih,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p",
                "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", out], check=True)
# contact sheet of 6 frames from the finished clip
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                           capture_output=True, text=True).stdout.strip())
thumbs = []
for k, t in enumerate(np.linspace(0.05, max(0.06, dur - 0.08), 6)):
    fn = f"{tmp}/s{k}.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", out, "-frames:v", "1", "-vf", "scale=270:480", fn], check=True)
    thumbs.append(Image.open(fn))
sheet = Image.new("RGB", (270 * 6, 480))
for k, im in enumerate(thumbs): sheet.paste(im, (k * 270, 0))
sheet.save(f"{base}/review/{tag}.jpg", quality=85)
print("clip", out, f"{dur:.2f}s")
