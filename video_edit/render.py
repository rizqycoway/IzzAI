import json, subprocess, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = "work/src_smooth.mp4"  # Video 1 de-juddered: repeated frames removed, motion-interpolated to 30 fps
OUT = sys.argv[1] if len(sys.argv) > 1 else "work/video_noaudio.mp4"
ONLY = None  # (t0,t1) preview
if len(sys.argv) > 3:
    ONLY = (float(sys.argv[2]), float(sys.argv[3]))
FONT = "fonts/Montserrat.ttf"
W, H, FPS = 1080, 1920, 30
SW, SH = 1080, 1920   # source is pre-scaled (lanczos) to output size on read
SRC_N = 1152                     # source frames (38.4 s)
DUR = 39.3
NF = int(round(DUR * FPS))
SUB_LIMIT = 0.875                # original burned-in subtitles live below this line

YEL = (255, 214, 0); NAVY = (12, 28, 74); BLUE = (30, 150, 245); WHITE = (255, 255, 255)

def font(size, wght=800):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_axes([wght])
    except Exception: pass
    return f

# ---------- easing ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_back(x, s=1.9):
    x = clamp(x); x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def lerp(a, b, x): return a + (b - a) * x

# ---------- face track ----------
face = np.array(json.load(open("face.json")))
SEGS = [0, 8.95, 18.5, 28.5, 99]
def smooth_track(win):
    out = {}
    for c in (1, 2, 3):
        vals = np.zeros(SRC_N)
        for i in range(SRC_N):
            t = i / FPS
            s0 = max(s for s in SEGS if s <= t); s1 = min(s for s in SEGS if s > t)
            m = (face[:, 0] >= max(s0, t - win)) & (face[:, 0] < min(s1, t + win))
            if not m.any():
                m = (face[:, 0] >= s0) & (face[:, 0] < s1)
            vals[i] = np.median(face[m, c]) if win < .5 else face[m, c].mean()
        out[c] = vals
    return out
def interp_track(sigma_s):
    """per-frame track: linear interpolation of detections, outlier rejection, Gaussian smoothing within each source segment"""
    from scipy.ndimage import gaussian_filter1d, median_filter
    tt = np.arange(SRC_N) / FPS
    out = {}
    for c in (1, 2, 3):
        vals = np.zeros(SRC_N)
        for s0, s1 in zip(SEGS[:-1], SEGS[1:]):
            m = (face[:, 0] >= s0) & (face[:, 0] < s1); fm = (tt >= s0) & (tt < s1)
            if not fm.any(): continue
            ft, fv = face[m, 0], median_filter(face[m, c], size=5, mode="nearest")
            v = np.interp(tt[fm], ft, fv)
            vals[fm] = gaussian_filter1d(v, sigma_s * FPS, mode="nearest")
        out[c] = vals
    return out
TRA = interp_track(0.45)   # avatar: smooth follow
TR = interp_track(0.45)

def ftrack(tr, si): si = min(si, SRC_N - 1); return tr[1][si], tr[2][si], tr[3][si]

# ---------- camera ----------
def camera(img, si, z, fx=0.5, fy=0.31, dy=0.0):
    """img: PIL source frame. z: zoom vs cover-fit. Face placed at screen (fx,fy)."""
    z = max(z, 1.0 / SUB_LIMIT + 0.01)
    cx, cy = anchor(si)
    vw, vh = SW / z, SH / z
    x0 = cx * SW - fx * vw
    y0 = cy * SH - fy * vh + dy * vh
    x0 = clamp(x0, 0, SW - vw); y0 = clamp(y0, 0, SH * SUB_LIMIT - vh)
    s = vw / W
    return img.transform((W, H), Image.AFFINE, (s, 0, x0, 0, s, y0), resample=Image.BICUBIC)

ANCH = {}
def anchor(si):
    """face position as a straight line across the current shot: camera moves only as designed"""
    t = si / FPS
    sh = shot_at(t); key = (sh[0], sh[1])
    if key not in ANCH:
        i0 = int(sh[0] * FPS); i1 = max(i0 + 2, min(SRC_N, int(sh[1] * FPS)))
        # keep within one source segment
        idx = np.arange(i0, i1); tt = idx / FPS
        s0 = max(x for x in SEGS if x <= t); s1 = min(x for x in SEGS if x > t)
        idx = idx[(tt >= s0) & (tt < s1)]
        if len(idx) < 2: idx = np.array([min(si, SRC_N - 1)] * 2)
        px = np.polyfit(idx, TR[1][idx], 1) if len(set(idx)) > 1 else (0, TR[1][idx[0]])
        py = np.polyfit(idx, TR[2][idx], 1) if len(set(idx)) > 1 else (0, TR[2][idx[0]])
        ANCH[key] = (px, py)
    px, py = ANCH[key]; si = min(si, SRC_N - 1)
    return px[0] * si + px[1], py[0] * si + py[1]

