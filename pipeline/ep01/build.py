"""Assemble EP01: vertical 1080x1920 @30fps, English narration + subtitles + SFX/music bed."""
import json, math, subprocess, os
import numpy as np
import soundfile as sf

B = "/home/claude/ep01"
os.chdir(B)
D = [float(x) for x in open("durations.txt").read().split(",")]
VO = [float(x) for x in open("vo/durs.txt").read().split(",")]
LINES = [l.strip() for l in open("script.txt") if l.strip()]
LUM = json.load(open("lum.json"))
N = len(D)
T = [0.0]
for d in D: T.append(T[-1] + d)
TOTAL = T[-1]
VO_OFF = 0.08
print("total", round(TOTAL, 2))

# ---------------- per-shot video ----------------
TARGET = {1: 55, 2: 45, 3: 62, 4: 60, 5: 60, 6: 62, 7: 58, 8: 52, 9: 45, 10: 52, 11: 70, 12: 58, 13: 45, 14: 48,
          15: 50, 16: 48, 17: 58, 18: 72, 19: 72, 20: 80, 21: 62, 22: 72}
SAT = {19: 0.82, 20: 0.85, 21: 0.62, 22: 0.85, 18: 0.9}
XOFF = {15: 170, 14: 40}          # crop centre shift (source px)
START = {12: 0.85}                 # skip the first part of a take
os.makedirs("seg", exist_ok=True)
for s in range(1, N + 1):
    out = f"seg/s{s:02d}.mp4"
    d = D[s - 1]
    if s == N:   # end card
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", "overlays/endcard.png", "-t", f"{d}",
                        "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", out], check=True)
        continue
    L = LUM[str(s)]
    w, h = L["w"], L["h"]
    cw = int(h * 9 / 16)
    x0 = (w - cw) // 2 + XOFF.get(s, 0)
    m = max(L["mean"], 3)
    g = math.log(m / 255) / math.log(TARGET[s] / 255)
    g = min(max(g, 0.38), 2.3)
    st = START.get(s, 0.0)
    clipdur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"clips/shot{s:02d}.mp4"],
                                   capture_output=True, text=True).stdout)
    avail = clipdur - st
    speed = 1.0
    if avail < d - 0.05 and s == 12:
        speed = avail / d          # gentle slow-down for the static close-up
    vf = (f"trim=start={st},setpts=(PTS-STARTPTS)/{speed},crop={cw}:{h}:{x0}:0,"
          f"scale=1080:1920:flags=lanczos,eq=gamma={g:.3f}:saturation={SAT.get(s, 1.0)}:contrast={1.18 if s == 18 else 1.06}:brightness={-0.05 if s == 18 else 0},"
          f"unsharp=5:5:0.6,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=duration={d},setpts=PTS-STARTPTS,format=yuv420p")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"clips/shot{s:02d}.mp4", "-vf", vf, "-an",
                    "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", out], check=True)
    print(f"s{s:02d} gamma={g:.2f} dur={d}")

open("seg/list.txt", "w").write("".join(f"file 's{s:02d}.mp4'\n" for s in range(1, N + 1)))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt", "-c", "copy", "seg/cut.mp4"], check=True)

# ---------------- audio ----------------
SR = 48000
n = int((TOTAL + 0.5) * SR)
music = np.zeros(n); sfx = np.zeros(n); voice = np.zeros(n)
t_all = np.arange(n) / SR
rng = np.random.default_rng(7)

def at(t): return int(t * SR)
def add(buf, start, sig, gain=1.0):
    i = at(start); j = min(n, i + len(sig))
    if i < n: buf[i:j] += sig[: j - i] * gain
def env(L, a=0.01, r=0.2):
    e = np.ones(L); A = int(a * SR); R = int(r * SR)
    if A: e[:A] = np.linspace(0, 1, A)
    if R: e[-R:] *= np.linspace(1, 0, R)
    return e
def lowpass(x, fc):
    # one-pole lowpass (cheap)
    a = math.exp(-2 * math.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    for k in range(len(x)):
        acc = (1 - a) * x[k] + a * acc; y[k] = acc
    return y
def lp_fast(x, fc):
    # FFT brickwall-ish lowpass for long signals
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))

# voice
for i in range(N):
    v, sr = sf.read(f"vo/{i+1:02d}.wav")
    if sr != SR:
        idx = np.arange(0, len(v), sr / SR); v = np.interp(idx, np.arange(len(v)), v)
    add(voice, T[i] + VO_OFF, v, 1.0)
