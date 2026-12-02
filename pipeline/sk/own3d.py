"""Procedural top-down 3D renderer (heightfield + Blinn-Phong + cast shadows + AO)."""
import math, random
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image, ImageDraw, ImageFilter

RW, RH = 720, 1280          # render resolution (upscaled x1.5 to 1080x1920)
PCX, PCY, PR = 360, 760, 268  # pan centre / radius (render px)
YY, XX = np.mgrid[0:RH, 0:RW].astype(np.float32)
LIGHT = np.array([-0.45, -0.6, 0.66]); LIGHT /= np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0, 0, 1.0]); HALF /= np.linalg.norm(HALF)

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def noise(seed, sigma, shape=(RH, RW)):
    r = np.random.default_rng(seed).standard_normal(shape).astype(np.float32)
    r = gaussian_filter(r, sigma); return r / (r.std() + 1e-6)

def shade(H, A, G, shininess=40, shadow=True, amb=0.46):
    gy, gx = np.gradient(H)
    nx, ny, nz = -gx, -gy, np.ones_like(H)
    inv = 1 / np.sqrt(nx * nx + ny * ny + 1)
    nx *= inv; ny *= inv; nz = inv
    dif = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
    sp = np.clip(nx * HALF[0] + ny * HALF[1] + nz * HALF[2], 0, 1) ** shininess * G
    sh = np.ones_like(H)
    if shadow:
        step = 3; slope = LIGHT[2] / math.hypot(LIGHT[0], LIGHT[1])
        for k in range(1, 9):
            dx = int(round(-LIGHT[0] / math.hypot(LIGHT[0], LIGHT[1]) * step * k))
            dy = int(round(-LIGHT[1] / math.hypot(LIGHT[0], LIGHT[1]) * step * k))
            S = np.roll(H, (dy, dx), axis=(0, 1))
            occ = (S - H - step * k * slope * 0.9)
            sh = np.minimum(sh, 1 - 0.6 * smoothstep(0, 6, occ))
        sh = gaussian_filter(sh, 1.2)
    ao = np.clip(1 - (gaussian_filter(H, 9) - H) * 0.025, 0.55, 1)
    light = (amb + 0.75 * dif * sh) * ao
    rgb = A * light[..., None] + (sp * sh * 255)[..., None]
    return np.clip(rgb, 0, 255)

# ---------------- static layers ----------------
def counter_layer():
    n1 = noise(11, 40); n2 = noise(12, 2.5); n3 = noise(13, 0.8)
    H = n1 * 1.5 + n2 * 0.6 + n3 * 0.25
    base = np.array([58, 54, 52], np.float32)
    A = base + (n1[..., None] * 6 + n2[..., None] * 5)
    G = np.full(H.shape, 0.12, np.float32)
    return H, A, G

def pan_layer():
    d = np.sqrt((XX - PCX) ** 2 + (YY - PCY) ** 2)
    inside = d < PR
    rim_prof = np.clip(1 - np.abs(d - (PR - 9)) / 12, 0, 1)
    H = np.where(inside, 10.0, 0.0) + rim_prof ** 0.6 * 42
    # handle towards bottom-right
    ang = math.radians(48)
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = XX - PCX, YY - PCY
    along = px * ux + py * uy; across = -px * uy + py * ux
    hmask = (along > PR - 5) & (along < PR + 330) & (np.abs(across) < 22 + (along - PR) * 0.015)
    hprof = np.clip(1 - (np.abs(across) / 26) ** 2, 0, 1) ** 0.5 * 30 + 10
    H = np.where(hmask, np.maximum(H, hprof), H)
    A = np.zeros((RH, RW, 3), np.float32)
    floor_col = np.array([34, 34, 38], np.float32)
    brushed = noise(21, (0.6, 6))
    A[:] = floor_col + brushed[..., None] * 2
    rim = rim_prof > 0.05
    A[rim] = np.array([128, 130, 138], np.float32)
    A[hmask] = np.array([30, 30, 32], np.float32)
    G = np.where(inside, 0.35, 0.0).astype(np.float32)
    G = np.where(rim, 0.9, G); G = np.where(hmask, 0.45, G)
    mask = (inside | rim | hmask).astype(np.float32)
    return H, A, G, mask, d

