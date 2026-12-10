"""EP01 v3 'In this town' - viral edit.
1080x1920 @30fps, Adam voice, 1-2 word yellow karaoke subtitles, title from frame 1,
zoom punch + shake on twists, cold night grade (red only in the bus twists),
1 s of silence before the heads snap, loop ending (no end card)."""
import math, subprocess, os
import numpy as np
import soundfile as sf

B = "/home/claude/ep01v3"
os.chdir(B)
os.makedirs("seg", exist_ok=True); os.makedirs("out", exist_ok=True)
GF = "/usr/share/fonts/truetype/google-fonts/ofl"

# shot: (clip, start offset in clip, duration in the edit)
SHOTS = [
    (1, 0.15, 0.9), (2, 0.15, 0.8), (3, 0.15, 0.8), (4, 0.2, 2.3),      # hook
    (5, 0.0, 3.0), (6, 0.2, 2.5), (7, 0.0, 1.8), (8, 0.2, 1.8), (9, 0.3, 2.0),
    (10, 0.0, 2.4), (11, 0.0, 1.8), (12, 0.3, 3.9), (13, 0.1, 3.1), (14, 0.0, 3.2),
    (15, 0.2, 3.0), (16, 0.2, 3.4), (17, 0.2, 2.1), (18, 0.3, 2.5), (19, 0.2, 3.3), (20, 0.15, 3.3),
    (21, 0.0, 2.9), (22, 0.3, 3.0), (23, 0.0, 2.9),
]
N = len(SHOTS)
T = [0.0]
for s in SHOTS: T.append(T[-1] + s[2])
TOTAL = T[-1]
def ST(clip): return T[clip - 1]          # edit start time of shot number `clip` (shots are in order)
print("total", round(TOTAL, 2))

# twist / punch moments (edit time) - zoom punch + shake
SNAP = ST(20) + (0.63 - 0.15)              # heads snap round on the bus
PUNCH = {
    1: [0.28], 2: [0.28], 3: [0.28],        # hook head snaps
    11: [0.0],                              # door open -> Max shock
    15: [1.32],                             # bat hit
    16: [0.94],                             # Leo points
    17: [0.0],                              # TWIST 2
    20: [0.63 - 0.15],                      # TWIST 3
    21: [0.65],                             # Leo's eyes ignite
    23: [0.6],                              # Max decides
}
STRONG = {20, 11, 21, 15}
RED = {1, 2, 3, 4, 20, 21, 22, 23}

# --- measure clip brightness over the used range for the grade ---
def mean_luma(clip, st, d):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{st}", "-t", f"{d}", "-i", f"clips/shot{clip:02d}.mp4",
                        "-vf", "scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8)
    return float(a.mean()) if len(a) else 60.0

