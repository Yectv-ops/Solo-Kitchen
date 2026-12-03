"""Video 002 – Marcella Hazan's tomato sauce with onion & butter, scaled for one.
Style: Italian trattoria editorial. Red-gingham tablecloth, cream/tomato-red palette, Playfair serif titles,
numbered red step medallions, 3-tile ingredient grid, top-down own3d saucepan simmer (butterfat pooling).
Stock (exact matches only): Pixabay 4667 (hot plain spaghetti lifted from pot), Coverr 6573 (grating hard cheese).
Run (repo root): PYTHONPATH=pipeline python3 videos/002-hazan-tomato-butter-sauce/scenes.py [preview]"""
import os, sys, math, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../pipeline"))
import numpy as np
from sk.core import *
from sk import own3d as O
from PIL import Image, ImageDraw, ImageFilter
VD = os.path.dirname(os.path.abspath(__file__))
TOTAL = 43.6
CREAM = (250, 241, 224); TRED = (196, 36, 30); INK = (40, 22, 18); BASIL = (70, 140, 60)
PCX, PCY, PRAD = 360, 760, 285  # saucepan centre (render px)

def S(name): return f"{VD}/stock/{name}.mp4"

# ---------------- typography ----------------
def serif_lines(lines, size=120, cols=None, weight="Black", italic=None, stroke=0, shadow=True, gap=-10):
    cols = cols or [CREAM] * len(lines); italic = italic or [False] * len(lines)
    ims = []
    for l, c, it in zip(lines, cols, italic):
        f = SERIF(size if not it else int(size * 0.8), weight, it)
        ims.append(text_img(l, f, fill=c, stroke=stroke, sfill=INK, shadow=shadow))
    w = max(i.width for i in ims); h = sum(i.height + gap for i in ims) - gap
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims: c.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height + gap
    return c

def medallion(n, label):
    """Red circle with serif numeral + cream ribbon label."""
    f = SERIF(66, "Black"); lab = SERIF(54, "Black")
    tw = int(lab.getlength(label)); W_ = 150 + tw + 60
    im = Image.new("RGBA", (W_ + 20, 150), (0, 0, 0, 0))
    sh = rrect((W_ - 40, 96), 48, (0, 0, 0, 110)).filter(ImageFilter.GaussianBlur(8)); im.alpha_composite(sh, (70, 36))
    im.alpha_composite(rrect((W_ - 60, 96), 48, CREAM + (250,)), (70, 27))
    d = ImageDraw.Draw(im)
    d.text((150, 75), label, font=lab, fill=INK, anchor="lm")
    d.ellipse([4, 4, 142, 142], fill=TRED, outline=CREAM, width=6)
    d.text((73, 70), str(n), font=f, fill=CREAM, anchor="mm")
    return im

def chip(txt, bg=CREAM, fg=INK, size=46, icon=None, italic=False):
    return pill(txt, SERIF(size, "Black", italic), bg=bg + (245,), fg=fg, padx=34, pady=14, icon=icon)

def strike(base, im, cx, cy, p, col=TRED):
    paste_c(base, im, cx, cy)
    if p > 0:
        d = ImageDraw.Draw(base)
        x0 = cx - im.width / 2 + 20; x1 = x0 + (im.width - 40) * clamp(p)
        d.line([(x0, cy + 6), (x1, cy - 6)], fill=col, width=20)

def header(base, t, t0):
    if "HDR" not in globals():
        globals()["HDR"] = pill("MARCELLA HAZAN  ·  SOLO", SERIF(32, "Bold"), bg=(40, 22, 18, 200), fg=CREAM, padx=28, pady=10)
    paste_c(base, HDR, 540, 210, alpha=ease_out((t - t0) / 0.3))

def tvig():
    """Gentle top/bottom darkening only (keeps the gingham bright)."""
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip(1 - y / 0.3, 0, 1) * 0.45 + np.clip((y - 0.62) / 0.38, 0, 1) * 0.55
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(Image.fromarray((np.repeat(a, W, 1) * 255).astype(np.uint8)))
    return im
TV = tvig()

# ---------------- own 3D ----------------
GING = O.surface_gingham()
def base_layers():
    return [a.copy() for a in GING]

