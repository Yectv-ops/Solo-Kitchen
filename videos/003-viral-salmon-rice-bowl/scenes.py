"""Video 003 – Emily Mariko's viral salmon rice bowl (ice-cube microwave trick), for one.
Style: clean Japanese-minimal. Warm off-white table + rattan placemat + charcoal bowl, coral/charcoal/nori palette,
LEFT-ALIGNED text blocks with big Anton step numbers (01-05), coral-strip quantity cards that stack, motion-graphic
microwave with running timer, own3d "layer reveal" (rice covering salmon, soy staining, sauces drawn on).
No stock footage. Run (repo root): PYTHONPATH=pipeline python3 videos/003-viral-salmon-rice-bowl/scenes.py [preview]"""
import os, sys, math, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../pipeline"))
import numpy as np
from sk.core import *
from sk import own3d as O
from PIL import Image, ImageDraw, ImageFilter
VD = os.path.dirname(os.path.abspath(__file__))
TOTAL = 42.8
CORAL = (255, 112, 84); CHAR = (30, 32, 36); OFF = (250, 247, 240); NORI = (46, 84, 58); SOFT = (120, 118, 112)
BX, BY, BR = 360, 760, 300   # bowl centre/radius (render px)

# ---------------- typography / overlays ----------------
def left_block(lines, sizes, cols, font=ANTON, stroke=8):
    ims = [text_img(l, font(s), fill=c, stroke=stroke, sfill=CHAR) for l, s, c in zip(lines, sizes, cols)]
    w = max(i.width for i in ims); h = sum(i.height - 30 for i in ims) + 30
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims: c.alpha_composite(i, (0, y)); y += i.height - 30
    return c

def paste_l(base, im, x, cy, scale=1.0, alpha=1.0):
    """paste with LEFT edge at x (scale around left-centre)."""
    if scale <= 0.01: return
    w = im.width * scale
    paste_c(base, im, x + w / 2, cy, scale=scale, alpha=alpha)

def step_head(n, word):
    num = text_img(f"{n:02d}", ANTON(150), fill=CORAL, stroke=8, sfill=CHAR)
    wd = text_img(word, ANTON(84), fill=OFF, stroke=8, sfill=CHAR)
    c = Image.new("RGBA", (num.width + wd.width - 10, max(num.height, wd.height)), (0, 0, 0, 0))
    c.alpha_composite(num, (0, 0)); c.alpha_composite(wd, (num.width - 30, num.height - wd.height - 18))
    return c

def qcard(q, alt, name, w=700):
    c = Image.new("RGBA", (w + 20, 132), (0, 0, 0, 0))
    sh = rrect((w, 116), 22, (0, 0, 0, 110)).filter(ImageFilter.GaussianBlur(8)); c.alpha_composite(sh, (10, 12))
    c.alpha_composite(rrect((w, 116), 22, OFF + (248,)))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 22, 115], 10, fill=CORAL)
    fq = ANTON(64); d.text((44, 58), q, font=fq, fill=CHAR, anchor="lm")
    qx = 44 + fq.getlength(q) + 22
    d.text((qx, 36), alt, font=PSB(28), fill=SOFT, anchor="lm")
    fn = PXB(38)
    while fn.getlength(name) > w - qx - 20 and fn.size > 24: fn = PXB(fn.size - 2)
    d.text((qx, 80), name, font=fn, fill=CHAR, anchor="lm")
    return c

def tag(txt, bg=CHAR, fg=OFF, size=38):
    return pill(txt, PXB(size), bg=bg + (235,), fg=fg, padx=28, pady=12)

def progress(base, n):
    for i in range(5):
        x = 860 + i * 26; col = CORAL if i < n else (255, 255, 255)
        a = 255 if i < n else 120
        ImageDraw.Draw(base).ellipse([x - 8, 205, x + 8, 221], fill=col + (a,))