TARGET = {9: 46, 5: 50, 14: 50, 10: 44, 13: 56, 17: 56, 15: 58, 16: 56, 19: 60, 22: 82, 20: 62, 4: 60}
for i, (clip, st, d) in enumerate(SHOTS):
    out = f"seg/s{i+1:02d}.mp4"
    m = max(mean_luma(clip, st, d), 4)
    tgt = TARGET.get(clip, 64)
    g = math.log(m / 255) / math.log(tgt / 255)
    g = min(max(g, 0.55), 1.9)
    if clip in RED:
        look = f"eq=gamma={g:.3f}:contrast=1.08:saturation=0.95"
    else:  # one cold night look
        look = (f"eq=gamma={g:.3f}:contrast=1.07:saturation=0.82,"
                "colorbalance=rs=-0.06:bs=0.09:rm=-0.04:bm=0.06:rh=-0.02:bh=0.03")
    zooms = []
    for p in PUNCH.get(clip, []):
        amp = 0.20 if clip in STRONG else 0.11
        zooms.append(f"{amp}*exp(-max(t-{p:.3f},0)*9)*gte(t,{p:.3f})")
    if zooms:
        Z = "(1+" + "+".join(zooms) + ")"
        sh = "+".join(f"gte(t,{p:.3f})*lt(t,{p+0.35:.3f})*{16 if clip in STRONG else 9}"
                      for p in PUNCH[clip])
        geo = (f"scale=w='trunc(1080*{Z}/2)*2':h='trunc(1920*{Z}/2)*2':eval=frame,"
               f"crop=1080:1920:x='(iw-1080)/2+({sh})*sin(t*97)':y='(ih-1920)/2+({sh})*cos(t*83)',")
    else:
        # slow constant push so no shot is ever static
        geo = (f"scale=w='trunc(1080*(1.02+0.025*t/{d})/2)*2':h='trunc(1920*(1.02+0.025*t/{d})/2)*2':eval=frame,"
               "crop=1080:1920,")
    vf = (f"setpts=PTS-STARTPTS,{geo}{look},unsharp=5:5:0.5,fps=30,"
          f"tpad=stop_mode=clone:stop_duration=1,trim=duration={d},setpts=PTS-STARTPTS,format=yuv420p")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{st}", "-i", f"clips/shot{clip:02d}.mp4", "-vf", vf, "-an",
                    "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", out], check=True)
    print(f"s{i+1:02d} clip{clip} mean={m:.0f} gamma={g:.2f} dur={d}")
open("seg/list.txt", "w").write("".join(f"file 's{i+1:02d}.mp4'\n" for i in range(N)))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt", "-c", "copy", "seg/cut.mp4"], check=True)

# ---------------- voice placement ----------------
LINES = [l.strip() for l in open("script.txt") if l.strip()]
VO_AT = [0.10, 2.85, ST(5) + 0.10, ST(6) + 0.05, ST(7) + 0.05, ST(9) + 0.20, ST(10) + 0.40, ST(12) + 0.30,
         ST(13) + 0.10, ST(14) + 0.10, ST(15) + 0.02, ST(16) + 0.15, ST(17) + 0.10, ST(18) + 0.10, ST(19) + 0.10,
         None, ST(21) + 0.50, ST(22) + 0.20, ST(23) + 0.30]
SR = 48000
n = int((TOTAL + 0.3) * SR)
voice = np.zeros(n); music = np.zeros(n); sfx = np.zeros(n)
VO = []
for i in range(19):
    v, sr = sf.read(f"vo/{i+1:02d}.wav")
    if v.ndim > 1: v = v.mean(axis=1)
    if sr != SR:
        idx = np.arange(0, len(v), sr / SR); v = np.interp(idx, np.arange(len(v)), v)
    VO.append(v)
VO_AT[15] = SNAP + 0.10 - len(VO[15]) / SR   # "...until the clock hit twelve" lands on the snap
for i in range(19):
    assert VO_AT[i] + len(VO[i]) / SR <= TOTAL + 0.05, i
    if i: assert VO_AT[i] >= VO_AT[i-1] + len(VO[i-1]) / SR - 0.02, (i, VO_AT[i])
print("VO starts", [round(x, 2) for x in VO_AT])

def at(t): return max(0, int(t * SR))
def add(buf, start, sig, gain=1.0):
    i = at(start); j = min(n, i + len(sig))
    if i < n and j > i: buf[i:j] += sig[: j - i] * gain
def env(L, a=0.01, r=0.2):
    e = np.ones(L); A = int(a * SR); R = int(r * SR)
    if A: e[:A] = np.linspace(0, 1, A)
    if R: e[-R:] *= np.linspace(1, 0, R)
    return e
def lp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 - 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))

for i in range(19): add(voice, VO_AT[i], VO[i])
voice *= 0.95 / np.abs(voice).max()