VIGNETTE = None
def vignette():
    global VIGNETTE
    if VIGNETTE is None:
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2)
        VIGNETTE = (1 - 0.28 * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
    return VIGNETTE

# ---------- graphic helpers ----------
def text_img(txt, size, fill=WHITE, stroke=0, stroke_fill=(0, 0, 0), wght=850, shadow=True):
    f = font(size, wght)
    b = f.getbbox(txt, stroke_width=stroke)
    w, h = b[2] - b[0] + 24, b[3] - b[1] + 24
    im = Image.new("RGBA", (w, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((12 - b[0], 12 - b[1] + 7), txt, font=f, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(5)))
        d = ImageDraw.Draw(im)
    d.text((12 - b[0], 12 - b[1]), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im

def pill(txt, size, bg, fg, padx=46, pady=20, minw=0, radius=None, shadow=True):
    f = font(size, 850)
    b = f.getbbox(txt)
    tw, th = b[2] - b[0], b[3] - b[1]
    w = max(minw, tw + padx * 2); h = th + pady * 2
    r = radius if radius is not None else h // 2
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((20, 26, 20 + w, 26 + h), r, fill=(0, 0, 0, 110))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), r, fill=bg)
    d.text((20 + (w - tw) / 2 - b[0], 20 + pady - b[1]), txt, font=f, fill=fg)
    return im

def caption_img(words, hl, size=74):
    """Ref style: white heavy caps w/ dark outline; one keyword on a yellow box with black text."""
    f = font(size, 900)
    gap = int(size * 0.28)
    parts = []
    for i, wd in enumerate(words):
        b = f.getbbox(wd)
        parts.append((wd, b, b[2] - b[0], i == hl))
    padx, pady = 16, 10
    asc = f.getbbox("HAMPIR")  # cap height reference
    ch = asc[3] - asc[1]
    widths = [p[2] + (2 * padx if p[3] else 0) for p in parts]
    tw = sum(widths) + gap * (len(parts) - 1)
    hgt = ch + 2 * pady
    im = Image.new("RGBA", (tw + 60, hgt + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh); d = ImageDraw.Draw(im)
    x = 30
    for (wd, b, w, isk), ww in zip(parts, widths):
        y = 30
        if isk:
            ds.rounded_rectangle((x, y + 6, x + ww, y + hgt + 6), 10, fill=(0, 0, 0, 170))
        else:
            ds.text((x - b[0], y + pady - asc[1] + 6), wd, font=f, fill=(0, 0, 0, 200), stroke_width=7, stroke_fill=(0, 0, 0, 200))
        x += ww + gap
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(4)))
    d = ImageDraw.Draw(im)
    x = 30
    for (wd, b, w, isk), ww in zip(parts, widths):
        y = 30
        if isk:
            d.rounded_rectangle((x, y, x + ww, y + hgt), 10, fill=YEL)
            d.text((x + padx - b[0], y + pady - asc[1]), wd, font=f, fill=(10, 10, 10))
        else:
            d.text((x - b[0], y + pady - asc[1]), wd, font=f, fill=WHITE, stroke_width=6, stroke_fill=(14, 14, 20))
        x += ww + gap
    return im

def paste_center(base, im, cx, cy, scale=1.0, alpha=1.0, blur=0):
    if alpha <= 0.01 or scale <= 0.01: return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if blur > 0.5:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 0.999:
        a = im.getchannel("A").point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    base.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))

# ---------- blue panel background (ref style) ----------
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = yy / H
    top = np.array([10, 30, 92], np.float32); bot = np.array([26, 74, 196], np.float32)
    img = top * (1 - t[..., None]) + bot * t[..., None]
    glow = np.exp(-(((xx - W * .5) / (W * .6)) ** 2 + ((yy - H * .55) / (H * .35)) ** 2))[..., None]
    img = img + glow * np.array([20, 40, 70], np.float32)
    dots = ((xx % 36 < 3) & (yy % 36 < 3))[..., None]
    img = np.where(dots, img + 14, img)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
