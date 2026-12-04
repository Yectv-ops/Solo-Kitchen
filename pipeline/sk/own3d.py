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

# =====================================================================================
# Generic food kit (added for videos 002/003). All functions draw into (H, A, G) heightfield
# layers at render resolution RW x RH; finish with shade() -> rgb, then to_full().
# =====================================================================================
from scipy.ndimage import distance_transform_edt

def blank(H0=0.0, col=(0, 0, 0), g=0.1):
    return (np.full((RH, RW), H0, np.float32), np.zeros((RH, RW, 3), np.float32) + np.array(col, np.float32),
            np.full((RH, RW), g, np.float32))

def to_full(rgb, sharpen=True, grade=(1, 1, 1)):
    rgb = np.clip(rgb * np.array(grade, np.float32), 0, 255)
    im = Image.fromarray(rgb.astype(np.uint8)).resize((1080, 1920), Image.LANCZOS)
    if sharpen: im = im.filter(ImageFilter.UnsharpMask(2, 60, 2))
    return im.convert("RGBA")

# ---------- surfaces ----------
def surface_wood(seed=61, tint=(150, 98, 60)):
    n = noise(seed, (60, 6)); fine = noise(seed + 1, (14, 1.2))
    grain = np.sin(XX * 0.03 + n * 2.0 + fine * 0.3)
    A = np.stack([tint[0] + grain * 18 + fine * 6, tint[1] + grain * 13 + fine * 4, tint[2] + grain * 8 + fine * 3], -1).astype(np.float32)
    return (grain * 0.8 + fine * 0.3).astype(np.float32), A, np.full((RH, RW), 0.15, np.float32)

def surface_gingham(c1=(196, 40, 36), c2=(250, 244, 232), cell=46, ang=8):
    """Woven red/white check tablecloth with thread texture and soft folds."""
    a = math.radians(ang); u = XX * math.cos(a) + YY * math.sin(a); v = -XX * math.sin(a) + YY * math.cos(a)
    bu = (np.floor(u / cell) % 2).astype(np.float32); bv = (np.floor(v / cell) % 2).astype(np.float32)
    k = (bu + bv) / 2  # 0 white, .5 mid, 1 red
    c1 = np.array(c1, np.float32); c2 = np.array(c2, np.float32)
    A = c2 * (1 - k[..., None]) + c1 * k[..., None]
    weave = (np.sin(u * 1.9) * np.sin(v * 1.9)) * 0.35
    folds = noise(81, 70) * 4 + noise(82, 25) * 1.2
    A = A * (0.97 + 0.03 * noise(83, 1.4)[..., None])
    return (folds + weave).astype(np.float32), A.astype(np.float32), np.full((RH, RW), 0.05, np.float32)

def surface_stone(col=(226, 222, 214), vein=(150, 146, 140), seed=91):
    n = noise(seed, 30); n2 = noise(seed + 1, 6)
    v = np.exp(-np.abs(np.sin(XX * 0.012 + YY * 0.006 + n * 2.2 + n2 * 0.3)) * 9)
    A = np.array(col, np.float32) * (1 - 0.5 * v[..., None]) + np.array(vein, np.float32) * 0.5 * v[..., None]
    A = A + noise(seed + 2, 1.2)[..., None] * 3
    return (n * 0.3).astype(np.float32), A.astype(np.float32), np.full((RH, RW), 0.35, np.float32)

def surface_linen(col=(70, 72, 76), seed=95):
    n = noise(seed, 1.0); w = np.sin(XX * 2.2) * 0.3 + np.sin(YY * 2.2) * 0.3
    A = np.array(col, np.float32) + (n * 4 + w * 6)[..., None]
    return (w + noise(seed + 1, 40) * 2).astype(np.float32), A.astype(np.float32), np.full((RH, RW), 0.04, np.float32)

# ---------- vessels ----------
def plate(Hc, Ac, Gc, cx, cy, R, col=(240, 238, 232), rim_col=None, base=0):
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); m = d < R
    prof = np.where(d < R * 0.72, 6, 6 + (np.clip((d - R * 0.72) / (R * 0.28), 0, 1) ** 1.5) * 22)
    prof = np.where(d > R - 10, prof * smoothstep(R + 2, R - 10, d), prof)
    Hc[:] = np.where(m, np.maximum(Hc, base + prof), Hc)
    Ac[m] = np.array(col, np.float32)
    if rim_col is not None: Ac[np.abs(d - R * 0.86) < 3] = np.array(rim_col, np.float32)
    Gc[m] = 0.9
    return d