rng = np.random.default_rng(11)
tt = np.arange(n) / SR
# --- music bed: low detuned drone + wind + dissonant pad, rising tension ---
drone = (np.sin(2*np.pi*55*tt) + .7*np.sin(2*np.pi*55.7*tt) + .45*np.sin(2*np.pi*77.8*tt) + .25*np.sin(2*np.pi*110.4*tt))
drone = lp(drone, 260)
wind = lp(rng.standard_normal(n), 520) * (0.6 + 0.4*np.sin(2*np.pi*0.11*tt))
pad = (np.sin(2*np.pi*233.1*tt) + np.sin(2*np.pi*246.9*tt + 1) + 0.6*np.sin(2*np.pi*349.2*tt)) * (0.5+0.5*np.sin(2*np.pi*0.23*tt))
inten = np.interp(tt, [0, ST(5), ST(7), ST(10), ST(12), ST(14), ST(18), ST(19), SNAP, TOTAL + 0.3],
                  [0.9, 0.45, 0.6, 0.75, 0.6, 0.8, 0.7, 0.9, 1.0, 0.9])
padg = np.interp(tt, [0, ST(10), ST(11), ST(19), SNAP, TOTAL], [0.15, 0.2, 0.6, 0.8, 1.0, 1.0])
music += (drone/np.abs(drone).max()*0.55 + wind/np.abs(wind).max()*0.35 + pad/np.abs(pad).max()*0.12*padg) * inten
# 1 s of TOTAL silence (music + sfx) before the heads snap; voice stays on top
sil = np.ones(n)
a, b = at(SNAP - 1.0), at(SNAP)
fade = int(0.08 * SR)
sil[a - fade:a] = np.linspace(1, 0, fade); sil[a:b] = 0
music *= sil

# --- sfx ---
def boom(start, g=0.9):
    L = int(1.8*SR); x = np.arange(L)/SR
    bm = np.sin(2*np.pi*(62*np.exp(-x*1.4)+30)*x) * np.exp(-x*2.2)
    nz = lp(rng.standard_normal(L), 1400) * np.exp(-x*8)
    hit = hp(rng.standard_normal(L), 2500) * np.exp(-x*40)
    add(sfx, start, bm + 0.45*nz/np.abs(nz).max() + 0.35*hit/np.abs(hit).max(), g)
def whoosh(start, dur=0.7, g=0.3):
    L = int(dur*SR); x = np.linspace(0, 1, L)
    s = lp(rng.standard_normal(L), 2200) * np.sin(np.pi*x)**2
    add(sfx, start, s/np.abs(s).max(), g)
def growl(start, dur=1.2, g=0.35):
    L = int(dur*SR); x = np.arange(L)/SR
    nz = rng.standard_normal(L) * (0.5 + 0.5*np.sin(2*np.pi*(19+6*np.sin(2*np.pi*1.3*x))*x))
    gr = lp(nz, 380) * env(L, 0.12, 0.4)
    add(sfx, start, gr/np.abs(gr).max(), g)
def heartbeat(start, end, bpm):
    k = start
    while k < end:
        for off, gg in ((0, 1.0), (0.17, 0.65)):
            L = int(0.16*SR); x = np.arange(L)/SR
            add(sfx, k+off, np.sin(2*np.pi*46*x)*np.exp(-x*28), 0.8*gg)
        k += 60/bpm
def creak(start, dur=1.6, g=0.22):
    L = int(dur*SR); x = np.arange(L)/SR
    f = 180 + 120*np.sin(2*np.pi*0.7*x) + 40*rng.standard_normal(L).cumsum()/np.sqrt(L)*3
    ph = 2*np.pi*np.cumsum(f)/SR
    s = np.sign(np.sin(ph)) * (0.5+0.5*np.sin(2*np.pi*13*x)) * env(L, 0.1, 0.4)
    add(sfx, start, lp(s, 2000), g)