COUNTER = counter_layer()
PAN = pan_layer()
DIST = PAN[4]

# ---------------- egg kernels ----------------
_rng = random.Random(5)
KERNELS = []
for i in range(14):
    s = 64; y, x = np.mgrid[0:s, 0:s].astype(np.float32) / (s - 1) * 2 - 1
    a = _rng.uniform(0, math.pi); e = _rng.uniform(0.55, 1.0)
    xr = x * math.cos(a) + y * math.sin(a); yr = (-x * math.sin(a) + y * math.cos(a)) / e
    n = gaussian_filter(np.random.default_rng(i).standard_normal((s, s)), 5); n /= n.std() + 1e-6
    r = np.sqrt(xr ** 2 + yr ** 2) * (1 + 0.15 * n)
    k = np.clip(1 - r ** 2, 0, 1) ** 1.3
    KERNELS.append(k.astype(np.float32))

def place(Hc, Ac, k, cx, cy, size, h, col):
    kk = np.array(Image.fromarray((k * 255).astype(np.uint8)).resize((size, size), Image.BILINEAR), np.float32) / 255
    x0, y0 = int(cx - size / 2), int(cy - size / 2)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(RW, x0 + size), min(RH, y0 + size)
    if xa >= xb or ya >= yb: return
    sub = kk[ya - y0:yb - y0, xa - x0:xb - x0] * h
    reg = Hc[ya:yb, xa:xb]
    upd = sub > reg
    reg[upd] = sub[upd]
    Ac[ya:yb, xa:xb][upd] = col

class EggState:
    """curds that swirl with stirring."""
    def __init__(self, n=120, seed=3, spread=0.72):
        r = random.Random(seed)
        self.c = []
        for i in range(n):
            rad = PR * spread * math.sqrt(r.random())
            self.c.append(dict(a=r.uniform(0, 2 * math.pi), r=rad, k=r.randrange(len(KERNELS)),
                               s=r.uniform(60, 120), h=r.uniform(12, 24), sh=r.uniform(0.9, 1.06),
                               w=r.uniform(0.6, 1.4), born=r.random()))

def egg_mass(Hc, Ac, Gc, t, cook, swirl, spread=0.74, wob_seed=0):
    """Base creamy/liquid egg mass + curds. cook 0=raw liquid ... 1=soft set."""
    d = DIST
    edge = PR * spread * (1 + 0.04 * np.sin(np.arctan2(YY - PCY, XX - PCX) * 5 + t * 0.7))
    m = smoothstep(edge + 6, edge - 10, d)
    raw = np.array([250, 180, 30], np.float32); set_ = np.array([255, 216, 96], np.float32)
    col = raw * (1 - cook) + set_ * cook
    ripple = np.sin(d * 0.08 - t * 3) * 0.6 * (1 - cook)
    hb = m * (6 + ripple + 3 * cook)
    upd = hb > Hc - 10
    base_h = 10 + hb
    Hc[:] = np.where(m > 0.01, np.maximum(Hc, base_h), Hc)
    Ac[:] = np.where((m > 0.5)[..., None], col * (0.97 + 0.03 * noise(31, 6)[..., None]), Ac)
    Gc[:] = np.where(m > 0.5, 0.85, Gc)
    return col

