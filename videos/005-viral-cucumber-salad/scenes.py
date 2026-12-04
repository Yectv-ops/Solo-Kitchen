"""Video 005 – Logan Moffitt's viral cucumber salad (shaken in a quart deli container), for one.
Style: "deli diagram". Dark slate-green linen, clear deli container top-down (own3d: supersampled cucumber slices,
mandoline, sauce coating, sesame, scallion rings, chili oil), tall Bebas Neue type, lime/ink palette.
Layout: hook = three counter tiles (1 / 1 / 5) over the hero; ingredients as left-column CALLOUT labels with lime
leader lines that point to where each one lands; flat side-view motion graphic for the shake. Stated hook (A/B: B).
No stock footage. Run (repo root): PYTHONPATH=pipeline python3 videos/005-viral-cucumber-salad/scenes.py [preview|srt]"""
import os, sys, math, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../pipeline"))
import numpy as np
from sk.core import *
from sk import own3d as O
from PIL import Image, ImageDraw, ImageFilter
VD = os.path.dirname(os.path.abspath(__file__))
TOTAL = 46.6
INK = (18, 26, 20); LIME = (186, 232, 90); GREEN = (52, 120, 58); MINT = (226, 244, 220); CHILI = (214, 56, 36)
SOY = (96, 52, 22); FISH = (170, 110, 40); SESOIL = (200, 140, 40)
CX, CY, R = 360, 790, 250
FCX, FCY, FR = CX * 1.5, CY * 1.5, R * 1.5