BG = Image.open("work/panel_bg.png").convert("RGBA").resize((W, H), Image.LANCZOS)  # blue bg rebuilt from the reference panel

def circle_mask(d):
    m = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
    return m.resize((d, d), Image.LANCZOS)
MASKS = {}
def avatar(src, si, d, tight=1.9):
    """Live presenter (lip-sync kept) in a yellow-ringed circle."""
    cx, cy, fh = ftrack(TRA, si)
    side = fh * SH * tight          # source pixels across the circle
    side = min(side, SW)
    x0 = clamp(cx * SW - side / 2, 0, SW - side); y0 = clamp(cy * SH - side * 0.42, 0, SH * SUB_LIMIT - side)
    crop = src.transform((d, d), Image.AFFINE, (side / d, 0, x0, 0, side / d, y0), resample=Image.BICUBIC).convert("RGBA")
    if d not in MASKS: MASKS[d] = circle_mask(d)
    ring = d + 28
    out = Image.new("RGBA", (ring + 40, ring + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((20, 30, 20 + ring, 30 + ring), fill=(0, 0, 0, 140))
    out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(out).ellipse((20, 20, 20 + ring, 20 + ring), fill=YEL)
    out.paste(crop, (34, 34), MASKS[d])
    return out

# ---------- icons ----------
def drop_icon(col, d=96):
    im = Image.new("RGBA", (d * 4, d * 4), (0, 0, 0, 0)); g = ImageDraw.Draw(im); s = d * 4
    g.ellipse((0, 0, s - 1, s - 1), fill=col)
    g.ellipse((s * .3, s * .42, s * .7, s * .82), fill=WHITE)
    g.polygon([(s * .5, s * .14), (s * .315, s * .56), (s * .685, s * .56)], fill=WHITE)
    return im.resize((d, d), Image.LANCZOS)
def label_icon(col, txt, d=96, size=34):
    im = Image.new("RGBA", (d * 4, d * 4), (0, 0, 0, 0)); g = ImageDraw.Draw(im); s = d * 4
    g.ellipse((0, 0, s - 1, s - 1), fill=col)
    f = font(size * 4, 900); b = f.getbbox(txt)
    g.text(((s - (b[2] - b[0])) / 2 - b[0], (s - (b[3] - b[1])) / 2 - b[1]), txt, font=f, fill=WHITE)
    return im.resize((d, d), Image.LANCZOS)
def lock_icon(col, d=96):
    im = Image.new("RGBA", (d * 4, d * 4), (0, 0, 0, 0)); g = ImageDraw.Draw(im); s = d * 4
    g.ellipse((0, 0, s - 1, s - 1), fill=col)
    g.rounded_rectangle((s * .29, s * .45, s * .71, s * .76), s * .05, fill=WHITE)
    g.arc((s * .35, s * .22, s * .65, s * .6), 180, 360, fill=WHITE, width=int(s * .07))
    g.line((s * .37, s * .41, s * .37, s * .47), fill=WHITE, width=int(s * .07))
    g.line((s * .63, s * .41, s * .63, s * .47), fill=WHITE, width=int(s * .07))
    g.ellipse((s * .46, s * .55, s * .54, s * .63), fill=col)
    return im.resize((d, d), Image.LANCZOS)
def check_icon(d=70):
    im = Image.new("RGBA", (d * 4, d * 4), (0, 0, 0, 0)); g = ImageDraw.Draw(im); s = d * 4
    g.ellipse((0, 0, s - 1, s - 1), fill=(22, 190, 100))
    g.line([(s * .26, s * .52), (s * .44, s * .7), (s * .76, s * .32)], fill=WHITE, width=int(s * .12), joint="curve")
    return im.resize((d, d), Image.LANCZOS)

def card(icon, label, value=None, w=860, h=136):
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 28, 20 + w, 28 + h), 30, fill=(0, 0, 0, 120))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(9)))
    g = ImageDraw.Draw(im)
    g.rounded_rectangle((20, 20, 20 + w, 20 + h), 30, fill=WHITE)
    im.alpha_composite(icon, (20 + 24, 20 + (h - icon.height) // 2))
    f = font(50, 900); b = f.getbbox(label)
    g.text((20 + 24 + icon.width + 28 - b[0], 20 + (h - (b[3] - b[1])) / 2 - b[1]), label, font=f, fill=NAVY)
    if value:
        p = pill(value, 50, YEL, (10, 10, 10), padx=26, pady=16, shadow=False)
        im.alpha_composite(p, (20 + w - p.width + 6, 20 + (h - p.height) // 2))
    else:
        c = check_icon(78)
        im.alpha_composite(c, (20 + w - 24 - 78, 20 + (h - 78) // 2))
    return im

def product_card(path, w, h, bg=(244, 246, 250)):
    p = Image.open(path).convert("RGBA")
    im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 42, 30 + w, 42 + h), 40, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    cardi = Image.new("RGB", (w, h), bg)
    # soft top-light on the card
    g = np.linspace(1.03, .93, h)[:, None, None]
    cardi = Image.fromarray(np.clip(np.asarray(cardi).astype(np.float32) * g, 0, 255).astype(np.uint8))
    sc = min((w * .84) / p.width, (h * .86) / p.height)
    pp = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    cardi = cardi.convert("RGBA")
    # soft contact shadow under the product
    shd = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px, py = (w - pp.width) // 2, (h - pp.height) // 2
    ImageDraw.Draw(shd).ellipse((px + pp.width * .1, py + pp.height - 14, px + pp.width * .9, py + pp.height + 14), fill=(0, 0, 0, 90))
    cardi = Image.alpha_composite(cardi, shd.filter(ImageFilter.GaussianBlur(10)))
    cardi.alpha_composite(pp, (px, py))
    cardi = cardi.convert("RGB")
    mask = Image.new("L", (w * 2, h * 2), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), 80, fill=255)
    im.paste(cardi, (30, 30), mask.resize((w, h), Image.LANCZOS))
    return im

def product_free(path, hgt):
    """product on transparent bg (for the hero shot)"""
    p = Image.open(path).convert("RGBA")
    pad = 160
    im = Image.new("RGBA", (p.width + pad * 2, p.height + pad * 2), (0, 0, 0, 0))
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((pad - 30, pad - 30, pad + p.width + 30, pad + p.height + 30), 80, fill=(255, 236, 200, 150))
    im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(70)))
    im.alpha_composite(p, (pad, pad))
    sc = hgt / im.height
    return im.resize((int(im.width * sc), hgt), Image.LANCZOS)

def photo_card(path, w, h, focus=(.5, .5)):
    p = Image.open(path).convert("RGB")
    sc = max(w / p.width, h / p.height)
    p = p.resize((int(p.width * sc + .5), int(p.height * sc + .5)), Image.LANCZOS)
    x0 = int(clamp(focus[0] * p.width - w / 2, 0, p.width - w)); y0 = int(clamp(focus[1] * p.height - h / 2, 0, p.height - h))
    p = p.crop((x0, y0, x0 + w, y0 + h))
    im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 42, 30 + w, 42 + h), 40, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    mask = Image.new("L", (w * 2, h * 2), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), 80, fill=255)
    im.paste(p, (30, 30), mask.resize((w, h), Image.LANCZOS))
    return im