HERO_P = f"{VD}/hero.png"
def hero_img():
    if not os.path.exists(HERO_P):
        H_, A_, G_ = base_layers(); cx, cy = 360, 700
        O.plate(H_, A_, G_, cx, cy, 320, col=(244, 242, 236), rim_col=(30, 60, 110))
        O.spaghetti_nest(H_, A_, G_, cx, cy, 205, n=190, base=14, col=(246, 214, 140), sauce=((220, 96, 40), 0.5), lift=55, w=8)
        O.sauce_dollop(H_, A_, G_, cx + 5, cy - 8, 95, 60)
        O.cheese_snow(H_, A_, G_, cx, cy - 5, 120, n=160)
        O.to_full(O.shade(H_, A_, G_, shininess=50), grade=(1.04, 1, 0.95)).save(HERO_P)
    return Image.open(HERO_P).convert("RGBA")

def hero_frame(st, a, z0, z1, rot0=0.0, rot1=0.0, dark=0.0, blur=0):
    if "hero" not in st: st["hero"] = hero_img()
    a = clamp(a); z = z0 + (z1 - z0) * ease_out(a) if z1 < z0 else z0 + (z1 - z0) * a
    im = st["hero"]
    rot = rot0 + (rot1 - rot0) * a
    cx, cy = 540, 1050
    w, h = W / z, H / z
    big = im.rotate(rot, Image.BICUBIC, center=(cx, cy)) if rot else im
    out = big.crop((int(cx - w / 2), int(cy - h * 0.55), int(cx - w / 2 + w), int(cy - h * 0.55 + h))).resize((W, H), Image.BICUBIC)
    if blur: out = out.filter(ImageFilter.GaussianBlur(blur))
    if dark: out = Image.alpha_composite(out, Image.new("RGBA", out.size, (0, 0, 0, int(255 * dark))))
    return out

PLUMS = [(random.Random(i).uniform(-150, 150), random.Random(i + 50).uniform(-150, 150), random.Random(i + 9).uniform(0, 3.1)) for i in range(7)]
def pan3d(t, sauce=1.0, plums=1.0, butter=None, onion=None, salt=(), fat=0.0, chunk=1.0, bubbles=0.0, spoon=None, nest=None):
    """butter: (x,y,melt,h_extra); onion: (x,y,scale,cooked,h_extra); spoon: (x,y,ang,press)."""
    H_, A_, G_ = base_layers()
    O.saucepan(H_, A_, G_, PCX, PCY, PRAD, handle_ang=38)
    if sauce > 0.01:
        O.sauce_surface(H_, A_, G_, PCX, PCY, PRAD * (0.55 + 0.45 * sauce), t, chunk=chunk, fat=fat, bubbles=bubbles, level=18)
    if plums > 0.01:
        for (dx, dy, an) in PLUMS:
            O.plum_tomato(H_, A_, G_, PCX + dx, PCY + dy, 92, 54, an, base=20, s=plums)
    if nest is not None:
        O.spaghetti_nest(H_, A_, G_, PCX, PCY, 215, n=120, base=20, col=(246, 214, 140), sauce=((205, 60, 30), nest[0]),
                         lift=30, w=8, seed=nest[1])
    if butter: O.butter_block(H_, A_, G_, butter[0], butter[1], 84, 66, base=24 + butter[3], melt=butter[2], ang=0.3)
    if onion: O.onion_half(H_, A_, G_, onion[0], onion[1], 82, base=24 + onion[4], ang=0.4, s=onion[2], cooked=onion[3])
    for (x, y) in salt: A_[int(y):int(y) + 3, int(x):int(x) + 3] = 252
    if spoon:
        x, y, ang, pr = spoon
        ca, sa = math.cos(ang), math.sin(ang)
        O.tube(H_, A_, G_, [(x + ca * 40, y + sa * 40), (x + ca * 420, y + sa * 420)], 22, 70 - pr * 20, (170, 120, 70), g=0.25)
        d = np.sqrt(((O.XX - x) * ca + (O.YY - y) * sa) ** 2 / 1.0 + ((-(O.XX - x) * sa + (O.YY - y) * ca) / 0.7) ** 2)
        m = d < 52; H_[m] = np.maximum(H_[m], 60 - pr * 20 + np.sqrt(np.clip(1 - (d[m] / 52) ** 2, 0, 1)) * 10)
        A_[m] = np.array([182, 132, 80], np.float32); G_[m] = 0.25
    rgb = O.shade(H_, A_, G_, shininess=60)
    return O.to_full(rgb, grade=(1.03, 1.0, 0.96))

