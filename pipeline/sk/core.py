import json, math, subprocess, sys, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
CACHE = os.path.expanduser(os.environ.get("SK_CACHE", "~/.cache/sk")) + "/"
F = CACHE + "fonts/"
def font(name, size): return ImageFont.truetype(F + name, size)
ANTON = lambda s: font("Anton-Regular.ttf", s)
PBLK = lambda s: font("Poppins-Black.ttf", s)
PXB = lambda s: font("Poppins-ExtraBold.ttf", s)
PSB = lambda s: font("Poppins-SemiBold.ttf", s)
LILITA = lambda s: font("LilitaOne-Regular.ttf", s)
BEBAS = lambda s: font("BebasNeue-Regular.ttf", s)
def SERIF(s, weight="Black", italic=False):
    """Playfair Display (variable). weight: Regular..Black."""
    f = font("PlayfairDisplay-Italic-VF.ttf" if italic else "PlayfairDisplay-VF.ttf", s)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f

YEL = (255, 206, 46); WHITE = (255, 255, 255); RED = (235, 52, 52); GRN = (88, 190, 90)

# ---------------- helpers ----------------
def ease_out_back(x, s=1.70158):
    x = min(max(x, 0), 1); x -= 1
    return x * x * ((s + 1) * x + s) + 1
def ease_out(x):
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def clamp(x, a=0, b=1): return max(a, min(b, x))

def text_img(txt, f, fill=WHITE, stroke=8, sfill=(0, 0, 0), shadow=True):
    bb = f.getbbox(txt, stroke_width=stroke)
    w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((20 - bb[0], 20 - bb[1]), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        a = im.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.6))
        sh.putalpha(a); sh = sh.transform(sh.size, Image.AFFINE, (1, 0, -4, 0, 1, -8))
        sh.alpha_composite(im); im = sh
    return im

def paste_c(base, im, cx, cy, scale=1.0, alpha=1.0, rot=0):
    if scale <= 0.01 or alpha <= 0.01: return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def rrect(size, r, fill, outline=None, width=0):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=fill, outline=outline, width=width)
    return im

def radial_ball(d, c_hi, c_lo, hl=(0.35, 0.3)):
    """3D-shaded sphere/ellipse via radial gradient."""
    y, x = np.mgrid[0:d, 0:d] / d
    r = np.sqrt((x - hl[0]) ** 2 + (y - hl[1]) ** 2) / 0.85
    r = np.clip(r, 0, 1)[..., None]
    col = np.array(c_hi) * (1 - r) + np.array(c_lo) * r
    return col

