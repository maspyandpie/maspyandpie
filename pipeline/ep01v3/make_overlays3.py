"""Title banner for EP01 v3 (1080x1920 canvas), shown from the first frame."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/ofl"
anton = f"{GF}/anton/Anton-Regular.ttf"
W, H = 1080, 470
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))


def centered(draw, y, text, size, fill, stroke=10):
    f = ImageFont.truetype(anton, size)
    w = draw.textlength(text, font=f)
    draw.text(((W - w) / 2, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))


# soft dark band behind the title so it reads on bright shots
band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
bd = ImageDraw.Draw(band)
bd.rounded_rectangle([40, 70, W - 40, 420], radius=40, fill=(0, 0, 0, 120))
band = band.filter(ImageFilter.GaussianBlur(22))
img.alpha_composite(band)
d = ImageDraw.Draw(img)
centered(d, 80, "IN THIS TOWN...", 150, (255, 255, 255, 255), 11)
centered(d, 268, "THE MIDNIGHT BUS BRINGS", 66, (255, 214, 0, 255), 7)
centered(d, 340, "SOMEONE YOU LOVE", 66, (255, 214, 0, 255), 7)
img.save("/home/claude/ep01v3/overlays_title.png")
print("ok")