def curds(Hc, Ac, Gc, es, t, cook, swirl, base=10):
    if cook <= 0.05: return
    col0 = np.array([255, 200, 60], np.float32); col1 = np.array([255, 222, 120], np.float32)
    for c in es.c:
        if c["born"] > cook * 1.15: continue
        grow = min(1, (cook * 1.15 - c["born"]) / 0.25)
        a = c["a"] + swirl * (0.6 + 0.8 * (1 - c["r"] / PR)) * c["w"]
        x = PCX + math.cos(a) * c["r"]; y = PCY + math.sin(a) * c["r"]
        col = (col0 * (1 - cook) + col1 * cook) * c["sh"]
        place(Hc, Ac, KERNELS[c["k"]], x, y, int(c["s"] * (0.4 + 0.6 * grow) * (0.6 + 0.4 * cook)), base + 6 + c["h"] * grow * (0.5 + 0.5 * cook), np.clip(col, 0, 255))

def yolk(Hc, Ac, Gc, x, y, r, s=1.0):
    if s <= 0.02: return
    d = np.sqrt((XX - x) ** 2 + (YY - y) ** 2)
    wr = r * 2.3 * s; yr = r * s
    aa = np.arctan2(YY - y, XX - x)
    white = smoothstep(wr + 3, wr - 8, d * (1 + 0.07 * np.sin(aa * 3 + x) + 0.05 * np.sin(aa * 5 + y)))
    hw = 10 + 5 * white
    Hc[:] = np.where(white > 0.02, np.maximum(Hc, hw), Hc)
    wcol = np.array([235, 232, 222], np.float32)
    wa = (0.45 + 0.4 * smoothstep(0.3, 0.0, white - 0.6))[..., None]
    Ac[:] = np.where((white > 0.3)[..., None], Ac * (1 - wa) + wcol * wa, Ac)
    Gc[:] = np.where(white > 0.3, 0.95, Gc)
    dome = np.clip(1 - (d / yr) ** 2, 0, 1)
    Hc[:] = np.where(dome > 0, np.maximum(Hc, 15 + np.sqrt(dome) * 16 * s), Hc)
    Ac[:] = np.where((dome > 0)[..., None], np.array([248, 150, 18], np.float32), Ac)
    Gc[:] = np.where(dome > 0, 1.0, Gc)

def butter(Hc, Ac, Gc, x, y, size, melt):
    hs = size * (1 - 0.6 * melt) / 2
    box = (np.abs(XX - x) < hs) & (np.abs(YY - y) < hs)
    soft = smoothstep(hs + 2, hs - 6, np.maximum(np.abs(XX - x), np.abs(YY - y)))
    h = 10 + soft * 26 * (1 - melt * 0.8)
    Hc[:] = np.where(soft > 0, np.maximum(Hc, h), Hc)
    Ac[:] = np.where((soft > 0.2)[..., None], np.array([250, 222, 120], np.float32), Ac)
    Gc[:] = np.where(soft > 0.2, 0.5, Gc)
    if melt > 0:  # puddle + foam
        d = np.sqrt((XX - x) ** 2 + (YY - y) ** 2); pr = size * (0.6 + 1.6 * melt)
        p = smoothstep(pr, pr - 8, d) * (soft < 0.2)
        Ac[:] = np.where((p > 0.3)[..., None], Ac * 0.4 + np.array([235, 190, 70], np.float32) * 0.6, Ac)
        Gc[:] = np.where(p > 0.3, 1.0, Gc)
        Hc[:] = np.where(p > 0.01, np.maximum(Hc, 10 + p * 2 + noise(41, 1.5) * 0.6 * p), Hc)

def dollop(Hc, Ac, Gc, x, y, r, spread=0.0):
    d = np.sqrt((XX - x) ** 2 + (YY - y) ** 2)
    rr = r * (1 + spread * 1.4)
    dome = np.clip(1 - (d / rr) ** 2, 0, 1)
    top = Hc.max() if False else 0
    base = gaussian_filter(Hc, 6)
    h = base + dome ** 0.8 * 13 * (1 - spread * 0.85) + 2 * dome
    m = dome > 0.0
    Hc[:] = np.where(m, np.maximum(Hc, h), Hc)
    a = smoothstep(0, 0.25, dome) * (1 - spread * 0.7)
    Ac[:] = Ac * (1 - a[..., None]) + np.array([255, 254, 248], np.float32) * a[..., None]
    Gc[:] = np.where(m & (a > 0.3), 0.25, Gc)

