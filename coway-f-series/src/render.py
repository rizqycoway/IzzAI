import numpy as np, math, sys, subprocess, functools
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 2; W, H = 1080, 1920; FPS = 30; DUR = 60.3
NAVY = (6, 27, 73); EB = (8, 123, 255); CYAN = (0, 224, 255); YEL = (255, 210, 0)
WHITE = (255, 255, 255); ORG = (255, 140, 60); GREY = (150, 165, 190)
FD = '/usr/share/fonts/opentype/inter/'
FONTS = {'K': FD + 'Inter-Black.otf', 'X': FD + 'Inter-ExtraBold.otf', 'B': FD + 'Inter-Bold.otf'}
import os
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'


@functools.lru_cache(None)
def F(size, w='K'):
    return ImageFont.truetype(FONTS[w], int(size * S))


def cl(x): return max(0., min(1., x))
def p(t, a, d): return cl((t - a) / d)
def lerp(a, b, x): return a + (b - a) * x
def eio(x):
    x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x):
    x = cl(x); return 1 - (1 - x) ** 3
def eback(x):
    x = cl(x); c1 = 1.5; c3 = c1 + 1; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def C(c, a): return (c[0], c[1], c[2], int(255 * cl(a)))
def R(*v): return [x * S for x in v]


def blank(w, h): return Image.new('RGBA', (int(w * S), int(h * S)), (0, 0, 0, 0))


_LUT = {}
def put(cv, im, cx, cy, sc=1., a=1., anchor='c'):
    """composite layer im with centre (or left edge) at (cx,cy) in 1080-space"""
    if a <= 0.004 or sc <= 0.02: return
    if abs(sc - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 0.996:
        k = int(a * 255)
        if k not in _LUT: _LUT[k] = [v * k // 255 for v in range(256)]
        im = im.copy(); im.putalpha(im.getchannel('A').point(_LUT[k]))
    x = int(round(cx * S - (0 if anchor == 'l' else im.width / 2)))
    y = int(round(cy * S - im.height / 2))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(cv.width, x + im.width), min(cv.height, y + im.height)
    if x1 <= x0 or y1 <= y0: return
    reg = im.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    cv.paste(reg, (x0, y0), reg)


@functools.lru_cache(512)
def txt(parts, size, w='K', bg=None, pad=(30, 12), rad=18, shadow=True, maxw=960):
    """parts: str or tuple of (text,colour). returns RGBA layer."""
    if isinstance(parts, str): parts = ((parts, WHITE),)
    full = ''.join(s for s, _ in parts)
    f = F(size, w)
    while f.getlength(full) + 2 * pad[0] * S * (bg is not None) > maxw * S and size > 16:
        size -= 2; f = F(size, w)
    asc, desc = f.getmetrics()
    tw = f.getlength(full)
    px = pad[0] * S if bg else 0; py = pad[1] * S if bg else 0
    m = 16 * S
    Wl, Hl = int(tw + 2 * px + 2 * m), int(asc + desc + 2 * py + 2 * m)
    im = Image.new('RGBA', (Wl, Hl), (0, 0, 0, 0))

    def write(d, off, colour=None):
        x = m + px + off[0]
        for s, c in parts:
            d.text((x, m + py + off[1]), s, font=f, fill=colour or c)
            x += f.getlength(s)
    if bg:
        ImageDraw.Draw(im).rounded_rectangle([m, m, Wl - m, Hl - m], rad * S, fill=bg)
    elif shadow:
        sh = Image.new('RGBA', (Wl, Hl), (0, 0, 0, 0))
        write(ImageDraw.Draw(sh), (0, 4 * S), (0, 10, 40, 150))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(6 * S)))
    write(ImageDraw.Draw(im), (0, 0))
    return im


def ptxt(cv, t, t0, parts, size, cx, cy, A=1., oy=0, kind='up', w='K', bg=None, anchor='c', dur=0.45, **kw):
    k = p(t, t0, dur)
    if k <= 0: return
    im = txt(parts, size, w, bg, **kw)
    if kind == 'pop':
        put(cv, im, cx, cy + oy, sc=lerp(0.5, 1, eback(k)), a=eout(k) * A, anchor=anchor)
    elif kind == 'wipe':
        e = eio(k); cw = max(1, int(im.width * e))
        put(cv, im.crop((0, 0, cw, im.height)), cx - im.width / S / 2, cy + oy, a=A, anchor='l')
    else:
        e = eout(k)
        put(cv, im, cx, cy + oy + 50 * (1 - e), a=e * A, anchor=anchor)