def egg_icon(d=120):
    S = d * 3
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    col = radial_ball(S, (255, 246, 232), (196, 150, 104), (0.38, 0.3))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse([S * 0.18, S * 0.05, S * 0.82, S * 0.95], fill=255)
    egg = Image.fromarray(col.astype(np.uint8), "RGB").convert("RGBA"); egg.putalpha(mask)
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([S * 0.2, S * 0.85, S * 0.85, S * 0.99], fill=(0, 0, 0, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(S * 0.03)); sh.alpha_composite(egg)
    ImageDraw.Draw(sh).ellipse([S * 0.32, S * 0.17, S * 0.45, S * 0.33], fill=(255, 255, 255, 150))
    return sh.resize((d, d), Image.LANCZOS)

def iso_box(d=120, top=(255, 236, 150), left=(236, 200, 90), right=(214, 172, 60)):
    S = d * 3; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    cx, cy, w, h, z = S / 2, S * 0.42, S * 0.42, S * 0.2, S * 0.28
    T = [(cx, cy - h), (cx + w, cy), (cx, cy + h), (cx - w, cy)]
    dr.ellipse([S * 0.1, S * 0.75, S * 0.9, S * 0.95], fill=(0, 0, 0, 90))
    im = im.filter(ImageFilter.GaussianBlur(S * 0.03)); dr = ImageDraw.Draw(im)
    dr.polygon([T[3], T[2], (T[2][0], T[2][1] + z), (T[3][0], T[3][1] + z)], fill=left)
    dr.polygon([T[2], T[1], (T[1][0], T[1][1] + z), (T[2][0], T[2][1] + z)], fill=right)
    dr.polygon(T, fill=top)
    dr.line([(cx - w * 0.5, cy - h * 0.5 + 6), (cx - w * 0.1, cy - h * 0.7 + 6)], fill=(255, 255, 255), width=int(S * 0.025))
    return im.resize((d, d), Image.LANCZOS)

def dollop(d=120):
    S = d * 3; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    # small bowl
    dr.ellipse([S * 0.1, S * 0.62, S * 0.9, S * 0.96], fill=(0, 0, 0, 80))
    im = im.filter(ImageFilter.GaussianBlur(S * 0.03)); dr = ImageDraw.Draw(im)
    dr.pieslice([S * 0.12, S * 0.3, S * 0.88, S * 0.92], 0, 180, fill=(70, 120, 170))
    dr.ellipse([S * 0.12, S * 0.5, S * 0.88, S * 0.7], fill=(250, 248, 240))
    for i, (x, y, r) in enumerate([(0.5, 0.48, 0.2), (0.42, 0.42, 0.13), (0.55, 0.35, 0.1)]):
        g = 250 - i * 6
        dr.ellipse([S * (x - r), S * (y - r * 0.8), S * (x + r), S * (y + r * 0.8)], fill=(g, g - 2, g - 10))
    dr.ellipse([S * 0.4, S * 0.33, S * 0.47, S * 0.39], fill=(255, 255, 255))
    return im.resize((d, d), Image.LANCZOS)

def shakers(d=120):
    S = d * 3; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse([S * 0.08, S * 0.82, S * 0.92, S * 0.98], fill=(0, 0, 0, 90))
    im = im.filter(ImageFilter.GaussianBlur(S * 0.03)); dr = ImageDraw.Draw(im)
    for x0, body, cap in [(0.12, (245, 245, 245), (190, 190, 200)), (0.54, (60, 60, 66), (190, 190, 200))]:
        dr.rounded_rectangle([S * x0, S * 0.32, S * (x0 + 0.34), S * 0.9], S * 0.08, fill=body)
        dr.rounded_rectangle([S * x0, S * 0.18, S * (x0 + 0.34), S * 0.36], S * 0.06, fill=cap)
        dr.rectangle([S * (x0 + 0.04), S * 0.4, S * (x0 + 0.1), S * 0.82], fill=(255, 255, 255, 90))
        for k in range(3):
            dr.ellipse([S * (x0 + 0.08 + k * 0.08), S * 0.24, S * (x0 + 0.11 + k * 0.08), S * 0.27], fill=(90, 90, 100))
    return im.resize((d, d), Image.LANCZOS)

def chive_icon(d=120):
    S = d * 3; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse([S * 0.1, S * 0.8, S * 0.9, S * 0.96], fill=(0, 0, 0, 90))
    im = im.filter(ImageFilter.GaussianBlur(S * 0.03)); dr = ImageDraw.Draw(im)
    random.seed(3)
    for k in range(7):
        x = S * (0.2 + k * 0.1); dx = random.uniform(-0.12, 0.12) * S
        dr.line([(x, S * 0.88), (x + dx, S * 0.12 + k % 3 * 12)], fill=(40 + k * 8, 140 + k * 8, 50), width=int(S * 0.045))
        dr.line([(x - 4, S * 0.86), (x + dx - 4, S * 0.16 + k % 3 * 12)], fill=(150, 220, 120), width=int(S * 0.012))
    return im.resize((d, d), Image.LANCZOS)

def flame_icon(d=80, color=(255, 120, 30)):
    S = d * 3; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    pts = []
    for i in range(60):
        t = i / 59 * 2 * math.pi
        x = math.sin(t) * 0.32 * (1 - 0.5 * (1 + math.cos(t)) / 2 * 0.0)
        y = -math.cos(t) * 0.42
        if y < 0: x *= (1 + y * 1.6)
        pts.append((S * (0.5 + x), S * (0.55 + y)))
    dr.polygon(pts, fill=color)
    inner = [(S * 0.5 + (x - S * 0.5) * 0.5, S * 0.68 + (y - S * 0.55) * 0.5) for x, y in pts]
    dr.polygon(inner, fill=(255, 220, 90))
    return im.resize((d, d), Image.LANCZOS)

# ---------------- background video reader ----------------
class Clip:
    """Stock clip -> 9:16 frames. src: path to mp4. cx/cy: crop centre (0..1). zoom0->zoom1 Ken Burns.
    speed<1 = slow motion. Call .frame() once per output frame, .close() when done."""
    def __init__(self, src, ss, dur, cx=0.5, zoom0=1.0, zoom1=1.08, speed=1.0, dark=0.0, blur=0, flip=False, cy=0.5):
        self.n = int(round(dur * FPS)) + 2
        src_dur = dur * speed
        BW, BH = int(W * 1.2), int(H * 1.2)
        vf = (f"crop=ih*9/16:ih:(iw-ih*9/16)*{cx}:0,scale={BW}:{BH}:flags=lanczos,"
              f"setpts=PTS/{speed},fps={FPS},unsharp=5:5:0.6")
        if flip: vf += ",hflip"
        cmd = ["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(src_dur + 0.5), "-i", str(src),
               "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        self.BW, self.BH = BW, BH; self.k = 0; self.last = None
        self.z0, self.z1, self.dark, self.blur, self.cy = zoom0, zoom1, dark, blur, cy
    def frame(self):
        buf = self.p.stdout.read(self.BW * self.BH * 3)
        if len(buf) == self.BW * self.BH * 3:
            self.last = np.frombuffer(buf, np.uint8).reshape(self.BH, self.BW, 3)
        if self.last is None:
            raise RuntimeError("Clip produced no frames (bad src/ss?)")
        a = self.last
        t = clamp(self.k / max(1, self.n - 1)); self.k += 1
        z = self.z0 + (self.z1 - self.z0) * t
        cw = int(self.BW / z); ch = int(cw * 16 / 9)
        x0 = (self.BW - cw) // 2; y0 = int((self.BH - ch) * self.cy)
        im = Image.fromarray(a[y0:y0 + ch, x0:x0 + cw]).resize((W, H), Image.BILINEAR)
        if self.blur: im = im.filter(ImageFilter.GaussianBlur(self.blur))
        if self.dark: im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), self.dark)
        return im.convert("RGBA")
    def close(self):
        try: self.p.stdout.close(); self.p.kill(); self.p.wait()
        except Exception: pass

