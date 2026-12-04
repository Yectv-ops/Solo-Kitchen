"""Video 004 – Budget Bytes' eggless chocolate mug cake with a peanut-butter centre, for one.
Style: "cocoa cutaway". Dusty-pink linen + teal mug (own3d top-down) alternating with a flat-graphic CUTAWAY of the
mug (side cross-section) where every ingredient drops in as a visible layer, the peanut butter sinks and the cake
rises. Palette cocoa / cream / peanut-tan / teal. Lilita One bubbly type, 2-column ingredient chips with texture
swatches, centred layout, open-loop hook (A/B test video A). No stock footage.
Run (repo root): PYTHONPATH=pipeline python3 videos/004-peanut-butter-mug-cake/scenes.py [preview]"""
import os, sys, math, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../pipeline"))
import numpy as np
from sk.core import *
from sk import own3d as O
from PIL import Image, ImageDraw, ImageFilter
VD = os.path.dirname(os.path.abspath(__file__))
TOTAL = 45.7
COCOA = (60, 34, 24); CREAM = (255, 246, 230); PB = (214, 150, 70); TEAL = (40, 112, 122); TIN = (50, 128, 138)
PINK = (214, 182, 176); BATTER = (74, 40, 26); SPONGE = (104, 62, 42)
CX, CY, MR = 360, 790, 250       # top-down mug centre / radius (render px)

# ======================= typography =======================
def ttl(lines, size, cols, stroke=10):
    ims = [text_img(l, LILITA(size), fill=c, stroke=stroke, sfill=COCOA) for l, c in zip(lines, cols)]
    w = max(i.width for i in ims); h = sum(i.height - 34 for i in ims) + 34
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims: c.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height - 34
    return c

def chip(q, name, swatch, w=420):
    """Ingredient chip: texture swatch disc, big quantity, name + grams."""
    c = Image.new("RGBA", (w + 16, 132), (0, 0, 0, 0))
    c.alpha_composite(rrect((w, 116), 30, (0, 0, 0, 120)).filter(ImageFilter.GaussianBlur(7)), (8, 12))
    c.alpha_composite(rrect((w, 116), 30, CREAM + (250,)))
    sw = swatch.resize((84, 84), Image.LANCZOS); m = Image.new("L", (84, 84), 0); ImageDraw.Draw(m).ellipse([0, 0, 83, 83], fill=255)
    sw.putalpha(m); d = ImageDraw.Draw(c)
    d.ellipse([12, 12, 104, 104], fill=COCOA); c.alpha_composite(sw, (16, 16))
    fq = LILITA(52)
    while fq.getlength(q) > w - 140 and fq.size > 30: fq = LILITA(fq.size - 2)
    d.text((122, 40), q, font=fq, fill=COCOA, anchor="lm")
    fn = PXB(28)
    while fn.getlength(name) > w - 140 and fn.size > 18: fn = PXB(fn.size - 1)
    d.text((124, 86), name, font=fn, fill=(150, 104, 70), anchor="lm")
    return c

def tagp(txt, bg=COCOA, fg=CREAM, size=40):
    return pill(txt, LILITA(size), bg=bg + (240,), fg=fg, padx=30, pady=10)

def step_tag(n, word):
    return pill(f"{n}  ·  {word}", LILITA(46), bg=PB + (250,), fg=COCOA, padx=34, pady=8)

def brand(im, t, t0):
    if "BRP" not in globals(): globals()["BRP"] = pill("SOLO KITCHEN · DESSERT FOR ONE", PXB(26), bg=COCOA + (200,), fg=CREAM, padx=22, pady=8)
    paste_c(im, BRP, 540, 200, alpha=clamp((t - t0) / 0.3))

def vig():
    y = np.linspace(0, 1, H)[:, None]
    a = np.clip(1 - y / 0.36, 0, 1) * 0.55 + np.clip((y - 0.7) / 0.3, 0, 1) * 0.45
    im = Image.new("RGBA", (W, H), COCOA + (0,)); im.putalpha(Image.fromarray((np.repeat(a, W, 1) * 255).astype(np.uint8)))
    return im
SV = vig()

def pop(t, t0, d=0.3): return ease_out_back((t - t0) / d) if t > t0 else 0