# ---------------------------------------------------------------- background
def make_bg():
    h, w = H * S, W * S
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    k = np.clip(y, 0, 1) ** 1.8 * 0.78
    glow = np.exp(-((x * 0.9) ** 2 + ((y - 1.05) * 1.6) ** 2) * 2.2) * 0.35
    k = np.clip(k + glow, 0, 1)
    nav = np.array(NAVY, np.float32); eb = np.array(EB, np.float32)
    img = nav[None, None, :] * (1 - k[..., None]) + eb[None, None, :] * k[..., None]
    im = Image.fromarray(img.astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(im, 'RGBA')
    for gy in range(40, H, 60):
        for gx in range(30, W, 60):
            d.ellipse(R(gx - 1.6, gy - 1.6, gx + 1.6, gy + 1.6), fill=(255, 255, 255, 16))
    return im


def orb(col, r):
    im = blank(r * 2.4, r * 2.4); d = ImageDraw.Draw(im)
    c = r * 1.2
    d.ellipse(R(c - r * .6, c - r * .6, c + r * .6, c + r * .6), fill=C(col, .5))
    return im.filter(ImageFilter.GaussianBlur(r * .35 * S))


BG = make_bg(); ORB1 = orb(CYAN, 300); ORB2 = orb(EB, 360)
rng = np.random.default_rng(7)
PART = [(rng.uniform(40, 1040), rng.uniform(0, H), rng.uniform(12, 40), rng.uniform(2, 5), rng.uniform(0, 6))
        for _ in range(26)]


def background(t):
    cv = BG.copy()
    put(cv, ORB1, 220 + 60 * math.sin(t * .25), 420 + 80 * math.cos(t * .2), a=.35)
    put(cv, ORB2, 880 + 70 * math.cos(t * .22), 1500 + 90 * math.sin(t * .18), a=.45)
    d = ImageDraw.Draw(cv, 'RGBA')
    for x, y0, sp, r, ph in PART:
        y = (y0 - sp * t) % (H + 40) - 20
        a = .10 + .10 * math.sin(t * 1.3 + ph)
        d.ellipse(R(x - r, y - r, x + r, y + r), fill=C(WHITE, a))
    return cv


# ---------------------------------------------------------------- icons
@functools.lru_cache(None)
def ac_icon(w):
    h = w * .34; m = 20
    im = blank(w + 2 * m, h + 2 * m + 10)
    sh = blank(w + 2 * m, h + 2 * m + 10)
    ImageDraw.Draw(sh).rounded_rectangle(R(m, m + 10, m + w, m + h + 10), h * .28 * S, fill=(0, 10, 40, 120))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(8 * S)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(R(m, m, m + w, m + h), h * .28 * S, fill=(246, 250, 255))
    d.rounded_rectangle(R(m + w * .06, m + h * .66, m + w * .94, m + h * .8), h * .07 * S, fill=(196, 210, 232))
    d.ellipse(R(m + w * .84, m + h * .24, m + w * .9, m + h * .24 + w * .06), fill=CYAN)
    d.rounded_rectangle(R(m + w * .08, m + h * .26, m + w * .3, m + h * .34), 3 * S, fill=(220, 230, 245))
    return im


@functools.lru_cache(None)
def house_icon(w):
    h = w * .92
    im = blank(w, h); d = ImageDraw.Draw(im, 'RGBA')
    sw = 14
    d.rectangle(R(w * .14, h * .42, w * .86, h - 24), fill=(255, 255, 255, 18))
    d.line(R(w * .14, h * .40, w * .14, h - 24, w * .86, h - 24, w * .86, h * .40), fill=WHITE, width=sw * S, joint='curve')
    d.line(R(30, h * .46, w / 2, 26, w - 30, h * .46), fill=WHITE, width=sw * S, joint='curve')
    for x, y in ((30, h * .46), (w / 2, 26), (w - 30, h * .46), (w * .14, h - 24), (w * .86, h - 24)):
        d.ellipse(R(x - sw / 2, y - sw / 2, x + sw / 2, y + sw / 2), fill=WHITE)
    # sofa
    sx, sy = w * .30, h * .80
    d.rounded_rectangle(R(sx, sy - 40, sx + w * .40, sy + 20), 16 * S, fill=(255, 255, 255, 70))
    d.rounded_rectangle(R(sx - 14, sy - 10, sx + w * .40 + 14, sy + 34), 14 * S, fill=(255, 255, 255, 110))
    return im


@functools.lru_cache(None)
def warn_icon(s):
    im = blank(s, s); d = ImageDraw.Draw(im)
    pts = R(s / 2, s * .08, s * .95, s * .88, s * .05, s * .88)
    d.polygon(pts, fill=YEL)
    d.line(pts + pts[:2], fill=YEL, width=int(s * .09 * S), joint='curve')
    f = F(s * .5, 'K')
    d.text((s / 2 * S, s * .58 * S), '!', font=f, fill=NAVY, anchor='mm')
    return im


@functools.lru_cache(None)
def doc_icon(w):
    h = w * 1.3
    im = blank(w + 40, h + 40); d = ImageDraw.Draw(im)
    m = 20
    d.rounded_rectangle(R(m, m, m + w, m + h), 22 * S, fill=(248, 251, 255))
    d.rounded_rectangle(R(m, m, m + w, m + 70), 22 * S, fill=EB)
    d.rectangle(R(m, m + 40, m + w, m + 70), fill=EB)
    d.text(R(m + 26, m + 35), 'BIL ELEKTRIK', font=F(26, 'K'), fill=WHITE, anchor='lm')
    for i in range(4):
        d.rounded_rectangle(R(m + 26, m + 100 + i * 34, m + w * (.85 - .15 * (i % 2)), m + 114 + i * 34), 6 * S, fill=(205, 216, 235))
    bx = m + 30
    for i, bh in enumerate((40, 60, 85, 115)):
        d.rounded_rectangle(R(bx + i * 52, m + h - 40 - bh, bx + i * 52 + 36, m + h - 40), 6 * S,
                            fill=YEL if i == 3 else (150, 190, 255))
    return im.rotate(6, resample=Image.BICUBIC, expand=True)


@functools.lru_cache(None)
def magnifier(s):
    im = blank(s, s); d = ImageDraw.Draw(im)
    r = s * .3; c = s * .38
    d.line(R(c + r * .7, c + r * .7, s * .92, s * .92), fill=WHITE, width=int(s * .1 * S))
    d.ellipse(R(c - r, c - r, c + r, c + r), fill=C(CYAN, .25), outline=WHITE, width=int(s * .07 * S))
    return im


@functools.lru_cache(None)
def compressor(w, accent, glow):
    h = w * 1.05
    im = blank(w + 80, h + 80); m = 40
    if glow:
        g = blank(w + 80, h + 80)
        ImageDraw.Draw(g).ellipse(R(m, m + h * .05, m + w, m + h * .95), fill=C(accent, .75))
        im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(22 * S)))
    d = ImageDraw.Draw(im)
    bx0, bx1 = m + w * .2, m + w * .78
    d.rounded_rectangle(R(m + w * .08, m + h * .88, m + w * .92, m + h * .97), 8 * S, fill=(40, 52, 80))
    d.rounded_rectangle(R(bx0, m + h * .12, bx1, m + h * .9), w * .2 * S, fill=(28, 36, 58))
    d.rounded_rectangle(R(bx0 + w * .06, m + h * .2, bx0 + w * .14, m + h * .8), 6 * S, fill=(70, 86, 120))
    d.ellipse(R(bx0, m + h * .06, bx1, m + h * .2), fill=(60, 74, 105))
    # pipes
    d.line(R(bx1, m + h * .35, m + w * .9, m + h * .35, m + w * .9, m + h * .1), fill=accent, width=int(w * .06 * S), joint='curve')
    d.line(R(bx1, m + h * .55, m + w * .97, m + h * .55, m + w * .97, m + h * .2), fill=accent, width=int(w * .06 * S), joint='curve')
    d.text(R(m + w * .49, m + h * .55), 'C', font=F(w * .22, 'K'), fill=accent, anchor='mm')
    return im