def brand(base, t, t0):
    if "BRP" not in globals():
        globals()["BRP"] = pill("SOLO KITCHEN · VIRAL FOR ONE", PXB(28), bg=(30, 32, 36, 200), fg=OFF, padx=24, pady=8)
    paste_l(base, BRP, 70, 213, alpha=ease_out((t - t0) / 0.3))

def vig_soft():
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip(1 - y / 0.33, 0, 1) * 0.5 + np.clip((y - 0.64) / 0.36, 0, 1) * 0.5
    im = Image.new("RGBA", (W, H), (20, 18, 16, 0)); im.putalpha(Image.fromarray((np.repeat(a, W, 1) * 255).astype(np.uint8)))
    return im
SV = vig_soft()

def steam(im, t, strength=1.0, cy=1140):
    O.steam(im, t, 540, cy, strength)

# ---------------- own 3D layers ----------------
_BASE = None
def table_bowl():
    global _BASE
    if _BASE is None:
        H_, A_, G_ = O.surface_plain()
        O.placemat(H_, A_, G_, BX, BY, 350)
        rin, fl = O.bowl(H_, A_, G_, BX, BY, BR, col=(46, 48, 54), inner=(58, 60, 66))
        _BASE = (H_, A_, G_, rin, fl)
    H_, A_, G_, rin, fl = _BASE
    return H_.copy(), A_.copy(), G_.copy(), rin, fl

LAY = {}
def layers():
    if LAY: return LAY
    H_, A_, G_, rin, fl = table_bowl(); LAY["empty"] = (H_, A_, G_)
    H_, A_, G_, rin, fl = table_bowl(); O.salmon_flakes(H_, A_, G_, BX, BY, 150, fl + 4); LAY["salmon"] = (H_, A_, G_)
    H_, A_, G_, rin, fl = table_bowl(); O.rice_mound(H_, A_, G_, BX, BY, rin - 8, fl + 6, dome=26); LAY["rice"] = (H_, A_, G_)
    H_, A_, G_, rin, fl = table_bowl()
    O.rice_mound(H_, A_, G_, BX, BY, rin - 8, fl + 6, dome=26, tint=((200, 140, 80), 0.2), seed=11)
    O.salmon_flakes(H_, A_, G_, BX - 10, BY + 10, 190, fl + 28, n=24, seed=3, s=0.85)
    LAY["mixed"] = (H_, A_, G_)
    LAY["fl"] = fl; LAY["rin"] = rin
    return LAY

def compose(state, extra=None, shin=50):
    H_, A_, G_ = [a.copy() for a in layers()[state]]
    if extra: extra(H_, A_, G_)
    return O.to_full(O.shade(H_, A_, G_, shininess=shin), grade=(1.02, 1.0, 0.98))

def reveal(s1, s2, r, extra=None, jitter=0.12, seed=1):
    """blend layer s2 over s1 inside radius r (render px) with organic edge."""
    L = layers(); a1 = L[s1]; a2 = L[s2]
    d = np.sqrt((O.XX - BX) ** 2 + (O.YY - BY) ** 2) * (1 + jitter * O.noise(seed, 8))
    m = d < r
    H_ = np.where(m, a2[0], a1[0]); A_ = np.where(m[..., None], a2[1], a1[1]); G_ = np.where(m, a2[2], a1[2])
    H_, A_, G_ = H_.copy(), A_.copy(), G_.copy()
    if extra: extra(H_, A_, G_)
    return O.to_full(O.shade(H_, A_, G_, shininess=50), grade=(1.02, 1.0, 0.98))