def logo_pill(hgt=70):
    lg = Image.open("work/logo.png"); sc = hgt / lg.height
    lg = lg.resize((int(lg.width * sc), hgt), Image.LANCZOS)
    w, h = lg.width + 110, hgt + 56
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 28, 20 + w, 28 + h), h // 2, fill=(0, 0, 0, 120))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(im).rounded_rectangle((20, 20, 20 + w, 20 + h), h // 2, fill=WHITE)
    im.alpha_composite(lg, (20 + 55, 20 + 28))
    return im

# ---------- assets ----------
A_BLACK = "work/v3_black.png"; A_WHITE = "work/v3_white.png"
A = {}
A["head1"] = text_img("PENAPIS AIR", 128, fill=YEL, stroke=8, stroke_fill=(20, 20, 30))
A["head1b"] = pill("UNTUK SEISI KELUARGA", 44, BLUE, WHITE)
A["coway"] = pill("COWAY", 46, BLUE, WHITE, padx=70)
A["villaem"] = text_img("VILLAEM 3", 168, fill=YEL, stroke=9, stroke_fill=(20, 20, 30))
A["penapis"] = pill("PENAPIS AIR", 48, WHITE, NAVY, padx=50)
A["kap"] = pill("KAPASITI TANGKI", 46, BLUE, WHITE)
A["num"] = text_img("11.4L", 260, fill=YEL, stroke=12, stroke_fill=(20, 20, 30))
A["h_suhu"] = pill("3 PILIHAN SUHU AIR", 50, YEL, (10, 10, 10), padx=60)
A["c_panas"] = card(drop_icon((235, 64, 52)), "AIR PANAS", "2.7L")
A["c_bilik"] = card(drop_icon((246, 160, 30)), "SUHU BILIK", "6.1L")
A["c_sejuk"] = card(drop_icon((40, 140, 240)), "AIR SEJUK", "2.6L")
A["h_ciri"] = pill("VILLAEM 3 DILENGKAPI", 50, BLUE, WHITE, padx=60)
A["c_uv"] = card(label_icon((120, 70, 220), "UV"), "UV STERILISASI")
A["c_lock"] = card(lock_icon((30, 120, 230)), "DUAL LOCK MODE")
A["c_eco"] = card(label_icon((30, 170, 90), "ECO", size=26), "ECO MODE")
A["cta1"] = pill("KLIK LINK DI BAWAH", 50, BLUE, WHITE, padx=60)
A["cta2"] = pill("PM SAYA SEKARANG!", 56, YEL, (10, 10, 10), padx=64)
A["pc_black_big"] = product_card(A_BLACK, 560, 700)
A["pc_white_s"] = product_card(A_WHITE, 300, 400, bg=(236, 240, 246))
A["pc_black_s"] = product_card(A_BLACK, 300, 400)
A["pc_black_m"] = product_card(A_BLACK, 420, 600)
A["pc_white_m"] = product_card(A_WHITE, 420, 600, bg=(236, 240, 246))
A["hero"] = product_free(A_BLACK, 1300)
A["prem"] = text_img("PREMIUM", 170, fill=YEL, stroke=9, stroke_fill=(20, 20, 30))
A["modern"] = text_img("& MODERN", 120, fill=WHITE, stroke=7, stroke_fill=(20, 20, 30))
A["pc_panel"] = photo_card("work/panel_close.png", 330, 420, focus=(.55, .5))
A["logo"] = logo_pill(64)
A["logo_s"] = logo_pill(50)
POUR = Image.open("work/pour.png").convert("RGB")
A["arrow"] = text_img("\u2193", 90, fill=WHITE, stroke=5, stroke_fill=(20, 20, 30), wght=900)