@functools.lru_cache(None)
def icon_circle(kind, r=62):
    s = r * 2 + 20
    im = blank(s, s); d = ImageDraw.Draw(im)
    c = s / 2
    d.ellipse(R(c - r, c - r, c + r, c + r), fill=CYAN)
    if kind == 'hp':
        d.text((c * S, c * S), 'HP', font=F(r * .62, 'K'), fill=NAVY, anchor='mm')
    elif kind == 'star':
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rr = r * (.62 if i % 2 == 0 else .27)
            pts += R(c + rr * math.cos(ang), c + rr * math.sin(ang) + 3)
        d.polygon(pts, fill=NAVY)
    elif kind == 'shield':
        pts = R(c, c - r * .62, c + r * .5, c - r * .38, c + r * .44, c + r * .2, c, c + r * .62,
                c - r * .44, c + r * .2, c - r * .5, c - r * .38)
        d.polygon(pts, fill=NAVY)
        d.line(R(c - r * .2, c, c - r * .03, c + r * .18, c + r * .25, c - r * .18), fill=CYAN, width=int(r * .12 * S), joint='curve')
    elif kind == 'check':
        d.line(R(c - r * .35, c, c - r * .08, c + r * .28, c + r * .4, c - r * .25), fill=NAVY, width=int(r * .2 * S), joint='curve')
    return im