# ======================= textures =======================
_rng = np.random.default_rng(4)
def tex(col, w, h, grain=6, sparkle=0.0, seed=0, pores=0.0):
    r = np.random.default_rng(seed)
    n = r.standard_normal((h, w)) * grain
    from scipy.ndimage import gaussian_filter
    n2 = gaussian_filter(r.standard_normal((h, w)), 6) * grain * 1.5
    a = np.array(col, np.float32)[None, None] + (n + n2)[..., None]
    if sparkle:
        s = r.random((h, w)) > 1 - sparkle * 0.01; a[s] = 255
    if pores:
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for i in range(int(w * h * pores / 400)):
            x, y = r.uniform(0, w), r.uniform(0, h); rr = r.uniform(2, 7)
            d.ellipse([x - rr, y - rr * 0.8, x + rr, y + rr * 0.8], fill=tuple(int(v * 0.55) for v in col))
            d.arc([x - rr, y - rr * 0.8, x + rr, y + rr * 0.8], 200, 340, fill=tuple(min(255, int(v * 1.35)) for v in col), width=2)
        a = np.asarray(im, np.float32)
    return np.clip(a, 0, 255).astype(np.uint8)

# ======================= cutaway (side cross-section) =======================
KX0, KX1, KTOP, KBOT = 280, 800, 860, 1520      # outer body
WALL = 34
IX0, IX1, IBOT = KX0 + WALL, KX1 - WALL, KBOT - WALL  # cavity
IW = IX1 - IX0
PXT = 44  # px per tablespoon (stylised)
TEX = {}
def textures():
    if TEX: return TEX
    hh = IBOT - 700
    TEX["flour"] = tex((246, 242, 234), IW, hh, 7, seed=1)
    TEX["cocoa"] = tex((98, 60, 46), IW, hh, 6, seed=2)
    TEX["sugar"] = tex((250, 248, 244), IW, hh, 5, sparkle=3, seed=3)
    TEX["bp"] = tex((232, 232, 236), IW, hh, 4, seed=4)
    TEX["batter"] = tex(BATTER, IW, hh, 2, seed=5)
    TEX["sponge"] = tex(SPONGE, IW + 200, hh + 200, 6, seed=6, pores=1.0)
    TEX["pb"] = tex(PB, 200, 200, 3, seed=7)
    TEX["milk"] = tex((250, 250, 246), 60, 60, 2, seed=8)
    TEX["oil"] = tex((232, 190, 80), 60, 60, 2, seed=9)
    TEX["salt"] = tex((255, 255, 255), 60, 60, 1, seed=10)
    return TEX

DRY = [("flour", 2.0), ("cocoa", 1.0), ("sugar", 0.67), ("bp", 0.25)]