MAYO = O.zigzag(BX - 10, BY + 30, 400, 90, n=9, ang=-0.6)
SRI = O.zigzag(BX, BY + 60, 380, 70, n=11, ang=-0.6, seed=2)
def toppings(H_, A_, G_, mayo=1.0, sri=1.0, avo=1.0, nori=0.0, ice=None):
    fl = layers()["fl"]
    if avo > 0.01:
        O.avocado_fan(H_, A_, G_, BX + 20 + (1 - avo) * 500, BY - 150, fl + 30, n=6, L=180, Wd=50, spread=0.15)
    if mayo > 0.01: O.tube(H_, A_, G_, O.partial(MAYO, mayo), 13, fl + 46, (250, 238, 206), g=0.9)
    if sri > 0.01: O.tube(H_, A_, G_, O.partial(SRI, sri), 8, fl + 52, (232, 64, 28), g=1.1)
    if nori > 0.01:
        O.nori_sheet(H_, A_, G_, BX + 250 + (1 - nori) * 400, BY + 380, 160, 210, 0.3, 4, curl=0.5)
        O.nori_sheet(H_, A_, G_, BX - 250 - (1 - nori) * 400, BY + 400, 160, 210, -0.25, 4, curl=0.5)
    if ice: O.ice_cube(H_, A_, G_, *ice)

HERO_P = f"{VD}/hero.png"
def hero_img():
    if not os.path.exists(HERO_P): compose("mixed", lambda h, a, g: toppings(h, a, g, nori=1.0)).save(HERO_P)
    return Image.open(HERO_P).convert("RGBA")

def zoomed(im, z, cx=540, cy=1140):
    if abs(z - 1) < 1e-3: return im.copy()
    w, h = W / z, H / z
    x0 = min(max(0, cx - w / 2), W - w); y0 = min(max(0, cy - h / 2), H - h)
    return im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.BICUBIC)

def cached(st, t, fn, fps=15):
    k = int(t * fps)
    if st.get("_k") != k: st["_k"] = k; st["_im"] = fn(k / fps)
    return st["_im"].copy()

def sprite(fn, box):
    H_, A_, G_ = O.blank(0, (0, 0, 0), 0.0)
    fn(H_, A_, G_)
    rgb = O.shade(H_, A_, G_, shininess=60)
    m = (H_ > 0.5).astype(np.uint8) * 255
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA"); im.putalpha(Image.fromarray(m).filter(ImageFilter.GaussianBlur(0.8)))
    im = im.crop(box); return im.resize((int(im.width * 1.5), int(im.height * 1.5)), Image.LANCZOS)

def falling_obj(im, icon, X, Y, q, rise=320):
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([X - 70 + q * 60, Y - 45 + q * 70, X + 70 + q * 60, Y + 45 + q * 70], fill=(0, 0, 0, int(120 * (1 - q * 0.6))))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14 + q * 20)))
    paste_c(im, icon, X, Y - q * rise, scale=1.0 + q * 0.5)

SPR = {}
def sprites():
    if not SPR:
        SPR["ice"] = sprite(lambda h, a, g: (a.__setitem__(slice(None), 120), O.ice_cube(h, a, g, 360, 640, 96, 1)), (290, 570, 430, 710))
        SPR["ice_s"] = sprite(lambda h, a, g: (a.__setitem__(slice(None), 120), O.ice_cube(h, a, g, 360, 640, 96, 1, melt=0.7)), (290, 570, 430, 710))
        r = random.Random(4); fl = []
        for i in range(7):
            def mk(h, a, g, i=i): O.salmon_flakes(h, a, g, 360, 640, 6, 1, n=1, seed=40 + i)
            fl.append(sprite(mk, (300, 580, 420, 700)))
        SPR["flakes"] = fl
    return SPR

FL_T = [9.05 + i * 0.22 for i in range(7)]
FL_P = [(BX + math.cos(i * 2.1) * 110 * (0.4 + (i % 3) * 0.3), BY + math.sin(i * 2.1) * 110 * (0.4 + (i % 3) * 0.3)) for i in range(7)]