def bowl(Hc, Ac, Gc, cx, cy, R, col=(52, 54, 58), inner=(64, 66, 70), wall=0.14, depth=26, speck=True):
    """Deep bowl seen from above: raised rim, inner floor lower. Returns (inner_radius, floor_height)."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); m = d < R
    rin = R * (1 - wall)
    rim = np.clip(1 - np.abs(d - (rin + R) / 2) / ((R - rin) / 2), 0, 1) ** 0.5
    floor = 14 + depth * 0.15
    inside_prof = floor + depth * smoothstep(rin * 0.55, rin, d) ** 2
    h = np.where(d < rin, inside_prof, floor + depth + rim * 10)
    h = np.where(d > R - 6, h * smoothstep(R + 2, R - 6, d), h)
    Hc[:] = np.where(m, np.maximum(Hc, h), Hc)
    A_in = np.array(inner, np.float32); A_out = np.array(col, np.float32)
    Ac[:] = np.where(m[..., None], np.where((d < rin)[..., None], A_in, A_out), Ac)
    Gc[m] = 0.8; Gc[m & (d < rin)] = 0.15
    if speck:
        s = noise(97, 0.7) > 2.3
        Ac[m & s] = Ac[m & s] * 0.6 + 200 * 0.4
    return rin, floor

def saucepan(Hc, Ac, Gc, cx, cy, R, handle_ang=40, body=(150, 152, 160), floor=(38, 38, 42)):
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); inside = d < R
    rim_prof = np.clip(1 - np.abs(d - (R - 8)) / 11, 0, 1)
    Hc[:] = np.where(inside, np.maximum(Hc, 10.0), Hc); Hc[:] = np.maximum(Hc, rim_prof ** 0.6 * 48 * (d < R + 4))
    ang = math.radians(handle_ang); ux, uy = math.cos(ang), math.sin(ang)
    px, py = XX - cx, YY - cy; along = px * ux + py * uy; across = -px * uy + py * ux
    hm = (along > R - 5) & (along < R + 360) & (np.abs(across) < 18 + (along - R) * 0.01)
    Hc[:] = np.where(hm, np.maximum(Hc, np.clip(1 - (np.abs(across) / 22) ** 2, 0, 1) ** 0.5 * 26 + 12), Hc)
    Ac[inside] = np.array(floor, np.float32) + noise(21, (0.6, 6))[inside][..., None] * 2
    rim = rim_prof > 0.05
    Ac[rim] = np.array(body, np.float32); Ac[hm] = np.array([28, 28, 30], np.float32)
    Gc[inside] = 0.35; Gc[rim] = 0.95; Gc[hm] = 0.5
    return d

# ---------- tubes / strands ----------
def tube(Hc, Ac, Gc, pts, w, base, col, g=0.6, col_fn=None, hscale=0.9):
    """Rounded tube along a polyline (spaghetti, mayo zigzag...). pts in render px."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0 = int(max(0, min(xs) - w - 2)), int(max(0, min(ys) - w - 2))
    x1, y1 = int(min(RW, max(xs) + w + 3)), int(min(RH, max(ys) + w + 3))
    if x0 >= x1 or y0 >= y1: return
    im = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).line([(x - x0, y - y0) for x, y in pts], fill=255, width=int(max(1, w)), joint="curve")
    m = np.asarray(im) > 127
    if not m.any(): return
    dist = gaussian_filter(distance_transform_edt(m).astype(np.float32), 1.1); r = w / 2
    prof = np.sqrt(np.clip(1 - (1 - np.clip(dist / r, 0, 1)) ** 2, 0, 1))
    reg = Hc[y0:y1, x0:x1]; bh = base if np.isscalar(base) else base[y0:y1, x0:x1]
    h = bh + prof * r * hscale
    upd = m & (h > reg)
    reg[upd] = h[upd]
    c = np.array(col, np.float32)
    sub = Ac[y0:y1, x0:x1]
    if col_fn is not None: sub[upd] = col_fn(x0, y0, upd)
    else: sub[upd] = c * (0.92 + 0.1 * prof[upd])[..., None]
    Gc[y0:y1, x0:x1][upd] = g

def spaghetti_nest(Hc, Ac, Gc, cx, cy, R, n=150, seed=3, base=10, col=(240, 205, 120), sauce=None, w=7.5, lift=26):
    """Twirled nest of pasta strands. sauce: (colour, amount 0..1) tints strands toward sauce colour."""
    r = random.Random(seed)
    for i in range(n):
        rr = R * (0.15 + 0.85 * r.random() ** 0.7); a0 = r.uniform(0, 2 * math.pi)
        span = r.uniform(1.2, 3.2); ecc = r.uniform(0.75, 1.0); off = (r.uniform(-0.2, 0.2) * R, r.uniform(-0.2, 0.2) * R)
        pts = []
        for k in range(40):
            a = a0 + span * k / 39
            rk = rr * (1 + 0.08 * math.sin(a * 3 + i))
            pts.append((cx + off[0] * (1 - rk / R) + math.cos(a) * rk, cy + off[1] * (1 - rk / R) + math.sin(a) * rk * ecc))
        hb = base + lift * (1 - (rr / R) ** 2) + i * 0.06
        c = np.array(col, np.float32) * r.uniform(0.93, 1.04)
        if sauce is not None:
            sc, amt = sauce; c = c * (1 - amt * r.uniform(0.5, 1)) + np.array(sc, np.float32) * amt * r.uniform(0.5, 1)
        tube(Hc, Ac, Gc, pts, w, hb, np.clip(c, 0, 255), g=0.75)

def zigzag(cx, cy, wdt, hgt, n=7, ang=0.0, wob=0.0, seed=0):
    r = random.Random(seed); pts = []
    ca, sa = math.cos(ang), math.sin(ang)
    for k in range(n * 8 + 1):
        t = k / (n * 8); x = (t - 0.5) * wdt; y = math.sin(t * n * math.pi) * hgt / 2 + wob * math.sin(t * 17 + seed)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts

def partial(pts, f):
    k = max(2, int(len(pts) * clamp01(f))); return pts[:k]

def clamp01(x): return max(0.0, min(1.0, x))

# ---------- tomato / onion / sauce ----------
def plum_tomato(Hc, Ac, Gc, x, y, L, Wd, ang, base=10, col=(205, 40, 28), s=1.0):
    if s <= 0.02: return
    ca, sa = math.cos(ang), math.sin(ang)
    px, py = XX - x, YY - y; u = (px * ca + py * sa) / (L * s / 2); v = (-px * sa + py * ca) / (Wd * s / 2)
    q = 1 - u * u - v * v; m = q > 0
    if not m.any(): return
    h = base + np.sqrt(np.clip(q, 0, 1)) * Wd * s * 0.45
    upd = m & (h > Hc)
    Hc[upd] = h[upd]
    c = np.array(col, np.float32)
    Ac[upd] = (c * (0.85 + 0.2 * np.sqrt(np.clip(q[upd], 0, 1)))[..., None])
    Gc[upd] = 1.0

def onion_half(Hc, Ac, Gc, x, y, r, base=10, ang=0.0, s=1.0, cooked=0.0):
    """Cut face up: concentric ring ridges."""
    if s <= 0.02: return
    r = r * s
    ca, sa = math.cos(ang), math.sin(ang)
    px, py = XX - x, YY - y; u = (px * ca + py * sa); v = (-px * sa + py * ca) / 0.88
    d = np.sqrt(u * u + v * v); m = d < r
    if not m.any(): return
    rings = (0.5 + 0.5 * np.cos(d / r * 15 * math.pi)) ** 6
    h = base + 16 * s + rings * 0.7 - (d / r) ** 4 * 8
    upd = m & (h > Hc)
    Hc[upd] = h[upd]
    raw = np.array([246, 236, 228], np.float32); ring = np.array([214, 180, 190], np.float32)
    ck = np.array([236, 150, 110], np.float32)
    col = raw[None] * (1 - 0.6 * rings[upd])[..., None] + ring[None] * 0.6 * rings[upd][..., None]
    col = col * (1 - cooked) + ck * cooked
    edge = (d[upd] > r * 0.93)[..., None]
    col = np.where(edge, np.array([200, 150, 120], np.float32) * (1 - cooked) + np.array([170, 70, 50], np.float32) * cooked, col)
    Ac[upd] = col; Gc[upd] = 0.6 + 0.3 * cooked