def cached(st, t, fn, fps=15):
    k = int(t * fps)
    if st.get("_k") != k: st["_k"] = k; st["_im"] = fn(k / fps)
    return st["_im"].copy()

def drop(t, te, dur=0.35):
    """0 before, falling 1->0 height fraction during, None when landed."""
    if t < te - dur: return -1
    if t >= te: return 0
    return (te - t) / dur

def falling_obj(im, icon, x, y, q):
    """q: 1 high .. 0 landed. Draw icon above its landing spot with growing shadow."""
    X, Y = x * 1.5, y * 1.5
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([X - 70 + q * 60, Y - 45 + q * 70, X + 70 + q * 60, Y + 45 + q * 70], fill=(0, 0, 0, int(130 * (1 - q * 0.6))))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14 + q * 20)))
    paste_c(im, icon, X, Y - q * 320, scale=1.0 + q * 0.5)

# small object sprites for falls (cut from own3d renders)
def sprite(fn, box):
    H_, A_, G_ = O.blank(0, (0, 0, 0), 0.0)
    fn(H_, A_, G_)
    rgb = O.shade(H_, A_, G_, shininess=60)
    m = (H_ > 0.5).astype(np.uint8) * 255
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA"); im.putalpha(Image.fromarray(m).filter(ImageFilter.GaussianBlur(0.8)))
    im = im.crop(box)
    return im.resize((int(im.width * 1.5), int(im.height * 1.5)), Image.LANCZOS)
SPR = {}
def sprites():
    if not SPR:
        SPR["butter"] = sprite(lambda h, a, g: O.butter_block(h, a, g, 360, 640, 84, 66, base=1, ang=0.3), (300, 580, 420, 700))
        SPR["onion"] = sprite(lambda h, a, g: O.onion_half(h, a, g, 360, 640, 82, base=1, ang=0.4), (270, 550, 450, 730))
    return SPR

# ---------------- ingredient tiles ----------------
def tile_render(kind):
    H_, A_, G_ = O.blank(2, (236, 232, 222), 0.3)
    n = O.noise(5, 30); H_ += n * 0.5
    cx, cy = 360, 640
    if kind == "tom":
        rin, fl = O.bowl(H_, A_, G_, cx, cy, 200, col=(244, 240, 232), inner=(240, 236, 228), wall=0.1, depth=20, speck=False)
        O.sauce_surface(H_, A_, G_, cx, cy, rin + 4, 0.0, chunk=0.6, level=fl + 8, bubbles=0)
        for i, (dx, dy, an) in enumerate(PLUMS[:5]):
            O.plum_tomato(H_, A_, G_, cx + dx * 0.7, cy + dy * 0.7, 84, 50, an, base=fl + 10)
    elif kind == "butter":
        O.plate(H_, A_, G_, cx, cy, 190, col=(244, 240, 232), rim_col=(30, 60, 110))
        O.butter_block(H_, A_, G_, cx, cy, 150, 110, base=8, ang=0.25)
    else:
        O.plate(H_, A_, G_, cx, cy, 190, col=(244, 240, 232), rim_col=(30, 60, 110))
        # quarter onion: half disc
        O.onion_half(H_, A_, G_, cx, cy + 30, 120, base=8, ang=0.0)
        H_[(O.YY > cy + 30) & (np.sqrt((O.XX - cx) ** 2 + (O.YY - cy - 30) ** 2) < 125)] = 8
        A_[(O.YY > cy + 30) & (np.sqrt((O.XX - cx) ** 2 + (O.YY - cy - 30) ** 2) < 125)] = (244, 240, 232)
    rgb = O.shade(H_, A_, G_, shininess=60)
    im = O.to_full(rgb, grade=(1.03, 1, 0.97))
    return im.crop((540 - 330, 960 - 330, 540 + 330, 960 + 330)).resize((270, 270), Image.LANCZOS)