def cutaway(bg, fill_fn=None):
    """Flat-graphic side cross-section of the mug drawn on `bg`. fill_fn(arr) paints the cavity contents into an
    (IBOT-700, IW, 3) array (rows = y 700..IBOT) and returns its alpha mask."""
    im = bg
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([KX0 - 20, KBOT - 34, KX1 + 70, KBOT + 50], fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
    # handle (behind the cut, right side)
    m = Image.new("L", im.size, 0); dm = ImageDraw.Draw(m)
    dm.rounded_rectangle([KX1 - 40, 990, KX1 + 160, 1320], 95, fill=255); dm.rounded_rectangle([KX1 - 2, 1045, KX1 + 104, 1265], 55, fill=0)
    hl = Image.new("RGBA", im.size, TEAL + (255,)); hl.putalpha(m); im.alpha_composite(hl)
    d = ImageDraw.Draw(im)
    CER = (238, 228, 212)
    d.rounded_rectangle([KX0, KTOP + 300, KX1, KBOT], 76, fill=CER)       # bottom block (cut section)
    g = np.linspace(0, 1, IBOT - KTOP)[:, None]
    back = (np.array([24, 74, 82])[None] * (1 - g) + np.array([14, 48, 54])[None] * g)
    shade_x = 1 - 0.25 * np.abs(np.linspace(-1, 1, IW))[None, :, None]
    back = (np.repeat(back[:, None, :], IW, 1) * shade_x).astype(np.uint8)
    im.paste(Image.fromarray(back), (IX0, KTOP))
    if fill_fn is not None:
        h = IBOT - 700
        arr = np.zeros((h, IW, 3), np.uint8); a = fill_fn(arr)
        cont = Image.fromarray(arr).convert("RGBA"); cont.putalpha(Image.fromarray(a))
        im.alpha_composite(cont, (IX0, 700))
    d = ImageDraw.Draw(im)
    d.rectangle([KX0, KTOP, IX0 - 1, KBOT - 80], fill=CER); d.rectangle([IX1 + 1, KTOP, KX1, KBOT - 80], fill=CER)
    for x0, x1 in [(KX0 + 10, IX0 - 8), (IX1 + 8, KX1 - 10)]:
        for yy in range(KTOP + 40, KBOT - 120, 44):
            d.line([(x0, yy + 14), (x1, yy)], fill=(222, 206, 186), width=3)
    for yy in range(IBOT + 14, KBOT - 10, 22):
        d.line([(IX0, yy), (IX1, yy)], fill=(226, 212, 194), width=2)
    # glaze outlines (outer + inner)
    ol = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(ol).rounded_rectangle([KX0, KTOP - 4, KX1, KBOT], 76, outline=TEAL, width=10)
    ImageDraw.Draw(ol).rectangle([KX0 + 10, KTOP - 10, KX1 - 10, KTOP + 90], fill=(0, 0, 0, 0))
    im.alpha_composite(ol); d = ImageDraw.Draw(im)
    d.line([(IX0 - 3, KTOP), (IX0 - 3, IBOT + 3), (IX1 + 3, IBOT + 3), (IX1 + 3, KTOP)], fill=(30, 92, 100), width=6)
    for x0, x1 in [(KX0 - 4, IX0 + 2), (IX1 - 2, KX1 + 4)]:
        d.rounded_rectangle([x0, KTOP - 14, x1, KTOP + 12], 13, fill=TEAL)
    return im

def wavy_top(base_y, amp, seed, bulge=0.0):
    x = np.arange(IW); r = random.Random(seed)
    return base_y - bulge * np.clip(1 - ((x - IW / 2) / (IW / 2)) ** 2, 0, 1) + amp * np.sin(x * 0.045 + r.uniform(0, 6)) + amp * 0.5 * np.sin(x * 0.11 + r.uniform(0, 6))

def fill_layers(n_layers, drop=None, salt=0.0):
    """Dry layers stacked: n_layers float (fractional = layer falling in)."""
    T = textures()
    def f(arr):
        h = arr.shape[0]; a = np.zeros(arr.shape[:2], np.uint8)
        ys = np.arange(h)[:, None] + 700
        top = np.full(IW, float(IBOT))
        for i, (k, tbsp) in enumerate(DRY):
            if i >= n_layers: break
            frac = clamp(n_layers - i)
            th = tbsp * PXT * ease_out(frac)
            new = wavy_top(top.min() - th, 3 + 3 * (k == "flour"), i, bulge=th * 0.25) if th > 0 else top
            new = np.minimum(new, top - 0.5)
            m = (ys >= new[None]) & (ys < top[None])
            arr[m] = T[k][:h][m]; a[m] = 255
            top = new
        if salt > 0:
            r = random.Random(3)
            for j in range(int(26 * salt)):
                x = int(IW / 2 + r.gauss(0, 50)); y = int(top[min(IW - 1, max(0, x))] - 700 - 2)
                if 0 <= x < IW - 3 and 0 < y < h - 3: arr[y - 2:y + 2, x - 2:x + 2] = 255; a[y - 2:y + 2, x - 2:x + 2] = 255
        f.top = top
        return a
    return f

def fill_batter(level_tbsp, pb=None, rise=0.0, bake=0.0, wet=None, mixq=1.0, dry_n=4.0):
    """Mixed batter (or rising sponge). pb: (cy_px, r) blob centre in cavity coords. rise 0..1 grows to sponge."""
    T = textures()
    def f(arr):
        h = arr.shape[0]; a = np.zeros(arr.shape[:2], np.uint8)
        ys = np.arange(h)[:, None] + 700
        lvl = IBOT - level_tbsp * PXT
        top_y = lvl - rise * (lvl - (KTOP + 10))
        x = np.arange(IW)
        dome = bake * 95 * np.clip(1 - ((x - IW / 2) / (IW / 2 + 30)) ** 2, 0, 1) ** 0.9
        top = top_y - dome + 2 * np.sin(x * 0.05) * (1 - bake)
        m = ys >= top[None]
        batter = T["batter"][:h].astype(np.float32)
        sponge = T["sponge"][100:100 + h, 100:100 + IW].astype(np.float32)
        col = batter * (1 - bake) + sponge * bake
        # glossy top band
        band = np.clip(1 - (ys - top[None]) / 14, 0, 1) * (1 - bake)
        col = col + band[..., None] * 60
        arr[m] = np.clip(col, 0, 255).astype(np.uint8)[m]; a[m] = 255
        if pb is not None:
            pcy, pr = pb; pcy = pcy - 700
            yy, xx = np.mgrid[0:h, 0:IW]
            e = ((xx - IW / 2) / (pr * 1.25)) ** 2 + ((yy - pcy) / pr) ** 2
            pm = e < 1
            shade = (1 - 0.25 * np.clip(e, 0, 1)) + 0.35 * np.clip(1 - (((xx - IW / 2 + pr * 0.4) / (pr * 0.5)) ** 2 + ((yy - pcy + pr * 0.45) / (pr * 0.3)) ** 2), 0, 1)
            pcol = np.array(PB, np.float32)[None, None] * shade[..., None]
            arr[pm] = np.clip(pcol, 0, 255).astype(np.uint8)[pm]; a[pm] = 255
            # molten halo when baked
            if bake > 0:
                ring = (e >= 1) & (e < 1.5)
                arr[ring] = (arr[ring] * 0.7 + np.array(PB) * 0.3).astype(np.uint8)
        f.top = top
        return a
    return f

def pour(im, x, y0, y1, col, w=16, t=0.0):
    d = ImageDraw.Draw(im); wob = math.sin(t * 22) * 3
    d.line([(x + wob, y0), (x, y1)], fill=col, width=w)
    d.line([(x + wob - w * 0.25, y0), (x - w * 0.25, y1)], fill=tuple(min(255, int(c * 1.15)) for c in col), width=max(2, w // 4))
    d.ellipse([x - w * 1.6, y1 - w * 0.6, x + w * 1.6, y1 + w * 0.6], fill=col)

BGC = {}
def cut_bg(kind="cocoa"):
    if kind not in BGC:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt((xx - 540) ** 2 + (yy - 1150) ** 2) / 1300
        if kind == "glow":
            c0, c1 = np.array([255, 170, 70]), np.array([70, 30, 14])
        else:
            c0, c1 = np.array([126, 78, 56]), np.array([46, 26, 18])
        bg = c0[None, None] * (1 - r[..., None]) + c1[None, None] * r[..., None]
        bg = bg + np.random.default_rng(1).standard_normal((H, W, 1)) * 2.5
        BGC[kind] = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
    return BGC[kind].copy()

# ======================= own3d top-down =======================
_BASE = None
def table_mug():
    global _BASE
    if _BASE is None:
        H_, A_, G_ = O.surface_linen(col=PINK)
        rin, fl = O.mug(H_, A_, G_, CX, CY, MR, col=TEAL, inner=TIN)
        _BASE = (H_, A_, G_, rin, fl)
    H_, A_, G_, rin, fl = _BASE
    return H_.copy(), A_.copy(), G_.copy(), rin, fl

def render3d(extra, shin=60):
    H_, A_, G_, rin, fl = table_mug()
    extra(H_, A_, G_, rin, fl)
    return O.to_full(O.shade(H_, A_, G_, shininess=shin), grade=(1.03, 1.0, 0.97))

def heaps(H_, A_, G_, rin, fl):
    O.powder_heap(H_, A_, G_, CX - 60, CY + 30, 120, fl + 2, (246, 242, 234), h=30, seed=1)
    O.powder_heap(H_, A_, G_, CX + 70, CY - 60, 85, fl + 2, (98, 60, 46), h=26, seed=2)
    O.powder_heap(H_, A_, G_, CX + 80, CY + 90, 60, fl + 2, (250, 248, 244), h=18, sparkle=1, seed=3)

CACHE3 = {}
def img3(key, fn):
    p = f"{VD}/c_{key}.png"
    if key not in CACHE3:
        if not os.path.exists(p): fn().save(p)
        CACHE3[key] = Image.open(p).convert("RGBA")
    return CACHE3[key].copy()

def hero():  # domed sponge, no PB visible (open loop)
    return img3("hero", lambda: render3d(lambda h, a, g, rin, fl: O.cake_top(h, a, g, CX, CY, rin, fl + 44, crack=0.45)))
def reveal():  # spooned: molten PB centre
    def ex(h, a, g, rin, fl):
        O.cake_top(h, a, g, CX, CY, rin, fl + 44, crack=0.45)
        O.molten_scoop(h, a, g, CX + 20, CY + 10, 95, fl + 86)
    return img3("reveal", lambda: render3d(ex))
def batter_img(sw_t=0.0, spoon_xy=None, pbb=False, key=None):
    def ex(h, a, g, rin, fl):
        O.batter(h, a, g, CX, CY, rin, fl + 30, swirl=1, t=sw_t)
        if pbb: O.pb_blob(h, a, g, CX + 6, CY - 4, 74, fl + 30, h=22)
        if spoon_xy: O.spoon(h, a, g, spoon_xy[0], spoon_xy[1], spoon_xy[2], L=330, bw=104, bh=140, base=70, load=spoon_xy[3])
    if key: return img3(key, lambda: render3d(ex))
    return render3d(ex)

def zoomed(im, z, cx=540, cy=1185):
    if abs(z - 1) < 1e-3: return im.copy()
    w, h = W / z, H / z
    x0 = min(max(0, cx - w / 2), W - w); y0 = min(max(0, cy - h / 2), H - h)
    return im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.BICUBIC)

def timer_ring(im, cx, cy, R, frac, label, col=PB):
    d = ImageDraw.Draw(im)
    d.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], fill=COCOA + (230,))
    d.arc([cx - R, cy - R, cx + R, cy + R], 0, 360, fill=(110, 80, 64), width=16)
    if frac > 0: d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * frac, fill=col, width=16)
    f = LILITA(int(R * 0.72)); d.text((cx, cy + 4), label, font=f, fill=CREAM, anchor="mm")