def stamp_chive(Hc, Ac, x, y, ang, L=24, w=8, hbase=None):
    ca, sa = math.cos(ang), math.sin(ang)
    x0, x1 = int(x - L), int(x + L + 1); y0, y1 = int(y - L), int(y + L + 1)
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(RW, x1), min(RH, y1)
    if x0 >= x1 or y0 >= y1: return
    px, py = XX[y0:y1, x0:x1] - x, YY[y0:y1, x0:x1] - y
    al = px * ca + py * sa; ac = -px * sa + py * ca
    m = (np.abs(al) < L / 2) & (np.abs(ac) < w / 2)
    prof = np.sqrt(np.clip(1 - (ac / (w / 2)) ** 2, 0, 1))
    reg = Hc[y0:y1, x0:x1]
    hb = reg.max() if hbase is None else hbase
    h = hb + 2 + prof * 5
    upd = m & (h > reg)
    reg[upd] = h[upd]
    Ac[y0:y1, x0:x1][upd] = np.array([60, 175, 50], np.float32) * (0.8 + 0.35 * prof[upd])[..., None]

def spatula_mask(x, y, ang):
    im = Image.new("L", (RW, RH), 0); d = ImageDraw.Draw(im)
    ca, sa = math.cos(ang), math.sin(ang)
    def P(a, b): return (x + a * ca - b * sa, y + a * sa + b * ca)
    d.polygon([P(-22, -48), P(30, -48), P(30, 48), P(-22, 48)], fill=255)
    d.polygon([P(25, -10), P(560, -14), P(560, 14), P(25, 10)], fill=200)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255

def spatula(Hc, Ac, Gc, x, y, ang, lift=0):
    m = spatula_mask(x, y, ang)
    h = 40 + lift + m * 14
    sel = m > 0.05
    Hc[:] = np.where(sel, np.maximum(Hc, h * smoothstep(0.05, 0.4, m) + Hc * (1 - smoothstep(0.05, 0.4, m))), Hc)
    Ac[:] = np.where((m > 0.4)[..., None], np.array([214, 56, 50], np.float32), Ac)
    Gc[:] = np.where(m > 0.4, 0.4, Gc)

def flame_ring(rgb, t, strength):
    if strength <= 0.01: return rgb
    d = DIST; ang = np.arctan2(YY - PCY, XX - PCX)
    flick = 0.6 + 0.4 * np.sin(ang * 22 + t * 25) * np.sin(ang * 9 - t * 13)
    ring = np.exp(-((d - PR - 10) / 9) ** 2) * flick * strength
    glow = np.exp(-((d - PR - 6) / 30) ** 2) * strength * 0.5
    col = np.array([90, 150, 255], np.float32)
    rgb = rgb + (ring * 1.4 + glow)[..., None] * col
    return np.clip(rgb, 0, 255)