# captions: (text, start, end, highlight index); end None -> next start
CAPS = [("KORANG", .76, 1.48, -1), ("TENGAH CARI", 1.48, 1.92, 1), ("PENAPIS AIR", 1.92, 2.56, 0),
        ("YANG SESUAI", 2.56, 3.12, 1), ("UNTUK KEGUNAAN", 3.12, 3.80, 1), ("SEISI KELUARGA?", 3.80, 4.80, 1),
        ("HAA,", 4.84, 5.62, 0), ("JOM SAYA", 5.62, 6.12, 0), ("KENALKAN", 6.12, 6.62, 0),
        ("PENAPIS AIR INI", 9.90, 11.04, 0), ("MEMPUNYAI", 11.04, 11.52, -1), ("KAPASITI TANGKI", 11.52, 12.58, 1),
        ("SEBANYAK", 12.58, 12.96, -1),
        ("MEMANG SESUAI", 15.20, 15.96, 1), ("UNTUK KEGUNAAN", 15.96, 16.72, 1), ("KELUARGA.", 16.72, 18.0, 0),
        ("MENARIKNYA,", 18.58, 19.60, 0), ("VILLAEM 3", 19.60, 20.18, 0), ("MENYEDIAKAN", 20.18, 20.76, -1),
        ("3 PILIHAN", 20.76, 21.60, 1), ("SUHU AIR.", 21.60, 22.50, 0),
        ("KAPASITI", 22.52, 22.96, -1), ("AIR PANAS 2.7L,", 22.96, 24.70, 2), ("SUHU BILIK 6.1L", 24.76, 26.44, 2),
        ("DAN", 26.44, 26.70, -1), ("AIR SEJUK 2.6L.", 26.70, 28.26, 2),
        ("VILLAEM 3", 28.26, 29.24, 0), ("DILENGKAPI", 29.24, 29.88, -1), ("UV STERILISASI,", 29.88, 31.12, 0),
        ("DUAL LOCK MODE", 31.12, 31.86, 0), ("DAN ECO MODE.", 31.86, 32.94, 1),
        ("REKA BENTUKNYA", 32.94, 33.68, -1), ("PULA PREMIUM", 33.68, 34.30, 1), ("DAN MODERN.", 34.30, 35.24, 1),
        ("NAK TAHU", 35.26, 35.60, -1), ("LEBIH LANJUT,", 35.60, 36.24, 1), ("TEKAN LINK", 36.24, 36.80, 1),
        ("DI BAWAH", 36.80, 37.22, 1), ("DAN PM SAYA", 37.22, 37.92, 1), ("SEKARANG.", 37.92, 39.30, 0)]