# ======================= scenes =======================
def scene_hook(t, k, st):  # 0 - 5.2
    if "a" not in st:
        st["a"] = ttl(["DON'T STIR"], 168, [CREAM])
        st["b"] = ttl(["THE LAST SPOONFUL"], 84, [PB])
        st["c"] = ttl(["WATCH WHAT IT DOES"], 92, [CREAM])
        st["sp"] = batter_img(spoon_xy=(CX + 20, CY - 10, -0.8, PB), key="hookspoon")
    if t < 2.6:
        im = zoomed(st["sp"], 1.55 - 0.2 * ease_out(t / 2.6), cy=1150)
        im.alpha_composite(SV)
        paste_c(im, st["a"], 540, 420, scale=pop(t, 0.0, 0.25) if t > 0.02 else 1.0)
        paste_c(im, st["b"], 540, 590, scale=pop(t, 0.8))
        # crossed stir icon
        if t > 1.2:
            s = pop(t, 1.2); d = ImageDraw.Draw(im); cx, cy, r = 860, 1560 - 600, 70 * s
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(232, 58, 58), width=int(14 * s) + 1)
            d.line([(cx - r * 0.7, cy + r * 0.7), (cx + r * 0.7, cy - r * 0.7)], fill=(232, 58, 58), width=int(14 * s) + 1)
    else:
        a = t - 2.6
        im = zoomed(hero(), 1.25 - 0.15 * ease_out(a / 2.6), cy=1185)
        O.steam(im, t, 540, 1050, 0.9)
        im.alpha_composite(SV)
        paste_c(im, st["c"], 540, 430, scale=pop(t, 2.6))
        frac = clamp((t - 3.0) / 1.6)
        if t > 3.0: timer_ring(im, 540, 640, 92, frac, f"{int(round(frac * 60))}s")
    return im