def ing_tile(img, qty, alt, name1, name2):
    T = Image.new("RGBA", (300, 540), (0, 0, 0, 0))
    sh = rrect((284, 524), 30, (0, 0, 0, 120)).filter(ImageFilter.GaussianBlur(10)); T.alpha_composite(sh, (10, 12))
    T.alpha_composite(rrect((284, 524), 30, CREAM + (250,)))
    d = ImageDraw.Draw(T)
    m = Image.new("L", (256, 256), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 255, 255], 24, fill=255)
    ph = img.resize((256, 256)); ph.putalpha(m); T.alpha_composite(ph, (14, 14))
    fq = SERIF(70, "Black")
    while fq.getlength(qty) > 260: fq = SERIF(fq.size - 4, "Black")
    d.text((142, 318), qty, font=fq, fill=TRED, anchor="mm")
    d.text((142, 378), alt, font=PSB(30), fill=(120, 100, 85), anchor="mm")
    d.line([(40, 410), (244, 410)], fill=(220, 200, 180), width=3)
    for i, l in enumerate([name1, name2]):
        fn = SERIF(40, "Bold")
        while fn.getlength(l) > 260: fn = SERIF(fn.size - 2, "Bold")
        d.text((142, 445 + i * 46), l, font=fn, fill=INK, anchor="mm")
    return T

# ---------------- scenes ----------------
def scene_hook(t, k, st):  # 0 - 6.0
    if "n3" not in st:
        st["n3"] = serif_lines(["3 ingredients."], 120, [CREAM], stroke=6)
        st["ng"] = chip("no garlic", size=70, italic=True); st["no"] = chip("no olive oil", size=70, italic=True)
        st["best"] = serif_lines(["The best", "tomato sauce"], 128, [CREAM, CREAM], italic=[True, False], stroke=6)
        st["ever"] = chip("YOU'LL EVER MAKE", bg=TRED, fg=CREAM, size=54)
    im = hero_frame(st, t / 6.0, 1.45, 1.0)
    im.alpha_composite(TV)
    if t < 3.6:
        paste_c(im, st["n3"], 540, 360, scale=ease_out_back(t / 0.3))
        for (te, key, y) in [(1.6, "ng", 540), (2.45, "no", 680)]:
            if t > te:
                p = ease_out_back((t - te) / 0.3)
                if p < 0.99: paste_c(im, st[key], 540, y, scale=p)
                else: strike(im, st[key], 540, y, (t - te - 0.35) / 0.3)
    else:
        paste_c(im, st["best"], 540, 440, scale=ease_out_back((t - 3.6) / 0.35))
        paste_c(im, st["ever"], 540, 700, scale=ease_out_back((t - 4.9) / 0.3))
    return im

def scene_intro(t, k, st):  # 6.0 - 10.4
    t0 = 6.0
    im = cached(st, t, lambda tt: pan3d(tt, fat=0.7, chunk=0.6, bubbles=1.0, plums=0.5, onion=(PCX - 70, PCY + 50, 1, 0.4, 0)))
    im = Image.alpha_composite(im, Image.new("RGBA", im.size, (20, 8, 4, 90)))
    if "card" not in st:
        c = Image.new("RGBA", (920, 560), (0, 0, 0, 0))
        sh = rrect((900, 540), 36, (0, 0, 0, 150)).filter(ImageFilter.GaussianBlur(14)); c.alpha_composite(sh, (12, 16))
        c.alpha_composite(rrect((900, 540), 36, CREAM + (250,)))
        d = ImageDraw.Draw(c)
        d.text((450, 80), "Marcella Hazan's", font=SERIF(62, "Bold", True), fill=TRED, anchor="mm")
        d.text((450, 185), "Tomato Sauce", font=SERIF(108, "Black"), fill=INK, anchor="mm")
        d.text((450, 290), "with Onion & Butter", font=SERIF(64, "Bold", True), fill=INK, anchor="mm")
        d.line([(160, 360), (740, 360)], fill=TRED, width=4)
        d.text((450, 410), "from Essentials of Classic", font=PSB(34), fill=(120, 100, 85), anchor="mm")
        d.text((450, 455), "Italian Cooking (Knopf, 1992)", font=PSB(34), fill=(120, 100, 85), anchor="mm")
        st["card"] = c
        stp = Image.new("RGBA", (420, 140), (0, 0, 0, 0)); ds = ImageDraw.Draw(stp)
        ds.rounded_rectangle([6, 6, 414, 134], 20, outline=TRED, width=9); ds.text((210, 72), "SCALED FOR ONE", font=ANTON(64), fill=TRED, anchor="mm")
        st["stamp"] = stp
    a = t - t0
    paste_c(im, st["card"], 540, 600, scale=0.9 + 0.1 * ease_out_back(a / 0.4), alpha=clamp(a / 0.2))
    if t > 9.3:
        q = ease_out_back((t - 9.3) / 0.25, 2.5)
        paste_c(im, st["stamp"], 720, 950, scale=2.2 - 1.2 * q if q < 1 else 1.0, rot=-12, alpha=clamp((t - 9.3) / 0.1))
    return im