def butter_block(Hc, Ac, Gc, x, y, w, h, base=10, melt=0.0, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    px, py = XX - x, YY - y; u = px * ca + py * sa; v = -px * sa + py * ca
    hw, hh = w / 2 * (1 - 0.5 * melt), h / 2 * (1 - 0.5 * melt)
    q = np.maximum(np.abs(u) - hw, np.abs(v) - hh)
    soft = smoothstep(4, -5, q)
    m = soft > 0.01
    hh_ = base + soft * 22 * (1 - melt * 0.85)
    upd = m & (hh_ > Hc)
    Hc[upd] = hh_[upd]; Ac[upd & (soft > 0.2)] = np.array([252, 226, 130], np.float32); Gc[upd] = 0.45

def sauce_surface(Hc, Ac, Gc, cx, cy, R, t, chunk=1.0, fat=0.0, bubbles=1.0, seed=5, col=(186, 34, 22), level=18):
    """Tomato sauce in a pan: chunky pieces, simmer bubbles, butterfat sheen pooling at the rim."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); m = d < R - 6
    n1 = noise(seed, 6); n2 = noise(seed + 1, 2)
    h = level + n1 * 0.45 + n2 * 0.12
    Hc[:] = np.where(m, np.maximum(Hc, h), Hc)
    c = np.array(col, np.float32)
    Ac[:] = np.where(m[..., None], c * (0.9 + 0.08 * n1[..., None]), Ac)
    Gc[:] = np.where(m, 0.9, Gc)
    r = random.Random(seed)
    for i in range(int(26 * chunk)):
        a = r.uniform(0, 2 * math.pi); rr = (R - 40) * math.sqrt(r.random())
        place(Hc, Ac, KERNELS[r.randrange(len(KERNELS))], cx + math.cos(a) * rr, cy + math.sin(a) * rr,
              int(r.uniform(40, 85) * (0.5 + 0.5 * chunk)), level + r.uniform(2.5, 5) * chunk, c * r.uniform(1.02, 1.14))
    if fat > 0:  # orange butterfat pooling near rim + floating droplets
        ring = smoothstep(R * 0.62, R - 10, d) * m * (0.55 + 0.45 * noise(seed + 7, 9)) * fat
        fc = np.array([238, 120, 30], np.float32)
        Ac[:] = Ac * (1 - 0.6 * ring[..., None]) + fc * 0.6 * ring[..., None]
        Gc[:] = np.maximum(Gc, ring * 1.6)
        for i in range(int(40 * fat)):
            a = r.uniform(0, 2 * math.pi) + t * 0.05; rr = (R - 30) * math.sqrt(r.random())
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr; s_ = r.uniform(5, 14)
            dd = (XX[int(y) - 16:int(y) + 16, int(x) - 16:int(x) + 16] - x) ** 2 + (YY[int(y) - 16:int(y) + 16, int(x) - 16:int(x) + 16] - y) ** 2
            mm = dd < s_ * s_
            sub = Ac[int(y) - 16:int(y) + 16, int(x) - 16:int(x) + 16]; sub[mm] = sub[mm] * 0.4 + fc * 0.6
            Gc[int(y) - 16:int(y) + 16, int(x) - 16:int(x) + 16][mm] = 2.0
    if bubbles > 0:
        rb = random.Random(int(t * 7) + seed)
        for i in range(int(14 * bubbles)):
            ph = (t * 1.3 + i * 0.37) % 1; rr0 = random.Random(i + seed * 31)
            a = rr0.uniform(0, 2 * math.pi); rr = (R - 50) * math.sqrt(rr0.random())
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            br = 4 + 12 * math.sin(ph * math.pi)
            dd = np.sqrt((XX - x) ** 2 + (YY - y) ** 2); dome = np.clip(1 - (dd / br) ** 2, 0, 1)
            sel = dome > 0
            Hc[sel] = np.maximum(Hc[sel], level + 6 + np.sqrt(dome[sel]) * br * 0.8)
            Gc[sel] = 1.6

# ---------- rice bowl kit ----------
RICE_K = []
for i in range(6):
    s = 24; y, x = np.mgrid[0:s, 0:s].astype(np.float32) / (s - 1) * 2 - 1
    a = i / 6 * math.pi; xr = x * math.cos(a) + y * math.sin(a); yr = (-x * math.sin(a) + y * math.cos(a)) / 0.45
    RICE_K.append((np.clip(1 - (xr ** 2 + yr ** 2), 0, 1) ** 0.7).astype(np.float32))

def rice_mound(Hc, Ac, Gc, cx, cy, R, base, dome=20, n=4200, seed=4, col=(255, 253, 246), tint=None, mix=0.0):
    """Mound of individual rice grains. tint: (colour, amount) for soy-stained rice."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); m = d < R
    hb = base + dome * np.clip(1 - (d / R) ** 2, 0, 1)
    Hc[:] = np.where(m, np.maximum(Hc, hb), Hc); S = Hc.copy()
    c0 = np.array(col, np.float32)
    if tint is not None: c0 = c0 * (1 - tint[1]) + np.array(tint[0], np.float32) * tint[1]
    Ac[:] = np.where(m[..., None], c0 * 0.9, Ac); Gc[:] = np.where(m, 0.5, Gc)
    r = random.Random(seed)
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); rr = R * math.sqrt(r.random()) * 0.98
        x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
        h0 = float(S[int(y), int(x)])
        cc = c0 * r.uniform(0.93, 1.04)
        if tint is not None and r.random() < 0.3: cc = cc * 0.9
        placek(Hc, Ac, RICE_K[r.randrange(6)], x, y, int(r.uniform(17, 22)), h0 + r.uniform(2.5, 4.5), cc)
    Gc[:] = np.where(m, 0.65, Gc)

def placek(Hc, Ac, k, cx, cy, size, h, col):
    kk = k if k.shape[0] == size else np.array(Image.fromarray((k * 255).astype(np.uint8)).resize((size, size), Image.BILINEAR), np.float32) / 255
    x0, y0 = int(cx - size / 2), int(cy - size / 2)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(RW, x0 + size), min(RH, y0 + size)
    if xa >= xb or ya >= yb: return
    sub = kk[ya - y0:yb - y0, xa - x0:xb - x0]
    reg = Hc[ya:yb, xa:xb]; hh = (h - 4) + sub * 4
    upd = (sub > 0.05) & (hh > reg)
    reg[upd] = hh[upd]; Ac[ya:yb, xa:xb][upd] = col