# ---------------- captions ----------------
class Captions:
    """Big word-highlight captions from words.json (whisper timings). fix: dict word->display word."""
    def __init__(self, words_path, total, fix=None, size=84, cy=1330, hl=YEL, fnt=None, fg=WHITE, stroke_col=(0, 0, 0)):
        words = json.load(open(words_path)); fix = fix or {}
        for w in words: w["w"] = fix.get(w["w"], w["w"])
        chunks, cur = [], []
        for w in words:
            cur.append(w); txt = " ".join(x["w"] for x in cur)
            if w["w"][-1:] in ".,!?" or len(cur) >= 3 or len(txt) > 15:
                chunks.append(cur); cur = []
        if cur: chunks.append(cur)
        # reading-speed pass: merge a chunk that would read faster than 20 chars/s with its neighbour
        # (max 6 words / 30 chars = two big caption lines)
        def cps(c, nxt):
            end = nxt[0]["s"] if nxt else total
            return len(" ".join(w["w"] for w in c)) / max(1e-3, min(end, c[-1]["e"] + 1.2) - c[0]["s"])
        changed = True
        while changed:
            changed = False
            for i, c in enumerate(chunks):
                if cps(c, chunks[i + 1] if i + 1 < len(chunks) else None) <= 20: continue
                for j in (i + 1, i - 1):
                    if not 0 <= j < len(chunks): continue
                    a, b = (c, chunks[j]) if j > i else (chunks[j], c)
                    m = a + b
                    if a[-1]["w"][-1:] in ".!?": continue  # never merge across a sentence end
                    if len(m) <= 6 and len(" ".join(w["w"] for w in m)) <= 32:
                        k = min(i, j); chunks[k:k + 2] = [m]; changed = True; break
                if changed: break
        out = []
        for i, c in enumerate(chunks):
            nxt = chunks[i + 1][0]["s"] if i + 1 < len(chunks) else total
            # hold each chunk until the next one starts (up to 1.2 s after its last word) for reading speed
            hold = 0.5 if c[-1]["w"][-1:] in ".!?" and i + 1 < len(chunks) else 1.2  # sentence end: let the next start early
            out.append({"words": c, "s": c[0]["s"], "e": min(nxt, c[-1]["e"] + hold)})
        for i in range(1, len(out)):  # start a chunk a little early when the previous one ended before it
            out[i]["s"] = max(out[i - 1]["e"], out[i]["s"] - 0.25)
        self.chunks, self.font, self.cy, self.cache = out, (fnt or PBLK(size)), cy, {}
        self.hl, self.fg, self.sc = hl, fg, stroke_col
        self.cy_override = {}  # optional: {(t0,t1): cy}
    def to_srt(self, path, max_cps=20.0):
        """Write the caption chunks (same timings the renderer uses) to SRT; returns [(index, text, cps)] over max_cps."""
        def ts(x):
            ms = int(round(x * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
        bad = []
        with open(path, "w") as f:
            for i, c in enumerate(self.chunks, 1):
                txt = " ".join(w["w"] for w in c["words"]); dur = c["e"] - c["s"]
                cps = len(txt) / max(dur, 1e-3)
                if cps > max_cps: bad.append((i, txt, round(cps, 1)))
                f.write(f"{i}\n{ts(c['s'])} --> {ts(c['e'])}\n{txt}\n\n")
        return bad
    def draw(self, base, t):
        cy = self.cy
        for (a, b), v in self.cy_override.items():
            if a <= t < b: cy = v
        for ci, c in enumerate(self.chunks):
            if c["s"] <= t < c["e"]:
                ws = c["words"]
                act = max([i for i, w in enumerate(ws) if w["s"] <= t + 0.02] or [0])
                key = (ci, act)
                if key not in self.cache:
                    parts = [w["w"].upper().strip(".,!?") for w in ws]
                    imgs = [text_img(p, self.font, fill=(self.hl if i == act else self.fg), stroke=10, sfill=self.sc) for i, p in enumerate(parts)]
                    sp = -12; tw = sum(i.width for i in imgs) + sp * (len(imgs) - 1)
                    if tw > 1000:
                        l1 = imgs[:len(imgs) // 2 + len(imgs) % 2]; lines = [l1, imgs[len(l1):]]
                    else:
                        lines = [imgs]
                    lh = imgs[0].height - 30
                    canvas = Image.new("RGBA", (1080, lh * len(lines) + 40), (0, 0, 0, 0))
                    for li, L in enumerate(lines):
                        lw = sum(i.width for i in L) + sp * (len(L) - 1); x = (1080 - lw) // 2
                        for im in L:
                            canvas.alpha_composite(im, (x, li * lh)); x += im.width + sp
                    self.cache[key] = canvas
                paste_c(base, self.cache[key], 540, cy, scale=0.8 + 0.2 * ease_out_back((t - c["s"]) / 0.18))
                return

def fix_words(path, fix=None):
    """Clean whisper words.json in place: split tokens glued with an em dash ("cake—watch") into two timed words and
    apply a display map {heard: shown}. Idempotent."""
    words = json.load(open(path)); fix = fix or {}; out = []
    for w in words:
        parts = [p for p in w["w"].replace("—", "— ").split(" ") if p] if "—" in w["w"] else [w["w"]]
        if len(parts) > 1:
            parts = [p.replace("—", ",") for p in parts]; n = len(parts); dur = (w["e"] - w["s"]) / n
            for i, p in enumerate(parts):
                out.append({"w": p, "s": round(w["s"] + i * dur, 2), "e": round(w["s"] + (i + 1) * dur, 2)})
        else:
            out.append(w)
    for w in out: w["w"] = fix.get(w["w"], w["w"])
    json.dump(out, open(path, "w"), indent=0)
    return out

def snap_words_to_segs(words_path, segs_path):
    """Whisper often starts the first word after a pause late; snap each script line's first word to the line's real
    start (segs.json from sk.tts) so captions appear with the voice. Idempotent."""
    words = json.load(open(words_path)); segs = json.load(open(segs_path))
    for sg in segs:
        cand = [w for w in words if sg["start"] - 0.4 <= w["s"] <= sg["start"] + 0.6]
        if cand and cand[0]["s"] > sg["start"]: cand[0]["s"] = round(sg["start"], 2)
    json.dump(words, open(words_path, "w"), indent=0)
    return words

# ---------------- reusable overlays ----------------
def pill(txt, f, bg=(0, 0, 0, 170), fg=WHITE, padx=34, pady=14, icon=None):
    bb = f.getbbox(txt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    iw = icon.width + 14 if icon else 0
    im = rrect((tw + padx * 2 + iw, th + pady * 2 + 8), (th + pady * 2) // 2, bg)
    d = ImageDraw.Draw(im)
    if icon: im.alpha_composite(icon, (padx - 6, (im.height - icon.height) // 2))
    d.text((padx + iw - bb[0], pady - bb[1] + 4), txt, font=f, fill=fg)
    return im

def tag_pill(text):
    """Small series header shown at y=215 on step scenes."""
    return pill(text.upper(), PXB(34), bg=(20, 20, 20, 190), fg=YEL)

def big_title(lines, size=120, color=WHITE, stroke=10):
    """Anton title; first line `color`, following lines yellow."""
    ims = [text_img(l, ANTON(size), fill=(color if i == 0 else YEL), stroke=stroke) for i, l in enumerate(lines)]
    w = max(i.width for i in ims); h = sum(i.height - 36 for i in ims) + 36
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims:
        c.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height - 36
    return c

def step_badge(n):
    return pill(f"STEP {n}", ANTON(52), bg=(255, 196, 30, 245), fg=(20, 20, 20), padx=30, pady=8)

def ing_card(q, name, sub, icon=None):
    """Ingredient card 900x150: q = quantity ('120 g'), name, sub = second unit / note. icon: PIL RGBA ~118px or None."""
    c = Image.new("RGBA", (900, 150), (0, 0, 0, 0))
    sh = rrect((880, 132), 34, (0, 0, 0, 120)).filter(ImageFilter.GaussianBlur(8))
    c.alpha_composite(sh, (12, 14))
    c.alpha_composite(rrect((880, 132), 34, (255, 252, 244, 245)), (0, 0))
    hl = Image.new("RGBA", (880, 132), (0, 0, 0, 0))
    ImageDraw.Draw(hl).rounded_rectangle([4, 4, 875, 52], 28, fill=(255, 255, 255, 120))
    c.alpha_composite(hl, (0, 0))
    x_q = 22
    if icon is not None:
        c.alpha_composite(icon.resize((118, 118)), (14, 6)); x_q = 145
    d = ImageDraw.Draw(c)
    fq = ANTON(56); bb = fq.getbbox(q); qw = max(150, bb[2] - bb[0] + 40)
    qb = rrect((qw, 84), 22, (255, 196, 30, 255)); dq = ImageDraw.Draw(qb)
    dq.text(((qw - bb[2] + bb[0]) // 2 - bb[0], (84 - bb[3] + bb[1]) // 2 - bb[1]), q, font=fq, fill=(25, 25, 25))
    c.alpha_composite(qb, (x_q, 24))
    nx = x_q + qw + 20
    fn = PXB(48)
    while fn.getlength(name) > 870 - nx and fn.size > 30: fn = PXB(fn.size - 2)
    d.text((nx, 18), name, font=fn, fill=(25, 25, 25))
    d.text((nx + 2, 80), sub, font=PSB(30), fill=(120, 110, 95))
    return c

def vignette():
    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt(((x - W / 2) / (W * 0.75)) ** 2 + ((y - H / 2) / (H * 0.7)) ** 2)
    a = np.clip((r - 0.55) * 1.2, 0, 0.7)
    top = np.clip(1 - y / 520, 0, 1) * 0.55
    bot = np.clip((y - 1050) / 870, 0, 1) * 0.55
    a = np.maximum(a, np.maximum(top, bot))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return im
VIG = vignette()

def end_card(allergens, source_name, source_url, note_lines=(), icon=None, accent=(200, 140, 0), bg=(255, 252, 244, 248),
             allergen_bg=(255, 236, 228), brand_font=None):
    """Outro card 900x760: allergens, recipe source, channel sign-off. icon: RGBA ~130px (default egg)."""
    card = Image.new("RGBA", (900, 760), (0, 0, 0, 0))
    sh = rrect((880, 740), 44, (0, 0, 0, 140)).filter(ImageFilter.GaussianBlur(12)); card.alpha_composite(sh, (12, 16))
    card.alpha_composite(rrect((880, 740), 44, bg))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([40, 40, 840, 210], 30, fill=allergen_bg)
    d.text((80, 58), "ALLERGENS", font=PXB(36), fill=(200, 40, 40))
    fa = PXB(52)
    while fa.getlength(allergens) > 740 and fa.size > 30: fa = PXB(fa.size - 2)
    d.text((80, 108), allergens, font=fa, fill=(30, 30, 30))
    d.text((60, 250), "Recipe source", font=PSB(34), fill=(130, 120, 105))
    fs = PXB(50)
    while fs.getlength(source_name) > 780 and fs.size > 28: fs = PXB(fs.size - 2)
    d.text((60, 296), source_name, font=fs, fill=(30, 30, 30))
    d.text((60, 362), source_url, font=PSB(32), fill=(130, 120, 105))
    for i, l in enumerate(note_lines[:2]):
        d.text((60, 430 + 46 * i), l, font=PSB(34), fill=(90, 85, 75))
    d.line([(60, 548), (840, 548)], fill=(225, 215, 200), width=3)
    card.alpha_composite(icon if icon is not None else egg_icon(130), (60, 580))
    d.text((210, 590), "SOLO KITCHEN", font=brand_font or ANTON(78), fill=(25, 25, 25))
    d.text((212, 680), "Follow for meals for one", font=PSB(34), fill=accent)
    return card

# ---------------- renderer ----------------
def render(scenes, captions, out_dir, which=None, preview=None):
    """scenes: list of (t0, t1, fn) where fn(t, k, st) -> RGBA 1080x1920 frame (st = per-scene dict; Clip objects
    stored in st are closed automatically). Renders each scene to out_dir/scenes/sN.mp4.
    preview: {scene_index: [times]} -> saves JPGs to out_dir/prev/ instead of encoding."""
    os.makedirs(f"{out_dir}/scenes", exist_ok=True); os.makedirs(f"{out_dir}/prev", exist_ok=True)
    idx = which if which is not None else (list(preview.keys()) if preview else range(len(scenes)))
    for i in idx:
        t0, t1, fn = scenes[i]
        f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
        st = {}
        enc = None; tmp = f"{out_dir}/scenes/s{i}.tmp.mp4"
        if not preview:
            enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                    "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                                    "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
        for k in range(f0, f1):
            t = k / FPS
            if preview and not any(abs(t - p) < 0.5 / FPS for p in preview[i]):
                if not getattr(fn, "cheap_skip", False):
                    fn(t, k, st)  # keep clip readers in sync
                continue
            im = fn(t, k, st)
            if captions: captions.draw(im, t)
            if preview: im.convert("RGB").save(f"{out_dir}/prev/p{t:06.2f}.jpg", quality=85)
            else: enc.stdin.write(im.convert("RGB").tobytes())
        for v in list(st.values()):
            if isinstance(v, Clip): v.close()
        if enc:
            enc.stdin.close()
            if enc.wait() == 0: os.replace(tmp, f"{out_dir}/scenes/s{i}.mp4")
            else: raise RuntimeError(f"encode failed scene {i}")
        print("scene", i, "done", flush=True)

def contact_sheet(paths, out, cols=4, w=360):
    ims = [Image.open(p).convert("RGB").resize((w, int(w * 16 / 9))) for p in paths]
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (w * cols, int(w * 16 / 9) * rows), "white")
    for i, im in enumerate(ims): s.paste(im, ((i % cols) * w, (i // cols) * int(w * 16 / 9)))
    s.save(out, quality=85)
