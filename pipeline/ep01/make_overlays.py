"""Overlay graphics for EP01 (1080x1920 canvas units)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random, math

GF = "/usr/share/fonts/truetype/google-fonts/ofl"
random.seed(4)

def font(path, size):
    return ImageFont.truetype(path, size)

# ---------- Mom's note ----------
W, H = 820, 600
paper = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(paper)
# torn-ish paper with slight noise
pts = []
for x in range(0, W + 1, 20):
    pts.append((x, random.randint(0, 8)))
for y in range(0, H + 1, 20):
    pts.append((W - random.randint(0, 8), y))
for x in range(W, -1, -20):
    pts.append((x, H - random.randint(0, 10)))
for y in range(H, -1, -20):
    pts.append((random.randint(0, 6), y))
d.polygon(pts, fill=(240, 232, 212, 255))
# ruled lines
for y in range(120, H - 40, 78):
    d.line([(40, y), (W - 40, y)], fill=(170, 190, 215, 255), width=3)
d.line([(95, 20), (95, H - 20)], fill=(220, 120, 120, 255), width=3)
# grain
noise = Image.effect_noise((W, H), 18).convert("L")
grain = Image.merge("RGBA", [noise, noise, noise, Image.new("L", (W, H), 28)])
mask = paper.split()[3]
paper = Image.composite(Image.alpha_composite(paper, grain), paper, mask)
d = ImageDraw.Draw(paper)
hand = f"{GF}/comicrelief/ComicRelief-Bold.ttf"
ink = (28, 32, 70, 255)
lines = [("Max,", 62, 0), ("whatever happens,", 66, -1), ("DON'T get on", 84, 1), ("the bus.", 84, -1), ("- Mom", 60, 0)]
y = 52
for text, size, tilt in lines:
    f = font(hand, size)
    layer = Image.new("RGBA", (W, 130), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((120, 10), text, font=f, fill=ink)
    layer = layer.rotate(tilt, resample=Image.BICUBIC)
    paper.alpha_composite(layer, (0, y))
    y += 96 if size < 80 else 104
# underline DON'T
d.line([(126, 352), (372, 347)], fill=(150, 20, 20, 255), width=7)
# blood smudge
d.ellipse([668, 470, 722, 512], fill=(105, 8, 8, 235))
for i in range(22):
    r = random.randint(2, 9)
    ang = random.uniform(0, 6.28); dist = random.uniform(30, 75)
    cx, cy = 695 + math.cos(ang) * dist, 490 + math.sin(ang) * dist * 0.7
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(105, 8, 8, 225))
d.line([(704, 505), (708, 572)], fill=(105, 8, 8, 230), width=8)
d.ellipse([701, 565, 715, 581], fill=(105, 8, 8, 230))
paper = paper.rotate(-4, resample=Image.BICUBIC, expand=True)
# drop shadow
sh = Image.new("RGBA", paper.size, (0, 0, 0, 0))
sh.paste((0, 0, 0, 150), mask=paper.split()[3])
sh = sh.filter(ImageFilter.GaussianBlur(18))
out = Image.new("RGBA", (paper.width + 60, paper.height + 60), (0, 0, 0, 0))
out.alpha_composite(sh, (36, 40))
out.alpha_composite(paper, (20, 16))
out.save("overlays/note.png")

# ---------- Emergency alert (phone notification) ----------
AW, AH = 960, 330
al = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
d = ImageDraw.Draw(al)
d.rounded_rectangle([0, 0, AW - 1, AH - 1], radius=48, fill=(22, 22, 26, 235))
d.rounded_rectangle([0, 0, AW - 1, AH - 1], radius=48, outline=(255, 70, 60, 255), width=4)
# warning triangle icon
cx, cy = 92, 92
d.polygon([(cx, cy - 46), (cx + 50, cy + 40), (cx - 50, cy + 40)], fill=(255, 59, 48, 255))
d.text((cx - 8, cy - 26), "!", font=font(f"{GF}/anton/Anton-Regular.ttf", 58), fill=(255, 255, 255, 255))
d.text((170, 44), "EMERGENCY ALERT", font=font(f"{GF}/anton/Anton-Regular.ttf", 64), fill=(255, 80, 70, 255))
d.text((AW - 140, 58), "now", font=font("/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf", 34), fill=(170, 170, 175, 255))
body = font("/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf", 52)
d.text((50, 160), "Stay inside.", font=body, fill=(255, 255, 255, 255))
d.text((50, 228), "Do NOT trust your neighbors.", font=body, fill=(255, 255, 255, 255))
al.save("overlays/alert.png")

# ---------- End card ----------
EW, EH = 1080, 1920
ec = Image.new("RGB", (EW, EH), (0, 0, 0))
d = ImageDraw.Draw(ec)
anton = f"{GF}/anton/Anton-Regular.ttf"
def ctext(y, text, size, fill):
    f = font(anton, size)
    w = d.textlength(text, font=f)
    d.text(((EW - w) / 2, y), text, font=f, fill=fill)
ctext(700, "WHAT DID", 150, (235, 235, 235))
ctext(860, "MAX CHOOSE?", 150, (235, 235, 235))
ctext(1060, "FOLLOW FOR", 120, (235, 235, 235))
ctext(1200, "PART 2", 190, (230, 30, 30))
ec.save("overlays/endcard.png")
print("ok", out.size, al.size)