def salmon_flakes(Hc, Ac, Gc, cx, cy, R, base, n=26, seed=8, s=1.0, items=None):
    """Flaked cooked salmon: pink-coral chunks with pale fat lines."""
    r = random.Random(seed); out = []
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); rr = R * math.sqrt(r.random())
        x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
        sz = int(r.uniform(50, 86) * s); k = KERNELS[r.randrange(len(KERNELS))]
        if sz < 4: continue
        kk = np.array(Image.fromarray((k * 255).astype(np.uint8)).resize((sz, sz), Image.BILINEAR), np.float32) / 255
        x0, y0 = int(x - sz / 2), int(y - sz / 2); xa, ya = max(0, x0), max(0, y0); xb, yb = min(RW, x0 + sz), min(RH, y0 + sz)
        if xa >= xb or ya >= yb: continue
        sub = kk[ya - y0:yb - y0, xa - x0:xb - x0]
        ang = r.uniform(0, math.pi); lx = (XX[ya:yb, xa:xb] - x) * math.cos(ang) + (YY[ya:yb, xa:xb] - y) * math.sin(ang)
        stripes = (np.sin(lx * 0.45) > 0.93)
        hh = base + sub * r.uniform(12, 18) + stripes * 0.8
        reg = Hc[ya:yb, xa:xb]; upd = (sub > 0.06) & (hh > reg)
        reg[upd] = hh[upd]
        cc = np.array([248, 128, 96], np.float32) * r.uniform(0.92, 1.05)
        col = np.where(stripes[..., None], np.array([250, 196, 172], np.float32), cc)
        Ac[ya:yb, xa:xb][upd] = col[upd]; Gc[ya:yb, xa:xb][upd] = 0.7

def ice_cube(Hc, Ac, Gc, x, y, size, base, melt=0.0, ang=0.3):
    s = size * (1 - 0.65 * melt)
    if s < 3: return
    ca, sa = math.cos(ang), math.sin(ang)
    px, py = XX - x, YY - y; u = px * ca + py * sa; v = -px * sa + py * ca
    q = np.maximum(np.abs(u), np.abs(v)) - s / 2 + 6
    rq = np.sqrt(np.maximum(np.abs(u) - s / 2 + 6, 0) ** 2 + np.maximum(np.abs(v) - s / 2 + 6, 0) ** 2)
    m = rq < 6
    h = base + s * 0.6 * (1 - melt * 0.4) + np.sqrt(np.clip(36 - rq ** 2, 0, 36)) - 6
    upd = m & (h > Hc)
    Hc[upd] = h[upd]
    Ac[upd] = Ac[upd] * 0.25 + np.array([200, 228, 246], np.float32) * 0.75
    Gc[upd] = 2.2

def avocado_fan(Hc, Ac, Gc, cx, cy, base, n=6, ang0=-0.6, spread=0.22, L=150, Wd=44, s=1.0):
    for i in range(n):
        a = ang0 + i * spread; ca, sa = math.cos(a), math.sin(a)
        x, y = cx + ca * 18 * i * s, cy + sa * 18 * i * s
        px, py = XX - x, YY - y; u = (px * ca + py * sa) / (L * s / 2); v = (-px * sa + py * ca) / (Wd * s / 2)
        v2 = v + 0.35 * (1 - u * u)  # crescent bend
        q = 1 - u * u - v2 * v2; m = q > 0
        if not m.any(): continue
        h = base + 4 + i * 1.5 + np.sqrt(np.clip(q, 0, 1)) * 9
        upd = m & (h > Hc); Hc[upd] = h[upd]
        inner = np.array([214, 222, 110], np.float32); outer = np.array([120, 168, 60], np.float32)
        tq = np.clip(q[upd] * 2.2, 0, 1)[..., None]
        col = outer * (1 - tq) + inner * tq
        skin = (q[upd] < 0.08) & (v2[upd] < 0)
        col[skin] = np.array([40, 62, 30], np.float32)
        Ac[upd] = col; Gc[upd] = 0.8