def scene_intro(t, k, st):  # 5.2 - 8.3
    t0 = 5.2
    if "a" not in st:
        st["src"] = tagp("BUDGET BYTES' RECIPE", bg=PB, fg=COCOA, size=40)
        st["a"] = ttl(["EGGLESS", "CHOCOLATE", "MUG CAKE"], 128, [CREAM, CREAM, PB])
        st["b"] = tagp("FOR ONE  ·  NO EGG  ·  1 MIN", size=40)
    a = t - t0
    im = zoomed(hero(), 1.1 + 0.05 * a / 2.8)
    O.steam(im, t, 540, 1050, 0.6)
    im.alpha_composite(SV)
    brand(im, t, t0)
    paste_c(im, st["src"], 540, 300, scale=pop(t, t0))
    paste_c(im, st["a"], 540, 520, scale=pop(t, t0 + 0.1))
    paste_c(im, st["b"], 540, 760, scale=pop(t, 7.6))
    return im

CHIPS = {}
def chips():
    if not CHIPS:
        T = textures(); sw = lambda k: Image.fromarray(T[k][:90, :90])
        CHIPS["flour"] = chip("2 tbsp", "flour · 15 g", sw("flour"))
        CHIPS["cocoa"] = chip("1 tbsp", "cocoa powder · 5 g", sw("cocoa"))
        CHIPS["sugar"] = chip("2 tsp", "sugar · 8 g", sw("sugar"))
        CHIPS["bp"] = chip("¼ tsp", "baking powder · 1 g", sw("bp"))
        CHIPS["salt"] = chip("pinch", "salt", Image.fromarray(tex((250, 250, 250), 90, 90, 12, sparkle=8, seed=11)))
        CHIPS["milk"] = chip("2 tbsp", "milk · 30 ml", sw("milk"))
        CHIPS["oil"] = chip("1 tbsp", "oil · 15 ml (13 g)", sw("oil"))
        CHIPS["pb"] = chip("1 tbsp", "peanut butter · 17 g", Image.fromarray(T["pb"][:90, :90]), w=560)
    return CHIPS