voice *= 0.92 / max(1e-6, np.abs(voice).max())

# music bed: detuned low drone + wind, intensity rises over the story
tt = t_all
drone = (np.sin(2 * np.pi * 55 * tt) + 0.7 * np.sin(2 * np.pi * 55.6 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt)
         + 0.25 * np.sin(2 * np.pi * 110.3 * tt))
drone = lp_fast(drone, 300)
wind = lp_fast(rng.standard_normal(n), 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * tt))
inten = np.interp(tt, [0, T[2], T[8], T[9], T[13], T[17], T[18], T[19], T[22], TOTAL + 0.5],
                  [0.7, 0.5, 0.55, 0.9, 0.8, 0.85, 0.5, 1.0, 1.0, 0.6])
music += (drone / np.abs(drone).max() * 0.5 + wind / np.abs(wind).max() * 0.35) * inten
# high eerie tone in the second half
eerie = np.sin(2 * np.pi * 880 * tt + 3 * np.sin(2 * np.pi * 0.4 * tt)) * 0.05
music += eerie * np.interp(tt, [0, T[9], T[10], TOTAL], [0, 0, 1, 1])

# heartbeat during the hiding scene and inside the bus
def heartbeat(start, end, bpm=92):
    k = start
    while k < end:
        for off, g in ((0, 1.0), (0.17, 0.7)):
            L = int(0.16 * SR); x = np.arange(L) / SR
            thump = np.sin(2 * np.pi * 48 * x) * np.exp(-x * 30)
            add(sfx, k + off, thump, 0.9 * g)
        k += 60 / bpm
heartbeat(T[13], T[16], 96)
heartbeat(T[17], T[18] + 0.5, 110)

# siren in the hook (two-tone wail)
L = int(D[0] * SR); x = np.arange(L) / SR
f = 760 + 220 * np.sign(np.sin(2 * np.pi * 1.1 * x))
ph = 2 * np.pi * np.cumsum(f) / SR
siren = np.sin(ph) * 0.5 + 0.3 * np.sin(2 * ph)
add(sfx, 0, lp_fast(siren, 2500) * env(L, 0.3, 0.6), 0.10)

# phone buzz (shot 5)
for k in range(3):
    L = int(0.32 * SR); x = np.arange(L) / SR
    bz = np.sign(np.sin(2 * np.pi * 150 * x)) * (0.6 + 0.4 * np.sin(2 * np.pi * 30 * x))
    add(sfx, T[4] + 0.15 + k * 0.45, lp_fast(bz, 900) * env(L, 0.01, 0.05), 0.16)
# alert tone (shot 6)
for k, fr in enumerate((1046, 880, 1046)):
    L = int(0.18 * SR); x = np.arange(L) / SR
    add(sfx, T[5] + 0.05 + k * 0.2, np.sin(2 * np.pi * fr * x) * env(L, 0.005, 0.06), 0.12)

# whooshes on drone shots
def whoosh(start, dur=1.0, g=0.35):
    L = int(dur * SR); x = np.linspace(0, 1, L)
    nz = rng.standard_normal(L)
    sweep = lp_fast(nz, 1800) * np.sin(np.pi * x) ** 2
    add(sfx, start, sweep / np.abs(sweep).max(), g)
whoosh(T[1] - 0.3, 1.1); whoosh(T[12] - 0.3, 1.1); whoosh(T[8] - 0.2, 0.8, 0.25)

# impacts on the twists
def boom(start, g=0.9):
    L = int(1.6 * SR); x = np.arange(L) / SR
    b = np.sin(2 * np.pi * (60 * np.exp(-x * 1.5) + 32) * x) * np.exp(-x * 2.6)
    nz = lp_fast(rng.standard_normal(L), 1200) * np.exp(-x * 9)
    add(sfx, start, (b + 0.5 * nz / np.abs(nz).max()), g)
for when in (T[7], T[9] + 0.2, T[14] + 0.3 * D[14], T[18] + 0.6, T[19] + 0.25 * D[19], T[20] + 0.15, T[22]):
    boom(when)
# riser before midnight
L = int(2.0 * SR); x = np.linspace(0, 1, L)
riser = np.sin(2 * np.pi * np.cumsum(300 + 900 * x ** 2) / SR) * x ** 2
add(sfx, T[18] + 0.6 - 2.0, riser, 0.12)
# clock ticks in the bus
k = T[17]
while k < T[18] + 0.55:
    L = int(0.03 * SR); x = np.arange(L) / SR
    add(sfx, k, np.sin(2 * np.pi * 2400 * x) * np.exp(-x * 200), 0.25); k += 0.5