def nori_sheet(Hc, Ac, Gc, x, y, w, h, ang, base, curl=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    px, py = XX - x, YY - y; u = px * ca + py * sa; v = -px * sa + py * ca
    m = (np.abs(u) < w / 2) & (np.abs(v) < h / 2)
    hh = base + 2 + curl * (u / (w / 2)) ** 2 * 10 + noise(99, 3) * 0.25
    upd = m & (hh > Hc); Hc[upd] = hh[upd]
    Ac[upd] = np.array([34, 48, 36], np.float32) + noise(98, 3)[upd][..., None] * 3
    Gc[upd] = 0.35

def parchment(Hc, Ac, Gc, cx, cy, size, base, cover=1.0, alpha=0.9):
    """Square parchment sheet slid over the bowl. cover: 0..1 slide-in from the right."""
    off = (1 - cover) * 900
    m = (np.abs(XX - cx - off) < size / 2) & (np.abs(YY - cy) < size / 2)
    if not m.any(): return
    cr = noise(101, 7) * 0.6 + noise(102, 26) * 2.2
    hh = np.maximum(Hc, base) + 3 + cr
    Hc[m] = hh[m]
    pc = np.array([240, 228, 205], np.float32)
    Ac[m] = Ac[m] * (1 - alpha) + pc * alpha; Gc[m] = 0.3

def sauce_dollop(Hc, Ac, Gc, cx, cy, R, base, col=(192, 36, 22), chunks=18, seed=2, h=24, gloss=1.3):
    """Smooth glossy mound of tomato sauce (spooned on pasta) with a few soft chunks."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    ang = np.arctan2(YY - cy, XX - cx)
    edge = R * (1 + 0.12 * np.sin(ang * 5 + seed) + 0.06 * np.sin(ang * 11))
    dome = np.clip(1 - (d / edge) ** 2, 0, 1)
    m = dome > 0
    hh = (base if np.isscalar(base) else base) + dome ** 0.6 * h + noise(seed + 50, 4) * 0.3 * dome
    upd = m & (hh > Hc - 4)
    Hc[upd] = np.maximum(Hc[upd], hh[upd])
    c = np.array(col, np.float32)
    Ac[upd] = c * (0.92 + 0.1 * noise(seed + 51, 5)[upd])[..., None]
    Gc[upd] = gloss
    r = random.Random(seed)
    for i in range(chunks):
        a = r.uniform(0, 2 * math.pi); rr = R * 0.75 * math.sqrt(r.random())
        x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
        hb = float(Hc[int(y), int(x)])
        place(Hc, Ac, KERNELS[r.randrange(len(KERNELS))], x, y, int(r.uniform(22, 40)), hb + r.uniform(2, 5), c * r.uniform(1.02, 1.15))

def cheese_snow(Hc, Ac, Gc, cx, cy, R, n=200, seed=6, col=(250, 240, 205)):
    r = random.Random(seed)
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); rr = R * math.sqrt(r.random()); x = cx + math.cos(a) * rr; y = cy + math.sin(a) * rr
        if not (2 <= x < RW - 3 and 2 <= y < RH - 3): continue
        an = r.uniform(0, 3.14); L = r.uniform(3, 8)
        tube(Hc, Ac, Gc, [(x, y), (x + math.cos(an) * L, y + math.sin(an) * L)], 3, float(Hc[int(y), int(x)]) + 0.5, col, g=0.2)

def surface_plain(col=(226, 218, 204), seed=111):
    n = noise(seed, 60); f = noise(seed + 1, 1.0)
    A = np.array(col, np.float32) + (n * 5 + f * 2.5)[..., None]
    return (n * 0.6 + f * 0.15).astype(np.float32), A.astype(np.float32), np.full((RH, RW), 0.12, np.float32)

def placemat(Hc, Ac, Gc, cx, cy, R, col=(196, 160, 110)):
    """Round woven bamboo/rattan placemat: concentric rounded ridges."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); m = d < R
    rid = np.abs(np.sin(d * 0.42)) ** 0.5
    h = 2 + rid * 2.2
    Hc[:] = np.where(m, np.maximum(Hc, h), Hc)
    c = np.array(col, np.float32)
    Ac[:] = np.where(m[..., None], c * (0.8 + 0.25 * rid[..., None]) + noise(112, (1, 8))[..., None] * 4, Ac)
    Gc[:] = np.where(m, 0.3, Gc)

# =====================================================================================
# Mug-cake kit (video 004): mug from above, glossy batter, domed sponge, molten centre.
# =====================================================================================
def mug(Hc, Ac, Gc, cx, cy, R, col=(238, 230, 216), inner=(226, 216, 200), handle_ang=-20, wall=0.15):
    """Ceramic mug seen from above: thick rim, deep inside, loop handle. Returns (inner_radius, floor_height)."""
    rin, fl = bowl(Hc, Ac, Gc, cx, cy, R, col=col, inner=inner, wall=wall, depth=34, speck=False)
    a = math.radians(handle_ang); ux, uy = math.cos(a), math.sin(a)
    hx, hy = cx + ux * (R + 52), cy + uy * (R + 52)
    d = np.sqrt((XX - hx) ** 2 + (YY - hy) ** 2)
    ring = np.clip(1 - np.abs(d - 54) / 17, 0, 1) ** 0.6
    along = (XX - cx) * ux + (YY - cy) * uy
    m = (ring > 0) & (along > R - 12)
    h = 30 + ring * 16
    Hc[:] = np.where(m, np.maximum(Hc, h), Hc)
    Ac[m] = np.array(col, np.float32); Gc[m] = 0.85
    # glaze highlight band on rim
    dd = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    band = (np.abs(dd - (rin + R) / 2) < (R - rin) * 0.25)
    Ac[band] = Ac[band] * 0.96 + 8
    return rin, fl

def batter(Hc, Ac, Gc, cx, cy, rin, level, swirl=1.0, mix=1.0, t=0.0, col=(74, 40, 26), dry=None, seed=3):
    """Glossy cake batter poured into the mug up to `level` (fills only where the vessel is lower, so the inner wall
    stays visible). swirl: spoon spiral ridges. mix<1 shows unmixed powder wedges: dry=[(colour, a0, a1), ...]."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    m = (d < rin) & (Hc < level)
    ang = np.arctan2(YY - cy, XX - cx)
    sp = np.sin(ang - np.log(d + 8) * 7 - t * 3) * swirl * smoothstep(8, 40, d)
    h = level + sp * 2.6 + noise(seed, 5) * 0.3
    Hc[m] = np.maximum(Hc[m], h[m])
    c = np.array(col, np.float32)
    A = c * (0.95 + 0.07 * sp[..., None]) + noise(seed + 1, 3)[..., None] * 1.5
    if dry is not None and mix < 1:
        for dc, a0, a1 in dry:
            w = ((ang - a0) % (2 * math.pi)) < ((a1 - a0) % (2 * math.pi))
            k = np.clip((1 - mix) * (0.85 + 0.25 * noise(seed + 7, 1.5)), 0, 1)
            A = np.where(w[..., None], A * (1 - k[..., None]) + np.array(dc, np.float32) * k[..., None], A)
            Hc[m & w] += (1 - mix) * (noise(seed + 8, 1.0)[m & w] * 1.2 + 3)
        Gc[m] = 1.5 * mix + 0.1
    else:
        Gc[m] = 1.5
    Ac[m] = A[m]
    return d

def cake_top(Hc, Ac, Gc, cx, cy, rin, level, dome=46, col=(104, 62, 42), seed=5, crack=1.0):
    """Risen microwave sponge domed above the rim: porous crumb, a central fissure with lighter crumb inside."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); m = d < rin + 1
    prof = np.clip(1 - (d / (rin + 1)) ** 2, 0, 1) ** 0.55
    pores = np.clip(noise(seed, 1.3), -3, 0.4) * 1.1 + noise(seed + 1, 4.5) * 1.2
    r = random.Random(seed); im = Image.new("L", (RW, RH), 0); dr = ImageDraw.Draw(im)
    a = r.uniform(0, math.pi)
    for j, (L, w) in enumerate([(0.75, 22), (0.4, 12), (0.35, 10)]):
        aa = a + (0 if j == 0 else r.uniform(0.9, 2.2)); ox, oy = (0, 0) if j == 0 else (math.cos(a) * rin * 0.3 * (1 if j == 1 else -1), math.sin(a) * rin * 0.3 * (1 if j == 1 else -1))
        pts = [(cx + ox + math.cos(aa) * rin * L * (k / 10 - 0.5) * 2 + r.uniform(-6, 6), cy + oy + math.sin(aa) * rin * L * (k / 10 - 0.5) * 2 + r.uniform(-6, 6)) for k in range(11)]
        dr.line(pts, fill=255, width=w, joint="curve")
    cr = gaussian_filter(np.asarray(im, np.float32) / 255, 3.0) * crack
    h = level + prof * dome + pores - cr * 12
    Hc[m] = np.maximum(Hc[m], h[m])
    c = np.array(col, np.float32)
    A = c * (0.9 + 0.12 * prof[..., None]) + pores[..., None] * 7
    A = A * (1 - 0.15 * cr[..., None]) + np.array([40, 22, 10], np.float32) * cr[..., None] * 0.3
    Ac[m] = A[m]; Gc[m] = 0.1 + 0.25 * cr[m]
    return d

def molten_scoop(Hc, Ac, Gc, cx, cy, R, base, col=(212, 146, 66), seed=9):
    """Spooned-out hollow in the sponge with a glossy molten peanut-butter pool welling up."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); ang = np.arctan2(YY - cy, XX - cx)
    edge = R * (1 + 0.09 * np.sin(ang * 4 + seed) + 0.05 * np.sin(ang * 9 + 1) + 0.04 * noise(seed, 2))
    k = np.clip(1 - d / edge, 0, 1); m = k > 0
    Hc[m] = np.minimum(Hc[m], (base - 4 - 16 * np.sqrt(k))[m] + noise(seed + 1, 1.2)[m] * 1.5)
    ring = (d < edge * 1.15) & ~m
    Ac[ring] = Ac[ring] * 0.75
    Ac[m] = Ac[m] * 0.72  # moist inner crumb
    pool = d < edge * 0.78
    lvl = base - 14 + 2 * np.clip(1 - d / (edge * 0.78), 0, 1) ** 0.5
    Hc[pool] = lvl[pool] + noise(seed + 2, 6)[pool] * 0.3
    c = np.array(col, np.float32)
    fl = np.sin(ang * 2 + d * 0.09) * 0.5 + 0.5
    A = c * (0.88 + 0.16 * fl[..., None])
    rimk = smoothstep(edge * 0.6, edge * 0.78, d)
    A = A * (1 - 0.25 * rimk[..., None]) + np.array([90, 50, 30], np.float32) * 0.25 * rimk[..., None]
    Ac[pool] = A[pool]; Gc[pool] = 2.0
def pb_blob(Hc, Ac, Gc, cx, cy, R, base, col=(206, 140, 62), seed=4, h=20, swirl=True):
    """Peanut-butter dollop: glossy, ridged swirl top."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); ang = np.arctan2(YY - cy, XX - cx)
    edge = R * (1 + 0.1 * np.sin(ang * 3 + seed) + 0.05 * np.sin(ang * 7))
    dome = np.clip(1 - (d / edge) ** 2, 0, 1); m = dome > 0
    rid = np.sin(ang + d * 0.25) * 1.5 * dome if swirl else 0
    hh = base + dome ** 0.55 * h + rid
    upd = m & (hh > Hc - 2)
    Hc[upd] = hh[upd]
    c = np.array(col, np.float32)
    Ac[upd] = (c * (0.9 + 0.12 * (np.sin(ang + d * 0.25) * 0.5 + 0.5))[..., None])[upd]
    Gc[upd] = 1.3

def powder_heap(Hc, Ac, Gc, cx, cy, R, base, col, h=16, grain=1.0, sparkle=0.0, seed=12):
    """Soft heap of a dry powder (flour, cocoa, sugar...) with fine grain; sparkle>0 adds glinting crystals."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); ang = np.arctan2(YY - cy, XX - cx)
    edge = R * (1 + 0.12 * np.sin(ang * 3 + seed) + 0.06 * np.sin(ang * 7 + seed * 2))
    dome = np.clip(1 - d / edge, 0, 1); m = dome > 0
    g = noise(seed, 0.7) * grain
    hh = base + dome ** 0.8 * h + g * 0.6 * dome
    upd = m & (hh > Hc)
    Hc[upd] = hh[upd]
    c = np.array(col, np.float32)
    Ac[upd] = (c * (0.95 + 0.05 * g[..., None]))[upd]
    Gc[upd] = 0.05
    if sparkle:
        s = (noise(seed + 3, 0.6) > 2.2) & upd
        Ac[s] = 255; Gc[s] = 3.0 * sparkle

def spoon(Hc, Ac, Gc, x, y, ang, L=300, bw=70, bh=96, base=60, load=None, load_seed=4):
    """Metal tablespoon seen from above, bowl at (x, y), handle along angle `ang`. load: colour of a heaped filling."""
    ux, uy = math.cos(ang), math.sin(ang)
    hx0, hy0 = x + ux * bh * 0.45, y + uy * bh * 0.45
    tube(Hc, Ac, Gc, [(hx0, hy0), (hx0 + ux * L * 0.5, hy0 + uy * L * 0.5), (hx0 + ux * L, hy0 + uy * L)], 18, base, (196, 198, 204), g=2.2)
    px, py = XX - x, YY - y; a = px * ux + py * uy; b = -px * uy + py * ux
    e = (a / (bh / 2)) ** 2 + (b / (bw / 2)) ** 2; m = e < 1
    hh = base + 4 + 6 * e
    Hc[m] = np.maximum(Hc[m], hh[m]); Ac[m] = np.array([200, 202, 208], np.float32) * (0.85 + 0.2 * e[m])[..., None]; Gc[m] = 2.5
    if load is not None:
        pb_blob(Hc, Ac, Gc, x, y, bw * 0.46, base + 8, col=load, seed=load_seed, h=18)

# =====================================================================================
# Cucumber-salad kit (video 005): clear deli container, cucumber slices, mandoline, toppings.
# =====================================================================================
def deli_container(Hc, Ac, Gc, cx, cy, R, base_col=None):
    """Clear plastic quart deli container from above: glossy double rim, ribbed floor ring. Returns floor height."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); m = d < R
    under = Ac.copy()
    floor = 4.0
    rib = (np.abs(np.sin(d * 0.9)) ** 4) * smoothstep(R * 0.78, R * 0.84, d) * smoothstep(R * 0.9, R * 0.86, d)
    h = floor + rib * 1.2
    rim1 = np.clip(1 - np.abs(d - (R - 6)) / 7, 0, 1) ** 0.5
    rim2 = np.clip(1 - np.abs(d - (R - 22)) / 5, 0, 1) ** 0.5
    h = np.maximum(h, np.maximum(rim1 * 40, rim2 * 30))
    Hc[:] = np.where(m, np.maximum(Hc * 0.2, h), Hc)
    tint = np.array([236, 244, 240], np.float32)
    k = np.where(m, 0.16 + 0.5 * np.maximum(rim1, rim2) + 0.15 * rib, 0)[..., None]
    Ac[:] = under * (1 - k) + tint * k
    Gc[m] = 1.6
    Gc[m & ((rim1 > 0.2) | (rim2 > 0.2))] = 3.0
    return floor

def _slice_kernel(size, seed):
    """One cucumber slice, supersampled: returns (height, colour, alpha) at `size` px."""
    S = size * 3; y, x = np.mgrid[0:S, 0:S].astype(np.float32); c = (S - 1) / 2
    rr = random.Random(seed * 100)
    ang = np.arctan2(y - c, x - c)
    r = np.sqrt((x - c) ** 2 + (y - c) ** 2) / c * (1 + 0.025 * np.sin(ang * 5 + seed))
    flesh = np.array([214, 234, 176], np.float32); inner = np.array([196, 222, 160], np.float32)
    col = flesh[None, None] * (1 - smoothstep(0.75, 0.3, r)[..., None]) + inner[None, None] * smoothstep(0.75, 0.3, r)[..., None]
    col = col * (0.96 + 0.04 * np.sin(ang * 23 + r * 9)[..., None])           # radial fibres
    skin = smoothstep(0.9, 0.94, r)
    sk_col = np.array([34, 86, 38], np.float32) * (0.85 + 0.3 * (np.sin(ang * 40 + seed) > 0.6))[..., None]
    col = col * (1 - skin[..., None]) + sk_col * skin[..., None]
    band = smoothstep(0.82, 0.88, r) * (1 - skin)
    col = col * (1 - band[..., None] * 0.5) + np.array([120, 176, 90], np.float32) * band[..., None] * 0.5
    lobe = 0.44 + 0.11 * np.cos(3 * (ang + seed))
    cav = smoothstep(lobe + 0.02, lobe - 0.04, r)
    col = col * (1 - cav[..., None] * 0.35) + np.array([232, 240, 200], np.float32) * cav[..., None] * 0.35
    for i in range(9):
        a = seed + i * 2 * math.pi / 9 + rr.uniform(-0.12, 0.12); rad = c * (0.3 + rr.uniform(-0.03, 0.03))
        sx, sy = c + math.cos(a) * rad, c + math.sin(a) * rad
        ca, sa = math.cos(a), math.sin(a)
        u = ((x - sx) * ca + (y - sy) * sa) / (c * 0.09); v = (-(x - sx) * sa + (y - sy) * ca) / (c * 0.05)
        sm = np.clip(1 - (u * u + v * v), 0, 1)
        col = col * (1 - sm[..., None]) + np.array([244, 248, 222], np.float32) * sm[..., None]
    alpha = np.clip((1.0 - r) * c / 1.5, 0, 1)
    h = (3.0 + 0.5 * (1 - r) + skin * 0.7) * (alpha > 0)
    def down(a): return np.array(Image.fromarray(a.astype(np.float32)).resize((size, size), Image.LANCZOS))
    return down(h), np.stack([down(col[..., k]) for k in range(3)], -1), np.clip(down(alpha), 0, 1)

SLICE_K = {}
def cuc_slice(Hc, Ac, Gc, x, y, size, base, tilt=0.0, ang=0.0, seed=0, tint=None):
    key = (size, seed % 6)
    if key not in SLICE_K: SLICE_K[key] = _slice_kernel(size, seed % 6)
    h, col, al = SLICE_K[key]
    if tilt or ang:
        sq = max(0.55, 1 - abs(tilt)); sz = (size, max(2, int(size * sq)))
        def tf(a):
            im = Image.fromarray(a.astype(np.float32)).resize(sz, Image.BILINEAR)
            return np.array(im.rotate(math.degrees(ang), Image.BILINEAR, expand=True))
        h, al = tf(h), np.clip(tf(al), 0, 1); col = np.stack([tf(col[..., k]) for k in range(3)], -1)
        hl = np.linspace(-1, 1, h.shape[0])[:, None] * tilt * 5
        h = h + np.where(al > 0.5, hl, 0)
    sh, sw = al.shape
    x0, y0 = int(x - sw / 2), int(y - sh / 2)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(RW, x0 + sw), min(RH, y0 + sh)
    if xa >= xb or ya >= yb: return
    sub = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0)); reg = (slice(ya, yb), slice(xa, xb))
    hv = h[sub] + base; a = al[sub]
    vis = (a > 0.02) & (hv > Hc[reg] - 0.5)
    cc = col[sub]
    if tint is not None:
        tc, ta = tint; cc = cc * (1 - ta) + np.array(tc, np.float32) * ta
    A = Ac[reg]; aa = (a * vis)[..., None]
    A[:] = A * (1 - aa) + cc * aa
    up = vis & (a > 0.5)
    Hc[reg][up] = hv[up]; Gc[reg][up] = 1.1