GRID = [(300, 330), (760, 330), (300, 470), (760, 470), (300, 610), (760, 610)]
DRY_T = [9.74, 10.72, 12.5, 14.28]
def scene_dry(t, k, st):  # 8.3 - 16.4
    t0 = 8.3
    C = chips()
    n = 0.0
    for i, te in enumerate(DRY_T):
        if t > te - 0.2: n = i + clamp((t - (te - 0.2)) / 0.6)
    im = cutaway(cut_bg(), fill_layers(n, salt=clamp((t - 15.8) / 0.4)))
    # falling powder curtain for the layer being added
    for i, te in enumerate(DRY_T):
        if te - 0.25 < t < te + 0.45:
            key = DRY[i][0]; col = {"flour": (246, 242, 234), "cocoa": (98, 60, 46), "sugar": (252, 250, 246), "bp": (236, 236, 240)}[key]
            r = random.Random(int(t * 30)); d = ImageDraw.Draw(im)
            for j in range(70):
                x = 540 + r.gauss(0, 50); y = r.uniform(760, 1300)
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col)
    if 15.7 < t < 16.25:
        r = random.Random(int(t * 30)); d = ImageDraw.Draw(im)
        for j in range(16):
            x = 540 + r.gauss(0, 40); y = r.uniform(800, 1200); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255))
    brand(im, t, t0)
    for i, (key, te) in enumerate(zip(["flour", "cocoa", "sugar", "bp", "salt"], DRY_T + [15.82])):
        if t > te - 0.1: paste_c(im, C[key], GRID[i][0], GRID[i][1], scale=pop(t, te - 0.1))
    # step label in the free grid slot
    if t > 15.9: paste_c(im, st.setdefault("ns", tagp("IN A BIG MUG", bg=PB, fg=COCOA, size=40)), GRID[5][0], GRID[5][1], scale=pop(t, 15.9))
    return im

def scene_wet(t, k, st):  # 16.4 - 21.1
    t0 = 16.4
    C = chips()
    if t < 19.55:
        mq = 0.0
        lvl = 3.92 * 1.0 * 0.62  # dry layers settle (~2.4 tbsp tall in cutaway)
        milk = clamp((t - 17.4) / 0.8); oil = clamp((t - 18.25) / 0.7)
        def ff(arr):
            f1 = fill_layers(4.0); a = f1(arr)
            h = arr.shape[0]; ys = np.arange(h)[:, None] + 700
            top = f1.top
            wet_top = top - (milk * 2 + oil * 1) * PXT * 0.55
            m = (ys >= wet_top[None]) & (ys < top[None] + 18)
            wc = np.array([250, 250, 246]) * (1 - oil / (milk * 2 + oil + 1e-6)) + np.array([232, 190, 80]) * (oil / (milk * 2 + oil + 1e-6))
            arr[m] = (arr[m] * 0.25 + wc * 0.75).astype(np.uint8) if milk + oil > 0 else arr[m]
            a[m] = 255
            return a
        im = cutaway(cut_bg(), ff)
        if 17.3 < t < 18.2: pour(im, 520, 700, 1300, (250, 250, 246), 18, t)
        if 18.2 < t < 19.0: pour(im, 560, 700, 1290, (232, 190, 80), 14, t)
    else:
        a = t - 19.55
        q = ease_out(clamp(a / 1.1))
        if "hp" not in st:
            st["hp"] = render3d(lambda h, a_, g, rin, fl: (heaps(h, a_, g, rin, fl), O.batter(h, a_, g, CX, CY, rin, fl + 10, swirl=0.1)))
        ang = a * 7
        sx, sy = CX + math.cos(ang) * 120, CY + math.sin(ang) * 100
        if "_k" not in st or st["_k"] != int(t * 15):
            st["_k"] = int(t * 15)
            st["bt"] = batter_img(sw_t=a * 2, spoon_xy=(sx, sy, ang + 2.2, None))
        im = Image.blend(st["hp"], st["bt"], q) if q < 1 else st["bt"].copy()
        im = zoomed(im, 1.12)
        im.alpha_composite(SV)
        paste_c(im, tagp("STIR UNTIL GLOSSY", bg=PB, fg=COCOA, size=48), 540, 610, scale=pop(t, 19.65))
    brand(im, t, t0)
    if t > 17.7: paste_c(im, C["milk"], GRID[0][0], GRID[0][1], scale=pop(t, 17.7))
    if t > 18.4: paste_c(im, C["oil"], GRID[1][0], GRID[1][1], scale=pop(t, 18.4))
    if t < 19.55:
        paste_c(im, step_tag(2, "WET"), 540, 470, scale=pop(t, t0 + 0.05))
    return im

