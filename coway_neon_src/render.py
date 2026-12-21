import math, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = os.path.dirname(os.path.abspath(__file__))
U = "/root/.claude/uploads/97f62e25-42ba-5cd2-b840-224a4e792a11"
SRC = f"{U}/7b298bb8-4793.mp4"
W, H, FPS = 1080, 1920, 30
DUR = 32.0
NF = int(DUR * FPS)

NAVY = (11, 22, 64)
YEL = (255, 210, 31)
CYAN = (24, 150, 240)
WHITE = (255, 255, 255)
GREEN = (34, 182, 90)
RED = (240, 72, 40)
ORANGE = (255, 140, 30)

FONT = f"{S}/fonts/Mont.ttf"
_fc = {}
def font(size, weight="Black"):
    k = (size, weight)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_name(weight)
        _fc[k] = f
    return _fc[k]

# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

# ---------------- sprite helpers (drawn at 2x, downscaled) ----------------
SS = 2
def down(im): return im.resize((max(1, im.width // SS), max(1, im.height // SS)), Image.LANCZOS)

def shadowed(im, off=(0, 10), blur=14, alpha=110):
    pad = blur * 2 + max(abs(off[0]), abs(off[1]))
    out = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", im.size, (5, 10, 35, 0)); sh.putalpha(a)
    out.alpha_composite(sh, (pad + off[0], pad + off[1]))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad))
    return out

def text_img(txt, size, fill, stroke=0, stroke_fill=NAVY, weight="Black", spacing=0):
    f = font(size * SS, weight)
    lines = txt.split("\n")
    sw = stroke * SS
    boxes = [f.getbbox(l, stroke_width=sw) for l in lines]
    lh = int(size * SS * 1.02) + spacing * SS
    w = max(b[2] - b[0] for b in boxes) + 8
    h = lh * (len(lines) - 1) + (boxes[-1][3]) + sw + 8
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        b = boxes[i]; lw = b[2] - b[0]
        d.text(((w - lw) / 2 - b[0], i * lh + 4), l, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke_fill)
    return down(im)

def headline(txt, size, fill=YEL):
    return shadowed(text_img(txt, size, fill, stroke=max(6, size // 13)), off=(0, 9), blur=8, alpha=170)

def pill(txt, bg, fg=WHITE, size=46, padx=60, pady=24, w=None, border=None):
    t = text_img(txt, size, fg)
    tw, th = t.size
    bw = (w or tw + padx * 2); bh = th + pady * 2
    im = Image.new("RGBA", (bw * SS, bh * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if border:
        d.rounded_rectangle((0, 0, bw * SS - 1, bh * SS - 1), radius=bh * SS // 2, fill=border)
        b = 6 * SS
        d.rounded_rectangle((b, b, bw * SS - 1 - b, bh * SS - 1 - b), radius=bh * SS // 2 - b, fill=bg)
    else:
        d.rounded_rectangle((0, 0, bw * SS - 1, bh * SS - 1), radius=bh * SS // 2, fill=bg)
    im = down(im); im.alpha_composite(t, ((bw - tw) // 2, (bh - th) // 2 + 1))
    return shadowed(im, off=(0, 8), blur=12, alpha=90)

def keybox(txt, size=74):
    t = text_img(txt, size, NAVY)
    bw, bh = t.width + 44, t.height + 14
    im = Image.new("RGBA", (bw * SS, bh * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw * SS - 1, bh * SS - 1), radius=16 * SS, fill=YEL, outline=NAVY, width=5 * SS)
    im = down(im); im.alpha_composite(t, ((bw - t.width) // 2, (bh - t.height) // 2 + 2))
    return im

def caption(parts, size=74):
    """parts: list of (word, is_key)."""
    imgs = [keybox(w, size) if k else text_img(w, size, WHITE, stroke=9) for w, k in parts]
    gap = 18
    w = sum(i.width for i in imgs) + gap * (len(imgs) - 1); h = max(i.height for i in imgs)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); x = 0
    for i in imgs:
        im.alpha_composite(i, (x, (h - i.height) // 2)); x += i.width + gap
    return shadowed(im, off=(0, 8), blur=10, alpha=140)

# ---------------- icons ----------------
def icon(kind, d=92):
    D = d * SS; im = Image.new("RGBA", (D, D), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    def circ(c): g.ellipse((0, 0, D - 1, D - 1), fill=c)
    lw = int(D * 0.09)
    if kind == "check":
        circ(GREEN)
        g.line([(D * .27, D * .52), (D * .44, D * .68), (D * .74, D * .34)], fill=WHITE, width=lw, joint="curve")
    elif kind == "hot":
        circ(RED)
        for k in (-1, 0, 1):
            cx = D / 2 + k * D * .2
            pts = [(cx + math.sin(i / 20 * 2 * math.pi) * D * .06, D * .25 + i / 20 * D * .5) for i in range(21)]
            g.line(pts, fill=WHITE, width=int(D * .07), joint="curve")
    elif kind == "cold":
        circ(CYAN)
        for a in range(3):
            an = a * math.pi / 3 + math.pi / 2
            g.line([(D / 2 - math.cos(an) * D * .3, D / 2 - math.sin(an) * D * .3), (D / 2 + math.cos(an) * D * .3, D / 2 + math.sin(an) * D * .3)], fill=WHITE, width=int(D * .07))
    elif kind == "leaf":
        circ(GREEN)
        g.ellipse((D * .26, D * .22, D * .74, D * .78), fill=WHITE)
        g.polygon([(D * .5, D * .14), (D * .3, D * .4), (D * .7, D * .4)], fill=WHITE)
        g.line([(D * .5, D * .32), (D * .5, D * .86)], fill=GREEN, width=int(D * .05))
    elif kind == "lock":
        circ(ORANGE)
        g.arc((D * .33, D * .2, D * .67, D * .56), 180, 360, fill=WHITE, width=int(D * .07))
        g.line([(D * .36, D * .38), (D * .36, D * .48)], fill=WHITE, width=int(D * .07))
        g.line([(D * .64, D * .38), (D * .64, D * .48)], fill=WHITE, width=int(D * .07))
        g.rounded_rectangle((D * .26, D * .44, D * .74, D * .78), radius=D * .06, fill=WHITE)
        g.ellipse((D * .46, D * .54, D * .54, D * .62), fill=ORANGE)
    elif kind == "drop":
        circ(CYAN)
        g.ellipse((D * .3, D * .38, D * .7, D * .78), fill=WHITE)
        g.polygon([(D * .5, D * .16), (D * .31, D * .52), (D * .69, D * .52)], fill=WHITE)
    elif kind.startswith("n"):
        circ(CYAN if kind != "n3" else GREEN)
        im = down(im); t = text_img(kind[1:], int(d * .58), WHITE)
        im.alpha_composite(t, ((d - t.width) // 2, (d - t.height) // 2 + 2)); return im
    return down(im)

def card(txt, left_icon, right_icon=None, w=880, h=None, size=48, bg=WHITE, fg=NAVY):
    t = text_img(txt, size, fg)
    h = h or max(140, t.height + 60)
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    g.rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=30 * SS, fill=bg)
    im = down(im)
    ic = icon(left_icon, 92); im.alpha_composite(ic, (28, (h - 92) // 2))
    x0 = 28 + 92 + 10; x1 = w - (28 + 92 + 10 if right_icon else 30)
    im.alpha_composite(t, (int(x0 + (x1 - x0 - t.width) / 2), (h - t.height) // 2 + 2))
    if right_icon:
        rc = icon(right_icon, 84); im.alpha_composite(rc, (w - 28 - 84, (h - 84) // 2))
    return shadowed(im, off=(0, 10), blur=14, alpha=110)

def rounded_photo(img, w, h, radius=36, border=0, border_col=WHITE):
    img = img.convert("RGBA")
    # cover-fit
    sc = max(w / img.width, h / img.height)
    img = img.resize((max(1, round(img.width * sc)), max(1, round(img.height * sc))), Image.LANCZOS)
    x0 = (img.width - w) // 2; y0 = (img.height - h) // 2
    img = img.crop((x0, y0, x0 + w, y0 + h))
    m = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=radius * SS, fill=255)
    img.putalpha(m.resize((w, h), Image.LANCZOS))
    if border:
        out = Image.new("RGBA", (w + 2 * border, h + 2 * border), (0, 0, 0, 0))
        bm = Image.new("L", ((w + 2 * border) * SS, (h + 2 * border) * SS), 0)
        ImageDraw.Draw(bm).rounded_rectangle((0, 0, bm.width - 1, bm.height - 1), radius=(radius + border) * SS, fill=255)
        bl = Image.new("RGBA", out.size, border_col + (255,)); bl.putalpha(bm.resize(out.size, Image.LANCZOS))
        out.alpha_composite(bl); out.alpha_composite(img, (border, border)); img = out
    return img

def circle_photo(img, d, ring=10, ring_col=YEL):
    img = img.convert("RGBA").resize((d, d), Image.LANCZOS)
    m = Image.new("L", (d * SS, d * SS), 0); ImageDraw.Draw(m).ellipse((0, 0, d * SS - 1, d * SS - 1), fill=255)
    img.putalpha(m.resize((d, d), Image.LANCZOS))
    D = d + 2 * ring
    out = Image.new("RGBA", (D * SS, D * SS), (0, 0, 0, 0)); ImageDraw.Draw(out).ellipse((0, 0, D * SS - 1, D * SS - 1), fill=ring_col)
    out = down(out); out.alpha_composite(img, (ring, ring))
    return shadowed(out, off=(0, 10), blur=16, alpha=120)

def shield(d=260):
    D = d * SS; im = Image.new("RGBA", (D, D), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    pts = [(D * .5, D * .04), (D * .9, D * .18), (D * .88, D * .52), (D * .5, D * .96), (D * .12, D * .52), (D * .1, D * .18)]
    g.polygon(pts, fill=(30, 140, 240))
    inner = [(D * .5, D * .1), (D * .83, D * .22), (D * .81, D * .5), (D * .5, D * .88)]
    g.polygon(inner, fill=(60, 170, 255))
    g.line([(D * .3, D * .48), (D * .45, D * .63), (D * .72, D * .34)], fill=WHITE, width=int(D * .08), joint="curve")
    return shadowed(down(im), off=(0, 14), blur=20, alpha=130)

def arrow_down(w=70, col=YEL):
    D = w * SS; im = Image.new("RGBA", (D, int(D * 1.2)), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    g.rectangle((D * .35, 0, D * .65, D * .6), fill=col, outline=NAVY, width=3 * SS)
    g.polygon([(0, D * .55), (D, D * .55), (D * .5, D * 1.15)], fill=col, outline=NAVY, width=3 * SS)
    return down(im)

# ---------------- backgrounds ----------------
def make_blue():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    top = np.array([8, 22, 78.]); mid = np.array([28, 86, 200.]); bot = np.array([14, 44, 140.])
    k = np.clip(y / 0.55, 0, 1); k2 = np.clip((y - 0.55) / 0.45, 0, 1)
    col = np.where(y[..., None] < 0.55, top + (mid - top) * (k[..., None] ** 1.2), mid + (bot - mid) * k2[..., None])
    col = np.broadcast_to(col, (H, W, 3)).copy()
    glow = np.exp(-((x * 0.9) ** 2 + ((y - 0.5) * 2.2) ** 2)) * 30
    col += glow[..., None] * np.array([0.5, 0.8, 1.0])
    vig = 1 - 0.25 * (x ** 2)
    col *= vig[..., None]
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert("RGBA")
    dots = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(dots)
    for yy in range(20, H, 46):
        for xx in range(20, W, 46):
            g.ellipse((xx - 2, yy - 2, xx + 2, yy + 2), fill=(120, 200, 255, 55))
    im.alpha_composite(dots)
    return im.convert("RGB")

# ---------------- footage ----------------
def load_footage():
    cmd = ["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"fps={FPS},scale=720:1280", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, 1280, 720, 3)
    return arr

FOOT = None
def src_frame(ts):
    i = int(round(ts * FPS)); i = max(0, min(len(FOOT) - 1, i))
    return Image.fromarray(FOOT[i])

def footage_canvas(ts, zoom, fx=0.5, fy=0.45):
    im = src_frame(ts)
    sw, sh = 720 / zoom, 1280 / zoom
    x0 = (720 - sw) * fx; y0 = (1280 - sh) * fy
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + sw, y0 + sh))

# ---------------- compositing ----------------
def place(canvas, sp, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    sw, sh = sp.width * scale, sp.height * scale
    left, top = cx - sw / 2, cy - sh / 2
    x0, y0 = math.floor(left), math.floor(top)
    fx, fy = left - x0, top - y0
    ow, oh = int(math.ceil(sw + fx)) + 1, int(math.ceil(sh + fy)) + 1
    s = 1.0 / scale
    if abs(scale - 1) < 1e-4 and fx < 1e-3 and fy < 1e-3:
        out = sp
    else:
        out = sp.transform((ow, oh), Image.AFFINE, (s, 0, -fx * s, 0, s, -fy * s), resample=Image.BICUBIC)
    if alpha < 0.999:
        a = out.split()[3].point(lambda v: int(v * alpha)); out = out.copy(); out.putalpha(a)
    # clip to canvas
    cx0, cy0 = max(0, x0), max(0, y0)
    if cx0 >= W or cy0 >= H or x0 + ow <= 0 or y0 + oh <= 0: return
    crop = out.crop((cx0 - x0, cy0 - y0, min(ow, W - x0), min(oh, H - y0)))
    canvas.alpha_composite(crop, (cx0, cy0))

def pop(t, t0, t1=None, dur=0.32, out_dur=0.15):
    """returns (scale, alpha)."""
    if t < t0: return 0, 0
    k = (t - t0) / dur
    sc = 0.55 + 0.45 * ease_back(k) if k < 1 else 1.0
    a = clamp(k * 2.5)
    if t1 is not None and t > t1 - out_dur:
        q = clamp((t1 - t) / out_dur); a *= q; sc *= 0.9 + 0.1 * q
    return sc, a

def slide_x(t, t0, dist=700, dur=0.38):
    if t < t0: return None
    return dist * (1 - ease_out((t - t0) / dur))

# ======================= ASSETS =======================
A = {}
def build_assets():
    A["blue"] = make_blue()
    f31 = Image.open(f"{S}/f31.png").convert("RGB")
    face = f31.crop((131, 300, 421, 590))
    A["head_big"] = circle_photo(face, 330, ring=12)
    A["head_sm"] = circle_photo(face, 200, ring=9)
    # hook
    A["h_coway"] = headline("COWAY\nNEON", 200)
    A["h_pill"] = pill("PENAPIS AIR SLIM", CYAN, size=50)
    # captions
    C = {}
    C["penapis"] = caption([("PENAPIS", False), ("AIR", True)])
    C["slim"] = caption([("SLIM", False), ("195MM", True)])
    C["padan"] = caption([("PADAN", False), ("DENGAN", False)], size=62)
    C["dapur"] = caption([("DAPUR KORANG", True)], size=70)
    C["suhu"] = caption([("SUHU", False), ("BIASA", True)])
    C["direct"] = caption([("DIRECT", True), ("FLOW", True)])
    C["ext"] = caption([("EXTENDED", False), ("FAUCET", True)])
    C["sistem"] = caption([("SISTEM", False), ("COWAY", True)])
    C["nano"] = caption([("NANO TRAP", True)])
    C["kanak"] = caption([("KANAK-KANAK", True)])
    C["hub"] = caption([("HUBUNGI", True), ("SAYA", True)], size=86)
    A["cap"] = C
    # colours scene
    A["p_warna"] = pill("5 WARNA MENARIK", CYAN, size=50, w=820)
    U2 = U
    prods = [("PUTIH", f"{U2}/6d3034e8-image.png"), ("HIJAU", f"{U2}/2305b0a3-image.png"),
             ("MERAH JAMBU", f"{U2}/14b4f1f2-image.png"), ("BIRU", f"{U2}/4cadfcdd-image.png"),
             ("HITAM", f"{U2}/133e9419-image.png")]
    cards = []
    for name, p in prods:
        im0 = Image.open(p).convert("RGBA"); _w = Image.new("RGBA", im0.size, (255, 255, 255, 255)); _w.alpha_composite(im0); im0 = _w.convert("RGB")
        im = Image.new("RGB", (im0.width * 2, im0.height * 2), (255, 255, 255)); im.paste(im0, (im0.width // 2, im0.height // 2))
        # trim white margins to product
        arr = np.asarray(im).astype(int); m = (arr.min(axis=2) < 245)
        ys, xs = np.where(m); bx = (xs.min(), ys.min(), xs.max(), ys.max())
        cw, ch = bx[2] - bx[0], bx[3] - bx[1]; pad = int(ch * 0.08)
        cx = (bx[0] + bx[2]) / 2; side_h = ch + 2 * pad; side_w = side_h * 0.78
        crop = im.crop((int(cx - side_w / 2), bx[1] - pad, int(cx + side_w / 2), bx[3] + pad))
        if crop.width < 300: crop = crop.resize((crop.width * 3, crop.height * 3), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80, 2))
        bg = Image.new("RGB", crop.size, (255, 255, 255)); bg.paste(crop)
        ph = rounded_photo(bg, 290, 372, radius=30, border=6, border_col=WHITE)
        lab = pill(name, YEL, NAVY, size=30, padx=26, pady=12)
        c = Image.new("RGBA", (ph.width + 60, ph.height + lab.height), (0, 0, 0, 0))
        c.alpha_composite(shadowed(ph, off=(0, 10), blur=14, alpha=120), (0, 0))
        sp_w = ph.width + 60
        c2 = Image.new("RGBA", (max(sp_w, lab.width), ph.height + 60 + lab.height - 40), (0, 0, 0, 0))
        c2.alpha_composite(shadowed(ph, off=(0, 10), blur=14, alpha=120), ((c2.width - ph.width - 60) // 2, 0))
        c2.alpha_composite(lab, ((c2.width - lab.width) // 2, ph.height + 10))
        cards.append(c2)
    A["prod_cards"] = cards
    # capacity scene
    A["p_kap"] = pill("KAPASITI AIR", YEL, NAVY, size=50, w=820)
    A["c_hot"] = card("AIR PANAS 1 LITER", "hot", "check")
    A["c_cold"] = card("AIR SEJUK 1.5 LITER", "cold", "check")
    # filtration scene
    A["p_sis"] = pill("SISTEM PENAPISAN", CYAN, size=50, w=820)
    A["h_segar"] = headline("AIR LEBIH\nSEGAR!", 104)
    A["c_n1"] = card("MENAPIS AIR", "n1", None, h=128)
    A["c_n2"] = card("KURANG BAU", "n2", None, h=128)
    A["c_n3"] = card("RASA LEBIH SEGAR", "n3", None, h=128)
    # extra features scene
    A["p_ciri"] = pill("CIRI TAMBAHAN", YEL, NAVY, size=50, w=820)
    A["c_eco"] = card("ECO MODE", "leaf", "check")
    A["c_lock"] = card("KUNCI KESELAMATAN\nKANAK-KANAK", "lock", "check", size=44)
    A["shield"] = shield(280)
    A["p_hotlock"] = pill("HOT LOCK (3S)", CYAN, size=44)
    # closing
    A["h_nak"] = headline("NAK TAHU", 150)
    A["h_lanjut"] = headline("LEBIH LANJUT??", 118)
    A["p_cta"] = pill("HUBUNGI SAYA SEKARANG!", YEL, NAVY, size=48, border=WHITE)
    A["arrow"] = arrow_down(70)
    # light streak for hook
    st = Image.new("RGBA", (1400, 60), (0, 0, 0, 0)); g = ImageDraw.Draw(st)
    for i in range(30):
        a = int(150 * (1 - abs(i - 15) / 15) ** 2)
        g.line([(0, 30 + i - 15), (1400, 30 + i - 15)], fill=(255, 245, 210, a))
    st = st.filter(ImageFilter.GaussianBlur(6))
    xm = np.linspace(-1, 1, 1400); fade = (np.clip(1 - np.abs(xm), 0, 1) ** 1.5 * 255).astype(np.uint8)
    am = np.asarray(st.split()[3]).astype(int) * fade[None, :] // 255
    st.putalpha(Image.fromarray(am.astype(np.uint8)))
    A["streak"] = st

# ======================= LIVE FACE CIRCLE =======================
TRACK = None
def build_track():
    import json
    d = json.load(open(f"{S}/faces.json"))
    n = len(d); xs = np.full(n, np.nan); ys = np.full(n, np.nan); ws = np.full(n, np.nan)
    for i, x, y, w in d:
        if x is not None and 140 <= w <= 260 and 330 <= y <= 560:
            xs[i], ys[i], ws[i] = x, y, w
    idx = np.arange(n); ok = ~np.isnan(xs)
    out = []
    for a in (xs, ys, ws):
        a = np.interp(idx, idx[ok], a[ok])
        k = np.ones(13) / 13; a = np.convolve(np.pad(a, 6, mode="edge"), k, mode="valid")
        out.append(a)
    return np.stack(out, 1), ok

def face_src_time(t):
    # stretches where the face is visible at the same moment are used lip-synced;
    # where he turns away to the machine, use another talking stretch instead
    if 9.35 <= t < 11.2: return 16.35 + (t - 9.35)
    if 25.15 <= t < 26.6: return 16.9 + (t - 25.15)
    return t

def head_live(t, d, ring):
    ts = face_src_time(t)
    i = max(0, min(len(FOOT) - 1, int(round(ts * FPS))))
    x, y, w = TRACK[0][min(i, len(TRACK[0]) - 1)]
    side = w * 2.0; cx, cy = x, y + w * 0.12
    x0 = min(max(cx - side / 2, 0), 720 - side); y0 = min(max(cy - side / 2, 0), 1280 - side)
    im = Image.fromarray(FOOT[i]).resize((d, d), Image.BICUBIC, box=(x0, y0, x0 + side, y0 + side))
    return circle_photo(im, d, ring=ring)

# ======================= TIMELINE =======================
# scene list: (start, end, kind)
SCENES = [
    (0.00, 3.86, "hook"),
    (3.86, 7.40, "warna"),
    (7.40, 11.00, "kapasiti"),
    (11.00, 15.85, "demo"),
    (15.85, 18.70, "sistem_foot"),
    (18.70, 23.45, "sistem"),
    (23.45, 26.40, "ciri"),
    (26.40, 28.10, "lock_foot"),
    (28.10, 29.50, "nak"),
    (29.50, 32.00, "cta"),
]
CUTS = [s for s, e, k in SCENES][1:]

def scene_at(t):
    for s, e, k in SCENES:
        if s <= t < e: return s, e, k
    return SCENES[-1]

def enter_zoom(t, s, amt=0.10, dur=0.30):
    return 1 + amt * (1 - ease_out((t - s) / dur))

def foot_bg(t, s, e, base=1.0, push=0.07, fx=0.5, fy=0.45, punch=0.10):
    k = ease_io((t - s) / max(0.1, e - s))
    z = (base + push * k) * enter_zoom(t, s, punch)
    return footage_canvas(t, z, fx, fy).convert("RGBA")

def blue_bg(t, s):
    z = enter_zoom(t, s, 0.06, 0.35)
    b = A["blue"]
    if z > 1.0005:
        sw, sh = W / z, H / z
        b = b.resize((W, H), Image.BICUBIC, box=((W - sw) / 2, (H - sh) / 2, (W + sw) / 2, (H + sh) / 2))
    return b.convert("RGBA")

def cap(c, name, t, t0, t1, y=1360):
    sc, a = pop(t, t0, t1, dur=0.22, out_dur=0.08)
    if a > 0: place(c, A["cap"][name], W / 2, y, sc, a)

def frame(t):
    s, e, k = scene_at(t)
    if k == "hook":
        c = foot_bg(t, s, e, base=1.0, push=0.10, punch=0.18, fy=0.5)
        # light streaks sweep
        for i, (d, yy, ang) in enumerate([(0.0, 600, -0.35), (0.15, 1100, -0.3), (0.3, 300, -0.4)]):
            q = (t - d) / 1.1
            if 0 <= q <= 1:
                sp = A["streak"].rotate(math.degrees(ang), expand=True, resample=Image.BICUBIC)
                place(c, sp, -400 + 1900 * ease_io(q), yy, 1.0, math.sin(q * math.pi))
        sc, a = pop(t, 0.08, 1.42, dur=0.4)
        place(c, A["h_coway"], W / 2, 1150, sc, a)
        sc, a = pop(t, 0.40, 1.42)
        place(c, A["h_pill"], W / 2, 1395, sc, a)
        cap(c, "penapis", t, 1.45, 2.12)
        cap(c, "slim", t, 2.12, 3.86)
    elif k == "warna":
        c = blue_bg(t, s)
        sc, a = pop(t, s + 0.05); place(c, A["p_warna"], W / 2, 200, sc, a)
        pos = [(200, 610), (540, 610), (880, 610), (370, 1100), (710, 1100)]
        for i, (x, y) in enumerate(pos):
            sc, a = pop(t, 4.55 + i * 0.13, dur=0.36)
            bob = math.sin((t - 4.5) * 2.2 + i) * 6
            place(c, A["prod_cards"][i], x, y + bob, sc * 0.98, a)
        sc, a = pop(t, 5.90, dur=0.25); place(c, A["cap"]["padan"], W / 2, 1460, sc, a)
        sc, a = pop(t, 6.55, dur=0.25); place(c, A["cap"]["dapur"], W / 2, 1570, sc, a)
    elif k == "kapasiti":
        c = blue_bg(t, s)
        sc, a = pop(t, s + 0.05); place(c, A["p_kap"], W / 2, 200, sc, a)
        for tt, key, y in [(8.02, "c_hot", 400), (9.30, "c_cold", 580)]:
            dx = slide_x(t, tt)
            if dx is not None: place(c, A[key], W / 2 + dx, y, 1, clamp((t - tt) * 5))
        sc, a = pop(t, s + 0.35, dur=0.4)
        place(c, A["prod_cards"][0], W / 2, 1060 + math.sin(t * 2) * 6, sc * 1.45, a)
        sc, a = pop(t, s + 0.2, dur=0.4)
        place(c, head_live(t, 260, 10), 840, 1540 + math.sin(t * 2.3) * 8, sc, a)
    elif k == "demo":
        c = foot_bg(t, s, e, base=1.04, push=0.10, fx=0.62, fy=0.45)
        cap(c, "suhu", t, 11.40, 12.06)
        cap(c, "direct", t, 12.06, 13.05)
        cap(c, "ext", t, 13.05, 14.70)
    elif k == "sistem_foot":
        c = foot_bg(t, s, e, base=1.0, push=0.08, fx=0.55)
        cap(c, "sistem", t, 15.90, 16.98)
        cap(c, "nano", t, 16.98, 18.70)
    elif k == "sistem":
        c = blue_bg(t, s)
        sc, a = pop(t, s + 0.05); place(c, A["p_sis"], W / 2, 170, sc, a)
        sc, a = pop(t, s + 0.20, dur=0.4); place(c, A["h_segar"], W / 2, 340, sc, a)
        for tt, key, y in [(19.38, "c_n1", 560), (20.45, "c_n2", 710), (22.05, "c_n3", 860)]:
            dx = slide_x(t, tt)
            if dx is not None: place(c, A[key], W / 2 + dx, y, 1, clamp((t - tt) * 5))
        # live product card from footage (machine with filtration glow)
        fr = src_frame(t).crop((330, 600, 720, 1185))
        ph = shadowed(rounded_photo(fr, 420, 630, radius=36, border=6), off=(0, 12), blur=16, alpha=130)
        sc, a = pop(t, s + 0.3, dur=0.4)
        place(c, ph, W / 2, 1340 + math.sin(t * 2) * 6, sc, a)
    elif k == "ciri":
        c = blue_bg(t, s)
        sc, a = pop(t, s + 0.05); place(c, A["p_ciri"], W / 2, 200, sc, a)
        for tt, key, y in [(24.48, "c_eco", 400), (25.50, "c_lock", 590)]:
            dx = slide_x(t, tt)
            if dx is not None: place(c, A[key], W / 2 + dx, y, 1, clamp((t - tt) * 5))
        sc, a = pop(t, 25.60, dur=0.45)
        place(c, A["shield"], W / 2, 1120 + math.sin(t * 2.4) * 8, sc, a)
        sc, a = pop(t, s + 0.25, dur=0.4)
        place(c, head_live(t, 260, 10), W / 2, 1560, sc, a)
    elif k == "lock_foot":
        c = foot_bg(t, s, e, base=1.02, push=0.08, fx=0.6, fy=0.4)
        sc, a = pop(t, s + 0.1); place(c, A["p_hotlock"], W / 2, 1230, sc, a)
        cap(c, "kanak", t, 26.68, 28.10)
    elif k == "nak":
        c = foot_bg(t, s, e, base=1.0, push=0.06, punch=0.14)
        sc, a = pop(t, 28.14, dur=0.3); place(c, A["h_nak"], W / 2, 1230, sc, a)
        sc, a = pop(t, 28.92, dur=0.3); place(c, A["h_lanjut"], W / 2, 1390, sc, a)
    else:  # cta
        c = foot_bg(t, s, e, base=1.0, push=0.10, fy=0.35)
        cap(c, "hub", t, 29.54, None, y=1320)
        sc, a = pop(t, 30.38, dur=0.35)
        pulse = 1 + 0.035 * math.sin((t - 30.4) * 6) if t > 30.8 else 1
        place(c, A["p_cta"], W / 2, 1475, sc * pulse, a)
        if t > 30.7:
            ay = 1590 + 14 * math.sin((t - 30.7) * 7)
            place(c, A["arrow"], W / 2, ay, 1, clamp((t - 30.7) * 4))
    # tiny white flash on footage<->graphic cuts
    for ct in CUTS:
        if 0 <= t - ct < 0.10:
            q = 1 - (t - ct) / 0.10
            ov = Image.new("RGBA", (W, H), (255, 255, 255, int(110 * q)))
            c.alpha_composite(ov)
    if t < 0.12:  # opening flash
        c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * (1 - t / 0.12)))))
    return c.convert("RGB")

def render_one(i):
    return np.asarray(frame(i / FPS)).tobytes()

if __name__ == "__main__":
    FOOT = load_footage()
    TRACK = build_track()
    build_assets()
    mode = sys.argv[1]
    if mode == "test":
        for ts in [float(x) for x in sys.argv[2:]]:
            frame(ts).save(f"{S}/test_{ts:05.2f}.png")
    else:
        out = sys.argv[2]
        from multiprocessing import Pool
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for n, b in enumerate(pool.imap(render_one, range(NF), chunksize=4)):
                p.stdin.write(b)
                if n % 120 == 0: print(n, flush=True)
        p.stdin.close(); p.wait()