CAPIMG = [caption_img(c[0].split(), c[3]) for c in CAPS]

# ---------- shot list ----------
# kind 'cam': z0,z1,fx0,fx1,fy ; kind 'panel': name
SHOTS = [
    (0.00, 2.56, "hero", None),                                                # product hero + hook
    (2.56, 4.80, "cam", dict(z0=1.20, z1=1.34, fx0=.5, fx1=.5, fy=.30)),       # slow push-in
    (4.80, 6.60, "cam", dict(z0=1.34, z1=1.40, fx0=.5, fx1=.5, fy=.34)),       # punch close-up
    (6.60, 9.85, "panel", "intro"),                                            # product name reveal
    (9.85, 12.95, "cam", dict(z0=1.24, z1=1.30, fx0=.36, fx1=.56, fy=.30)),    # side move medium
    (12.95, 15.10, "pour", None),     # push for 11.4L
    (15.10, 18.50, "cam", dict(z0=1.30, z1=1.15, fx0=.5, fx1=.5, fy=.33)),     # smooth pull-out
    (18.50, 20.72, "cam", dict(z0=1.24, z1=1.36, fx0=.5, fx1=.5, fy=.31)),     # new angle push-in
    (20.72, 28.50, "panel", "suhu"),
    (28.50, 29.62, "cam", dict(z0=1.22, z1=1.32, fx0=.5, fx1=.5, fy=.32)),     # wide re-establish
    (29.62, 32.94, "panel", "ciri"),
    (32.94, 35.24, "panel", "design"),                                         # product showcase
    (35.24, DUR,   "cam", dict(z0=1.18, z1=1.36, fx0=.5, fx1=.5, fy=.29)),     # CTA push-in
]
# transitions at boundaries: 'whip' (motion blur slide), 'zoom' (punch), 'flash'
TRANS = {2.56: "flash", 4.80: "zoom", 6.60: "whip", 9.85: "whip", 12.95: "flash", 15.10: "zoom", 18.50: "flash",
         20.72: "whip", 28.50: "whip", 29.62: "whip", 32.94: "whip", 35.24: "whip"}

def shot_at(t):
    for s in SHOTS:
        if s[0] <= t < s[1]: return s
    return SHOTS[-1]

def render_cam(src, si, t, sh, extra_zoom=1.0):
    p = sh[3]; u = (t - sh[0]) / (sh[1] - sh[0])
    e = ease_io(u)
    z = lerp(p["z0"], p["z1"], e) * extra_zoom
    fx = lerp(p["fx0"], p["fx1"], e)
    im = camera(src, si, z, fx, p["fy"])
    a = np.asarray(im).astype(np.float32) * vignette()
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")

def slide_in(base, im, cx, cy, t, t0, dx=1, dur=.32):
    """card slides in from right with overshoot + motion blur, like the ref."""
    u = (t - t0) / dur
    if u < 0: return
    e = ease_back(u, 1.4)
    x = lerp(cx + dx * 900, cx, e)
    speed = abs(ease_back(min(u + .08, 1), 1.4) - e) * 900
    piece = im
    if speed > 8:
        piece = motion_blur_rgba(im, int(min(speed * .8, 90)), horiz=True)
    paste_center(base, piece, x, cy, alpha=clamp(u * 3))

def motion_blur_rgba(im, k, horiz=True):
    a = np.asarray(im).astype(np.float32)
    n = 9; acc = np.zeros_like(a)
    for i in range(n):
        off = int((i / (n - 1) - .5) * k)
        acc += np.roll(a, off, axis=1 if horiz else 0)
    return Image.fromarray((acc / n).astype(np.uint8), "RGBA")

def pop(base, im, cx, cy, t, t0, t1=None, dur=.28, out=.18):
    if t < t0: return
    s = ease_back((t - t0) / dur, 2.2) * .9 + .1 if t - t0 < dur else 1
    al = clamp((t - t0) / .08)
    if t1 is not None:
        if t > t1 + out: return
        if t > t1:
            v = (t - t1) / out; s *= 1 + .15 * v; al *= 1 - v
    # gentle breathing so nothing feels static
    paste_center(base, im, cx, cy, s, al)