def scene_ing(t, k, st):  # 10.4 - 15.5
    t0 = 10.4
    if "bg" not in st:
        H_, A_, G_ = base_layers()
        st["bg"] = O.to_full(O.shade(H_, A_, G_), grade=(1.03, 1, 0.97))
        st["tiles"] = [ing_tile(tile_render("tom"), "½ cup", "120 g", "canned", "plum tomatoes"),
                       ing_tile(tile_render("butter"), "18 g", "1¼ tbsp", "butter", "(unsalted ok)"),
                       ing_tile(tile_render("onion"), "¼", "≈ 35 g", "onion", "peeled, whole")]
        st["ti"] = serif_lines(["What you need"], 86, [CREAM], italic=[True], stroke=5)
        st["sv"] = pill("SERVES 1  ·  + SALT", PXB(34), bg=(40, 22, 18, 215), fg=CREAM)
    a = t - t0; z = 1.0 + 0.05 * a / 5
    bg = st["bg"].resize((int(W * z), int(H * z)), Image.BILINEAR).crop((int(W * (z - 1) / 2), int(H * (z - 1) / 2), int(W * (z - 1) / 2) + W, int(H * (z - 1) / 2) + H))
    im = bg.copy(); im.alpha_composite(TV)
    header(im, t, t0)
    paste_c(im, st["ti"], 540, 310, scale=ease_out_back(a / 0.3))
    paste_c(im, st["sv"], 540, 1000, alpha=ease_out((a - 0.5) / 0.3))
    for i, (x, ta) in enumerate(zip([215, 515, 815], [11.05, 12.75, 14.3])):
        p = ease_out_back((t - ta) / 0.35)
        paste_c(im, st["tiles"][i], x, 650 + (1 - ease_out((t - ta) / 0.35)) * 120, scale=0.7 + 0.3 * p, alpha=clamp((t - ta) / 0.15))
    return im

