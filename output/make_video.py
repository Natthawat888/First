"""Still image -> vertical fashion promo (clip-B style): Ken Burns crops, fast cuts, small English captions, no audio."""
import sys, os, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 720, 1280, 25
img = Image.open(SRC).convert("RGB")
# warm, slightly moody grade like the reference
img = ImageEnhance.Contrast(img).enhance(1.08)
img = ImageEnhance.Color(img).enhance(0.92)
arr = np.asarray(img).astype(np.float32)
arr[..., 0] *= 1.04; arr[..., 2] *= 0.95
img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
IW, IH = img.size

SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"
SERIF_BI = "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf"
f = lambda p, s: ImageFont.truetype(p, s)

def box(cx, cy, w):
    """crop box (x0,y0,x1,y1) of 9:16 aspect centred at cx,cy with width w (image px)"""
    h = w * 16 / 9
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)

def clamp(b):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    x0 = min(max(x0, 0), IW - w); y0 = min(max(y0, 0), IH - h)
    return (x0, y0, x0 + w, y0 + h)

def ease(t): return 0.5 - 0.5 * math.cos(math.pi * t)

# shots: (duration s, start box, end box, caption spec)
FULLW = IH * 9 / 16  # widest possible 9:16 crop
shots = [
    (1.6, box(470, IH/2, FULLW), box(470, IH/2, FULLW*0.88), ("title", "NEW IN", "the city tote")),
    (0.9, box(225, 560, 270), box(240, 545, 230), None),                       # bag close
    (1.0, box(510, 240, 230), box(505, 235, 200), None),                       # face
    (1.2, box(220, 600, 250), box(250, 600, 250), ("label", "MONOGRAM PRINT", "black / cream")),
    (0.9, box(330, 420, 170), box(330, 440, 150), ("label", "STITCHED STRAPS", "contrast edge")),
    (1.0, box(250, 230, 250), box(250, 260, 230), None),                       # city towers
    (1.2, box(400, 450, 190), box(390, 460, 165), ("label", "ARM CANDY", "watch + chain")),
    (1.1, box(170, 650, 200), box(200, 640, 180), ("label", "STRUCTURED SHAPE", "fits everyday")),
    (1.0, box(560, 380, 330), box(540, 380, 300), None),                       # body + arm lean
    (1.0, box(230, 520, 300), box(230, 520, 260), None),                       # bag + hand
    (2.6, box(470, IH/2, FULLW*0.80), box(470, IH/2, FULLW), ("end", "city tote", "shop now")),
]

def render_crop(b, sharpen):
    b = clamp(b)
    fr = img.resize((W, H), Image.LANCZOS, box=b)
    if sharpen: fr = fr.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    return fr

def vignette():
    y, x = np.ogrid[:H, :W]
    d = np.sqrt(((x - W/2) / (W/2))**2 + ((y - H/2) / (H/2))**2)
    return np.clip(1 - 0.35 * np.clip(d - 0.55, 0, 1) ** 1.4, 0, 1)[..., None]
VIG = vignette()

def text_layer(spec, t_in, frame_t):
    """returns RGBA overlay; t_in = seconds since shot start"""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # persistent small vertical brand strip (right edge), like the reference
    strip = Image.new("RGBA", (420, 26), (0, 0, 0, 0))
    ImageDraw.Draw(strip).text((0, 2), "CITY TOTE  |  BLACK / CREAM", font=f(SANS, 15), fill=(255, 255, 255, 150))
    lay.alpha_composite(strip.rotate(-90, expand=True), (W - 40, 120))
    if not spec: return lay
    kind, a, b = spec
    k = min(1, t_in / 0.35)  # fade / slide-in
    al = int(255 * ease(k)); dy = int(18 * (1 - ease(k)))
    if kind == "title":
        fa, fb = f(SANS_B, 58), f(SERIF_I, 64)
        wa = d.textlength(a, font=fa); wb = d.textlength(b, font=fb)
        d.text(((W - wa) / 2, 800 + dy), a, font=fa, fill=(255, 255, 255, al))
        d.text(((W - wb) / 2 + 30, 860 + dy), b, font=fb, fill=(255, 255, 255, al))
    elif kind == "label":
        fa, fb = f(SANS, 30), f(SANS, 18)
        wa = d.textlength(a, font=fa)
        x = (W - wa) / 2; y = H - 330 + dy
        d.text((x, y), a, font=fa, fill=(255, 255, 255, al))
        d.line((x, y + 44, x + wa, y + 44), fill=(255, 255, 255, int(al * .7)), width=1)
        wb = d.textlength(b, font=fb)
        d.text((x + wa - wb, y + 50), b, font=fb, fill=(255, 255, 255, int(al * .85)))
    elif kind == "end":
        fa, fb = f(SERIF_BI, 84), f(SANS, 24)
        wa = d.textlength(a, font=fa); wb = d.textlength(b.upper(), font=fb)
        d.text(((W - wa) / 2, H/2 + 200 + dy), a, font=fa, fill=(255, 255, 255, al))
        k2 = max(0, min(1, (t_in - 0.5) / 0.4)); al2 = int(255 * k2)
        bx = (W - wb) / 2
        d.rectangle((bx - 26, H/2 + 320, bx + wb + 26, H/2 + 372), outline=(255, 255, 255, al2), width=2)
        d.text((bx, H/2 + 332), b.upper(), font=fb, fill=(255, 255, 255, al2))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(lay.getchannel('A').point(lambda v: int(v * .55)).filter(ImageFilter.GaussianBlur(6)))
    sh.alpha_composite(lay); return sh

os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                       "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
rng = np.random.default_rng(1)
gt = 0
for si, (dur, b0, b1, cap) in enumerate(shots):
    n = round(dur * FPS)
    zoomed = (b0[2] - b0[0]) < FULLW * 0.7
    for i in range(n):
        t = i / max(n - 1, 1); e = ease(t)
        b = tuple(b0[j] + (b1[j] - b0[j]) * e for j in range(4))
        fr = render_crop(b, zoomed).convert("RGBA")
        fr.alpha_composite(text_layer(cap, i / FPS, gt))
        a = np.asarray(fr.convert("RGB")).astype(np.float32) * VIG
        a += rng.normal(0, 4, (H, W, 1))                 # film grain
        if si > 0 and i < 2: a = a + (255 - a) * (0.55 if i == 0 else 0.2)  # flash cut
        if si == len(shots) - 1 and i > n - 12: a *= (n - 1 - i) / 11   # fade out
        ff.stdin.write(np.clip(a, 0, 255).astype(np.uint8).tobytes())
        gt += 1 / FPS
ff.stdin.close(); ff.wait()
print("done", OUT, round(gt, 2), "s")