# ======================= typography =======================
def bb(lines, sizes, cols, stroke=8, align="c"):
    ims = [text_img(l, BEBAS(s), fill=c, stroke=stroke, sfill=INK) for l, s, c in zip(lines, sizes, cols)]
    w = max(i.width for i in ims); h = sum(i.height - 30 for i in ims) + 30
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims:
        c.alpha_composite(i, ((w - i.width) // 2 if align == "c" else 0, y)); y += i.height - 30
    return c

def callout(q, name, sub, w=560, accent=LIME):
    c = Image.new("RGBA", (w + 14, 120), (0, 0, 0, 0))
    c.alpha_composite(rrect((w, 104), 18, (0, 0, 0, 120)).filter(ImageFilter.GaussianBlur(7)), (7, 10))
    c.alpha_composite(rrect((w, 104), 18, MINT + (248,)))
    d = ImageDraw.Draw(c)
    fq = BEBAS(70); qw = max(118, int(fq.getlength(q)) + 34)
    d.rounded_rectangle([0, 0, qw, 103], 18, fill=accent); d.rectangle([qw - 18, 0, qw, 103], fill=accent)
    d.text((qw / 2, 54), q, font=fq, fill=INK, anchor="mm")
    fn = BEBAS(52)
    while fn.getlength(name) > w - qw - 30 and fn.size > 30: fn = BEBAS(fn.size - 2)
    d.text((qw + 18, 34), name, font=fn, fill=INK, anchor="lm")
    d.text((qw + 20, 78), sub, font=PSB(27), fill=(70, 96, 72), anchor="lm")
    c.anchor_x = w  # right edge for leader line
    return c

def tagb(txt, bg=INK, fg=LIME, size=50):
    return pill(txt, BEBAS(size), bg=bg + (238,), fg=fg, padx=30, pady=6)

def brand(im, t, t0):
    if "BRP" not in globals(): globals()["BRP"] = pill("SOLO KITCHEN · VIRAL FOR ONE", BEBAS(34), bg=INK + (210,), fg=LIME, padx=22, pady=4)
    paste_c(im, BRP, 540, 200, alpha=clamp((t - t0) / 0.3))

def pop(t, t0, d=0.28): return ease_out_back((t - t0) / d) if t > t0 else 0

def leader(im, x0, y0, x1, y1, p, col=LIME):
    """animated leader line from the label (x0,y0) to the target (x1,y1) with an elbow."""
    if p <= 0: return
    d = ImageDraw.Draw(im)
    ex, ey = x0 + 40, y0
    pts = [(x0, y0), (ex, ey), (x1, y1)]
    L1 = 40; L2 = math.hypot(x1 - ex, y1 - ey); tot = (L1 + L2) * clamp(p)
    if tot <= L1: d.line([(x0, y0), (x0 + tot, y0)], fill=INK, width=12); d.line([(x0, y0), (x0 + tot, y0)], fill=col, width=6); return
    f = (tot - L1) / max(L2, 1); xe, ye = ex + (x1 - ex) * f, ey + (y1 - ey) * f
    d.line([(x0, y0), (ex, ey), (xe, ye)], fill=INK, width=12, joint="curve"); d.line([(x0, y0), (ex, ey), (xe, ye)], fill=col, width=6, joint="curve")
    if p >= 1:
        d.ellipse([x1 - 15, y1 - 15, x1 + 15, y1 + 15], fill=INK); d.ellipse([x1 - 10, y1 - 10, x1 + 10, y1 + 10], fill=col)

ROWS = [330, 458, 586, 714]
def show_callouts(im, t, items):
    """items: [(t_in, callout_img, (tx, ty) full-res target)]"""
    for i, (ti, img, tgt) in enumerate(items):
        if t <= ti: continue
        y = ROWS[i]
        paste_c(im, img, 60 + img.width / 2, y, scale=pop(t, ti))
        if tgt is not None: leader(im, 60 + img.anchor_x, y, tgt[0], tgt[1], (t - ti - 0.15) / 0.35)

def vig():
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip(1 - y / 0.42, 0, 1) * 0.5 + np.clip((y - 0.72) / 0.28, 0, 1) * 0.4
    im = Image.new("RGBA", (W, H), INK + (0,)); im.putalpha(Image.fromarray((np.repeat(a, W, 1) * 255).astype(np.uint8)))
    return im
SV = vig()

# ======================= own3d =======================
_B = {}
def table():
    if "t" not in _B:
        H_, A_, G_ = O.surface_linen(col=(44, 56, 50)); fl = O.deli_container(H_, A_, G_, CX, CY, R)
        _B["t"] = (H_, A_, G_, fl)
    H_, A_, G_, fl = _B["t"]; return H_.copy(), A_.copy(), G_.copy(), fl

NSL = 64
def pile(n, seed=1):
    key = ("p", n, seed)
    if key not in _B:
        H_, A_, G_, fl = table(); O.slice_pile(H_, A_, G_, CX, CY, R, fl, n, seed=seed); _B[key] = (H_, A_, G_, fl)
    H_, A_, G_, fl = _B[key]; return H_.copy(), A_.copy(), G_.copy(), fl

def shade(H_, A_, G_): return O.to_full(O.shade(H_, A_, G_, shininess=70), grade=(1.0, 1.03, 0.98))

GARLIC = [(CX - 60, CY - 40), (CX + 30, CY + 20), (CX + 80, CY - 90), (CX - 20, CY + 100), (CX - 110, CY + 40)]
def dressed(soy=1.0, fish=1.0, oil=1.0, sugar=1.0, msg=1.0, garlic=1.0, scal=1.0, seed=1):
    H_, A_, G_, fl = pile(NSL, seed)
    if soy > 0: O.coat(H_, A_, G_, CX + 20, CY - 10, R, SOY, 1.0 * soy, seed=21)
    if fish > 0: O.coat(H_, A_, G_, CX - 40, CY + 30, R * 0.8, FISH, 0.35 * fish, seed=22)
    if oil > 0: O.sprinkle(H_, A_, G_, CX + 10, CY, R * 0.55 * oil + 5, int(40 * oil), SESOIL, size=(5, 10), seed=23, h=0.6, g=3.0, shape="blob")
    if sugar > 0: O.sprinkle(H_, A_, G_, CX - 20, CY - 30, R * 0.5, int(90 * sugar), (252, 252, 250), size=(3, 5), seed=24, h=0.8, g=2.0, shape="blob")
    if msg > 0: O.sprinkle(H_, A_, G_, CX + 50, CY + 40, R * 0.3, int(40 * msg), (255, 255, 255), size=(3, 6), seed=25, h=0.8, g=2.2, shape="blob")
    if garlic > 0:
        for i, (x, y) in enumerate(GARLIC[:max(1, int(round(5 * garlic)))]):
            O.pb_blob(H_, A_, G_, x, y, 13, float(H_[int(y), int(x)]) + 0.5, col=(240, 228, 176), seed=60 + i, h=5, swirl=False)
    if scal > 0: O.scallion_rings(H_, A_, G_, CX, CY, R * 0.78, int(60 * scal), seed=41)
    return H_, A_, G_, fl

def shaken(seeds=1.0, chili=0.0):
    """after shaking: re-tumbled coated slices, garlic/scallion spread through."""
    H_, A_, G_, fl = pile(NSL, 7)
    O.coat(H_, A_, G_, CX, CY, R, SOY, 0.8, seed=27, spread=1.2, gloss=2.4)
    O.coat(H_, A_, G_, CX, CY, R, FISH, 0.2, seed=28, spread=1.2)
    O.scallion_rings(H_, A_, G_, CX, CY, R * 0.8, 60, seed=43)
    O.sprinkle(H_, A_, G_, CX, CY, R * 0.8, 50, SESOIL, size=(5, 9), seed=29, h=0.5, g=3.0, shape="blob")
    if seeds > 0: O.sprinkle(H_, A_, G_, CX, CY, R * 0.82, int(320 * seeds), (238, 220, 178), size=(6, 9), seed=31, g=0.5)
    if chili > 0:
        r = random.Random(5)
        for i in range(int(4 * chili + 0.5)):
            a = r.uniform(0, 6.28); rr = r.uniform(20, 140); x, y = CX + math.cos(a) * rr, CY + math.sin(a) * rr
            pts = [(x + math.cos(a + k * 0.9) * 22 * k / 3, y + math.sin(a + k * 0.9) * 18 * k / 3) for k in range(5)]
            O.drizzle(H_, A_, G_, pts, 22, (226, 84, 30), flakes=30, seed=50 + i, amt=0.42)
    return H_, A_, G_, fl

CACHE = {}
def img(key, fn):
    p = f"{VD}/c_{key}.png"
    if key not in CACHE:
        if not os.path.exists(p): fn().save(p)
        CACHE[key] = Image.open(p).convert("RGBA")
    return CACHE[key].copy()
def hero(): return img("hero", lambda: shade(*shaken(1.0, 1.0)[:3]))

def zoomed(im, z, cx=540, cy=1185):
    if abs(z - 1) < 1e-3: return im.copy()
    w, h = W / z, H / z
    x0 = min(max(0, cx - w / 2), W - w); y0 = min(max(0, cy - h / 2), H - h)
    return im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.BICUBIC)

def cached(st, t, fn, fps=15):
    k = int(t * fps)
    if st.get("_k") != k: st["_k"] = k; st["_im"] = fn()
    return st["_im"].copy()

def pour(im, x, y1, col, t, w=14):
    d = ImageDraw.Draw(im); wob = math.sin(t * 22) * 3
    d.line([(x + wob, 0), (x, y1)], fill=col, width=w)
    d.line([(x + wob - 3, 0), (x - 3, y1)], fill=tuple(min(255, int(c * 1.4) + 20) for c in col), width=3)

# ======================= scenes =======================
def tile(num, word):
    c = Image.new("RGBA", (270, 300), (0, 0, 0, 0))
    c.alpha_composite(rrect((256, 284), 30, (0, 0, 0, 120)).filter(ImageFilter.GaussianBlur(8)), (8, 12))
    c.alpha_composite(rrect((256, 284), 30, INK + (236,)))
    d = ImageDraw.Draw(c)
    d.text((128, 128), num, font=BEBAS(230), fill=LIME, anchor="mm")
    f = BEBAS(56)
    while f.getlength(word) > 230: f = BEBAS(f.size - 2)
    d.text((128, 246), word, font=f, fill=MINT, anchor="mm")
    return c

def scene_hook(t, k, st):  # 0 - 6.0
    if "t1" not in st:
        st["t1"] = tile("1", "CUCUMBER"); st["t2"] = tile("1", "CONTAINER"); st["t3"] = tile("5", "MINUTES")
        st["ban"] = bb(["TIKTOK'S FAVORITE SALAD"], [118], [MINT])
    im = zoomed(hero(), 1.32 - 0.22 * ease_out(t / 6.0))
    im.alpha_composite(SV)
    paste_c(im, st["ban"], 540, 300, scale=1.0 if t < 0.05 else 1.0)
    for x, ti, im_ in [(195, 0.85, st["t1"]), (530, 2.15, st["t2"]), (865, 3.25, st["t3"])]:
        if t > ti: paste_c(im, im_, x, 560, scale=pop(t, ti))
    if t > 4.2:
        d = ImageDraw.Draw(im); p = ease_out((t - 4.2) / 0.4)
        d.rounded_rectangle([540 - 330 * p, 236, 540 + 330 * p, 248], 6, fill=LIME)
    return im

def scene_intro(t, k, st):  # 6.0 - 9.05
    t0 = 6.0
    if "a" not in st:
        st["a"] = bb(["LOGAN MOFFITT'S"], [96], [MINT])
        st["b"] = bb(["VIRAL", "CUCUMBER SALAD"], [190, 150], [LIME, LIME])
        st["c"] = tagb("SERVES 1  ·  NO COOK  ·  5 MIN", size=48)
    a = t - t0
    im = zoomed(hero(), 1.12 + 0.06 * a / 3)
    im.alpha_composite(SV)
    brand(im, t, t0)
    paste_c(im, st["a"], 540, 300, scale=pop(t, t0 + 0.05))
    paste_c(im, st["b"], 540, 500, scale=pop(t, t0 + 0.4))
    paste_c(im, st["c"], 540, 730, scale=pop(t, 7.6))
    return im

S1_T0, S1_T1 = 9.3, 14.7
def scene_s1(t, k, st):  # 9.05 - 15.05
    t0 = 9.05
    if "c1" not in st:
        st["c1"] = callout("1", "ENGLISH CUCUMBER", "≈ 350 g, sliced thin")
        st["c2"] = callout("1 QT", "DELI CONTAINER", "quart = about 1 liter, with lid")
        st["c3"] = tagb("USE THE HAND GUARD!", bg=CHILI, fg=(255, 255, 255), size=80)
    q = clamp((t - S1_T0) / (S1_T1 - S1_T0))
    n = int(NSL * q)
    stroke = (t * 2.2) % 1  # back-and-forth slicing strokes
    off = (math.sin(stroke * math.pi) * 70)
    def f():
        H_, A_, G_, fl = table()
        if n > 0: O.slice_pile(H_, A_, G_, CX, CY, R, fl, n, seed=1)
        bx, by = O.mandoline(H_, A_, G_, CX, CY + 10, 640, 150, 0.0)
        L = 330 * (1 - q) + 70
        O.cucumber_whole(H_, A_, G_, bx + 30 + L + off * 0.3, by + 4, bx + 20 + off * 0.3, by + 4, 66, 58)
        return shade(H_, A_, G_)
    im = cached(st, t, f, fps=15)
    im.alpha_composite(SV)
    brand(im, t, t0)
    show_callouts(im, t, [(9.9, st["c1"], (FCX + 260, FCY + 20)), (11.7, st["c2"], (FCX - FR + 30, FCY - 170))])
    if t > 13.55:
        paste_c(im, st["c3"], 540, ROWS[2] + 10, scale=pop(t, 13.55))
    return im

def scene_s2(t, k, st):  # 15.05 - 21.4
    t0 = 15.05
    if "c1" not in st:
        st["c1"] = callout("1 TBSP", "SOY SAUCE", "15 ml")
        st["c2"] = callout("1 TSP", "FISH SAUCE", "5 ml")
        st["c3"] = callout("½ TSP", "SESAME OIL", "2.5 ml")
    soy = clamp((t - 16.4) / 1.2); fish = clamp((t - 18.4) / 0.9); oil = clamp((t - 20.4) / 0.6)
    im = cached(st, t, lambda: shade(*dressed(soy, fish, oil, 0, 0, 0, 0)[:3]), fps=15)
    if 16.3 < t < 17.4: pour(im, FCX + 30, FCY - 20, SOY, t, 16)
    if 18.35 < t < 19.1: pour(im, FCX - 60, FCY + 40, FISH, t, 10)
    if 20.35 < t < 20.95: pour(im, FCX + 15, FCY, SESOIL, t, 7)
    im.alpha_composite(SV)
    brand(im, t, t0)
    show_callouts(im, t, [(16.4, st["c1"], (FCX + 30, FCY - 20)), (18.4, st["c2"], (FCX - 60, FCY + 40)), (20.35, st["c3"], (FCX + 15, FCY))])
    return im

def scene_s3(t, k, st):  # 21.4 - 27.85
    t0 = 21.4
    if "c1" not in st:
        st["c1"] = callout("½ TSP", "SUGAR", "2 g")
        st["c2"] = callout("PINCH", "MSG", "about 1/8 tsp")
        st["c3"] = callout("1", "GARLIC CLOVE", "grated, about 5 g")
        st["c4"] = callout("1", "SCALLION", "sliced, about 15 g")
    sug = clamp((t - 22.5) / 0.6); msg = clamp((t - 23.7) / 0.5); gar = clamp((t - 25.5) / 0.9); sc = clamp((t - 26.9) / 0.7)
    im = cached(st, t, lambda: shade(*dressed(1, 1, 1, sug, msg, gar, sc)[:3]), fps=15)
    im.alpha_composite(SV)
    brand(im, t, t0)
    show_callouts(im, t, [(22.5, st["c1"], (FCX - 30, FCY - 45)), (23.7, st["c2"], (FCX + 75, FCY + 60)),
                          (25.5, st["c3"], (GARLIC[0][0] * 1.5, GARLIC[0][1] * 1.5)), (26.9, st["c4"], (FCX + 200, FCY + 180))])
    return im

def scene_shake(t, k, st):  # 27.85 - 30.1
    t0 = 27.85
    if "bg" not in st:
        yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt((xx - 540) ** 2 + (yy - 1100) ** 2) / 1300
        bg = np.array(GREEN)[None, None] * (1 - r[..., None]) + np.array(INK)[None, None] * r[..., None]
        st["bg"] = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
        st["txt"] = bb(["SHAKE IT", "HARD!"], [210, 250], [MINT, LIME], stroke=10)
        st["lid"] = tagb("LID ON", size=110)
    a = t - t0
    sh = 1.0 if a > 0.6 else 0.0
    ang = math.sin(a * 26) * 16 * sh; dx = math.sin(a * 26 + 0.6) * 40 * sh; dy = math.cos(a * 52) * 16 * sh
    im = st["bg"].copy()
    # container (side view): clear tub with lid and tumbling slices, drawn on its own layer then rotated
    L = Image.new("RGBA", (720, 760), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    body = [(110, 160), (610, 160), (570, 700), (150, 700)]
    d.polygon(body, fill=(230, 244, 236, 70)); d.line(body + [body[0]], fill=(240, 250, 246, 220), width=8)
    r = random.Random(int(a * 30 * sh) if sh else 1)
    lid_q = ease_out(clamp((a - 0.05) / 0.4))
    for i in range(26):
        x = r.uniform(170, 550); y = r.uniform(300 if not sh else 200, 680)
        rw = r.uniform(60, 90); rh = rw * r.uniform(0.25, 1.0); rot = r.uniform(0, 180)
        s_ = Image.new("RGBA", (int(rw) + 8, int(rw) + 8), (0, 0, 0, 0)); sd = ImageDraw.Draw(s_)
        cx_, cy_ = s_.width / 2, s_.height / 2
        sd.ellipse([cx_ - rw / 2, cy_ - rh / 2, cx_ + rw / 2, cy_ + rh / 2], fill=(34, 90, 40))
        sd.ellipse([cx_ - rw / 2 + 5, cy_ - rh / 2 + 4, cx_ + rw / 2 - 5, cy_ + rh / 2 - 4], fill=(206, 228, 160))
        sd.ellipse([cx_ - rw / 5, cy_ - rh / 5, cx_ + rw / 5, cy_ + rh / 5], fill=(226, 236, 196))
        s_ = s_.rotate(rot, expand=True); L.alpha_composite(s_, (int(x - s_.width / 2), int(y - s_.height / 2)))
    d = ImageDraw.Draw(L)
    d.polygon([(130, 640), (590, 640), (570, 700), (150, 700)], fill=(110, 64, 26, 150))  # dressing at the bottom
    ly = 160 - (1 - lid_q) * 260
    d.rounded_rectangle([90, ly - 34, 630, ly + 8], 14, fill=(236, 246, 240, 235)); d.line([(110, ly - 12), (610, ly - 12)], fill=(200, 214, 206), width=4)
    d.line([(150, 210), (175, 640)], fill=(255, 255, 255, 120), width=12)
    L = L.rotate(ang, Image.BICUBIC, expand=True)
    if sh:  # motion blur echo
        ghost = L.copy(); gp = ghost.split()[3].point(lambda v: int(v * 0.3)); ghost.putalpha(gp)
        im.alpha_composite(ghost, (int(540 - L.width / 2 - dx * 0.8), int(1150 - L.height / 2 - dy)))
    im.alpha_composite(L, (int(540 - L.width / 2 + dx), int(1150 - L.height / 2 + dy)))
    if sh:
        d = ImageDraw.Draw(im)
        for i in range(6):
            yy = 900 + i * 80; s = 1 if i % 2 else -1
            x0 = 540 + s * (430 + (a * 300 + i * 40) % 60)
            d.line([(x0, yy), (x0 + s * 90, yy)], fill=LIME, width=10)
    paste_c(im, st["lid"], 540, 330, scale=pop(t, t0 + 0.05)) if a < 0.65 else paste_c(im, st["txt"], 540, 430, scale=pop(t, t0 + 0.6))
    brand(im, t, t0)
    return im

def scene_tip(t, k, st):  # 30.1 - 35.75
    t0 = 30.1
    if "c1" not in st:
        st["c1"] = callout("1 TSP", "SESAME SEEDS", "about 3 g, on top")
        st["c2"] = tagb("EAT IT STRAIGHT FROM THE CONTAINER", size=46)
        st["c3"] = callout("+", "CHILI OIL", "optional, for heat", accent=CHILI)
    seeds = clamp((t - 30.5) / 0.8); chili = clamp((t - 34.6) / 0.6)
    im = cached(st, t, lambda: shade(*shaken(seeds, chili)[:3]), fps=15 if (t < 31.4 or 34.5 < t < 35.3) else 5)
    if 30.45 < t < 31.3:  # falling seeds
        r = random.Random(int(t * 30)); d = ImageDraw.Draw(im)
        for i in range(40):
            x = FCX + r.gauss(0, 120); y = r.uniform(500, 1150); d.ellipse([x - 5, y - 3, x + 5, y + 3], fill=(238, 220, 178))
    im.alpha_composite(SV)
    brand(im, t, t0)
    show_callouts(im, t, [(30.5, st["c1"], (FCX - 120, FCY - 80))])
    if t > 31.7: paste_c(im, st["c2"], 540, ROWS[1], scale=pop(t, 31.7))
    if t > 34.6:
        img_ = st["c3"]; paste_c(im, img_, 60 + img_.width / 2, ROWS[2] + 10, scale=pop(t, 34.6))
        leader(im, 60 + img_.anchor_x, ROWS[2] + 10, FCX + 60, FCY - 30, (t - 34.75) / 0.35, col=CHILI)
    return im

def scene_out(t, k, st):  # 35.75 - TOTAL
    t0 = 35.75
    if "card" not in st:
        ic = Image.new("RGBA", (130, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(ic)
        d.ellipse([10, 10, 120, 120], fill=(34, 90, 40)); d.ellipse([18, 18, 112, 112], fill=(210, 232, 166))
        for i in range(9):
            a = i * 0.7; d.ellipse([65 + math.cos(a) * 22 - 4, 65 + math.sin(a) * 22 - 3, 65 + math.cos(a) * 22 + 4, 65 + math.sin(a) * 22 + 3], fill=(244, 248, 222))
        st["card"] = end_card("SOY, WHEAT, FISH, SESAME", "Logan Moffitt (@logagm)", "amounts measured by BuzzFeed",
                              ("Viral TikTok recipe; he eyeballs it.", "Serves 1. Careful with the mandoline."),
                              icon=ic, accent=GREEN, bg=MINT + (250,), allergen_bg=(255, 232, 222))
    a = t - t0
    im = zoomed(hero(), 1.05 + 0.08 * a / 10).filter(ImageFilter.GaussianBlur(5 * clamp(a / 0.4)))
    im = Image.alpha_composite(im, Image.new("RGBA", im.size, INK + (int(110 * clamp(a / 0.4)),)))
    paste_c(im, st["card"], 540, 760, scale=0.85 + 0.15 * ease_out_back(a / 0.4), alpha=clamp(a / 0.25))
    return im

for _f in (scene_hook, scene_intro, scene_s1, scene_s2, scene_s3, scene_shake, scene_tip, scene_out): _f.cheap_skip = True
SCENES = [(0.0, 6.0, scene_hook), (6.0, 9.05, scene_intro), (9.05, 15.05, scene_s1), (15.05, 21.4, scene_s2),
          (21.4, 27.85, scene_s3), (27.85, 30.1, scene_shake), (30.1, 35.75, scene_tip), (35.75, TOTAL, scene_out)]

def make_captions():
    return Captions(f"{VD}/words.json", TOTAL, hl=LIME, fnt=BEBAS(132), stroke_col=INK)

if __name__ == "__main__":
    cap = make_captions()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render(SCENES, cap, VD, preview={0: [0.0, 4.6], 1: [8.2], 2: [11.0, 14.3], 3: [19.0, 21.0], 4: [24.5, 27.6],
                                         5: [28.2, 29.4], 6: [32.5, 35.4], 7: [40.0]})
    elif len(sys.argv) > 1 and sys.argv[1] == "srt":
        print(cap.to_srt(f"{VD}/captions.srt"))
    else:
        render(SCENES, cap, VD)
        from sk.audio import assemble
        assemble(VD, len(SCENES), TOTAL,
                 pops=[0.85, 2.15, 3.25, 6.05, 6.4, 7.6, 9.9, 11.7, 13.55, 16.4, 18.4, 20.35, 22.5, 23.7, 25.5, 26.9, 28.45, 30.5, 31.7, 34.6, 35.75],
                 whooshes=[6.0, 9.05, 15.05, 21.4, 27.85, 30.1, 35.75], seed=26)