@functools.lru_cache(None)
def prod_card():
    raw = Image.open(HERE + 'product_raw.png').convert('RGBA')
    pw = 900; ph = pw * raw.height / raw.width
    cw, ch = 960, ph + 60; M = 60
    im = blank(cw + 2 * M, ch + 2 * M)
    sh = blank(cw + 2 * M, ch + 2 * M)
    ImageDraw.Draw(sh).rounded_rectangle(R(M, M + 16, M + cw, M + ch + 16), 40 * S, fill=(0, 8, 35, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(22 * S)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(R(M, M, M + cw, M + ch), 40 * S, fill=(255, 255, 255))
    pr = raw.resize((int(pw * S), int(ph * S)), Image.LANCZOS)
    im.alpha_composite(pr, (int((M + 30) * S), int((M + 30) * S)))
    mask = blank(cw + 2 * M, ch + 2 * M)
    ImageDraw.Draw(mask).rounded_rectangle(R(M, M, M + cw, M + ch), 40 * S, fill=WHITE)
    return im, np.asarray(mask.getchannel('A'), np.float32) / 255., (cw, ch)


@functools.lru_cache(None)
def prod_glow():
    im = blank(1300, 800)
    ImageDraw.Draw(im).ellipse(R(150, 150, 1150, 650), fill=C(CYAN, .55))
    return im.filter(ImageFilter.GaussianBlur(70 * S))


def product_with_shine(k):
    im, mask, _ = prod_card()
    if k <= 0 or k >= 1: return im
    h, w = mask.shape
    xs = np.arange(w, dtype=np.float32)[None, :]; ys = np.arange(h, dtype=np.float32)[:, None]
    pos = lerp(-0.3, 1.3, eio(k)) * w
    band = np.exp(-((xs - pos + 0.45 * ys) / (55 * S)) ** 2) * 0.75 * mask
    sh = np.zeros((h, w, 4), np.uint8); sh[..., :3] = 255; sh[..., 3] = (band * 255).astype(np.uint8)
    out = im.copy(); out.alpha_composite(Image.fromarray(sh, 'RGBA'))
    return out


@functools.lru_cache(None)
def chip(text):
    f = F(42, 'X'); tw = f.getlength(text) / S
    w, h = tw + 150, 86
    im = blank(w + 20, h + 20); d = ImageDraw.Draw(im)
    d.rounded_rectangle(R(10, 10, 10 + w, 10 + h), h / 2 * S, fill=C(CYAN, .16), outline=C(CYAN, .9), width=3 * S)
    ic = icon_circle('check', 26)
    im.alpha_composite(ic, (int((10 + 14) * S), int((10 + h / 2 - ic.height / S / 2) * S)))
    d.text(R(10 + 92, 10 + h / 2), text, font=f, fill=WHITE, anchor='lm')
    return im


# ---------------------------------------------------------------- scenes
def tag(cv, t, t0, A, label='INFO AIRCOND'):
    ptxt(cv, t, t0, ((label, CYAN),), 30, 540, 175, A, kind='pop', w='X', bg=C(CYAN, .14), pad=(26, 10), rad=30)


def air_waves(cv, t, cx, cy, w, A):
    d = ImageDraw.Draw(cv, 'RGBA')
    for i in range(4):
        ph = ((t * .55 + i / 4) % 1)
        y = cy + ph * 120
        a = A * math.sin(ph * math.pi) * .9
        pts = []
        for j in range(25):
            x = cx - w / 2 + w * j / 24
            pts += R(x, y + 10 * math.sin(j / 24 * 2 * math.pi * 1.5 + t * 3 + i))
        d.line(pts, fill=C(CYAN, a), width=7 * S, joint='curve')


def s1(cv, t, A, oy):
    tag(cv, t, 0.0, A)
    k = p(t, 0.05, 0.6)
    if k > 0:
        put(cv, house_icon(640), 540, 700 + oy, sc=lerp(.6, 1, eback(k)), a=eout(k) * A)
    k2 = p(t, 0.45, 0.5)
    if k2 > 0:
        put(cv, ac_icon(300), 540, 690 + oy, sc=lerp(.5, 1, eback(k2)), a=eout(k2) * A)
        air_waves(cv, t, 540, 760 + oy, 260, A * eout(p(t, .8, .6)))
    ptxt(cv, t, 0.7, 'BIL ELEKTRIK', 104, 540, 1110, A, oy)
    ptxt(cv, t, 1.1, (('MAKIN TINGGI?', NAVY),), 100, 540, 1235, A, oy, kind='wipe', bg=YEL, dur=.6)
    # bill counter
    k = p(t, 2.4, 0.5)
    if k > 0:
        v = lerp(128.40, 396.80, eio(p(t, 3.9, 2.1)))
        card = blank(600, 190); d = ImageDraw.Draw(card)
        d.rounded_rectangle(R(10, 10, 590, 180), 30 * S, fill=(250, 252, 255))
        d.text(R(44, 52), 'BIL BULAN INI', font=F(30, 'X'), fill=(90, 110, 150), anchor='lm')
        d.text(R(42, 118), f'RM {v:,.2f}', font=F(70, 'K'), fill=NAVY if v < 300 else (225, 60, 40), anchor='lm')
        e = eout(k)
        put(cv, card, 500, 1430 + oy + 40 * (1 - e), a=e * A)
        ka = p(t, 3.9, .4)
        if ka > 0:
            bounce = -14 * abs(math.sin(t * 5)) * p(t, 3.9, 2.1)
            arr = blank(130, 150); da = ImageDraw.Draw(arr)
            da.polygon(R(65, 10, 125, 75, 88, 75, 88, 140, 42, 140, 42, 75, 5, 75), fill=YEL)
            put(cv, arr, 880, 1430 + oy + bounce, sc=lerp(.4, 1, eback(ka)), a=eout(ka) * A)
    ptxt(cv, t, 3.0, (('*Angka ilustrasi sahaja', C(WHITE, .65)),), 28, 540, 1560, A, oy, w='B', shadow=False)


def s2(cv, t, A, oy):
    tag(cv, t, 6.25, A)
    k = p(t, 6.3, .7)
    if k > 0:
        put(cv, doc_icon(300), lerp(-250, 410, eout(k)), 600 + oy, a=A)
    k = p(t, 6.75, .55)
    if k > 0:
        pulse = 1 + .05 * math.sin((t - 6.75) * 2 * math.pi * 1.4)
        g = blank(360, 360); ImageDraw.Draw(g).ellipse(R(60, 60, 300, 300), fill=C(YEL, .45))
        put(cv, g.filter(ImageFilter.GaussianBlur(30 * S)), 720, 500 + oy, sc=pulse, a=eout(k) * A)
        put(cv, warn_icon(230), 720, 490 + oy, sc=lerp(.3, 1, eback(k)) * pulse, a=eout(k) * A)
    ptxt(cv, t, 7.0, 'AIRCOND ANTARA', 92, 540, 960, A, oy)
    ptxt(cv, t, 7.3, 'PERKARA YANG', 92, 540, 1070, A, oy)
    ptxt(cv, t, 7.6, (('PERLU DIPERIKSA.', NAVY),), 90, 540, 1190, A, oy, kind='wipe', bg=YEL, dur=.6)
    k = p(t, 8.5, .5)
    if k > 0:
        put(cv, ac_icon(330), 540, 1390 + oy, sc=lerp(.6, 1, eback(k)), a=eout(k) * A)
        km = p(t, 8.85, .4)
        if km > 0:
            mx = 540 + 150 * math.sin((t - 8.85) * 2.4)
            put(cv, magnifier(190), mx + 30, 1380 + oy, sc=lerp(.4, 1, eback(km)), a=eout(km) * A)
    ptxt(cv, t, 9.0, (('JENIS AIRCOND YANG DIGUNAKAN?', CYAN),), 40, 540, 1520, A, oy, w='X')


def graph(cv, x0, y0, w, h, fn, pr, accent, A, setp=None):
    d = ImageDraw.Draw(cv, 'RGBA')
    d.line(R(x0, y0, x0, y0 + h, x0 + w, y0 + h), fill=C(WHITE, .55 * A), width=4 * S)
    d.polygon(R(x0 + w + 14, y0 + h, x0 + w - 4, y0 + h - 9, x0 + w - 4, y0 + h + 9), fill=C(WHITE, .55 * A))
    if setp is not None:
        yy = y0 + h * setp
        for xx in range(int(x0 + 8), int(x0 + w - 10), 26):
            d.line(R(xx, yy, xx + 13, yy), fill=C(WHITE, .35 * A), width=3 * S)
    if pr <= 0: return None
    n = max(2, int(160 * pr))
    pts = []
    for i in range(n + 1):
        x = pr * i / n
        pts.append((x0 + 6 + (w - 20) * x, y0 + h * fn(x)))
    flat = [v * S for xy in pts for v in xy]
    d.line(flat, fill=C(accent, .35 * A), width=16 * S, joint='curve')
    d.line(flat, fill=C(accent, A), width=7 * S, joint='curve')
    hx, hy = pts[-1]
    d.ellipse(R(hx - 11, hy - 11, hx + 11, hy + 11), fill=C(WHITE, A))
    return pts


def ni_fn(x): return .5 - .3 * math.cos(2 * math.pi * x / .26)
def inv_fn(x): return .5 - .3 * math.exp(-x * 6) + .012 * math.sin(x * 30)


def panel(cv, top, label, accent, active, A, oy, t, t_in, fromleft):
    k = p(t, t_in, .6)
    if k <= 0: return None, 0
    e = eout(k); dx = (-1 if fromleft else 1) * 700 * (1 - e)
    a = A * e
    d = ImageDraw.Draw(cv, 'RGBA')
    y0 = top + oy
    d.rounded_rectangle(R(70 + dx, y0, 1010 + dx, y0 + 540), 36 * S, fill=C(WHITE, .07 * a),
                        outline=C(accent if active > 0 else WHITE, (.25 + .7 * active) * a), width=int((3 + 2 * active) * S))
    put(cv, txt(((label, NAVY),), 36, 'K', accent, (22, 8), 24), 104 + dx, y0 + 58, a=a, anchor='l')
    return dx, a


def s3(cv, t, A, oy):
    ptxt(cv, t, 11.0, (('NON-INVERTER', ORG), (' VS ', YEL), ('INVERTER', CYAN)), 66, 540, 230, A, oy, kind='pop')
    ptxt(cv, t, 14.6, 'CARA OPERASI COMPRESSOR BERBEZA', 38, 540, 320, A, oy, w='X')
    # ---- non inverter
    act_ni = eio(p(t, 17.1, .4)) * (1 - .7 * eio(p(t, 21.6, .4)))
    top = 400
    dx, a = panel(cv, top, 'NON-INVERTER', ORG, act_ni, A, oy, t, 12.9, True)
    if a:
        pr = p(t, 17.8, 3.6)
        ph = (pr / .26) % 1
        on = pr > 0 and ph < .5
        if pr >= 1: on = False
        vib = 3 * math.sin(t * 90) if on else 0
        put(cv, compressor(200, ORG, on), 230 + dx + vib, top + oy + 270, a=a)
        st = ('HIDUP', NAVY) if on else ('MATI', WHITE)
        put(cv, txt((st,), 30, 'K', ORG if on else C(GREY, .6), (20, 6), 20), 230 + dx, top + oy + 455, a=a)
        graph(cv, 430 + dx, top + oy + 130, 540, 280, ni_fn, pr, ORG, a, setp=.5)
        put(cv, txt((('Suhu bilik', C(WHITE, .7)),), 24, 'B', shadow=False), 440 + dx, top + oy + 115, a=a, anchor='l')
        put(cv, txt((('Masa', C(WHITE, .7)),), 24, 'B', shadow=False), 965 + dx, top + oy + 445, a=a)
        ptxt(cv, t, 19.1, (('HIDUP & MATI', YEL), (' IKUT SUHU BILIK', WHITE)), 34, 690, top + 495, A, oy, w='X', maxw=560)
    # ---- inverter
    act_iv = eio(p(t, 21.7, .4))
    top = 980
    dx, a = panel(cv, top, 'INVERTER', CYAN, act_iv, A, oy, t, 13.3, False)
    if a:
        pr = p(t, 22.5, 3.8)
        run = pr > 0
        spd = .85 * math.exp(-pr * 3) + .38 + .04 * math.sin(t * 3) if run else 0
        vib = 2 * spd * math.sin(t * 80) if run else 0
        put(cv, compressor(200, CYAN, run), 230 + dx + vib, top + oy + 250, a=a)
        # speed gauge
        gx, gy, gr = 230 + dx, top + oy + 470, 62
        d = ImageDraw.Draw(cv, 'RGBA')
        d.arc(R(gx - gr, gy - gr, gx + gr, gy + gr), 180, 360, fill=C(WHITE, .25 * a), width=12 * S)
        if run:
            d.arc(R(gx - gr, gy - gr, gx + gr, gy + gr), 180, 180 + 180 * min(spd, 1), fill=C(CYAN, a), width=12 * S)
        ang = math.pi + math.pi * min(spd, 1)
        d.line(R(gx, gy, gx + (gr - 14) * math.cos(ang), gy + (gr - 14) * math.sin(ang)), fill=C(WHITE, a), width=6 * S)
        d.ellipse(R(gx - 9, gy - 9, gx + 9, gy + 9), fill=C(WHITE, a))
        put(cv, txt((('KELAJUAN', C(WHITE, .75)),), 20, 'X', shadow=False), gx, gy + 22, a=a)
        graph(cv, 430 + dx, top + oy + 130, 540, 280, inv_fn, pr, CYAN, a, setp=.5)
        put(cv, txt((('Suhu bilik', C(WHITE, .7)),), 24, 'B', shadow=False), 440 + dx, top + oy + 115, a=a, anchor='l')
        put(cv, txt((('Masa', C(WHITE, .7)),), 24, 'B', shadow=False), 965 + dx, top + oy + 445, a=a)
        ptxt(cv, t, 23.6, (('LARAS KELAJUAN, ', WHITE), ('SUHU LEBIH STABIL', YEL)), 34, 690, top + 495, A, oy, w='X', maxw=560)


def ni_pow(x): return .12 + .70 / (1 + math.exp(-14 * math.cos(2 * math.pi * x / .24)))
def inv_pow(x): return .30 + .52 * math.exp(-x * 9) + .015 * math.sin(x * 26)


def s4(cv, t, A, oy):
    ptxt(cv, t, 27.0, 'PENGGUNAAN TENAGA', 84, 540, 270, A, oy, kind='pop')
    ptxt(cv, t, 27.4, (('MENGIKUT TEMPOH PENGGUNAAN', CYAN),), 38, 540, 360, A, oy, w='X')
    k = p(t, 27.3, .5)
    if k > 0:
        a = eout(k) * A
        d = ImageDraw.Draw(cv, 'RGBA')
        y0 = 440 + oy + 40 * (1 - eout(k))
        d.rounded_rectangle(R(70, y0, 1010, y0 + 650), 36 * S, fill=C(WHITE, .07 * a), outline=C(WHITE, .22 * a), width=3 * S)
        ox, oyy, pw, ph = 150, y0 + 580, 800, 470
        d.line(R(ox, oyy - ph - 20, ox, oyy, ox + pw + 20, oyy), fill=C(WHITE, .6 * a), width=4 * S)
        d.polygon(R(ox, oyy - ph - 34, ox - 9, oyy - ph - 16, ox + 9, oyy - ph - 16), fill=C(WHITE, .6 * a))
        d.polygon(R(ox + pw + 34, oyy, ox + pw + 16, oyy - 9, ox + pw + 16, oyy + 9), fill=C(WHITE, .6 * a))
        put(cv, txt((('Penggunaan tenaga', C(WHITE, .75)),), 26, 'B', shadow=False), ox + 16, y0 + 50, a=a, anchor='l')
        put(cv, txt((('Tempoh penggunaan', C(WHITE, .75)),), 26, 'B', shadow=False), ox + pw - 120, oyy + 38, a=a)
        pr = p(t, 28.0, 3.8)
        for fn, col in ((ni_pow, ORG), (inv_pow, CYAN)):
            if pr <= 0: break
            n = max(2, int(220 * pr))
            pts = [(ox + 8 + (pw - 10) * pr * i / n, oyy - ph * fn(pr * i / n)) for i in range(n + 1)]
            poly = [v * S for xy in (pts + [(pts[-1][0], oyy), (pts[0][0], oyy)]) for v in xy]
            d.polygon(poly, fill=C(col, .12 * a))
            flat = [v * S for xy in pts for v in xy]
            d.line(flat, fill=C(col, .3 * a), width=16 * S, joint='curve')
            d.line(flat, fill=C(col, a), width=7 * S, joint='curve')
            hx, hy = pts[-1]
            d.ellipse(R(hx - 10, hy - 10, hx + 10, hy + 10), fill=C(WHITE, a))
        # legend
        ly = y0 + 690
        for lx, col, lab in ((250, ORG, 'Non-Inverter'), (640, CYAN, 'Inverter')):
            d.rounded_rectangle(R(lx, ly - 7, lx + 46, ly + 7), 7 * S, fill=C(col, a))
            put(cv, txt(lab, 34, 'X', shadow=False), lx + 62, ly, a=a, anchor='l')
    ptxt(cv, t, 29.3, 'TEKNOLOGI INVERTER BERPOTENSI', 50, 540, 1250, A, oy)
    ptxt(cv, t, 31.0, 'MENGGUNAKAN TENAGA', 66, 540, 1340, A, oy)
    ptxt(cv, t, 32.6, (('DENGAN ', WHITE), ('LEBIH CEKAP', YEL)), 66, 540, 1430, A, oy, kind='pop')
    ptxt(cv, t, 27.6, (('*Dalam keadaan penggunaan tertentu. Graf ialah ilustrasi.', C(WHITE, .65)),), 26, 540, 1530, A, oy, w='B', shadow=False)


def prod_state(t):
    if t < 34: return None
    a = eout(p(t, 34.05, .5))
    if t < 39.6:
        y = 780; sc = lerp(.6, .86, eback(p(t, 34.1, .8))) * (1 + .04 * eio(p(t, 35, 4.5)))
    elif t < 48.75:
        k = eio(p(t, 39.6, .7)); y = lerp(780, 460, k); sc = lerp(.894, .72, k)
    elif t < 56.0:
        k = eio(p(t, 48.75, .7)); y = lerp(460, 640, k); sc = lerp(.72, .92, k)
    else:
        k = eio(p(t, 56.0, .7)); y = lerp(640, 620, k); sc = lerp(.92, .8, k)
    if t > 48.75:
        y += 8 * math.sin((t - 48.75) * 1.6) * p(t, 48.75, 1.0)
    return y, sc, a


def product(cv, t):
    st = prod_state(t)
    if not st: return
    y, sc, a = st
    glow = .55 + .15 * math.sin(t * 2)
    put(cv, prod_glow(), 540, y, sc=sc, a=a * glow)
    shine = 0
    for t0 in (35.3, 38.6, 49.4, 57.0):
        if t0 <= t < t0 + 1.0: shine = (t - t0) / 1.0
    put(cv, product_with_shine(shine), 540, y, sc=sc, a=a)
    _, _, (cw, ch) = prod_card()
    # brackets in scene 5
    kb = p(t, 37.0, .4) * (1 - p(t, 39.3, .3))
    if kb > 0:
        d = ImageDraw.Draw(cv, 'RGBA')
        pulse = 8 * math.sin(t * 5)
        hw, hh, L = cw / 2 * sc + 26 + pulse, ch / 2 * sc + 26 + pulse, 70
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = 540 + sx * hw, y + sy * hh
                d.line(R(cx - sx * L, cy, cx, cy, cx, cy - sy * L), fill=C(YEL, kb), width=9 * S, joint='curve')
    kbadge = p(t, 37.9, .45) * (1 - p(t, 39.3, .3))
    if kbadge > 0:
        put(cv, txt((('INVERTER', NAVY),), 34, 'K', CYAN, (22, 8), 24), 540 + cw / 2 * sc - 120, y - ch / 2 * sc,
            sc=lerp(.4, 1, eback(p(t, 37.9, .45))), a=kbadge)


def s5(cv, t, A, oy):
    ptxt(cv, t, 34.3, (('PILIHAN YANG BOLEH DIPERTIMBANGKAN', CYAN),), 30, 540, 400, A, oy, kind='pop', w='X', bg=C(CYAN, .14), pad=(26, 10), rad=30)
    ptxt(cv, t, 36.6, 'COWAY F-SERIES', 112, 540, 1150, A, oy, kind='pop')
    ptxt(cv, t, 37.9, (('INVERTER AIR CONDITIONER', YEL),), 60, 540, 1270, A, oy)


def row(cv, t, t0, y, icon, title, A, oy):
    k = p(t, t0, .55)
    if k <= 0: return 0
    e = eout(k); dx = 500 * (1 - e); a = e * A
    d = ImageDraw.Draw(cv, 'RGBA')
    d.rounded_rectangle(R(70 + dx, y + oy - 100, 1010 + dx, y + oy + 100), 34 * S, fill=C(WHITE, .08 * a), outline=C(CYAN, .5 * a), width=3 * S)
    put(cv, icon_circle(icon), 170 + dx, y + oy, sc=lerp(.5, 1, eback(k)), a=a)
    put(cv, txt(title, 46), 250 + dx, y + oy - 38, a=a, anchor='l')
    return a


def s6(cv, t, A, oy):
    row(cv, t, 40.0, 790, 'hp', 'PILIHAN KUASA', A, oy)
    for t0, lab, x in ((40.85, '1.0HP', 250), (42.45, '1.5HP', 470)):
        k = p(t, t0, .45)
        if k > 0:
            put(cv, txt(((lab, NAVY),), 44, 'K', YEL, (26, 8), 22), x, 790 + oy + 40, sc=lerp(.4, 1, eback(k)), a=eout(k) * A, anchor='l')
    row(cv, t, 44.1, 1030, 'star', 'PENARAFAN TENAGA', A, oy)
    ptxt(cv, t, 44.9, (('MENGIKUT MODEL', YEL),), 42, 250, 1030 + 40, A, oy, anchor='l', w='K')
    row(cv, t, 46.5, 1270, 'shield', 'CARE SERVICE', A, oy)
    ptxt(cv, t, 47.3, (('MENGIKUT PAKEJ', YEL),), 42, 250, 1270 + 40, A, oy, anchor='l', w='K')
    ptxt(cv, t, 44.5, (('*Tertakluk pada model dan pakej yang dipilih.', C(WHITE, .65)),), 26, 540, 1420, A, oy, w='B', shadow=False)


def s7(cv, t, A, oy):
    A1 = A * (1 - eio(p(t, 55.65, .35))); oy1 = oy - 30 * eio(p(t, 55.65, .35))
    ptxt(cv, t, 49.0, 'JANGAN TENGOK', 96, 540, 950, A1, oy1, kind='pop')
    ptxt(cv, t, 49.8, (('HARGA SAHAJA.', NAVY),), 92, 540, 1065, A1, oy1, kind='wipe', bg=YEL, dur=.6)
    ptxt(cv, t, 52.15, (('TENGOK JUGA:', CYAN),), 50, 540, 1190, A1, oy1, w='K')
    for t0, lab, y in ((52.7, 'TEKNOLOGI', 1290), (53.75, 'KECEKAPAN TENAGA', 1390), (54.85, 'PENJAGAAN JANGKA PANJANG', 1490)):
        k = p(t, t0, .45)
        if k > 0:
            put(cv, chip(lab), 540, y + oy1, sc=lerp(.5, 1, eback(k)), a=eout(k) * A1)
    # CTA
    ptxt(cv, t, 56.15, 'NAK TAHU AIRCOND', 88, 540, 960, A, oy, kind='pop')
    ptxt(cv, t, 56.75, (('YANG SESUAI?', YEL),), 88, 540, 1070, A, oy, kind='pop')
    k = p(t, 57.6, .5)
    if k > 0:
        cyb = 1290 + oy
        ring = ((t - 57.6) % 1.2) / 1.2
        btn = txt((('HUBUNGI KAMI', NAVY),), 66, 'K', YEL, (64, 26), 60)
        bw, bh = btn.width / S - 32, btn.height / S - 32
        d = ImageDraw.Draw(cv, 'RGBA')
        g = 30 * eout(ring)
        d.rounded_rectangle(R(540 - bw / 2 - g, cyb - bh / 2 - g, 540 + bw / 2 + g, cyb + bh / 2 + g), (bh / 2 + g) * S,
                            outline=C(YEL, (1 - ring) * .8 * eout(k)), width=5 * S)
        pulse = 1 + .03 * math.sin((t - 57.6) * 5)
        put(cv, btn, 540, cyb, sc=lerp(.4, 1, eback(k)) * pulse, a=eout(k) * A)


SC = [(0, 6.25, s1), (6.25, 10.85, s2), (10.85, 26.85, s3), (26.85, 34.0, s4),
      (34.0, 39.6, s5), (39.6, 48.75, s6), (48.75, 99, s7)]


def frame(t):
    cv = background(t)
    for a, b, fn in SC:
        if a <= t < b:
            x = eio(p(t, b - .32, .32))
            fn(cv, t, 1 - x, -40 * x)
    product(cv, t)
    return cv.reduce(2)


if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            frame(float(ts)).save(HERE + f'still_{float(ts):05.2f}.png')
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3])
        N = int(round(DUR * FPS))
        a, b = i * N // n, (i + 1) * N // n
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                               '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                               '-pix_fmt', 'yuv420p', HERE + f'seg{i}.mp4'], stdin=subprocess.PIPE)
        for f in range(a, b):
            ff.stdin.write(frame(f / FPS).tobytes())
        ff.stdin.close(); ff.wait()