def scene_pb(t, k, st):  # 21.1 - 27.6
    t0 = 21.1
    C = chips()
    if t < 25.5:
        # spoon comes in from top-right, drops the blob at 21.3
        if t < 23.0:
            q = ease_out(clamp((t - 21.2) / 1.1))
            sx, sy = CX + 20 + (1 - q) * 360, CY - 10 - (1 - q) * 520
            key = int(t * 15)
            if st.get("_k") != key:
                st["_k"] = key; st["f"] = batter_img(spoon_xy=(sx, sy, -0.8, PB))
            im = st["f"].copy()
        else:
            q = ease_out(clamp((t - 23.0) / 0.6))
            sx, sy = CX + 20 + q * 380, CY - 10 - q * 560
            key = int(t * 15)
            if st.get("_k") != key:
                st["_k"] = key; st["f"] = batter_img(pbb=True, spoon_xy=(sx, sy, -0.8, None) if q < 1 else None)
            im = st["f"].copy()
        im = zoomed(im, 1.12)
        im.alpha_composite(SV)
        paste_c(im, C["pb"], 540, 330, scale=pop(t, 22.8))
        if t > 24.5:
            s = pop(t, 24.5)
            stamp = st.setdefault("stamp", ttl(["DON'T STIR!"], 130, [(255, 90, 80)]))
            paste_c(im, stamp, 540, 520, scale=s, rot=-6)
    else:
        a = t - 25.5
        sink = ease_out(clamp(a / 1.4))
        lvl = 4.6
        top_y = IBOT - lvl * PXT
        pcy = top_y + 10 + sink * (IBOT - top_y) * 0.45
        im = cutaway(cut_bg(), fill_batter(lvl, pb=(pcy, 46)))
        d = ImageDraw.Draw(im)
        # arrow showing the sink
        if a > 0.2:
            ax = 180; d.line([(ax, 1000), (ax, 1000 + 180 * sink)], fill=PB, width=14)
            if sink > 0.6: d.polygon([(ax - 26, 1000 + 180 * sink), (ax + 26, 1000 + 180 * sink), (ax, 1040 + 180 * sink)], fill=PB)
        paste_c(im, st.setdefault("sk", ttl(["IT SINKS..."], 110, [CREAM])), 540, 360, scale=pop(t, 25.55))
        if t > 26.7:
            st.setdefault("gc", tagp("→ GOOEY CENTER", bg=PB, fg=COCOA, size=56))
            paste_c(im, st["gc"], 540, 540, scale=pop(t, 26.7))
    brand(im, t, t0)
    return im

def scene_zap(t, k, st):  # 27.6 - 30.3
    t0 = 27.6
    a = t - t0
    rise = ease_out(clamp((a - 0.2) / 2.0))
    lvl = 4.6; top_y = IBOT - lvl * PXT
    pcy = top_y + 10 + (IBOT - top_y) * 0.45
    pcy2 = pcy - rise * (pcy - (KTOP + IBOT) / 2) * 0.55
    im = cut_bg("glow")
    # turntable
    d = ImageDraw.Draw(im); d.ellipse([200, KBOT - 40, 880, KBOT + 60], fill=(255, 236, 200, 90))
    im = cutaway(im, fill_batter(lvl, pb=(pcy2, 46 + 6 * rise), rise=rise * 1.08, bake=rise))
    O.steam(im, t, 540, 820, 0.5 * rise)
    if "t" not in st: st["t"] = tagp("MICROWAVE ON HIGH", bg=COCOA, fg=CREAM, size=52)
    paste_c(im, st["t"], 540, 330, scale=pop(t, 27.7))
    frac = clamp((t - 28.1) / 1.9)
    timer_ring(im, 470, 560, 110, frac, f"{int(frac * 60) // 60}:{int(frac * 60) % 60:02d}" if frac < 1 else "1:00")
    if t > 29.4: paste_c(im, tagp("ABOUT 1 MIN", bg=PB, fg=COCOA, size=44), 830, 560, scale=pop(t, 29.4))
    brand(im, t, t0)
    return im

def check_row(ok, txt):
    col = (96, 190, 110) if ok else (232, 70, 64)
    c = Image.new("RGBA", (860, 120), (0, 0, 0, 0))
    c.alpha_composite(rrect((840, 104), 30, (0, 0, 0, 110)).filter(ImageFilter.GaussianBlur(7)), (10, 12))
    c.alpha_composite(rrect((840, 104), 30, CREAM + (250,)))
    d = ImageDraw.Draw(c)
    d.ellipse([16, 12, 96, 92], fill=col)
    if ok: d.line([(36, 54), (51, 70), (77, 36)], fill=(255, 255, 255), width=10, joint="curve")
    else: d.line([(38, 34), (74, 70)], fill=(255, 255, 255), width=10); d.line([(74, 34), (38, 70)], fill=(255, 255, 255), width=10)
    f = LILITA(48)
    while f.getlength(txt) > 700 and f.size > 28: f = LILITA(f.size - 2)
    d.text((120, 52), txt, font=f, fill=COCOA, anchor="lm")
    return c