# hook: three head snaps + impact, low growl
for k in range(3): whoosh(T[k] + 0.12, 0.35, 0.35); boom(T[k] + 0.28, 0.45)
growl(0.3, 2.4, 0.3)
whoosh(ST(5) - 0.35, 0.7, 0.35)                      # cut to "earlier"
for k in range(3):                                    # phones buzzing
    L = int(0.3*SR); x = np.arange(L)/SR
    bz = np.sign(np.sin(2*np.pi*150*x)) * (0.6 + 0.4*np.sin(2*np.pi*30*x))
    add(sfx, ST(5) + 1.0 + k*0.42, lp(bz, 900)*env(L, 0.01, 0.05), 0.18)
for k, fr in enumerate((1046, 880, 1046)):            # alert tone
    L = int(0.17*SR); x = np.arange(L)/SR
    add(sfx, ST(5) + 2.4 + k*0.19, np.sin(2*np.pi*fr*x)*env(L, 0.005, 0.06), 0.13)
growl(ST(7) + 0.1, 1.6, 0.5); boom(ST(7) + 0.05, 0.5)   # Patel runs at camera
growl(ST(8) + 0.3, 1.2, 0.35)
for k in range(7):                                    # running footsteps
    L = int(0.08*SR); x = np.arange(L)/SR
    add(sfx, ST(9) + 0.1 + k*0.28, lp(rng.standard_normal(L), 600)*np.exp(-x*50), 0.35)
creak(ST(10) + 0.3, 1.7, 0.25)                         # door creaks open
boom(ST(11), 0.9)                                      # TWIST 1
whoosh(ST(12) - 0.3, 0.6, 0.2)
heartbeat(ST(14), ST(15) + 1.0, 104)
growl(ST(14) + 1.2, 1.6, 0.4)                          # it sniffs
growl(ST(15) + 0.6, 0.9, 0.55)                         # it lunges
whoosh(ST(15) + 1.12, 0.25, 0.6)                       # bat swing
boom(ST(15) + 1.32, 1.0)                               # bat hit
L = int(0.12*SR); x = np.arange(L)/SR                  # wooden crack
add(sfx, ST(15) + 1.32, hp(rng.standard_normal(L), 1500)*np.exp(-x*45), 0.9)
boom(ST(15) + 1.85, 0.35)                              # body hits the ground
growl(ST(16) + 0.2, 2.0, 0.4)
boom(ST(16) + 0.94, 0.6)                               # Leo points
boom(ST(17), 0.6)                                      # TWIST 2
heartbeat(ST(16), ST(18), 100)
k = ST(19)                                             # clock ticks, heartbeat in the bus
while k < SNAP - 1.0:
    L = int(0.03*SR); x = np.arange(L)/SR
    add(sfx, k, np.sin(2*np.pi*2400*x)*np.exp(-x*200), 0.28); k += 0.5
heartbeat(ST(19), SNAP - 1.0, 112)
sfx *= sil
boom(SNAP, 1.15); growl(SNAP + 0.05, 2.2, 0.55)        # TWIST 3 after the silence
L = int(0.6*SR); x = np.arange(L)/SR                    # bell strike "twelve"
add(sfx, SNAP, (np.sin(2*np.pi*523*x) + .5*np.sin(2*np.pi*1046*x+.3) + .3*np.sin(2*np.pi*1569*x))*np.exp(-x*4), 0.18)
boom(ST(21) + 0.65, 0.7); whoosh(ST(21) + 0.3, 0.5, 0.3)
boom(ST(22) + 0.9, 0.55)
boom(ST(23) + 0.6, 0.8)

# ducking: music/sfx dip under the voice, voice always on top
venv = np.convolve(np.abs(voice), np.ones(int(0.12*SR))/int(0.12*SR), mode="same")
duck = 1 - 0.6*np.clip(venv/0.05, 0, 1)
mus = music/np.abs(music).max()
sfx_n = sfx/np.abs(sfx).max()
mix = voice*1.0 + mus*0.17*duck + sfx_n*0.55*(0.65 + 0.35*duck)
mix = np.tanh(mix*1.15)/math.tanh(1.15)
mix *= 0.95/np.abs(mix).max()
sf.write("seg/mix.wav", np.stack([mix, mix], 1)[: int(TOTAL*SR)], SR)