def slice_pile(Hc, Ac, Gc, cx, cy, R, base, n, seed=1, tint=None, size=104, order=None):
    """n cucumber slices dropped into a container of radius R; returns positions used."""
    r = random.Random(seed); pos = []
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); rr = R * 0.78 * math.sqrt(r.random())
        x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
        sz = int(size * r.uniform(0.86, 1.06))
        hb = float(gaussian_filter(Hc[int(y) - 3:int(y) + 4, int(x) - 3:int(x) + 4], 1).max()) if 3 < x < RW - 4 and 3 < y < RH - 4 else base
        hb = max(base, hb - 1.5)
        cuc_slice(Hc, Ac, Gc, x, y, sz, hb, tilt=r.uniform(-0.35, 0.35), ang=r.uniform(0, math.pi), seed=i, tint=tint)
        pos.append((x, y))
    return pos

def cucumber_whole(Hc, Ac, Gc, x0, y0, x1, y1, w, base):
    """Whole English cucumber (long capsule) with bumpy dark-green skin from (x0,y0) to (x1,y1)."""
    tube(Hc, Ac, Gc, [(x0, y0), (x1, y1)], w, base, (48, 108, 50), g=0.9, hscale=0.8)
    L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / max(L, 1), (y1 - y0) / max(L, 1)
    r = random.Random(3)
    for i in range(int(L / 14)):
        t = r.random(); off = r.uniform(-0.35, 0.35) * w
        px, py = x0 + ux * L * t - uy * off, y0 + uy * L * t + ux * off
        if 0 < px < RW and 0 < py < RH:
            hb = float(Hc[int(py), int(px)])
            place(Hc, Ac, KERNELS[i % len(KERNELS)], px, py, 9, hb + 1.2, np.array([70, 130, 64], np.float32))
    # pale cut face at the end being sliced
    cuc_slice(Hc, Ac, Gc, x1, y1, int(w * 1.0), base + w * 0.3, tilt=0.7, ang=math.atan2(uy, ux), seed=2)