def scene_tip(t, k, st):  # 30.3 - 37.2
    t0 = 30.3
    if "r1" not in st:
        st["r1"] = check_row(True, "TOP SET, BUT STILL SOFT")
        st["r2"] = check_row(False, "OVERCOOKED = RUBBERY")
        st["r3"] = check_row(True, "OVER 1000 W? CHECK AT 0:50")
        st["h"] = ttl(["WHEN TO STOP"], 112, [CREAM])
    a = t - t0
    im = zoomed(hero(), 1.35 - 0.2 * ease_out(a / 6), cy=1185)
    O.steam(im, t, 540, 1050, 0.6)
    im.alpha_composite(SV)
    brand(im, t, t0)
    paste_c(im, st["h"], 540, 330, scale=pop(t, t0))
    if t > 30.9: paste_c(im, st["r1"], 540, 500, scale=pop(t, 30.9))
    if t > 32.9: paste_c(im, st["r2"], 540, 630, scale=pop(t, 32.9))
    if t > 34.4: paste_c(im, st["r3"], 540, 760, scale=pop(t, 34.4))
    return im

def scene_out(t, k, st):  # 37.2 - TOTAL
    t0 = 37.2
    if "card" not in st:
        ic = Image.new("RGBA", (130, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(ic)
        d.rounded_rectangle([14, 30, 98, 120], 20, fill=TEAL); d.arc([80, 50, 124, 100], -90, 90, fill=TEAL, width=12)
        d.ellipse([20, 18, 92, 48], fill=SPONGE); d.ellipse([44, 24, 68, 40], fill=PB)
        st["card"] = end_card("WHEAT, MILK, PEANUTS", "Budget Bytes", "budgetbytes.com",
                              ("Eggless mug cake, 1 serving as written.", "Over 1000 W: check at 50 seconds."),
                              icon=ic, accent=(170, 100, 40), bg=CREAM + (250,), allergen_bg=(255, 228, 210))
        st["lbl"] = tagp("THE PEANUT BUTTER CENTER", bg=PB, fg=COCOA, size=48)
    a = t - t0
    im = zoomed(reveal(), 1.3 - 0.15 * ease_out(a / 1.6), cy=1185)
    O.steam(im, t, 560, 1050, 0.8)
    if t < 38.4:
        im.alpha_composite(SV)
        paste_c(im, st["lbl"], 540, 420, scale=pop(t, t0))
    else:
        b = clamp((t - 38.4) / 0.35)
        im = im.filter(ImageFilter.GaussianBlur(6 * b))
        im = Image.alpha_composite(im, Image.new("RGBA", im.size, (20, 10, 6, int(110 * b))))
        paste_c(im, st["card"], 540, 760, scale=0.85 + 0.15 * ease_out_back((t - 38.4) / 0.4), alpha=b)
    return im

for _f in (scene_hook, scene_intro, scene_dry, scene_wet, scene_pb, scene_zap, scene_tip, scene_out): _f.cheap_skip = True
SCENES = [(0.0, 5.2, scene_hook), (5.2, 8.3, scene_intro), (8.3, 16.4, scene_dry), (16.4, 21.1, scene_wet),
          (21.1, 27.6, scene_pb), (27.6, 30.3, scene_zap), (30.3, 37.2, scene_tip), (37.2, TOTAL, scene_out)]

def make_captions():
    c = Captions(f"{VD}/words.json", TOTAL, hl=PB, fnt=LILITA(96), stroke_col=COCOA)
    c.cy_override = {(8.3, 19.55): 790, (25.5, 27.6): 790}   # cutaway scenes: keep the mug contents clear
    return c

if __name__ == "__main__":
    cap = make_captions()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render(SCENES, cap, VD, preview={0: [0.0, 1.6, 4.2], 1: [7.9], 2: [11.0, 16.1], 3: [18.7, 20.6], 4: [22.0, 25.0, 27.2],
                                         5: [29.6], 6: [35.5], 7: [37.9, 42.0]})
    elif len(sys.argv) > 1 and sys.argv[1] == "srt":
        print(cap.to_srt(f"{VD}/captions.srt"))
    else:
        render(SCENES, cap, VD)
        from sk.audio import assemble
        assemble(VD, len(SCENES), TOTAL,
                 pops=[0.05, 0.8, 2.6, 5.2, 7.6, 9.64, 10.62, 12.4, 14.18, 15.72, 17.7, 18.4, 22.8, 24.5, 26.7, 27.7, 29.4, 30.9, 32.9, 34.4, 38.4],
                 whooshes=[2.6, 5.2, 8.3, 16.4, 19.55, 21.1, 25.5, 27.6, 30.3, 37.2], seed=21)