# zombie growls
def growl(start, dur=1.2, g=0.35):
    L = int(dur * SR); x = np.arange(L) / SR
    nz = rng.standard_normal(L) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * x))
    gr = lp_fast(nz, 420) * env(L, 0.15, 0.4)
    add(sfx, start, gr / np.abs(gr).max(), g)
growl(1.0, 2.2, 0.3); growl(T[7] + 0.1, 1.6, 0.45); growl(T[8] + 0.2, 1.4, 0.3); growl(T[14] + 0.4, 1.4, 0.3)
growl(T[18] + 0.7, 2.0, 0.4)

# ducking: lower music + sfx under the voice
venv = np.abs(voice)
win = int(0.12 * SR)
venv = np.convolve(venv, np.ones(win) / win, mode="same")
duck = 1 - 0.55 * np.clip(venv / 0.05, 0, 1)
music_n = music / max(1e-6, np.abs(music).max())
mix = voice * 1.0 + music_n * 0.16 * duck + sfx * (0.7 + 0.3 * duck)
mix = np.tanh(mix * 1.1) / math.tanh(1.1)
mix *= 0.95 / np.abs(mix).max()
st = np.stack([mix, mix], axis=1)
sf.write("seg/mix.wav", st, SR)

# ---------------- subtitles (ASS) ----------------
HL = {"sirens", "glowing", "Mom", "bus", "Leo", "twelve", "choice", "everywhere", "neighbors", "orders", "still", "gone", "smiled", "midnight,", "too."}
def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"
ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 0", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Sub,Anton,104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,8,3,2,60,60,560,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for i, line in enumerate(LINES[:N - 1]):   # the end card carries the last line
    words = line.replace("...", "…").split()
    start = T[i] + VO_OFF; dur = VO[i]
    weights = [len(w.strip(".,:…")) + 2 for w in words]
    # pauses at punctuation
    for k, w in enumerate(words):
        if w.endswith(("…", ",", ".", ":")): weights[k] += 4
    tot = sum(weights); acc = 0; wt = []
    for wgt in weights:
        wt.append(start + dur * acc / tot); acc += wgt
    wt.append(start + dur)
    # chunks of up to 3 words, break after punctuation
    chunks = []; cur = []
    for k, w in enumerate(words):
        cur.append(k)
        if len(cur) == 3 or w.endswith(("…", ",", ".", ":")) and len(cur) >= 1:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    for c in chunks:
        c0 = wt[c[0]]; c1 = wt[c[-1] + 1] + 0.05
        if c is chunks[-1]: c1 = max(c1, min(T[i + 1] - 0.02, c1 + 0.25))
        txt = []
        for k in c:
            w = words[k].replace("…", "...").upper()
            if words[k] in HL or words[k].strip(".,") in HL:
                txt.append("{\\c&H2A2AFF&}" + w + "{\\c&HFFFFFF&}")
            else:
                txt.append(w)
        body = "{\\fscx85\\fscy85\\t(0,90,\\fscx100\\fscy100)}" + " ".join(txt)
        ass.append(f"Dialogue: 0,{ts(c0)},{ts(c1)},Sub,,0,0,0,,{body}")
open("seg/subs.ass", "w").write("\n".join(ass) + "\n")

# ---------------- final composite ----------------
a5 = T[4] + 0.3; a7 = T[6]
n11 = T[10] + 0.25; n12 = T[11]
fc = (
    f"[1:v]format=rgba[al];"
    f"[0:v][al]overlay=x=60:y='if(lt(t,{a5}+0.28),-360+(t-{a5})/0.28*520,160)':enable='between(t,{a5},{a7})'[v1];"
    f"[2:v]format=rgba,fade=in:st={n11}:d=0.25:alpha=1[nt];"
    f"[v1][nt]overlay=x=80:y=560:enable='between(t,{n11},{n12})'[v2];"
    f"[v2]vignette=angle=0.55,noise=alls=5:allf=t,subtitles=seg/subs.ass:fontsdir=/usr/share/fonts/truetype/google-fonts/ofl/anton[v]"
)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "seg/cut.mp4", "-loop", "1", "-i", "overlays/alert.png",
                "-loop", "1", "-i", "overlays/note.png", "-i", "seg/mix.wav",
                "-filter_complex", fc, "-map", "[v]", "-map", "3:a", "-t", f"{TOTAL:.3f}",
                "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "out/EP01.mp4"], check=True)
print("done")