def compose_pan(t, cook=0.0, swirl=0.0, es=None, egg=True, yolks=(), butter_s=None, flame=0.0,
                spat=None, cream=None, chives=(), salt=(), lift=0.0):
    Hc, Ac, Gc = [a.copy() for a in COUNTER]
    pH, pA, pG, pm, _ = PAN
    sel = pm > 0
    Hc[sel] = pH[sel] + 2; Ac[sel] = pA[sel]; Gc[sel] = pG[sel]
    if butter_s: butter(Hc, Ac, Gc, *butter_s)
    if egg: egg_mass(Hc, Ac, Gc, t, cook, swirl)
    for y_ in yolks: yolk(Hc, Ac, Gc, *y_)
    if es is not None: curds(Hc, Ac, Gc, es, t, cook, swirl)
    if cream: dollop(Hc, Ac, Gc, *cream)
    for ch in chives: stamp_chive(Hc, Ac, *ch)
    for (x, y) in salt:
        Ac[int(y):int(y) + 3, int(x):int(x) + 3] = 252
    if spat: spatula(Hc, Ac, Gc, *spat)
    rgb = shade(Hc, Ac, Gc)
    rgb = flame_ring(rgb, t, flame)
    im = Image.fromarray(rgb.astype(np.uint8)).resize((1080, 1920), Image.LANCZOS)
    if lift > 0:
        # pan lifted toward camera: scale up around pan centre, darker counter
        s = 1 + 0.07 * lift
        big = im.resize((int(1080 * s), int(1920 * s)), Image.BILINEAR)
        cx, cy = PCX * 1.5 * s, PCY * 1.5 * s
        im = big.crop((int(cx - PCX * 1.5), int(cy - PCY * 1.5), int(cx - PCX * 1.5) + 1080, int(cy - PCY * 1.5) + 1920))
    return im.filter(ImageFilter.UnsharpMask(2, 60, 2)).convert("RGBA")

# ---------------- falling particles (overlay at full res) ----------------
def falling(im, items):
    """items: (x_full, y_full, height_px, kind)"""
    d = ImageDraw.Draw(im, "RGBA")
    for x, y, h, kind in items:
        sx, sy = x + h * 0.35, y + h * 0.45
        if kind == "salt":
            d.rectangle([sx, sy, sx + 4, sy + 4], fill=(0, 0, 0, 70))
            d.rectangle([x - h * 0.0, y - h, x + 5, y - h + 5], fill=(255, 255, 255, 255))
        elif kind == "pepper":
            d.rectangle([x, y - h, x + 4, y - h + 4], fill=(30, 25, 20, 255))
        elif kind == "chive":
            s = 1 + h / 300
            d.line([(sx - 10, sy), (sx + 10, sy + 4)], fill=(0, 0, 0, 60), width=7)
            d.line([(x - 12 * s, y - h), (x + 12 * s, y - h + 5 * s)], fill=(80, 165, 60, 255), width=int(8 * s))