# ---------------- scenes ----------------
def scene_hook(t, k, st):  # 0 - 5.9
    if "t1" not in st:
        st["t1"] = left_block(["1 ICE CUBE"], [190], [CORAL])
        st["t2"] = left_block(["= FLUFFY", "LEFTOVER RICE"], [96, 96], [OFF, OFF])
        st["t3"] = left_block(["THE SALMON BOWL", "THAT BROKE", "TIKTOK"], [104, 104, 150], [OFF, OFF, CORAL])
        st["ice"] = compose("rice", lambda h, a, g: O.ice_cube(h, a, g, BX + 10, BY - 5, 96, layers()["fl"] + 30))
    if t < 3.3:
        im = zoomed(st["ice"], 1.9 - 0.35 * ease_out(t / 3.3), cx=555, cy=1132)
        steam(im, t * 1.3, 0.9, cy=1100)
        im.alpha_composite(SV)
        paste_l(im, st["t1"], 60, 400, scale=ease_out_back(t / 0.3))
        paste_l(im, st["t2"], 70, 600, scale=ease_out_back((t - 1.0) / 0.3))
        # arrow to the cube
        if t > 0.45:
            p = ease_out((t - 0.45) / 0.3); d = ImageDraw.Draw(im)
            x0, y0, x1, y1 = 800, 690, 660, 880
            xe, ye = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
            d.line([(x0, y0), (xe, ye)], fill=CORAL, width=16)
            if p > 0.95:
                ux, uy = (x1 - x0), (y1 - y0); L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
                d.polygon([(x1 + ux * 40, y1 + uy * 40), (x1 - uy * 30, y1 + ux * 30), (x1 + uy * 30, y1 - ux * 30)], fill=CORAL)
    else:
        if "hero" not in st: st["hero"] = hero_img()
        a = t - 3.3
        im = zoomed(st["hero"], 1.35 - 0.25 * ease_out(a / 2.6))
        im.alpha_composite(SV)
        paste_l(im, st["t3"], 60, 520, scale=ease_out_back(a / 0.35))
    return im

def scene_intro(t, k, st):  # 5.9 - 8.6
    t0 = 5.9
    if "hero" not in st:
        st["hero"] = hero_img()
        st["a"] = left_block(["EMILY MARIKO'S", "VIRAL LUNCH"], [100, 100], [OFF, CORAL])
        st["b"] = tag("MADE FOR ONE  ·  5 MIN", bg=CORAL, fg=CHAR, size=40)
    a = t - t0
    im = zoomed(st["hero"], 1.1 + 0.06 * a / 2.7)
    steam(im, t, 0.5)
    im.alpha_composite(SV)
    brand(im, t, t0)
    paste_l(im, st["a"], 60, 430, scale=ease_out_back(a / 0.35))
    paste_l(im, st["b"], 70, 640, scale=ease_out_back((t - 7.7) / 0.3))
    return im

def scene_s1(t, k, st):  # 8.6 - 14.5
    t0 = 8.6
    sp = sprites()
    if "h" not in st:
        st["h"] = step_head(1, "FLAKE & LAYER")
        st["c1"] = qcard("55 g", "2 oz", "cooked salmon, flaked")
        st["c2"] = qcard("160 g", "1 cup", "cold cooked rice")
    landed = sum(1 for x in FL_T if t >= x)
    if t < 12.4:
        def f(tt):
            def ex(h, a, g):
                fl = layers()["fl"]
                r = random.Random(0)
                for i in range(landed):
                    O.salmon_flakes(h, a, g, FL_P[i][0], FL_P[i][1], 6, fl + 4, n=1, seed=40 + i)
            return compose("empty", ex)
        im = cached(st, t, f, fps=30)
        for i, te in enumerate(FL_T):
            if te - 0.35 < t < te: falling_obj(im, sp["flakes"][i], FL_P[i][0] * 1.5, FL_P[i][1] * 1.5, (te - t) / 0.35)
    else:
        q = ease_out(clamp((t - 12.4) / 1.5))
        im = cached(st, t, lambda tt: reveal("salmon", "rice", 20 + q * 300, seed=3))
        # falling grains
        rng = random.Random(int(t * 30)); d = ImageDraw.Draw(im)
        if t < 13.9:
            for i in range(60):
                x = 540 + rng.gauss(0, 120); y = 1140 + rng.gauss(0, 120) - rng.uniform(0, 400)
                d.ellipse([x - 5, y - 2, x + 5, y + 2], fill=(252, 250, 244))
    im.alpha_composite(SV)
    brand(im, t, t0); progress(im, 1)
    paste_l(im, st["h"], 50, 360, scale=ease_out_back((t - t0) / 0.3))
    if t > 9.0: paste_l(im, st["c1"], 60, 540, scale=ease_out_back((t - 9.0) / 0.3))
    if t > 12.5: paste_l(im, st["c2"], 60, 680, scale=ease_out_back((t - 12.5) / 0.3))
    return im

