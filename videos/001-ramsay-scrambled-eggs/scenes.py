"""Video 001 – Gordon Ramsay's silky scrambled eggs (REFERENCE IMPLEMENTATION, delivered 2026-12-02).
Shows the scene-function pattern: each scene is fn(t, k, st) -> RGBA frame; stock Clip objects live in st;
own 3D shots come from sk.own3d. Stock clips were Pixabay ids (see S()). Not meant to be re-rendered by scheduled runs.
Run (from repo root): PYTHONPATH=pipeline python3 videos/001-ramsay-scrambled-eggs/scenes.py [preview]"""
import os, sys, math, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../pipeline"))
from sk.core import *
from sk import own3d as O
from PIL import Image, ImageDraw, ImageFilter
VD = os.path.dirname(os.path.abspath(__file__))
def S(pid): return f"{VD}/stock/pixabay_{pid}.mp4"
TOTAL = 45.2
TAG = tag_pill("Gordon Ramsay's scrambled eggs")
def header(base, t, t0):
    paste_c(base, TAG, 540, 215, alpha=ease_out((t - t0) / 0.3))

# ---------------- scene definitions ----------------
def scene_hook(t, k, st):
    # 0 - 5.77 : whisk w/ STOP X, then creamy stir with title
    if t < 2.55:
        if "c1" not in st: st["c1"] = Clip(S(24525), 2.0, 2.6, cx=0.42, zoom0=1.15, zoom1=1.3)
        im = st["c1"].frame(); im.alpha_composite(VIG)
        # red X
        p = ease_out_back((t - 0.15) / 0.3)
        if "X" not in st:
            X = Image.new("RGBA", (700, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(X)
            d.ellipse([20, 20, 680, 680], outline=RED, width=46)
            d.line([(150, 150), (550, 550)], fill=RED, width=60)
            st["X"] = X; st["stop"] = big_title(["STOP", "WHISKING!"], 170, WHITE, 12)
        paste_c(im, st["X"], 540, 960, scale=0.85 * p, alpha=0.9)
        paste_c(im, st["stop"], 540, 520, scale=ease_out_back((t - 0.0) / 0.25))
        return im
    if "c2" not in st:
        st["c1"].close(); st["c2"] = Clip(S(10789), 0.3, 3.3, cx=0.36, zoom0=1.25, zoom1=1.1)
        st["t2"] = big_title(["SILKIEST", "SCRAMBLED EGGS"], 128, WHITE, 10)
        st["by"] = pill("GORDON RAMSAY'S METHOD", PXB(40), bg=(255, 206, 46, 240), fg=(20, 20, 20))
    im = st["c2"].frame(); im.alpha_composite(VIG)
    a = t - 2.55
    paste_c(im, st["by"], 540, 330, scale=ease_out_back(a / 0.3))
    paste_c(im, st["t2"], 540, 520, scale=ease_out_back((a - 0.15) / 0.35))
    return im

INGS = [("3", "cold eggs", "large", egg_icon, 7.5),
        ("8 g", "butter", "½ tbsp", lambda: iso_box(), 8.6),
        ("1 tsp", "crème fraîche", "5 g · or sour cream", dollop, 9.7),
        ("pinch", "salt & pepper", "season at the end", shakers, 11.3),
        ("1 tbsp", "chives, chopped", "≈ 3 g", chive_icon, 12.35)]
def ing_card(q, name, sub, icon):
    c = Image.new("RGBA", (900, 150), (0, 0, 0, 0))
    sh = rrect((880, 132), 34, (0, 0, 0, 120)).filter(ImageFilter.GaussianBlur(8))
    c.alpha_composite(sh, (12, 14))
    card = rrect((880, 132), 34, (255, 252, 244, 245))
    # bevel highlight
    c.alpha_composite(card, (0, 0))
    hl = Image.new("RGBA", (880, 132), (0, 0, 0, 0))
    ImageDraw.Draw(hl).rounded_rectangle([4, 4, 875, 52], 28, fill=(255, 255, 255, 120))
    c.alpha_composite(hl, (0, 0))
    ic = icon(); c.alpha_composite(ic.resize((118, 118)), (14, 6))
    d = ImageDraw.Draw(c)
    qb = rrect((190, 84), 22, (255, 196, 30, 255)); dq = ImageDraw.Draw(qb)
    fq = ANTON(56); bb = fq.getbbox(q)
    dq.text(((190 - bb[2] + bb[0]) // 2 - bb[0], (84 - bb[3] + bb[1]) // 2 - bb[1]), q, font=fq, fill=(25, 25, 25))
    c.alpha_composite(qb, (145, 24))
    d.text((355, 18), name, font=PXB(48), fill=(25, 25, 25))
    d.text((357, 80), sub, font=PSB(30), fill=(120, 110, 95))
    return c

def scene_ing(t, k, st):
    t0 = 5.77
    if "bg" not in st:
        st["bg"] = Clip(S(65734), 1.0, 4.3, cx=0.5, zoom0=1.05, zoom1=1.2, dark=0.35)
        st["cards"] = [ing_card(q, n, s, ic) for q, n, s, ic, _ in INGS]
        st["ti"] = big_title(["SOLO VERSION"], 110, WHITE, 9)
        st["sv"] = pill("SERVES 1  ·  5 MIN", PXB(36), bg=(20, 20, 20, 200), fg=WHITE)
    if t > 9.0 and "bg2" not in st:
        st["bg"].close(); st["bg"] = Clip(S(72930), 2.0, 4.7, cx=0.4, zoom0=1.15, zoom1=1.3, dark=0.4); st["bg2"] = 1
    im = st["bg"].frame(); im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["ti"], 540, 340, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["sv"], 540, 445, alpha=ease_out((t - t0 - 0.3) / 0.3))
    for i, (c, ing) in enumerate(zip(st["cards"], INGS)):
        ta = ing[4] - 0.1
        p = ease_out_back((t - ta) / 0.35)
        x = 540 + (1 - ease_out((t - ta) / 0.35)) * 500
        paste_c(im, c, x, 590 + i * 140, scale=0.6 + 0.4 * p, alpha=clamp((t - ta) / 0.15))
    return im

def step_badge(n):
    return pill(f"STEP {n}", ANTON(52), bg=(255, 196, 30, 245), fg=(20, 20, 20), padx=30, pady=8)

def scene_crack(t, k, st):
    t0 = 13.55
    if "c" not in st:
        st["c"] = Clip(S(30706), 1.9, 2.0, cx=0.45, zoom0=1.15, zoom1=1.25)
        st["b"] = step_badge(1); st["ti"] = big_title(["CRACK INTO", "A COLD PAN"], 120)
        st["but"] = pill("+ 8 g BUTTER", PXB(48), bg=(255, 252, 244, 240), fg=(25, 25, 25), icon=iso_box(70))
        st["nw"] = big_title(["NO WHISKING"], 100, RED, 9)
        X = Image.new("RGBA", (120, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(X)
        d.line([(15, 15), (105, 105)], fill=RED, width=22); d.line([(105, 15), (15, 105)], fill=RED, width=22)
        st["x"] = X
    if t > 15.4 and "c2" not in st:
        st["c"].close(); st["c"] = Clip(S(246644), 0.0, 2.1, cx=0.5, zoom0=1.3, zoom1=1.15); st["c2"] = 1
    im = st["c"].frame(); im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["b"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["ti"], 540, 500, scale=ease_out_back((t - t0 - 0.1) / 0.3))
    paste_c(im, st["but"], 540, 690, scale=ease_out_back((t - 15.5) / 0.3))
    if t > 16.25:
        paste_c(im, st["nw"], 540, 860, scale=ease_out_back((t - 16.25) / 0.3))
    return im

def timer_pill(on, secs):
    col = (255, 120, 30, 245) if on else (60, 140, 230, 245)
    ic = flame_icon(64, (255, 230, 200)) if on else None
    return pill(("ON THE HEAT  " if on else "OFF THE HEAT  ") + secs, ANTON(64), bg=col, fg=WHITE, icon=ic, padx=36, pady=12)

def scene_heat(t, k, st):
    t0 = 17.38
    if "c" not in st:
        st["c"] = Clip(S(11290), 3.6, 2.4, cx=0.5, zoom0=1.1, zoom1=1.25)
        st["b"] = step_badge(2); st["ti"] = big_title(["HIGH HEAT", "+ SPATULA"], 120)
        st["on"] = timer_pill(True, "30 s"); st["off"] = timer_pill(False, "10 s")
    if t > 20.0 and "c2" not in st:
        st["c"].close(); st["c"] = Clip(S(10789), 3.5, 3.4, cx=0.36, zoom0=1.1, zoom1=1.25); st["c2"] = 1
    im = st["c"].frame(); im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["b"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["ti"], 540, 500, scale=ease_out_back((t - t0 - 0.1) / 0.3))
    if t > 20.5:
        paste_c(im, st["on"], 540, 720, scale=ease_out_back((t - 20.5) / 0.3))
    if t > 21.85:
        paste_c(im, st["off"], 540, 860, scale=ease_out_back((t - 21.85) / 0.3))
    return im

# ---- own 3D animation: on/off rhythm ----
def make_bg_grad():
    y = np.linspace(0, 1, H)[:, None, None]
    top = np.array([46, 30, 22]); bot = np.array([14, 10, 10])
    a = top * (1 - y) + bot * y
    a = np.repeat(a, W, axis=1)
    return Image.fromarray(a.astype(np.uint8)).convert("RGBA")
def stove_layer():
    S = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(S)
    # counter top perspective plane
    d.polygon([(0, 1050), (W, 1050), (W, H), (0, H)], fill=(34, 30, 30))
    d.ellipse([240, 1020, 840, 1200], fill=(70, 70, 76))
    d.ellipse([290, 1040, 790, 1175], fill=(40, 40, 44))
    d.ellipse([400, 1075, 680, 1145], fill=(95, 95, 100))
    return S
def flames(t, strength):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if strength <= 0.02: return L
    d = ImageDraw.Draw(L)
    for i in range(18):
        ang = i / 18 * 2 * math.pi
        x = 540 + math.cos(ang) * 145; y = 1110 + math.sin(ang) * 38
        h = (38 + 16 * math.sin(t * 23 + i * 1.7)) * strength
        d.polygon([(x - 13, y), (x + 13, y), (x + 2 * math.sin(t * 9 + i), y - h)], fill=(80, 150, 255, int(230 * strength)))
        d.polygon([(x - 6, y), (x + 6, y), (x, y - h * 0.55)], fill=(200, 230, 255, int(230 * strength)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([300, 1010, 780, 1190], fill=(60, 120, 255, int(120 * strength)))
    glow = glow.filter(ImageFilter.GaussianBlur(40)); glow.alpha_composite(L)
    return glow
def pan_img(t, done):
    P = Image.new("RGBA", (900, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(P)
    # handle
    d.polygon([(700, 240), (895, 205), (900, 245), (705, 285)], fill=(30, 30, 32))
    d.polygon([(700, 240), (895, 205), (896, 218), (702, 254)], fill=(80, 80, 86))
    # pan body (side)
    d.ellipse([60, 150, 740, 470], fill=(28, 28, 30))
    d.rectangle([60, 230, 740, 390], fill=(28, 28, 30))
    d.ellipse([60, 70, 740, 390], fill=(58, 58, 62))
    d.ellipse([80, 82, 720, 375], fill=(22, 22, 24))
    # creamy eggs: many blobs, shade by noise
    rnd = random.Random(7)
    base_c = np.array([255, 214, 90]); cooked = np.array([255, 236, 160])
    col = base_c * (1 - done) + cooked * done
    egg = Image.new("RGBA", (900, 520), (0, 0, 0, 0)); de = ImageDraw.Draw(egg)
    de.ellipse([130, 120, 670, 345], fill=tuple(int(c * 0.9) for c in col) + (255,))
    nb = int(10 + 40 * done)
    for i in range(nb):
        a = rnd.uniform(0, 2 * math.pi) + t * 1.8 * (0.5 + rnd.random())
        r = rnd.uniform(0, 1) ** 0.6
        x = 400 + math.cos(a) * 230 * r; y = 232 + math.sin(a) * 92 * r
        s = rnd.uniform(26, 60)
        sh = rnd.uniform(0.85, 1.08)
        c = tuple(int(min(255, v * sh)) for v in col)
        de.ellipse([x - s, y - s * 0.55, x + s, y + s * 0.55], fill=c + (255,))
        de.ellipse([x - s * 0.5, y - s * 0.45, x + s * 0.1, y - s * 0.15], fill=(255, 246, 200, 255))
    m = Image.new("L", (900, 520), 0); ImageDraw.Draw(m).ellipse([100, 95, 700, 362], fill=255)
    egg.putalpha(Image.fromarray(np.minimum(np.array(egg.split()[3]), np.array(m))))
    P.alpha_composite(egg)
    # spatula
    a = t * 4.2
    sx = 400 + math.cos(a) * 150; sy = 230 + math.sin(a) * 55
    d = ImageDraw.Draw(P)
    d.line([(sx, sy - 10), (sx + 160, sy - 330)], fill=(200, 60, 60), width=26)
    d.rounded_rectangle([sx - 40, sy - 34, sx + 40, sy + 14], 14, fill=(225, 80, 80))
    # rim highlight
    d.arc([60, 70, 740, 390], 190, 330, fill=(140, 140, 150), width=6)
    return P

def scene_rhythm(t, k, st):
    t0 = 23.3
    if "bg" not in st:
        st["bg"] = make_bg_grad(); st["stove"] = stove_layer()
        st["ti"] = big_title(["REPEAT FOR", "~3 MINUTES"], 120)
        st["on"] = timer_pill(True, "30 s"); st["off"] = timer_pill(False, "10 s")
        st["res"] = pill("SOFT, NEVER RUBBERY", PXB(46), bg=(88, 190, 90, 245), fg=WHITE)
    a = t - t0
    im = st["bg"].copy()
    # accelerated cycles: 1.6 s per cycle, 1.2 on / 0.4 off
    cyc = 1.3; ph = (a % cyc) / cyc; onfrac = 0.72
    if ph < onfrac: lift = 0; on = True
    else:
        q = (ph - onfrac) / (1 - onfrac); lift = math.sin(q * math.pi); on = False
    lift_e = lift
    im.alpha_composite(st["stove"])
    im.alpha_composite(flames(t, 1.0))
    done = clamp(a / 5.0)
    P = pan_img(t, done)
    py = 905 - lift_e * 140
    # pan shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([230, 1050, 850, 1170], fill=(0, 0, 0, int(140 * (1 - lift_e * 0.6))))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
    paste_c(im, P, 575, py, scale=0.85, rot=lift_e * 6)
    # labels
    paste_c(im, st["ti"], 540, 320, scale=ease_out_back(a / 0.3))
    pl = st["on"] if on else st["off"]
    paste_c(im, pl, 540, 500, scale=1.0 + 0.05 * math.sin(a * 10))
    # clock 0:00 -> 3:00
    secs = int(clamp(a / 4.6) * 180)
    clk = text_img(f"{secs // 60}:{secs % 60:02d}", ANTON(110), fill=YEL, stroke=8)
    paste_c(im, clk, 540, 1480)
    bar = Image.new("RGBA", (700, 26), (255, 255, 255, 60)); ImageDraw.Draw(bar).rounded_rectangle([0, 0, int(699 * clamp(a / 4.6)), 25], 12, fill=YEL)
    paste_c(im, bar, 540, 1570)
    if a > 2.1:
        paste_c(im, st["res"], 540, 612, scale=ease_out_back((a - 2.1) / 0.3))
    return im

def scene_season(t, k, st):
    t0 = 28.54
    if "c" not in st:
        st["c"] = Clip(S(248797), 0.0, 4.2, cx=0.38, zoom0=1.15, zoom1=1.3, speed=1.0)
        st["b"] = step_badge(3); st["ti"] = big_title(["SEASON AT", "THE END"], 120)
        st["w"] = pill("SALT EARLY = WATERY EGGS", PXB(44), bg=(235, 52, 52, 240), fg=WHITE)
    im = st["c"].frame(); im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["b"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["ti"], 540, 500, scale=ease_out_back((t - t0 - 0.1) / 0.3))
    if t > 30.7: paste_c(im, st["w"], 540, 690, scale=ease_out_back((t - 30.7) / 0.3))
    return im

def scene_finish(t, k, st):
    t0 = 32.63
    if "c" not in st:
        st["c"] = Clip(S(10789), 7.0, 2.5, cx=0.36, zoom0=1.3, zoom1=1.15)
        st["b"] = step_badge(4)
        st["cf"] = pill("+ 1 tsp CRÈME FRAÎCHE", PXB(48), bg=(255, 252, 244, 240), fg=(25, 25, 25), icon=dollop(72))
        st["s1"] = pill("STOPS THE COOKING", PXB(40), bg=(20, 20, 20, 200), fg=YEL)
        st["ch"] = pill("+ CHIVES", PXB(52), bg=(88, 190, 90, 245), fg=WHITE, icon=chive_icon(72))
        st["to"] = pill("PILE ON TOAST", PXB(52), bg=(255, 196, 30, 245), fg=(20, 20, 20))
    if t > 35.0 and "c2" not in st:
        st["c"].close(); st["c"] = Clip(S(11597), 26.4, 2.7, cx=0.55, zoom0=1.15, zoom1=1.3); st["c2"] = 1
    im = st["c"].frame(); im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["b"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["cf"], 540, 480, scale=ease_out_back((t - 33.1) / 0.3))
    if t > 33.8: paste_c(im, st["s1"], 540, 595, scale=ease_out_back((t - 33.8) / 0.3))
    if t > 35.05: paste_c(im, st["ch"], 540, 730, scale=ease_out_back((t - 35.05) / 0.3))
    if t > 36.1: paste_c(im, st["to"], 540, 860, scale=ease_out_back((t - 36.1) / 0.3))
    return im

def scene_outro(t, k, st):
    t0 = 37.69
    if "c" not in st:
        if st.get("c") is None: st["c"] = Clip(S(10789), 0.5, 7.6, cx=0.36, zoom0=1.0, zoom1=1.15, speed=0.6, dark=0.5, blur=6)
        card = Image.new("RGBA", (900, 760), (0, 0, 0, 0))
        sh = rrect((880, 740), 44, (0, 0, 0, 140)).filter(ImageFilter.GaussianBlur(12)); card.alpha_composite(sh, (12, 16))
        card.alpha_composite(rrect((880, 740), 44, (255, 252, 244, 248)))
        d = ImageDraw.Draw(card)
        d.rounded_rectangle([40, 40, 840, 210], 30, fill=(255, 236, 228))
        d.text((80, 58), "ALLERGENS", font=PXB(36), fill=(200, 40, 40))
        d.text((80, 108), "Contains EGG & MILK", font=PXB(52), fill=(30, 30, 30))
        d.text((60, 250), "Recipe source", font=PSB(34), fill=(130, 120, 105))
        d.text((60, 296), "Gordon Ramsay Restaurants", font=PXB(50), fill=(30, 30, 30))
        d.text((60, 362), "gordonramsayrestaurants.com", font=PSB(32), fill=(130, 120, 105))
        d.text((60, 430), "Solo version: halved, same", font=PSB(34), fill=(90, 85, 75))
        d.text((60, 476), "2 : 1 egg-to-butter ratio", font=PSB(34), fill=(90, 85, 75))
        d.line([(60, 548), (840, 548)], fill=(225, 215, 200), width=3)
        card.alpha_composite(egg_icon(130), (60, 580))
        d.text((210, 590), "SOLO KITCHEN", font=ANTON(78), fill=(25, 25, 25))
        d.text((212, 680), "Follow for meals for one", font=PSB(34), fill=(200, 140, 0))
        st["card"] = card
    im = st["c"].frame()
    a = t - t0
    paste_c(im, st["card"], 540, 760, scale=0.85 + 0.15 * ease_out_back(a / 0.4), alpha=clamp(a / 0.2))
    return im


# ================= own 3D scenes (v2) =================
from sk import own3d as O
ES = O.EggState()
HERO_P = VD + "/hero.png"
def hero_img():
    if not os.path.exists(HERO_P): O.hero_render().save(HERO_P)
    return Image.open(HERO_P).convert("RGBA")
def hero_frame(st, a, z0=1.0, z1=1.12, steam=1.0, dark=0.0, blur=0):
    if "hero" not in st: st["hero"] = hero_img()
    z = z0 + (z1 - z0) * a
    cx, cy = 525, 1050
    w, h = W / z, H / z
    im = st["hero"].crop((int(cx - w * cx / W), int(cy - h * cy / H), int(cx - w * cx / W + w), int(cy - h * cy / H + h))).resize((W, H), Image.BICUBIC)
    if steam: O.steam(im, a * 6, cx, cy - 120, steam)
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    if dark: im = Image.alpha_composite(im, Image.new("RGBA", im.size, (0, 0, 0, int(255 * dark))))
    return im

def spat_at(t, rad=150, speed=2.4):
    a = t * speed
    x = O.PCX + math.cos(a) * rad; y = O.PCY + math.sin(a) * rad * 0.8
    return (x, y, 0.75 + 0.25 * math.sin(a)), a

def scene_hook(t, k, st):
    if t < 2.55:
        if "c1" not in st: st["c1"] = Clip(S(24525), 2.0, 2.6, cx=0.42, zoom0=1.15, zoom1=1.3)
        im = st["c1"].frame(); im.alpha_composite(VIG)
        p = ease_out_back((t - 0.15) / 0.3)
        if "X" not in st:
            X = Image.new("RGBA", (700, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(X)
            d.ellipse([20, 20, 680, 680], outline=RED, width=46)
            d.line([(150, 150), (550, 550)], fill=RED, width=60)
            st["X"] = X; st["stop"] = big_title(["STOP", "WHISKING!"], 170, WHITE, 12)
        paste_c(im, st["X"], 540, 960, scale=0.85 * p, alpha=0.9)
        paste_c(im, st["stop"], 540, 520, scale=ease_out_back(t / 0.25))
        return im
    if "t2" not in st:
        st["c1"].close()
        st["t2"] = big_title(["SILKIEST", "SCRAMBLED EGGS"], 128, WHITE, 10)
        st["by"] = pill("GORDON RAMSAY'S METHOD", PXB(40), bg=(255, 206, 46, 240), fg=(20, 20, 20))
    a = t - 2.55
    im = hero_frame(st, a / 3.3, 1.18, 1.0)
    im.alpha_composite(VIG)
    paste_c(im, st["by"], 540, 330, scale=ease_out_back(a / 0.3))
    paste_c(im, st["t2"], 540, 500, scale=ease_out_back((a - 0.15) / 0.35))
    return im

def scene_crack(t, k, st):
    t0 = 13.55
    if "b" not in st:
        st["b"] = step_badge(1); st["ti"] = big_title(["CRACK INTO", "A COLD PAN"], 120)
        st["but"] = pill("+ 8 g BUTTER", PXB(48), bg=(255, 252, 244, 240), fg=(25, 25, 25), icon=iso_box(70))
        st["nw"] = big_title(["NO WHISKING"], 100, RED, 9)
    ys = []
    for te, (x, y) in zip([13.7, 14.2, 14.7], [(300, 830), (425, 720), (455, 875)]):
        s_ = ease_out_back((t - te) / 0.3, 2.2)
        if t > te: ys.append((x, y, 28, s_))
    im = O.compose_pan(t, egg=False, butter_s=(320, 690, 62, 0.0), yolks=ys)
    # falling whole egg with soft shadow
    if "egg" not in st: st["egg"] = egg_icon(260)
    for te, (x, y) in zip([13.7, 14.2, 14.7], [(300, 830), (425, 720), (455, 875)]):
        if te - 0.3 < t < te:
            q = (te - t) / 0.3
            X, Y = x * 1.5, y * 1.5
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([X - 60 + q * 50, Y - 40 + q * 60, X + 60 + q * 50, Y + 40 + q * 60], fill=(0, 0, 0, int(140 * (1 - q * 0.6))))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14 + q * 20)))
            paste_c(im, st["egg"], X, Y - q * 260, scale=0.7 + q * 0.6, rot=q * 40)
    im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["b"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["ti"], 540, 500, scale=ease_out_back((t - t0 - 0.1) / 0.3))
    paste_c(im, st["but"], 540, 690, scale=ease_out_back((t - 15.5) / 0.3))
    if t > 16.25:
        paste_c(im, st["nw"], 540, 840, scale=ease_out_back((t - 16.25) / 0.3))
    return im

def scene_heat(t, k, st):
    t0 = 17.38
    if "b" not in st:
        st["c"] = Clip(S(11290), 3.6, 2.7, cx=0.5, zoom0=1.1, zoom1=1.25)
        st["b"] = step_badge(2); st["ti"] = big_title(["HIGH HEAT", "+ SPATULA"], 120)
        st["on"] = timer_pill(True, "30 s"); st["off"] = timer_pill(False, "10 s")
    if t < 20.0:
        im = st["c"].frame()
    else:
        if "closed" not in st: st["c"].close(); st["closed"] = 1
        sp, a = spat_at(t)
        cook = 0.08 + 0.37 * clamp((t - 20.0) / 3.3)
        on = t < 21.85
        lift = 0 if on else ease_out((t - 21.85) / 0.3)
        im = O.compose_pan(t, cook=cook, swirl=a * 0.25, es=ES, flame=(1.0 if on else max(0, 1 - (t - 21.85) / 0.2)), spat=sp, lift=lift)
    im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["b"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["ti"], 540, 500, scale=ease_out_back((t - t0 - 0.1) / 0.3))
    if t > 20.5: paste_c(im, st["on"], 540, 700, scale=ease_out_back((t - 20.5) / 0.3))
    if t > 21.85: paste_c(im, st["off"], 540, 830, scale=ease_out_back((t - 21.85) / 0.3))
    return im

SALT = [(random.Random(i).uniform(170, 550), random.Random(i + 99).uniform(580, 940), 28.85 + i * 0.018, "salt" if i % 3 else "pepper") for i in range(90)]
def scene_season(t, k, st):
    t0 = 28.54
    if "b" not in st:
        st["b"] = step_badge(3); st["ti"] = big_title(["SEASON AT", "THE END"], 120)
        st["w"] = pill("SALT EARLY = WATERY EGGS", PXB(44), bg=(235, 52, 52, 240), fg=WHITE)
    sp, a = spat_at(t, 150, 1.6)
    landed = [(x, y) for x, y, ts, kd in SALT if t > ts + 0.35 and kd == "salt"]
    im = O.compose_pan(t, cook=0.85, swirl=a * 0.25 + 2, es=ES, spat=sp if t > 30.8 else None, salt=landed)
    d = ImageDraw.Draw(im, "RGBA")
    for x, y, ts, kd in SALT:
        if t > ts + 0.35 and kd == "pepper":
            d.rectangle([x * 1.5, y * 1.5, x * 1.5 + 4, y * 1.5 + 4], fill=(35, 28, 22, 255))
    O.falling(im, [(x * 1.5, y * 1.5, (ts + 0.35 - t) / 0.35 * 500, kd) for x, y, ts, kd in SALT if ts < t < ts + 0.35])
    im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["b"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["ti"], 540, 500, scale=ease_out_back((t - t0 - 0.1) / 0.3))
    if t > 30.7: paste_c(im, st["w"], 540, 690, scale=ease_out_back((t - 30.7) / 0.3))
    return im

CHV = [(random.Random(i).uniform(190, 530), random.Random(i + 7).uniform(600, 930), random.Random(i + 3).uniform(0, 3.14), 35.05 + i * 0.03) for i in range(28)]
def scene_finish(t, k, st):
    t0 = 32.63
    if "b" not in st:
        st["b"] = step_badge(4)
        st["cf"] = pill("+ 1 tsp CRÈME FRAÎCHE", PXB(48), bg=(255, 252, 244, 240), fg=(25, 25, 25), icon=dollop(72))
        st["s1"] = pill("STOPS THE COOKING", PXB(40), bg=(20, 20, 20, 200), fg=YEL)
        st["ch"] = pill("+ CHIVES", PXB(52), bg=(88, 190, 90, 245), fg=WHITE, icon=chive_icon(72))
        st["to"] = pill("PILE ON TOAST", PXB(52), bg=(255, 196, 30, 245), fg=(20, 20, 20))
    if t < 36.1:
        cr = None
        if t > 33.0:
            r = 36 * ease_out_back((t - 33.0) / 0.3, 2.0)
            spread = clamp((t - 34.0) / 0.9)
            cr = (O.PCX - 20, O.PCY + 10, max(1, r), spread * 0.8)
        sp, a = spat_at(t, 120, 2.0)
        chs = [(x, y, an) for x, y, an, ts in CHV if t > ts + 0.3]
        im = O.compose_pan(t, cook=0.9, swirl=a * 0.2 + 3, es=ES, cream=cr, chives=chs, spat=sp if 33.9 < t < 35.0 else None)
        if 32.75 < t < 33.0:
            q = (33.0 - t) / 0.25; d = ImageDraw.Draw(im, "RGBA")
            X, Y = (O.PCX - 20) * 1.5, (O.PCY + 10) * 1.5 - q * 300; s_ = 50 + q * 40
            d.ellipse([X - s_, Y - s_, X + s_, Y + s_], fill=(255, 254, 248, 255))
        O.falling(im, [(x * 1.5, y * 1.5, (ts + 0.3 - t) / 0.3 * 600, "chive") for x, y, an, ts in CHV if ts < t < ts + 0.3])
    else:
        im = hero_frame(st, (t - 36.1) / 1.6, 1.0, 1.08)
    im.alpha_composite(VIG)
    header(im, t, t0)
    paste_c(im, st["b"], 540, 330, scale=ease_out_back((t - t0) / 0.3))
    paste_c(im, st["cf"], 540, 470, scale=ease_out_back((t - 33.1) / 0.3))
    if t > 33.8: paste_c(im, st["s1"], 540, 585, scale=ease_out_back((t - 33.8) / 0.3))
    if t > 35.05: paste_c(im, st["ch"], 540, 700, scale=ease_out_back((t - 35.05) / 0.3))
    if t > 36.1: paste_c(im, st["to"], 540, 820, scale=ease_out_back((t - 36.1) / 0.3))
    return im

_old_outro = scene_outro
def scene_outro(t, k, st):
    t0 = 37.69
    if "card" not in st:
        st["c"] = None
        tmp = {}
        _old_outro.__globals__  # noqa
        # build card using old function's construction by calling once with a dummy clip
    a = t - t0
    im = hero_frame(st, a / 7.5, 1.05, 1.2, steam=0.6, dark=0.45, blur=5)
    if "card" not in st:
        st2 = {}
        _old_outro(t0, 0, st2); st2["c"].close(); st["card"] = st2["card"]
    paste_c(im, st["card"], 540, 760, scale=0.85 + 0.15 * ease_out_back(a / 0.4), alpha=clamp(a / 0.2))
    return im

SCENES = [(0.0, 5.77, scene_hook), (5.77, 13.55, scene_ing), (13.55, 17.38, scene_crack),
          (17.38, 23.3, scene_heat), (23.3, 28.54, scene_rhythm), (28.54, 32.63, scene_season),
          (32.63, 37.69, scene_finish), (37.69, TOTAL, scene_outro)]


if __name__ == "__main__":
    cap = Captions(f"{VD}/words.json", TOTAL, fix={"creme": "crème", "fraiche": "fraîche", "fraiche,": "fraîche,",
                                                   "-and": "and", "-off": "off", "restaurants.": "Restaurants."})
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render(SCENES, cap, VD, preview={0: [3.8], 2: [14.1], 4: [25.6], 6: [34.0]})
    else:
        render(SCENES, cap, VD)
        from sk.audio import assemble
        assemble(VD, len(SCENES), TOTAL, pops=[7.4, 8.5, 9.6, 11.2, 12.25, 15.4, 16.15, 20.4, 21.75, 30.6, 33.0, 35.0, 36.0],
                 whooshes=[2.5, 5.72, 13.5, 17.33, 23.25, 28.49, 32.58, 37.64], seed=7)