# ---------------- hero flat-lay (toast + eggs) ----------------
def hero_render(seed=7):
    r = random.Random(seed)
    # wood table
    n = noise(61, (60, 6)); fine = noise(62, (14, 1.2))
    grain = np.sin(XX * 0.03 + n * 2.0 + fine * 0.3)
    A = np.stack([150 + grain * 18 + fine * 6, 98 + grain * 13 + fine * 4, 60 + grain * 8 + fine * 3], -1).astype(np.float32)
    H = grain * 0.8 + fine * 0.3
    G = np.full(H.shape, 0.15, np.float32)
    # plate
    cx, cy, R = 360, 700, 330
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    plate = d < R
    prof = np.where(d < R * 0.72, 6, 6 + (np.clip((d - R * 0.72) / (R * 0.28), 0, 1) ** 1.5) * 22)
    prof = np.where(d > R - 10, prof * smoothstep(R + 2, R - 10, d), prof)
    H = np.where(plate, np.maximum(H, prof), H)
    A[plate] = np.array([238, 236, 230], np.float32)
    rimline = (np.abs(d - R * 0.86) < 3)
    A[rimline] = np.array([40, 70, 110], np.float32)
    G[plate] = 0.9
    # toast (rotated rounded square)
    ang = math.radians(-12); ca, sa = math.cos(ang), math.sin(ang)
    tx, ty = cx - 15, cy + 15
    px, py = XX - tx, YY - ty
    ax = px * ca + py * sa; ay = -px * sa + py * ca
    def rbox(hw, hh, rad):
        qx = np.maximum(np.abs(ax) - (hw - rad), 0); qy = np.maximum(np.abs(ay) - (hh - rad), 0)
        return np.sqrt(qx ** 2 + qy ** 2) - rad + np.minimum(np.maximum(np.abs(ax) - (hw - rad), np.abs(ay) - (hh - rad)), 0)
    sd = rbox(215, 190, 60) + 8 * np.clip((-ay - 120) / 70, 0, 1) * np.cos(ax / 60)  # domed loaf top
    toast = sd < 0
    crust = (sd > -16) & toast
    pores = noise(71, 1.3); pores2 = noise(72, 3)
    th = 34 + smoothstep(0, -14, sd) * 6 + pores * 1.2
    H = np.where(toast, np.maximum(H, th), H)
    tcol = np.stack([214 + pores2 * 10, 150 + pores2 * 12, 70 + pores2 * 8], -1)
    A = np.where(toast[..., None], tcol, A)
    A = np.where(crust[..., None], np.array([140, 80, 35], np.float32) + pores[..., None] * 6, A)
    G = np.where(toast, 0.2, G)
    # egg pile on toast
    es = EggState(n=230, seed=9, spread=0.62)
    pile = smoothstep(175, 60, np.sqrt(((XX - tx) / 1.05) ** 2 + ((YY - ty) / 0.95) ** 2))
    base = 40 + pile * 34
    m = pile > 0.02
    H = np.where(m, np.maximum(H, base), H)
    A = np.where((pile > 0.15)[..., None], np.array([250, 212, 100], np.float32), A)
    G = np.where(pile > 0.15, 0.5, G)
    cr = random.Random(4)
    for i in range(150):
        a = cr.uniform(0, 2 * math.pi); rr = 165 * math.sqrt(cr.random())
        x = tx + math.cos(a) * rr * 1.05; y = ty + math.sin(a) * rr * 0.95
        hb = 40 + float(smoothstep(175, 60, np.array(rr))) * 34
        col = np.array([255, 210 + cr.uniform(-8, 14), 90 + cr.uniform(-15, 30)], np.float32)
        place(H, A, KERNELS[cr.randrange(14)], x, y, int(cr.uniform(60, 115)), hb + cr.uniform(10, 22), np.clip(col, 0, 255))
    G = np.where(pile > 0.15, 0.7, G)
    # dollop of crème fraîche
    dollop(H, A, G, tx + 40, ty - 50, 34)
    # chives & pepper
    for i in range(45):
        a = cr.uniform(0, 2 * math.pi); rr = 170 * math.sqrt(cr.random())
        stamp_chive(H, A, tx + math.cos(a) * rr, ty + math.sin(a) * rr, cr.uniform(0, math.pi), L=cr.uniform(18, 28), w=8)
    for i in range(120):
        a = cr.uniform(0, 2 * math.pi); rr = 175 * math.sqrt(cr.random())
        x, y = int(tx + math.cos(a) * rr), int(ty + math.sin(a) * rr)
        A[y:y + 2, x:x + 3] = (40, 32, 25)
    # a few loose chives on plate & salt flakes
    for i in range(9):
        a = cr.uniform(0, 2 * math.pi); rr = cr.uniform(235, 285)
        stamp_chive(H, A, cx + math.cos(a) * rr, cy + math.sin(a) * rr, cr.uniform(0, math.pi), L=24, w=8, hbase=8)
    rgb = shade(H, A, G, shininess=50)
    # warm grade
    rgb = np.clip(rgb * np.array([1.04, 1.0, 0.93]), 0, 255)
    return Image.fromarray(rgb.astype(np.uint8)).resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 70, 2))

def steam(im, t, cx=525, cy=1050, strength=1.0):
    L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    r = random.Random(1)
    for i in range(14):
        ph = (t * 0.35 + i / 14) % 1
        x = cx + r.uniform(-200, 200) + math.sin(t * 1.3 + i) * 40 * ph
        y = cy - ph * 700
        s = 60 + ph * 140
        a = int(55 * math.sin(ph * math.pi) * strength)
        d.ellipse([x - s, y - s * 0.7, x + s, y + s * 0.7], fill=(255, 255, 255, a))
    L = L.filter(ImageFilter.GaussianBlur(38))
    im.alpha_composite(L)
    return im