def microwave(t, frac, label):
    """Motion-graphic microwave: off-white body, glowing window with the bowl turning, digital timer."""
    if "MW" not in globals():
        bg = np.zeros((H, W, 3), np.float32)
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt((xx - 540) ** 2 + (yy - 1100) ** 2) / 1300
        bg[:] = (np.array(CORAL) * (1 - r[..., None]) * 0.85 + np.array(CHAR) * r[..., None])
        globals()["MW"] = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
        bowl = compose("rice", lambda h, a, g: (O.ice_cube(h, a, g, BX + 10, BY - 5, 96, layers()["fl"] + 30), O.parchment(h, a, g, BX, BY, 600, layers()["fl"] + 40, cover=1, alpha=0.86))).crop((540 - 470, 1140 - 470, 540 + 470, 1140 + 470)).resize((330, 330), Image.LANCZOS)
        m = Image.new("L", bowl.size, 0); ImageDraw.Draw(m).ellipse([10, 10, 320, 320], fill=255); bowl.putalpha(m)
        globals()["MWB"] = bowl
    im = MW.copy(); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 90, 900, 990, 1540
    sh = rrect((x1 - x0, y1 - y0), 60, (0, 0, 0, 140)).filter(ImageFilter.GaussianBlur(26)); im.alpha_composite(sh, (x0 + 10, y0 + 30))
    body = rrect((x1 - x0, y1 - y0), 60, (246, 242, 234, 255)); im.alpha_composite(body, (x0, y0))
    d.rounded_rectangle([x0 + 40, y0 + 50, x0 + 640, y1 - 50], 36, fill=(24, 22, 22))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    pul = 0.8 + 0.2 * math.sin(t * 8)
    gd.rounded_rectangle([x0 + 60, y0 + 70, x0 + 620, y1 - 70], 30, fill=(255, 196, 90, int(170 * pul)))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    # turning bowl (squashed ellipse = seen through door)
    b = MWB.rotate(-t * 70, Image.BICUBIC).resize((330, 170), Image.LANCZOS)
    im.alpha_composite(b, (x0 + 175, y0 + 300))
    # door glass reflection
    ref = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ref).polygon([(x0 + 80, y0 + 70), (x0 + 260, y0 + 70), (x0 + 120, y1 - 70), (x0 + 60, y1 - 70)], fill=(255, 255, 255, 40))
    im.alpha_composite(ref)
    d.rounded_rectangle([x0 + 690, y0 + 60, x1 - 40, y0 + 200], 20, fill=(24, 22, 22))
    secs = int(frac * 90); txt = f"{secs // 60}:{secs % 60:02d}"
    d.text(((x0 + 690 + x1 - 40) / 2, y0 + 130), txt, font=ANTON(92), fill=CORAL, anchor="mm")
    for i in range(3):
        for j in range(2):
            cx_, cy_ = x0 + 735 + j * 110, y0 + 270 + i * 100
            d.ellipse([cx_ - 32, cy_ - 32, cx_ + 32, cy_ + 32], fill=(222, 216, 206))
    d.rounded_rectangle([x0 + 700, y1 - 120, x1 - 50, y1 - 60], 26, fill=CORAL)
    d.text(((x0 + 700 + x1 - 50) / 2, y1 - 90), "START", font=PXB(30), fill=OFF, anchor="mm")
    return im