def render_panel(src, si, t, sh):
    base = BG.copy()
    name = sh[3]; t0 = sh[0]
    # slow camera drift on the whole panel
    if name == "intro":
        pop(base, A["logo"], W / 2, 215, t, 6.66)
        pop(base, A["pc_black_big"], W / 2, 690, t, 6.62, dur=.35)
        pop(base, avatar(src, si, 190), W / 2 + 290, 380, t, 6.80)
        pop(base, A["villaem"], W / 2, 1150, t, 7.38)
        pop(base, A["penapis"], W / 2, 1290, t, 8.10)
    elif name == "suhu":
        pop(base, A["h_suhu"], W / 2, 230, t, 20.76)
        slide_in(base, A["c_panas"], W / 2, 400, t, 22.96)
        slide_in(base, A["c_bilik"], W / 2, 570, t, 24.76)
        slide_in(base, A["c_sejuk"], W / 2, 740, t, 26.70)
        pop(base, A["pc_panel"], W / 2 - 175, 1060, t, 20.74)
        pop(base, avatar(src, si, 280), W / 2 + 190, 1060, t, 20.80)
    elif name == "ciri":
        pop(base, A["h_ciri"], W / 2, 230, t, 29.24)
        slide_in(base, A["c_uv"], W / 2, 400, t, 29.88)
        slide_in(base, A["c_lock"], W / 2, 570, t, 31.12)
        slide_in(base, A["c_eco"], W / 2, 740, t, 32.06)
        pop(base, A["pc_black_s"], W / 2 - 175, 1060, t, 29.64)
        pop(base, avatar(src, si, 280), W / 2 + 190, 1060, t, 29.70)
    elif name == "design":
        pop(base, A["pc_black_m"], W / 2 - 235, 860, t, 32.96, dur=.35)
        pop(base, A["pc_white_m"], W / 2 + 235, 860, t, 33.10, dur=.35)
        pop(base, A["prem"], W / 2, 330, t, 33.90)
        pop(base, A["modern"], W / 2, 470, t, 34.30)
    # gentle push on panel
    u = ease_io((t - t0) / (sh[1] - t0)); z = 1 + .035 * u
    if z > 1.001:
        s = 1 / z; o = (1 - s) / 2
        base = base.transform((W, H), Image.AFFINE, (s, 0, o * W, 0, s, o * H), resample=Image.BICUBIC)
    return base

def render_hero(src, si, t):
    im = camera(src, si, 1.25, .5, .30)
    im = im.filter(ImageFilter.GaussianBlur(16))
    a = np.asarray(im).astype(np.float32) * .62 * vignette()
    base = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    u = ease_io(t / 2.56); s = lerp(.94, 1.04, u)
    paste_center(base, A["hero"], W / 2, 760 + 20 * (1 - u), s)
    pop(base, A["head1"], W / 2, 1240, t, 0.12, None, dur=.4)
    pop(base, A["head1b"], W / 2, 1385, t, 0.40, None, dur=.35)
    return base

def render_shot(src, si, t, sh, extra_zoom=1.0):
    if sh[2] == "pour":
        u = ease_io((t - sh[0]) / (sh[1] - sh[0])); z = lerp(1.0, 1.10, u)
        vw, vh = POUR.width / z, POUR.height / z
        x0 = (POUR.width - vw) * .55; y0 = (POUR.height - vh) * lerp(.2, .45, u)
        s = vw / W
        im = POUR.transform((W, H), Image.AFFINE, (s, 0, x0, 0, s, y0), resample=Image.BICUBIC)
        a = np.asarray(im).astype(np.float32)
        g = np.clip(1 - np.arange(H) / (H * .42), 0, 1)[:, None, None] ** 1.5 * .7   # darken top for text
        a = a * (1 - g) + np.array([10, 30, 92], np.float32) * g
        base = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        overlays_cam(base, t)
        return base
    if sh[2] == "hero":
        return render_hero(src, si, t)
    if sh[2] == "cam":
        im = render_cam(src, si, t, sh, extra_zoom)
        overlays_cam(im, t)
        return im
    return render_panel(src, si, t, sh)

def overlays_cam(base, t):
    # opening headline (like ref 'RM20' hook)
    # 11.4L big number
    pop(base, A["kap"], W / 2, 250, t, 12.70, 14.95)
    pop(base, A["num"], W / 2, 430, t, 12.98, 14.95, dur=.35)
    # CTA
    if t >= 36.24:
        pop(base, A["cta1"], W / 2, 1110, t, 36.24)
        b = abs(math.sin((t - 36.24) * 5)) * 16
        pop(base, A["arrow"], W / 2, 1215 + b, t, 36.40)
    pop(base, A["cta2"], W / 2, 1505, t, 37.40, dur=.35)
    pop(base, A["logo_s"], W / 2, 190, t, 37.60, dur=.35)