# ---------------- subtitles: 1-2 words, current word yellow ----------------
def ts(t):
    t = max(0, t); h = int(t//3600); m = int(t % 3600//60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"
KEY = {"MIDNIGHT", "LOVE", "GLOWING.", "GONE.", "BUS.", "SMILED.", "ORDERS", "STILL...", "TWELVE.", "TOO.", "MOM.", "ME.", "FIRST.", "AWAY."}
ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Sub,Anton,138,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,2,0,1,10,5,2,50,50,640,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
YEL = "{\\c&H00D7FF&}"; WHT = "{\\c&HFFFFFF&}"; REDC = "{\\c&H3030FF&}"
for i, line in enumerate(LINES):
    words = line.split()
    start = VO_AT[i] + 0.05; dur = len(VO[i])/SR - 0.12
    wts = []
    for w in words:
        wt = len(w.strip(".,…")) + 2.5
        if w.endswith("..."): wt += 5
        elif w.endswith((",", ".")): wt += 3
        wts.append(wt)
    tot = sum(wts); acc = 0; wt_t = []
    for x in wts: wt_t.append(start + dur*acc/tot); acc += x
    wt_t.append(start + dur)
    chunks = []; cur = []
    for k, w in enumerate(words):
        cur.append(k)
        if len(cur) == 2 or w.endswith((",", ".", "...")) or len(w) >= 8:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    nxt = VO_AT[i+1] if i + 1 < len(LINES) else TOTAL
    for c in chunks:
        for j, k in enumerate(c):
            t0 = wt_t[k]; t1 = wt_t[k+1]
            if k == c[-1]:
                t1 = min(t1 + 0.25, nxt - 0.02) if c is chunks[-1] else t1
            parts = []
            for kk in c:
                w = words[kk].upper()
                col = YEL if kk == k else (REDC if w in KEY else WHT)
                parts.append(col + w)
            pop = "{\\fscx112\\fscy112\\t(0,80,\\fscx100\\fscy100)}" if j == 0 else ""
            ass.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},Sub,,0,0,0,,{pop}{' '.join(parts)}")
open("seg/subs.ass", "w").write("\n".join(ass) + "\n")

# ---------------- final composite ----------------
a0 = ST(5) + 2.3; a1 = ST(7)            # emergency alert slides in
n0 = ST(12) + 0.25; n1 = ST(13)         # Mom's note
fc = (f"[0:v]vignette=angle=0.5,noise=alls=4:allf=t[b];"
      f"[1:v]format=rgba,fade=out:st={ST(5)-0.3:.2f}:d=0.3:alpha=1[ti];[b][ti]overlay=0:0:enable='lt(t,{ST(5):.2f})'[v0];"
      f"[2:v]format=rgba,scale=900:-1[al];"
      f"[v0][al]overlay=x=90:y='if(lt(t,{a0}+0.25),-330+(t-{a0})/0.25*800,470)':enable='between(t,{a0},{a1})'[v1];"
      f"[3:v]format=rgba,fade=in:st={n0}:d=0.2:alpha=1[nt];"
      f"[v1][nt]overlay=x=100:y=520:enable='between(t,{n0},{n1})'[v2];"
      f"[v2]subtitles=seg/subs.ass:fontsdir={GF}/anton[v]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "seg/cut.mp4", "-loop", "1", "-i", "overlays_title.png",
                "-loop", "1", "-i", "../ep01/overlays/alert.png", "-loop", "1", "-i", "../ep01/overlays/note.png",
                "-i", "seg/mix.wav", "-filter_complex", fc, "-map", "[v]", "-map", "4:a", "-t", f"{TOTAL:.3f}",
                "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-profile:v", "high", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "out/EP01_v3_master.mp4"], check=True)
print("done", TOTAL)