def scene_s2(t, k, st):  # 14.5 - 20.5
    t0 = 14.5
    sp = sprites(); fl = layers()["fl"]
    if "h" not in st:
        st["h"] = step_head(2, "ICE, COVER, ZAP")
        st["c1"] = qcard("1", "cube", "ice, right in the middle")
        st["c2"] = tag("COVER WITH PARCHMENT", size=40)
        st["c3"] = qcard("1–1½", "min", "microwave, covered")
    if t < 17.9:
        q = drop(t, 15.25)
        cov = ease_out(clamp((t - 16.55) / 0.55))
        def f(tt):
            def ex(h, a, g):
                if q == 0: O.ice_cube(h, a, g, BX + 10, BY - 5, 96, fl + 30)
                if cov > 0: O.parchment(h, a, g, BX, BY, 600, fl + 40, cover=cov, alpha=0.86)
            return compose("rice", ex)
        im = cached(st, t, f, fps=30 if t < 17.2 else 15)
        if 0 < q: falling_obj(im, sp["ice"], (BX + 10) * 1.5, (BY - 5) * 1.5, q)
    else:
        a = t - 17.9
        im = microwave(t, clamp((t - 18.1) / 2.2), "")
    im.alpha_composite(SV)
    brand(im, t, t0); progress(im, 2)
    paste_l(im, st["h"], 50, 360, scale=ease_out_back((t - t0) / 0.3))
    if t > 15.0: paste_l(im, st["c1"], 60, 540, scale=ease_out_back((t - 15.0) / 0.3))
    if t > 16.5: paste_l(im, st["c2"], 70, 665, scale=ease_out_back((t - 16.5) / 0.3))
    if t > 18.6: paste_l(im, st["c3"], 60, 780, scale=ease_out_back((t - 18.6) / 0.3))
    return im

def drop(t, te, dur=0.35):
    if t < te - dur: return -1
    if t >= te: return 0
    return (te - t) / dur

def scene_s3(t, k, st):  # 20.5 - 23.9
    t0 = 20.5
    sp = sprites(); fl = layers()["fl"]
    if "h" not in st:
        st["h"] = step_head(3, "STEAM MAGIC")
        st["c1"] = left_block(["ICE MELTS", "→ STEAM"], [92, 92], [OFF, CORAL])
        st["c2"] = tag("REMOVE WHAT'S LEFT OF THE CUBE", size=36)
    cov = 1 - ease_out(clamp((t - 20.55) / 0.5))
    out = clamp((t - 22.25) / 0.7)
    def f(tt):
        def ex(h, a, g):
            if out <= 0: O.ice_cube(h, a, g, BX + 10, BY - 5, 96, fl + 30, melt=0.7)
            if cov > 0: O.parchment(h, a, g, BX, BY, 600, fl + 40, cover=cov, alpha=0.86)
        return compose("rice", ex)
    im = cached(st, t, f, fps=30 if t < 21.2 or 22.2 < t < 23.0 else 15)
    steam(im, t * 1.2, 1.2 * (1 - cov), cy=1100)
    if out > 0: falling_obj(im, sp["ice_s"], (BX + 10) * 1.5 + out * 200, (BY - 5) * 1.5, out, rise=700)
    im.alpha_composite(SV)
    brand(im, t, t0); progress(im, 3)
    paste_l(im, st["h"], 50, 360, scale=ease_out_back((t - t0) / 0.3))
    if t > 20.6: paste_l(im, st["c1"], 60, 570, scale=ease_out_back((t - 20.6) / 0.3))
    if t > 22.2: paste_l(im, st["c2"], 70, 760, scale=ease_out_back((t - 22.2) / 0.3))
    return im