def draw_caption(base, t, on_panel=False):
    for (txt, a, b, hl), im in zip(CAPS, CAPIMG):
        if a <= t < b:
            y = 1360 if not on_panel else 1330
            if t < 2.56: y = 1580
            u = (t - a) / .16
            s = (ease_back(u, 2.0) * .25 + .75) if u < 1 else 1
            paste_center(base, im, W / 2, y, s, clamp(u * 2.5))
            return

def light_leak(t):
    """warm light leak over the opening, like the ref's first frames"""
    if t > 1.3: return None
    yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    cx = lerp(-100, W * .9, ease_out(t / 1.3)); cy = H * .18
    g = np.exp(-(((xx - cx) / 420) ** 2 + ((yy - cy) / 700) ** 2))
    k = (1 - ease_io(t / 1.3)) * .9
    leak = np.stack([g * 255, g * 190, g * 110], -1) * k
    return np.asarray(Image.fromarray(leak.astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32)

def frame(src, si, t):
    sh = shot_at(t)
    # boundary handling
    tb = None
    for b in TRANS:
        if abs(t - b) < .2: tb = b
    if tb is not None and TRANS[tb] == "whip" and abs(t - tb) < .14:
        prev = shot_at(tb - .001); nxt = shot_at(tb + .001)
        if t < tb:
            im = render_shot(src, si, t, prev); if_p = prev
            v = 1 - (tb - t) / .14; off = -ease_io(v) * H * .35
        else:
            im = render_shot(src, si, t, nxt); if_p = nxt
            v = 1 - (t - tb) / .14; off = ease_io(v) * H * .35
        if if_p[2] == "cam": draw_caption(im, t)
        else: draw_caption(im, t, True)
        a = np.asarray(im.convert("RGB")).astype(np.float32)
        def vshift(x, d):
            d = int(d)
            if d == 0: return x
            idx = np.clip(np.arange(H) - d, 0, H - 1)
            return x[idx]
        a = vshift(a, off)
        k = 20 + 160 * v; acc = np.zeros_like(a); n = 21
        for i in range(n):
            acc += vshift(a, (i / (n - 1) - .5) * k)
        return np.clip(acc / n, 0, 255).astype(np.uint8)
    extra = 1.0
    if tb is not None and TRANS[tb] in ("zoom", "flash") and t >= tb:
        extra = 1 + .06 * (1 - ease_out((t - tb) / .3))
    im = render_shot(src, si, t, sh, extra)
    draw_caption(im, t, sh[2] == "panel")
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    # flashes
    fl = 0
    if t < .35: fl = 1 - ease_out(t / .35)
    if tb is not None and TRANS[tb] == "flash" and t >= tb: fl = max(fl, .85 * (1 - ease_out((t - tb) / .22)))
    if tb is not None and TRANS[tb] == "zoom" and t >= tb: fl = max(fl, .18 * (1 - ease_out((t - tb) / .15)))
    lk = light_leak(t)
    if lk is not None: a = 255 - (255 - a) * (255 - lk) / 255   # screen blend
    if fl > 0: a = a * (1 - fl) + 255 * fl
    if t > DUR - .45:   # soft ending
        a *= 1 - .65 * ease_io((t - (DUR - .45)) / .45)
    return np.clip(a, 0, 255).astype(np.uint8)

def main():
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf",
                           "eq=contrast=1.07:saturation=1.06:gamma=0.98,colorbalance=rm=0.025:bm=-0.03:rh=0.02:bh=-0.02,hqdn3d=2:1.5:3:3,scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int,cas=0.45",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    f0, f1 = (0, NF) if ONLY is None else (int(ONLY[0] * FPS), int(ONLY[1] * FPS))
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-tune", "film",
                           "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
    cur = -1; src = None; last = None
    for fi in range(f1):
        t = fi / FPS
        si = min(fi, SRC_N - 1)
        while cur < si:
            buf = rd.stdout.read(SW * SH * 3)
            if len(buf) < SW * SH * 3: break
            last = buf; cur += 1
        if fi < f0: continue
        src = Image.frombuffer("RGB", (SW, SH), last)
        wr.stdin.write(frame(src, si, t).tobytes())
        if fi % 60 == 0: print("frame", fi, flush=True)
    wr.stdin.close(); wr.wait(); rd.kill()

if __name__ == "__main__":
    main()