def mandoline(Hc, Ac, Gc, cx, cy, L, Wd, ang, base=44):
    """Plastic mandoline slicer bridging the container: white deck, dark blade slot, grey side rails."""
    ux, uy = math.cos(ang), math.sin(ang); px, py = XX - cx, YY - cy
    a = px * ux + py * uy; b = -px * uy + py * ux
    m = (np.abs(a) < L / 2) & (np.abs(b) < Wd / 2)
    rail = m & (np.abs(b) > Wd / 2 - 16)
    slot = m & (np.abs(a - L * 0.08) < 5) & (np.abs(b) < Wd / 2 - 16)
    Hc[m] = base + 4; Hc[rail] = base + 12; Hc[slot] = base - 6
    Ac[m] = np.array([244, 244, 240], np.float32); Ac[rail] = np.array([150, 160, 156], np.float32); Ac[slot] = np.array([30, 30, 32], np.float32)
    edge = m & (np.abs(a - L * 0.08 - 7) < 2) & (np.abs(b) < Wd / 2 - 16)
    Ac[edge] = np.array([210, 214, 220], np.float32); Gc[edge] = 3.0
    Gc[m & ~edge] = 0.6
    return (cx + ux * L * 0.08, cy + uy * L * 0.08)

def coat(Hc, Ac, Gc, cx, cy, R, col, amt, mask_h=5.0, seed=21, spread=1.0, gloss=1.8):
    """Sauce coating: tints the food (H above mask_h) inside radius R*spread with col by amt, adds gloss, and pools
    a thin layer on the container floor."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2) * (1 + 0.2 * noise(seed, 10))
    k = np.clip(1 - d / (R * spread), 0, 1) ** 0.5 * amt
    inside = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2) < R * 0.97
    k = k * inside
    food = (Hc > mask_h) & inside
    Ac[:] = np.where(food[..., None], Ac * (1 - k[..., None] * 0.55) + np.array(col, np.float32) * k[..., None] * 0.55, Ac)
    Gc[:] = np.where(food & (k > 0.05), np.maximum(Gc, gloss * k + 1.0), Gc)
    pool = (~food) & inside & (d < R * 0.9)
    Ac[pool] = Ac[pool] * (1 - 0.6 * k[pool][..., None]) + np.array(col, np.float32) * 0.6 * k[pool][..., None]
    Gc[pool & (k > 0.05)] = 2.4

def sprinkle(Hc, Ac, Gc, cx, cy, R, n, col, size=(3, 5), seed=31, h=1.2, g=0.4, shape="seed"):
    """Sesame seeds / sugar crystals / chili flakes scattered on top of whatever is there."""
    r = random.Random(seed)
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); rr = R * math.sqrt(r.random()); x = cx + math.cos(a) * rr; y = cy + math.sin(a) * rr
        if not (6 < x < RW - 7 and 6 < y < RH - 7): continue
        hb = float(Hc[int(y), int(x)])
        if shape == "seed":
            an = r.uniform(0, math.pi); L = r.uniform(*size)
            tube(Hc, Ac, Gc, [(x - math.cos(an) * L / 2, y - math.sin(an) * L / 2), (x + math.cos(an) * L / 2, y + math.sin(an) * L / 2)], L * 0.6, hb + 0.3, col, g=g)
        else:
            s = int(r.uniform(*size)); place(Hc, Ac, KERNELS[i % len(KERNELS)], x, y, s, hb + h, np.array(col, np.float32) * r.uniform(0.9, 1.08))
            if g > 1: Gc[int(y), int(x)] = 3.0

def scallion_rings(Hc, Ac, Gc, cx, cy, R, n, seed=41):
    r = random.Random(seed)
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); rr = R * math.sqrt(r.random()); x = cx + math.cos(a) * rr; y = cy + math.sin(a) * rr
        if not (12 < x < RW - 13 and 12 < y < RH - 13): continue
        hb = float(Hc[int(y), int(x)]); s = r.uniform(13, 21)
        green = r.random() < 0.7
        col = (70, 160, 60) if green else (236, 244, 220)
        d = np.sqrt((XX[int(y) - 12:int(y) + 13, int(x) - 12:int(x) + 13] - x) ** 2 + (YY[int(y) - 12:int(y) + 13, int(x) - 12:int(x) + 13] - y) ** 2)
        ring = (d < s / 2) & (d > s / 2 - 3.6)
        reg = (slice(int(y) - 12, int(y) + 13), slice(int(x) - 12, int(x) + 13))
        Hc[reg][ring] = hb + 2.0; Ac[reg][ring] = col; Gc[reg][ring] = 0.9

def drizzle(Hc, Ac, Gc, pts, w, col, flakes=0, seed=51, amt=0.7):
    """Chili-oil drizzle along a polyline: translucent glossy red with dark chili flakes."""
    im = Image.new("L", (RW, RH), 0); ImageDraw.Draw(im).line(pts, fill=255, width=int(w), joint="curve")
    m = gaussian_filter(np.asarray(im, np.float32) / 255, 1.2) * amt
    Ac[:] = Ac * (1 - m[..., None]) + np.array(col, np.float32) * m[..., None]
    Gc[:] = np.where(m > 0.2, 3.0, Gc); Hc[:] = Hc + m * 0.8
    r = random.Random(seed)
    ys, xs = np.nonzero(m > 0.3)
    for i in range(min(flakes, len(xs))):
        k = r.randrange(len(xs)); x, y = xs[k] + r.uniform(-3, 3), ys[k] + r.uniform(-3, 3)
        if 4 < x < RW - 5 and 4 < y < RH - 5:
            place(Hc, Ac, KERNELS[i % len(KERNELS)], x, y, int(r.uniform(4, 8)), float(Hc[int(y), int(x)]) + 0.8, np.array([110, 20, 12], np.float32))

def container_lid(Hc, Ac, Gc, cx, cy, R, alpha=0.55):
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); m = d < R + 4
    rings = np.abs(np.sin(d * 0.25)) ** 6 * smoothstep(R * 0.5, R * 0.55, d) * 0.8
    Hc[m] = 60 + rings[m] * 2 + np.clip(1 - np.abs(d - R) / 8, 0, 1)[m] * 8
    Ac[m] = Ac[m] * (1 - alpha) + np.array([238, 244, 242], np.float32) * alpha
    Gc[m] = 2.6