def scene_s4(t, k, st):  # 23.9 - 27.0
    t0 = 23.9
    if "h" not in st:
        st["h"] = step_head(4, "SOY & MIX")
        st["c1"] = qcard("1 tbsp", "15 ml", "soy sauce")
        st["c2"] = tag("MIX IT ALL UP", bg=CORAL, fg=CHAR, size=44)
    soy = clamp((t - 24.4) / 1.4)
    if t < 26.0:
        def f(tt):
            def ex(h, a, g):
                d = np.sqrt((O.XX - BX - 20) ** 2 + (O.YY - BY + 10) ** 2) * (1 + 0.25 * O.noise(7, 6))
                m = d < 40 + 170 * soy
                a[m] = a[m] * 0.55 + np.array([110, 62, 30], np.float32) * 0.45
                g[m] = 1.2
            return compose("rice", ex)
        im = cached(st, t, f)
        if 24.3 < t < 25.9:  # pouring stream
            d = ImageDraw.Draw(im)
            wob = math.sin(t * 20) * 4
            d.line([(560 + wob, 300), (570, 1125)], fill=(70, 36, 18, 255), width=14)
            d.line([(556 + wob, 300), (566, 1125)], fill=(150, 90, 50, 255), width=4)
    else:
        q = clamp((t - 26.0) / 0.5)
        if "mx" not in st: st["mx"] = compose("mixed")
        if "pre" not in st: st["pre"] = st["_im"].copy()
        im = Image.blend(st["pre"], st["mx"], q)
        # stirring chopsticks swirl hint
        d = ImageDraw.Draw(im); a = t * 9
        x, y = 540 + math.cos(a) * 120, 1140 + math.sin(a) * 90
        d.line([(x, y), (x + 260, y - 520)], fill=(196, 160, 110), width=16)
        d.line([(x + 30, y + 6), (x + 300, y - 505)], fill=(196, 160, 110), width=16)
    im.alpha_composite(SV)
    brand(im, t, t0); progress(im, 4)
    paste_l(im, st["h"], 50, 360, scale=ease_out_back((t - t0) / 0.3))
    if t > 24.3: paste_l(im, st["c1"], 60, 540, scale=ease_out_back((t - 24.3) / 0.3))
    if t > 26.05: paste_l(im, st["c2"], 70, 670, scale=ease_out_back((t - 26.05) / 0.3))
    return im

def scene_s5(t, k, st):  # 27.0 - 32.5
    t0 = 27.0
    if "h" not in st:
        st["h"] = step_head(5, "TOP IT")
        st["c1"] = qcard("1 tbsp", "14 g", "Kewpie mayo")
        st["c2"] = qcard("1 tsp", "6 g", "sriracha  (optional)")
        st["c3"] = qcard("½", "≈ 70 g", "avocado, sliced")
    mayo = clamp((t - 28.15) / 0.9); sri = clamp((t - 29.95) / 0.8); avo = ease_out(clamp((t - 31.2) / 0.6))
    im = cached(st, t, lambda tt: compose("mixed", lambda h, a, g: toppings(h, a, g, mayo, sri, avo)), fps=30 if t < 31.9 else 15)
    im.alpha_composite(SV)
    brand(im, t, t0); progress(im, 5)
    paste_l(im, st["h"], 50, 360, scale=ease_out_back((t - t0) / 0.3))
    if t > 28.1: paste_l(im, st["c1"], 60, 530, scale=ease_out_back((t - 28.1) / 0.3))
    if t > 29.5: paste_l(im, st["c2"], 60, 665, scale=ease_out_back((t - 29.5) / 0.3))
    if t > 31.2: paste_l(im, st["c3"], 60, 800, scale=ease_out_back((t - 31.2) / 0.3))
    return im