SALT = [(PCX + random.Random(i).uniform(-140, 140), PCY + random.Random(i + 99).uniform(-140, 140), 17.35 + i * 0.012) for i in range(60)]
def scene_s1(t, k, st):  # 15.5 - 19.7
    t0 = 15.5
    sp = sprites()
    if "m" not in st:
        st["m"] = medallion(1, "Everything in the pan")
        st["salt"] = chip("+ a pinch of salt", size=48, italic=True)
        st["dc"] = chip("DON'T CHOP THE ONION", bg=TRED, fg=CREAM, size=46)
    ps = clamp((t - 15.65) / 0.5)
    qb = drop(t, 16.35); qo = drop(t, 16.85)
    landed_salt = tuple((x, y) for x, y, ts in SALT if t > ts + 0.3)
    def f(tt):
        return pan3d(tt, sauce=ease_out(ps), plums=ease_out(ps), butter=(PCX + 90, PCY - 90, 0, 0) if qb == 0 else None,
                     onion=(PCX - 70, PCY + 50, 1, 0, 0) if qo == 0 else None, salt=landed_salt, bubbles=0)
    im = cached(st, t, f, fps=30 if t < 17.8 else 15)
    if 0 < qb: falling_obj(im, sp["butter"], PCX + 90, PCY - 90, qb)
    if 0 < qo: falling_obj(im, sp["onion"], PCX - 70, PCY + 50, qo)
    O.falling(im, [(x * 1.5, y * 1.5, (ts + 0.3 - t) / 0.3 * 500, "salt") for x, y, ts in SALT if ts < t < ts + 0.3])
    im.alpha_composite(TV)
    header(im, t, t0)
    paste_c(im, st["m"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    if t > 17.3: paste_c(im, st["salt"], 540, 470, scale=ease_out_back((t - 17.3) / 0.3))
    if t > 18.45: paste_c(im, st["dc"], 540, 590, scale=ease_out_back((t - 18.45) / 0.3))
    return im

def dial(frac, label):
    D = Image.new("RGBA", (560, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(D)
    d.rounded_rectangle([0, 0, 559, 149], 75, fill=(40, 22, 18, 225))
    d.ellipse([18, 18, 132, 132], fill=CREAM)
    d.pieslice([24, 24, 126, 126], -90, -90 + 360 * frac, fill=TRED)
    d.text((160, 75), label, font=SERIF(58, "Black"), fill=CREAM, anchor="lm")
    return D

def scene_s2(t, k, st):  # 19.7 - 26.6
    t0 = 19.7
    if "m" not in st:
        st["m"] = medallion(2, "Low & slow, uncovered")
        st["ff"] = serif_lines(["until the butter", "floats free"], 84, [CREAM, (255, 190, 90)], italic=[True, False], stroke=5)
        st["mash"] = chip("mash the big pieces", size=48, italic=True)
    a = t - t0
    melt = clamp((t - 19.9) / 2.4); fat = clamp((t - 21.2) / 2.6)
    ck = 0.15 + 0.45 * clamp(a / 6); chunk = 1 - 0.35 * clamp(a / 5) - 0.3 * clamp((t - 25.0) / 1.2)
    sp = None
    if t > 24.85:
        q = (t - 24.85) / 1.75
        sx = PCX + 70 + 60 * math.sin(q * 7); sy = PCY - 40 + 40 * math.cos(q * 5)
        sp = (sx, sy, math.radians(-60), abs(math.sin(q * 9)))
    bob = 4 * math.sin(t * 2.2)
    pl = 1 - 0.45 * clamp(a / 5.0) - 0.55 * clamp((t - 24.9) / 1.4)
    def f(tt):
        return pan3d(tt, fat=fat, chunk=chunk, bubbles=1.0, plums=pl, butter=(PCX + 90, PCY - 90, melt, 0) if melt < 0.98 else None,
                     onion=(PCX - 70, PCY + 50 + bob, 1, ck, 0), spoon=sp)
    im = cached(st, t, f)
    im.alpha_composite(TV)
    header(im, t, t0)
    paste_c(im, st["m"], 540, 330, scale=ease_out_back(a / 0.3))
    if t > 20.6:
        mins = 30 + 15 * clamp((t - 20.6) / 4)
        paste_c(im, dial(clamp((t - 20.6) / 4) * 0.75 + 0.25, "30–45 MIN"), 540, 470, scale=ease_out_back((t - 20.6) / 0.3))
    if t > 22.05: paste_c(im, st["ff"], 540, 660, scale=ease_out_back((t - 22.05) / 0.35))
    if t > 24.8: paste_c(im, st["mash"], 540, 840, scale=ease_out_back((t - 24.8) / 0.3))
    return im

def scene_s3(t, k, st):  # 26.6 - 31.0
    t0 = 26.6
    if "m" not in st:
        st["m"] = medallion(3, "Onion out, pasta in")
        st["sp"] = chip("+ 100 g spaghetti", size=54)
        st["sp2"] = pill("3.5 oz dry  ·  cooked al dente", PXB(32), bg=(40, 22, 18, 215), fg=CREAM)
        st["toss"] = chip("toss & serve", bg=TRED, fg=CREAM, size=50, italic=True)
    if t < 28.0:
        lift = ease_out(clamp((t - 26.75) / 1.1))
        def f(tt):
            return pan3d(tt, fat=1.0, chunk=0.35, bubbles=0.6, plums=0, onion=(PCX - 70, PCY + 50, 1, 0.6, 0) if lift < 0.02 else None)
        im = cached(st, t, f, fps=30)
        if lift >= 0.02:
            if "on" not in st:
                st["on"] = sprite(lambda h, a, g: O.onion_half(h, a, g, 360, 640, 82, base=1, ang=0.4, cooked=0.6), (270, 550, 450, 730))
            X, Y = (PCX - 70) * 1.5 + lift * 120, (PCY + 50) * 1.5 - lift * 700
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([X - 70 + lift * 90, Y - 40 + lift * 260, X + 70 + lift * 90, Y + 40 + lift * 260], fill=(0, 0, 0, int(140 * (1 - lift))))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16 + lift * 20)))
            paste_c(im, st["on"], X, Y, scale=1 + lift * 0.6, alpha=1 - clamp((lift - 0.8) / 0.2))
    elif t < 29.6:
        if "c" not in st: st["c"] = Clip(S("pixabay_4667"), 0.6, 1.7, cx=0.45, zoom0=1.25, zoom1=1.4)
        im = st["c"].frame()
    else:
        if "c" in st and "cl" not in st: st["c"].close(); st["cl"] = 1
        q = clamp((t - 29.6) / 1.4)
        im = cached(st, t, lambda tt: pan3d(tt, sauce=1 - 0.5 * q, plums=0, chunk=0.3, fat=0.6 * (1 - q), nest=(0.15 + 0.45 * q, int(tt * 6) % 3)))
    im.alpha_composite(TV)
    header(im, t, t0)
    paste_c(im, st["m"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    if t > 29.0:
        paste_c(im, st["sp"], 540, 480, scale=ease_out_back((t - 29.0) / 0.3))
        paste_c(im, st["sp2"], 540, 585, alpha=ease_out((t - 29.2) / 0.3))
    if t > 30.0: paste_c(im, st["toss"], 540, 700, scale=ease_out_back((t - 30.0) / 0.3))
    return im

def scene_tip(t, k, st):  # 31.0 - 33.45
    t0 = 31.0
    if "c" not in st:
        st["c"] = Clip(S("coverr_coverr-a-man-grates-parmesan-cheese-6573"), 2.0, 2.6, cx=0.55, zoom0=1.15, zoom1=1.3)
        st["tp"] = serif_lines(["Tip"], 110, [(255, 190, 90)], italic=[True], stroke=5)
        st["pm"] = chip("grated parmesan, at the table", size=46)
    im = st["c"].frame(); im.alpha_composite(TV)
    header(im, t, t0)
    paste_c(im, st["tp"], 540, 340, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["pm"], 540, 480, scale=ease_out_back((t - t0 - 0.25) / 0.3))
    return im

def scene_outro(t, k, st):  # 33.45 - TOTAL
    t0 = 33.45
    if "card" not in st:
        ic = Image.new("RGBA", (130, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(ic)
        d.ellipse([6, 14, 124, 124], fill=TRED); d.ellipse([28, 36, 60, 60], fill=(240, 110, 90))
        d.polygon([(52, 22), (66, 4), (80, 22), (66, 30)], fill=BASIL)
        st["card"] = end_card("Contains MILK & GLUTEN", "Marcella Hazan", "Essentials of Classic Italian Cooking",
                              ("Solo version: ¼ of the original,", "same tomato : butter : onion ratio"),
                              icon=ic, accent=TRED, bg=CREAM + (250,), brand_font=SERIF(70, "Black"))
    a = t - t0
    im = hero_frame(st, a / 10, 1.0, 1.12, dark=0.45, blur=5)
    paste_c(im, st["card"], 540, 760, scale=0.85 + 0.15 * ease_out_back(a / 0.4), alpha=clamp(a / 0.2))
    return im

for _f in (scene_hook, scene_intro, scene_ing, scene_s1, scene_s2, scene_s3, scene_outro): _f.cheap_skip = True
SCENES = [(0.0, 6.0, scene_hook), (6.0, 10.4, scene_intro), (10.4, 15.5, scene_ing), (15.5, 19.7, scene_s1),
          (19.7, 26.6, scene_s2), (26.6, 31.0, scene_s3), (31.0, 33.45, scene_tip), (33.45, TOTAL, scene_outro)]

if __name__ == "__main__":
    cap = Captions(f"{VD}/words.json", TOTAL, fix={"Hazon's": "Hazan's", "18": "18", "100": "100"}, hl=(255, 190, 90),
                   fnt=PBLK(84))
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render(SCENES, cap, VD, preview={0: [1.0, 3.2, 5.2], 1: [9.8], 2: [14.8], 3: [16.6, 19.0], 4: [21.0, 23.5, 25.9],
                                         5: [27.3, 28.8, 30.5], 6: [32.5], 7: [36.0]})
    else:
        render(SCENES, cap, VD)
        from sk.audio import assemble
        assemble(VD, len(SCENES), TOTAL,
                 pops=[0.05, 1.65, 2.5, 4.9, 9.3, 11.05, 12.75, 14.3, 16.35, 16.85, 17.3, 18.45, 20.6, 22.05, 24.8, 29.0, 30.0, 31.25],
                 whooshes=[3.6, 6.0, 10.4, 15.5, 19.7, 26.6, 28.0, 29.6, 31.0, 33.45], seed=11)