def scene_tip(t, k, st):  # 32.5 - 34.9
    t0 = 32.5
    if "h" not in st:
        st["h"] = left_block(["TIP"], [150], [CORAL])
        st["c1"] = left_block(["SCOOP IT UP WITH", "ROASTED SEAWEED"], [84, 84], [OFF, OFF])
        st["c2"] = tag("SEAWEED SNACKS MAY CONTAIN SESAME", size=32)
    nori = ease_out(clamp((t - 32.6) / 0.7))
    im = cached(st, t, lambda tt: compose("mixed", lambda h, a, g: toppings(h, a, g, nori=nori)), fps=30 if t < 33.4 else 15)
    im.alpha_composite(SV)
    brand(im, t, t0)
    paste_l(im, st["h"], 60, 380, scale=ease_out_back((t - t0) / 0.3))
    paste_l(im, st["c1"], 60, 570, scale=ease_out_back((t - t0 - 0.2) / 0.3))
    if t > 33.6: paste_l(im, st["c2"], 70, 740, scale=ease_out_back((t - 33.6) / 0.3))
    return im

def scene_outro(t, k, st):  # 34.9 - TOTAL
    t0 = 34.9
    if "card" not in st:
        st["hero"] = hero_img()
        ic = Image.new("RGBA", (130, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(ic)
        d.ellipse([6, 10, 124, 128], fill=CHAR); d.ellipse([22, 26, 108, 112], fill=OFF)
        d.ellipse([40, 44, 80, 84], fill=CORAL); d.ellipse([66, 60, 96, 86], fill=(120, 168, 60))
        st["card"] = end_card("FISH, SOY, EGG, WHEAT", "I Am a Food Blog", "iamafoodblog.com",
                              ("Viral bowl by Emily Mariko (TikTok).", "Seaweed snacks may contain sesame."),
                              icon=ic, accent=CORAL, bg=OFF + (250,), allergen_bg=(255, 228, 218))
    a = t - t0
    im = zoomed(st["hero"], 1.05 + 0.1 * a / 8).filter(ImageFilter.GaussianBlur(5))
    im = Image.alpha_composite(im, Image.new("RGBA", im.size, (0, 0, 0, 110)))
    paste_c(im, st["card"], 540, 760, scale=0.85 + 0.15 * ease_out_back(a / 0.4), alpha=clamp(a / 0.2))
    return im

for _f in (scene_hook, scene_intro, scene_s1, scene_s2, scene_s3, scene_s4, scene_s5, scene_tip, scene_outro): _f.cheap_skip = True
SCENES = [(0.0, 5.9, scene_hook), (5.9, 8.6, scene_intro), (8.6, 14.5, scene_s1), (14.5, 20.5, scene_s2),
          (20.5, 23.9, scene_s3), (23.9, 27.0, scene_s4), (27.0, 32.5, scene_s5), (32.5, 34.9, scene_tip),
          (34.9, TOTAL, scene_outro)]

if __name__ == "__main__":
    cap = Captions(f"{VD}/words.json", TOTAL, fix={"Kewpie": "Kewpie"}, hl=CORAL, fnt=PBLK(84))
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render(SCENES, cap, VD, preview={0: [1.5, 4.5], 1: [7.9], 2: [9.6, 13.0, 14.0], 3: [15.1, 16.9, 19.5], 4: [21.0, 22.6],
                                         5: [25.0, 26.6], 6: [28.6, 31.8], 7: [34.0], 8: [37.0]})
    else:
        render(SCENES, cap, VD)
        from sk.audio import assemble
        assemble(VD, len(SCENES), TOTAL,
                 pops=[0.05, 1.0, 3.3, 7.7, 9.0, 12.5, 15.0, 15.25, 16.5, 18.6, 20.6, 22.2, 24.3, 26.05, 28.1, 29.5, 31.2, 33.6],
                 whooshes=[3.3, 5.9, 8.6, 14.5, 17.9, 20.5, 23.9, 27.0, 32.5, 34.9], seed=14)
