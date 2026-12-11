"""Coway F-Series explainer - scrapbook/paper-collage style on a navy background."""
import numpy as np, math, sys, os, json, subprocess, functools
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
S = 2; W, H = 1080, 1920; FPS = 30; DUR = 60.3
NAVY = (6, 27, 73); EB = (8, 123, 255)
INK = (28, 28, 32); PAPER = (251, 248, 241); YEL = (255, 212, 59); RED = (214, 58, 43)
BLUE = (31, 95, 209); GREEN = (40, 150, 90); WHITE = (255, 255, 255); GREY = (110, 110, 118)
FONTS = {'M': 'marker.woff', 'T': 'type.woff', 'K': 'kalam.woff',
         'P5': 'poppins-latin-500-normal.woff', 'P6': 'poppins-latin-600-normal.woff',
         'P8': 'poppins-latin-800-normal.woff'}


@functools.lru_cache(None)
def F(key, size): return ImageFont.truetype(HERE + FONTS[key], int(size * S))


def cl(x): return max(0., min(1., x))
def p(t, a, d): return cl((t - a) / d)
def lerp(a, b, x): return a + (b - a) * x
def eio(x):
    x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x):
    x = cl(x); return 1 - (1 - x) ** 3
def eback(x):
    x = cl(x); c1 = 1.6; c3 = c1 + 1; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def C(c, a): return (c[0], c[1], c[2], int(255 * cl(a)))
def R(*v): return [x * S for x in v]
def blank(w, h): return Image.new('RGBA', (int(w * S), int(h * S)), (0, 0, 0, 0))


_LUT = {}
def put(cv, im, cx, cy, sc=1., a=1., anchor='c'):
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


# ------------------------------------------------------------------ text
@functools.lru_cache(1024)
def T(s, fk, size, col=INK, stroke=0, scol=INK):
    f = F(fk, size)
    sw = int(stroke * S)
    l, tp, r, b = f.getbbox(s, stroke_width=sw)
    asc, desc = f.getmetrics()
    m = 6 * S
    im = Image.new('RGBA', (int(r - l + 2 * m), int(asc + desc + 2 * sw + 2 * m)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((m - l, m + sw), s, font=f, fill=col, stroke_width=sw, stroke_fill=scol)
    return im


def tw(s, fk, size): return F(fk, size).getlength(s) / S


def text(cv, s, fk, size, x, y, a=1, col=INK, anchor='c', sc=1.):
    put(cv, T(s, fk, size, col), x, y, sc=sc, a=a, anchor=anchor)


def highlight(cv, x0, y, w, h, prog, a=1, seed=0):
    """yellow marker stroke drawn left->right on the canvas (1080 space)"""
    if prog <= 0 or a <= 0: return
    rng = np.random.default_rng(seed)
    x1 = x0 + w * eio(prog)
    d = ImageDraw.Draw(cv, 'RGBA')
    top = [(x0 + (x1 - x0) * i / 8, y - h / 2 + rng.uniform(-3, 3)) for i in range(9)]
    bot = [(x1 - (x1 - x0) * i / 8, y + h / 2 + rng.uniform(-3, 3)) for i in range(9)]
    d.polygon([v * S for xy in top + bot for v in xy], fill=C(YEL, .95 * a))


def hl_text(cv, t, t0, s, fk, size, x, y, a, dur=.45, seed=1):
    """text with a marker highlight sweeping behind it"""
    w = tw(s, fk, size)
    highlight(cv, x - w / 2 - 16, y + size * .06, w + 32, size * .78, p(t, t0, dur), a, seed)
    text(cv, s, fk, size, x, y, a * eout(p(t, t0, .25)))


# ------------------------------------------------------------------ paper pieces
def torn_poly(w, h, rng, step=16, amp=3.2):
    pts = []
    for i in range(int(w / step) + 1): pts.append((i * step, rng.uniform(-amp, amp)))
    for i in range(int(h / step) + 1): pts.append((w + rng.uniform(-amp, amp), i * step))
    for i in range(int(w / step), -1, -1): pts.append((i * step, h + rng.uniform(-amp, amp)))
    for i in range(int(h / step), -1, -1): pts.append((rng.uniform(-amp, amp), i * step))
    return pts


def tape_on(im, cx, cy, ang, rng, length=130):
    tp = blank(length, 44); d = ImageDraw.Draw(tp)
    pts = torn_poly(length, 44, rng, step=8, amp=2.4)
    d.polygon([v * S for xy in pts for v in xy], fill=(236, 228, 200, 200))
    tp = tp.rotate(ang, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(tp, (int(cx * S - tp.width / 2), int(cy * S - tp.height / 2)))


@functools.lru_cache(None)
def paper(w, h, seed=0, grid=False, tapes=((.1, 0, -14), (.9, 0, 12)), col=PAPER, rot=0.):
    rng = np.random.default_rng(seed)
    M = 50
    im = blank(w + 2 * M, h + 2 * M)
    pts = [(x + M, y + M) for x, y in torn_poly(w, h, rng)]
    sh = blank(w + 2 * M, h + 2 * M)
    ImageDraw.Draw(sh).polygon([v * S for x, y in pts for v in (x + 5, y + 12)], fill=(0, 5, 25, 140))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * S)))
    body = blank(w + 2 * M, h + 2 * M)
    db = ImageDraw.Draw(body)
    db.polygon([v * S for xy in pts for v in xy], fill=col)
    if grid:
        for gx in range(M + 20, M + int(w), 38):
            db.line(R(gx, M + 4, gx, M + h - 4), fill=(180, 205, 235), width=int(1.4 * S))
        for gy in range(M + 20, M + int(h), 38):
            db.line(R(M + 4, gy, M + w - 4, gy), fill=(180, 205, 235), width=int(1.4 * S))
        db.polygon([v * S for xy in pts for v in xy], outline=col, width=int(8 * S))
    # grain
    arr = np.asarray(body).astype(np.int16)
    noise = rng.normal(0, 5, arr.shape[:2]).astype(np.int16)
    arr[..., :3] = np.clip(arr[..., :3] + noise[..., None], 0, 255)
    body = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    im.alpha_composite(body)
    for tx, ty, ang in tapes:
        tape_on(im, M + w * tx, M + h * ty, ang, rng)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return im


@functools.lru_cache(None)
def photo(key, w, rot=0., seed=3, tapes=((.5, 0, -4),)):
    src = Image.open(HERE + {'bill': 'bill.png', 'prod': 'product_raw.png'}[key]).convert('RGBA')
    pad = 26 if key == 'prod' else 0
    pw = w - 2 * 12 - 2 * pad
    ph = pw * src.height / src.width
    h = ph + 2 * 12 + 2 * pad
    rng = np.random.default_rng(seed)
    M = 50
    im = blank(w + 2 * M, h + 2 * M)
    sh = blank(w + 2 * M, h + 2 * M)
    ImageDraw.Draw(sh).rectangle(R(M + 6, M + 14, M + w + 6, M + h + 14), fill=(0, 5, 25, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12 * S)))
    ImageDraw.Draw(im).rectangle(R(M, M, M + w, M + h), fill=(255, 255, 255))
    pr = src.resize((int(pw * S), int(ph * S)), Image.LANCZOS)
    im.alpha_composite(pr, (int((M + 12 + pad) * S), int((M + 12 + pad) * S)))
    for tx, ty, ang in tapes:
        tape_on(im, M + w * tx, M + h * ty, ang, rng, 150)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return im


@functools.lru_cache(None)
def label(s, fk='M', size=40, bg=YEL, fg=INK, pad=(22, 8), sub=None, subsize=22):
    f = F(fk, size)
    w = f.getlength(s) / S + 2 * pad[0]
    hs = size * 1.15 + 2 * pad[1] + (subsize * 1.2 if sub else 0)
    if sub: w = max(w, F('K', subsize).getlength(sub) / S + 2 * pad[0])
    im = blank(w + 14, hs + 14); d = ImageDraw.Draw(im)
    d.rectangle(R(6, 6, w + 6, hs + 6), fill=INK)
    d.rectangle(R(1, 1, w, hs), fill=bg, outline=INK, width=int(3 * S))
    d.text(R(w / 2, pad[1] + size * .6), s, font=f, fill=fg, anchor='mm')
    if sub:
        d.text(R(w / 2, hs - pad[1] - subsize * .55), sub, font=F('K', subsize), fill=fg, anchor='mm')
    return im


@functools.lru_cache(None)
def tag(s='ILUSTRASI', size=22):
    f = F('T', size); w = f.getlength(s) / S + 28; h = size + 18
    im = blank(w + 8, h + 8); d = ImageDraw.Draw(im)
    d.rectangle(R(3, 3, w + 3, h + 3), fill=(250, 248, 242), outline=INK, width=int(2 * S))
    d.text(R(w / 2 + 3, h / 2 + 4), s, font=f, fill=INK, anchor='mm')
    return im


@functools.lru_cache(None)
def stamp(s, col=RED, size=44, rot=-8, seed=5):
    f = F('M', size); w = f.getlength(s) / S + 50; h = size + 40
    im = blank(w + 20, h + 20); d = ImageDraw.Draw(im)
    d.rounded_rectangle(R(10, 10, w + 10, h + 10), 14 * S, outline=col, width=int(5 * S))
    d.rounded_rectangle(R(18, 18, w + 2, h + 2), 10 * S, outline=col, width=int(2 * S))
    d.text(R(w / 2 + 10, h / 2 + 12), s, font=f, fill=col, anchor='mm')
    arr = np.asarray(im).copy()
    rng = np.random.default_rng(seed)
    holes = rng.random(arr.shape[:2]) < .12
    arr[..., 3][holes] = (arr[..., 3][holes] * .3).astype(np.uint8)
    im = Image.fromarray(arr, 'RGBA').filter(ImageFilter.GaussianBlur(.6))
    return im.rotate(rot, resample=Image.BICUBIC, expand=True)


# ------------------------------------------------------------------ doodles
def hline(d, pts, col=INK, w=6, seed=0, amp=1.6, closed=False):
    rng = np.random.default_rng(seed)
    if closed: pts = list(pts) + [pts[0]]
    dense = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 10))
        for i in range(n):
            dense.append((lerp(x0, x1, i / n), lerp(y0, y1, i / n)))
    dense.append(pts[-1])
    ph = rng.uniform(0, 6, 2)
    out = [(x + amp * math.sin(i * .35 + ph[0]), y + amp * math.cos(i * .3 + ph[1])) for i, (x, y) in enumerate(dense)]
    d.line([v * S for xy in out for v in xy], fill=col, width=int(w * S), joint='curve')
    for x, y in (out[0], out[-1]):
        d.ellipse(R(x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=col)


def rrect_pts(x0, y0, x1, y1, r, n=6):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ell_pts(cx, cy, rx, ry, n=40, a0=0, a1=360):
    return [(cx + rx * math.cos(math.radians(lerp(a0, a1, i / n))), cy + ry * math.sin(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def fill(d, pts, col): d.polygon([v * S for xy in pts for v in xy], fill=col)


@functools.lru_cache(None)
def ac_doodle(w, seed=11):
    h = w * .34; m = 12
    im = blank(w + 2 * m, h + 2 * m); d = ImageDraw.Draw(im)
    body = rrect_pts(m, m, m + w, m + h, h * .25)
    fill(d, body, (255, 255, 255))
    fill(d, rrect_pts(m + w * .06, m + h * .64, m + w * .94, m + h * .8, 6), (200, 212, 230))
    hline(d, body, w=5, seed=seed, closed=True)
    hline(d, [(m + w * .06, m + h * .64), (m + w * .94, m + h * .64)], w=4, seed=seed + 1)
    d.ellipse(R(m + w * .85, m + h * .25, m + w * .85 + 14, m + h * .25 + 14), fill=(0, 200, 255))
    return im


@functools.lru_cache(None)
def house_doodle(w, seed=21):
    h = w * .9
    im = blank(w, h); d = ImageDraw.Draw(im)
    wall = [(w * .16, h * .42), (w * .84, h * .42), (w * .84, h * .96), (w * .16, h * .96)]
    fill(d, wall, (240, 236, 226)); hline(d, wall, w=7, seed=seed, closed=True)
    roof = [(w * .05, h * .46), (w * .5, h * .06), (w * .95, h * .46)]
    fill(d, roof, RED); hline(d, roof, w=7, seed=seed + 1, closed=True)
    door = [(w * .60, h * .96), (w * .60, h * .72), (w * .74, h * .72), (w * .74, h * .96)]
    fill(d, door, (120, 160, 220)); hline(d, door, w=5, seed=seed + 2)
    win = [(w * .24, h * .72), (w * .44, h * .72), (w * .44, h * .88), (w * .24, h * .88)]
    fill(d, win, (190, 225, 255)); hline(d, win, w=5, seed=seed + 3, closed=True)
    return im


@functools.lru_cache(None)
def compressor_doodle(w, seed=31):
    h = w * 1.05; m = 10
    im = blank(w + 2 * m, h + 2 * m); d = ImageDraw.Draw(im)
    o = lambda x, y: (m + x * w, m + y * h)
    base = rrect_pts(*o(.06, .86), *o(.94, .96), 6)
    fill(d, base, (90, 96, 110)); hline(d, base, w=5, seed=seed, closed=True)
    body = rrect_pts(*o(.2, .12), *o(.76, .9), w * .18)
    fill(d, body, (70, 78, 96)); hline(d, body, w=6, seed=seed + 1, closed=True)
    fill(d, rrect_pts(*o(.27, .22), *o(.35, .78), 8), (130, 140, 160))
    top = ell_pts(*o(.48, .14), w * .28, h * .06)
    fill(d, top, (110, 118, 136)); hline(d, top, w=5, seed=seed + 2)
    for y0, y1, x1 in ((.35, .08, .9), (.55, .2, .98)):
        pipe = [o(.76, y0), o(x1, y0), o(x1, y1)]
        hline(d, pipe, col=INK, w=17, seed=seed + 3, amp=.8)
        hline(d, pipe, col=(205, 120, 60), w=9, seed=seed + 3, amp=.8)
    return im


@functools.lru_cache(None)
def warn_doodle(s, seed=41):
    im = blank(s, s); d = ImageDraw.Draw(im)
    tri = [(s * .5, s * .08), (s * .94, s * .88), (s * .06, s * .88)]
    fill(d, tri, YEL); hline(d, tri, w=8, seed=seed, closed=True)
    d.text(R(s * .5, s * .6), '!', font=F('M', s * .48), fill=INK, anchor='mm')
    return im


@functools.lru_cache(None)
def icon_doodle(kind, s=110, seed=51):
    im = blank(s, s); d = ImageDraw.Draw(im); c = s / 2
    if kind == 'star':
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5; rr = s * (.46 if i % 2 == 0 else .2)
            pts.append((c + rr * math.cos(ang), c + 4 + rr * math.sin(ang)))
        fill(d, pts, YEL); hline(d, pts, w=6, seed=seed, closed=True)
    elif kind == 'shield':
        pts = [(c, s * .06), (s * .88, s * .24), (s * .8, s * .64), (c, s * .95), (s * .2, s * .64), (s * .12, s * .24)]
        fill(d, pts, (120, 190, 255)); hline(d, pts, w=6, seed=seed, closed=True)
        hline(d, [(s * .32, s * .5), (s * .46, s * .64), (s * .7, s * .36)], w=8, seed=seed + 1)
    elif kind == 'hp':
        pts = ell_pts(c, c, s * .44, s * .44)
        fill(d, pts, YEL); hline(d, pts, w=6, seed=seed)
        d.text(R(c, c + 2), 'HP', font=F('M', s * .34), fill=INK, anchor='mm')
    elif kind == 'box':
        pts = [(s * .14, s * .14), (s * .86, s * .14), (s * .86, s * .86), (s * .14, s * .86)]
        fill(d, pts, WHITE); hline(d, pts, w=6, seed=seed, closed=True)
    elif kind == 'up':
        pts = [(c, s * .04), (s * .92, s * .5), (s * .66, s * .5), (s * .66, s * .96), (s * .34, s * .96), (s * .34, s * .5), (s * .08, s * .5)]
        fill(d, pts, RED); hline(d, pts, w=6, seed=seed, closed=True)
    return im


def tick(cv, cx, cy, s, prog, a, col=GREEN):
    if prog <= 0: return
    pts = [(cx - s * .32, cy), (cx - s * .06, cy + s * .26), (cx + s * .42, cy - s * .36)]
    L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); L = (L1 + L2) * eio(prog)
    out = [pts[0]]
    if L <= L1: out.append((lerp(pts[0][0], pts[1][0], L / L1), lerp(pts[0][1], pts[1][1], L / L1)))
    else: out += [pts[1], (lerp(pts[1][0], pts[2][0], (L - L1) / L2), lerp(pts[1][1], pts[2][1], (L - L1) / L2))]
    d = ImageDraw.Draw(cv, 'RGBA')
    d.line([v * S for xy in out for v in xy], fill=C(col, a), width=int(10 * S), joint='curve')


def ink_path(cv, pts, prog, col, a, w=6):
    if prog <= 0 or len(pts) < 2: return
    n = max(2, int(len(pts) * prog))
    seg = pts[:n]
    d = ImageDraw.Draw(cv, 'RGBA')
    d.line([v * S for xy in seg for v in xy], fill=C(col, a), width=int(w * S), joint='curve')
    hx, hy = seg[-1]
    if prog < 1: d.ellipse(R(hx - 7, hy - 7, hx + 7, hy + 7), fill=C(col, a))


# ------------------------------------------------------------------ background + captions
def make_bg():
    h, w = H * S, W * S
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    k = np.clip(y, 0, 1) ** 1.7 * .75 + np.exp(-((x * .9) ** 2 + ((y - 1.05) * 1.6) ** 2) * 2.2) * .3
    k = np.clip(k, 0, 1)
    img = np.array(NAVY, np.float32)[None, None] * (1 - k[..., None]) + np.array(EB, np.float32)[None, None] * k[..., None]
    rng = np.random.default_rng(1)
    img += rng.normal(0, 3.5, (h, w, 1)).astype(np.float32)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(im, 'RGBA')
    for gy in range(40, H, 60):
        for gx in range(30, W, 60):
            d.ellipse(R(gx - 1.5, gy - 1.5, gx + 1.5, gy + 1.5), fill=(255, 255, 255, 14))
    return im


BG = make_bg()


def load_words():
    segs = json.load(open(HERE + 'vo.json'))
    raw = [[w[0], w[1], w[2].strip()] for s in segs for w in s['w']]
    words = []
    for st, en, w in raw:
        if words and (w.startswith('-') or w.startswith('.') or w == 'kah'):
            words[-1][2] += w; words[-1][1] = en; continue
        words.append([st, en, w])
    fix = {'ekon': 'aircond', 'aikon': 'aircond', 'bill': 'bil', 'kompresor': 'compressor', 'KOWE': 'Coway',
           'penarapan': 'penarafan', 'Tahukah': 'Tahukah'}
    out = []
    for st, en, w in words:
        core = w.strip(',.?')
        if core == 'Penatak':
            out += [[st, st + .2, 'Pernah'], [st + .2, en, 'tak']]; continue
        out.append([st, en, fix.get(core, core)])
    for i in range(len(out)):
        nxt = out[i + 1][0] if i + 1 < len(out) else DUR
        out[i][1] = min(nxt, max(out[i][1] + .25, out[i][0] + .2)) if nxt - out[i][1] < .6 else out[i][1] + .25
    return out


WORDS = load_words()
CAP_Y = 1610


def captions(cv, t):
    for st, en, w in WORDS:
        if st <= t < en:
            k = p(t, st, .1)
            put(cv, T(w, 'P8', 80, WHITE, stroke=7, scol=(10, 10, 14)), 540, CAP_Y, sc=lerp(1.14, 1, eout(k)))
            return


# ------------------------------------------------------------------ scenes
def grp(t, t0, A, oy, d=.45):
    k = p(t, t0, d)
    return oy + 40 * (1 - eout(k)), eout(k) * A


def pop(t, t0, d=.45): k = p(t, t0, d); return lerp(.55, 1, eback(k)), eout(k)


def card(cv, t, t0, w, h, cx, cy, A, oy, seed=0, grid=False, tapes=((.1, 0, -14), (.9, 0, 12))):
    dy, a = grp(t, t0, A, oy)
    if a > 0: put(cv, paper(w, h, seed, grid, tapes), cx, cy + dy, a=a)
    return dy, a


def s1(cv, t, A, oy):
    dy, a = card(cv, t, 0.0, 960, 330, 540, 315, A, oy, seed=1)
    if a:
        text(cv, 'INFO AIRCOND  ·  BIL ELEKTRIK', 'T', 28, 540, 200 + dy, a, GREY)
        ImageDraw.Draw(cv, 'RGBA').line(R(130, 232 + dy, 950, 232 + dy), fill=C(INK, .5 * a), width=int(2 * S))
        text(cv, 'BIL ELEKTRIK', 'M', 92, 540, 300 + dy, a)
        hl_text(cv, t, .7, 'MAKIN TINGGI?', 'M', 92, 540, 405 + dy, a, .5)
    # phase A: house doodle
    B = A * (1 - eio(p(t, 3.25, .3)))
    sc, a2 = pop(t, .6)
    if a2:
        cx = 540 - 200 * eio(p(t, 3.25, .3))
        put(cv, house_doodle(520), cx, 870 + oy, sc=sc, a=a2 * B)
        put(cv, ac_doodle(230), cx, 900 + oy, sc=sc, a=a2 * B)
        d = ImageDraw.Draw(cv, 'RGBA')
        for i in range(3):
            ph = (t * .7 + i / 3) % 1
            yy = 960 + oy + ph * 60
            aw = B * a2 * math.sin(ph * math.pi)
            pts = [(cx - 90 + 180 * j / 12, yy + 7 * math.sin(j / 12 * 6.3 + t * 4)) for j in range(13)]
            d.line([v * S for xy in pts for v in xy], fill=C(BLUE, aw), width=int(6 * S), joint='curve')
        put(cv, tag(), 850, 640 + oy, *pop(t, 1.0)[0:1], a=pop(t, 1.0)[1] * B)
        sc3, a3 = pop(t, 1.5)
        put(cv, label('aircond setiap hari', 'K', 40), cx, 1150 + oy, sc=sc3, a=a3 * B)
    # phase B: bill photo + counter
    sc, a2 = pop(t, 3.35, .5)
    if a2:
        put(cv, photo('bill', 760, -3.), 540, 830 + oy, sc=sc, a=a2 * A)
        text(cv, 'gambar: ilustrasi bil elektrik', 'T', 22, 540, 1080 + oy, a2 * A * .7, WHITE)
    sc, a2 = pop(t, 3.9)
    if a2:
        v = lerp(128.40, 396.80, eio(p(t, 4.0, 1.9)))
        put(cv, label(f'RM {v:,.2f}', 'M', 64, sub='bil bulan ni', subsize=26), 510, 1220 + oy, sc=sc, a=a2 * A)
        bounce = -12 * abs(math.sin(t * 5)) * p(t, 4.0, 1.9)
        put(cv, icon_doodle('up', 120), 840, 1215 + oy + bounce, sc=sc, a=a2 * A)
        text(cv, '*angka ilustrasi sahaja', 'T', 22, 540, 1345 + oy, a2 * A * .7, WHITE)


def s2(cv, t, A, oy):
    dy, a = card(cv, t, 6.25, 960, 420, 540, 355, A, oy, seed=2)
    if a:
        text(cv, 'SEMAK DULU', 'T', 28, 540, 200 + dy, a, GREY)
        text(cv, 'AIRCOND ANTARA', 'M', 84, 540, 290 + dy, a)
        text(cv, 'PERKARA YANG', 'M', 84, 540, 385 + dy, a * eout(p(t, 7.0, .3)))
        hl_text(cv, t, 7.5, 'PERLU DIPERIKSA.', 'M', 84, 540, 485 + dy, a, .5)
    sc, a2 = pop(t, 6.5)
    if a2:
        put(cv, photo('bill', 560, 4., seed=8), 410, 830 + oy, sc=sc, a=a2 * A)
    sc, a2 = pop(t, 6.9)
    if a2:
        wig = 1 + .05 * math.sin((t - 6.9) * 8) * (1 - p(t, 6.9, 2.5))
        put(cv, warn_doodle(230), 830, 760 + oy, sc=sc * wig, a=a2 * A)
    sc, a2 = pop(t, 7.9, .4)
    if a2: put(cv, stamp('PERIKSA!'), 760, 990 + oy, sc=lerp(1.6, 1, eout(p(t, 7.9, .25))), a=a2 * A)
    dy, a = card(cv, t, 8.6, 820, 190, 540, 1215, A, oy, seed=4, tapes=((.5, 0, -3),))
    if a:
        text(cv, 'Semak:', 'K', 40, 170, 1175 + dy, a, RED, anchor='l')
        put(cv, icon_doodle('box', 80), 205, 1245 + dy, a=a)
        tick(cv, 210, 1245 + dy, 70, p(t, 9.4, .4), a)
        text(cv, 'jenis aircond yang digunakan', 'K', 46, 265, 1245 + dy, a, anchor='l')


def ni_fn(x): return .5 - .32 * math.cos(2 * math.pi * x / .26)
def inv_fn(x): return .5 - .32 * math.exp(-x * 6) + .012 * math.sin(x * 30)


def graph_pts(fn, x0, y0, w, h, seed):
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6)
    return [(x0 + 8 + (w - 20) * i / 200, y0 + h * fn(i / 200) + .8 * math.sin(i * .5 + ph)) for i in range(201)]


def axes(cv, x0, y0, w, h, a, ylab, xlab, setp=None):
    d = ImageDraw.Draw(cv, 'RGBA')
    d.line(R(x0, y0 - 10, x0, y0 + h, x0 + w, y0 + h), fill=C(INK, a), width=int(4 * S), joint='curve')
    d.polygon(R(x0, y0 - 24, x0 - 9, y0 - 6, x0 + 9, y0 - 6), fill=C(INK, a))
    d.polygon(R(x0 + w + 14, y0 + h, x0 + w - 4, y0 + h - 9, x0 + w - 4, y0 + h + 9), fill=C(INK, a))
    text(cv, ylab, 'T', 22, x0 + 16, y0 - 12, a, GREY, anchor='l')
    text(cv, xlab, 'T', 22, x0 + w - 8 - tw(xlab, 'T', 22) / 2, y0 + h - 20, a, GREY)
    if setp is not None:
        yy = y0 + h * setp
        for xx in range(int(x0 + 10), int(x0 + w - 10), 24):
            d.line(R(xx, yy, xx + 12, yy), fill=C(GREY, .8 * a), width=int(3 * S))


def comp_card(cv, t, top, name, t_in, A, oy, seed, kind):
    dy, a = card(cv, t, t_in, 960, 455, 540, top + 227, A, oy, seed=seed, grid=True, tapes=((.08, 0, -16),))
    if not a: return
    y0 = top + dy
    put(cv, label(name, 'M', 36), 75, y0 + 50, a=a, anchor='l')
    gx, gy, gw, gh = 440, y0 + 110, 520, 250
    axes(cv, gx, gy, gw, gh, a, 'suhu bilik', 'masa', .5)
    if kind == 'ni':
        pr = p(t, 17.8, 3.5)
        ph = (pr / .26) % 1
        on = 0 < pr < 1 and ph < .5
        vib = 2.5 * math.sin(t * 80) if on else 0
        put(cv, compressor_doodle(190), 245 + vib, y0 + 240, a=a)
        if pr > 0:
            st = stamp('HIDUP', GREEN, 34, -8) if on else stamp('MATI', RED, 34, 6)
            put(cv, st, 245, y0 + 390, a=a)
        ink_path(cv, graph_pts(ni_fn, gx, gy, gw, gh, 1), pr, RED, a)
        hl_t = 19.2; note = ('hidup & mati', ' ikut suhu bilik')
    else:
        pr = p(t, 22.5, 3.7)
        run = pr > 0
        spd = (.85 * math.exp(-pr * 3) + .38 + .04 * math.sin(t * 3)) if run else 0
        vib = 2 * spd * math.sin(t * 80) if run else 0
        put(cv, compressor_doodle(170), 245 + vib, y0 + 215, a=a)
        cx, cy, r = 245, y0 + 400, 52
        d = ImageDraw.Draw(cv, 'RGBA')
        d.arc(R(cx - r, cy - r, cx + r, cy + r), 180, 360, fill=C(INK, a), width=int(5 * S))
        if run: d.arc(R(cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8), 180, 180 + 180 * min(spd, 1), fill=C(BLUE, a), width=int(9 * S))
        ang = math.pi + math.pi * min(spd, 1)
        d.line(R(cx, cy, cx + (r - 12) * math.cos(ang), cy + (r - 12) * math.sin(ang)), fill=C(RED, a), width=int(5 * S))
        d.ellipse(R(cx - 7, cy - 7, cx + 7, cy + 7), fill=C(INK, a))
        text(cv, 'kelajuan', 'K', 26, cx, cy + 22, a)
        ink_path(cv, graph_pts(inv_fn, gx, gy, gw, gh, 2), pr, BLUE, a)
        hl_t = 25.8; note = ('suhu lebih stabil', 'laras kelajuan, ')
    # note line
    ka = eout(p(t, hl_t - .6, .4)) * a
    if ka:
        if kind == 'ni':
            hs, rest = note; ws = tw(hs, 'K', 38); wr = tw(rest, 'K', 38); x0 = 700 - (ws + wr) / 2
            highlight(cv, x0 - 8, y0 + 412, ws + 16, 34, p(t, hl_t, .45), ka, 3)
            text(cv, hs, 'K', 38, x0, y0 + 408, ka, anchor='l'); text(cv, rest, 'K', 38, x0 + ws, y0 + 408, ka, anchor='l')
        else:
            hs, pre = note; ws = tw(hs, 'K', 38); wp = tw(pre, 'K', 38); x0 = 700 - (ws + wp) / 2
            highlight(cv, x0 + wp - 8, y0 + 412, ws + 16, 34, p(t, hl_t, .45), ka, 4)
            text(cv, pre, 'K', 38, x0, y0 + 408, ka, anchor='l'); text(cv, hs, 'K', 38, x0 + wp, y0 + 408, ka, anchor='l')


def s3(cv, t, A, oy):
    dy, a = card(cv, t, 10.9, 960, 230, 540, 250, A, oy, seed=5)
    if a:
        text(cv, 'NON-INVERTER  vs  INVERTER', 'M', 54, 540, 215 + dy, a)
        text(cv, 'cara compressor beroperasi berbeza', 'K', 42, 540, 300 + dy, a * eout(p(t, 14.6, .35)), RED)
    sc, a2 = pop(t, 11.5)
    put(cv, tag(), 920, 395 + oy, sc=sc, a=a2 * A)
    comp_card(cv, t, 420, 'NON-INVERTER', 12.9, A, oy, 6, 'ni')
    comp_card(cv, t, 905, 'INVERTER', 13.3, A, oy, 7, 'inv')


def ni_pow(x): return .12 + .70 / (1 + math.exp(-14 * math.cos(2 * math.pi * x / .24)))
def inv_pow(x): return .30 + .52 * math.exp(-x * 9) + .015 * math.sin(x * 26)


def s4(cv, t, A, oy):
    dy, a = card(cv, t, 26.9, 960, 230, 540, 250, A, oy, seed=9)
    if a:
        text(cv, 'PENGGUNAAN TENAGA', 'M', 68, 540, 215 + dy, a)
        text(cv, 'ikut tempoh penggunaan', 'K', 44, 540, 305 + dy, a * eout(p(t, 27.4, .35)), RED)
    dy, a = card(cv, t, 27.3, 960, 600, 540, 700, A, oy, seed=10, grid=True, tapes=((.5, 0, 3),))
    if a:
        put(cv, tag(), 900, 430 + dy, a=a)
        gx, gy, gw, gh = 130, 470 + dy, 820, 400
        axes(cv, gx, gy, gw, gh, a, 'penggunaan tenaga', 'tempoh penggunaan')
        pr = p(t, 28.0, 3.8)
        ink_path(cv, graph_pts(lambda x: 1 - ni_pow(x), gx, gy, gw, gh, 5), pr, RED, a)
        ink_path(cv, graph_pts(lambda x: 1 - inv_pow(x), gx, gy, gw, gh, 6), pr, BLUE, a)
        for t0, lab, col, x in ((30.0, 'non-inverter', RED, 300), (30.4, 'inverter', BLUE, 620)):
            sc, a3 = pop(t, t0)
            put(cv, label(lab, 'K', 32, bg=WHITE, fg=col), x, 945 + dy, sc=sc, a=a3 * a)
    dy, a = card(cv, t, 29.2, 900, 280, 540, 1210, A, oy, seed=12, tapes=((.06, 0, -20),))
    if a:
        text(cv, 'Teknologi inverter berpotensi', 'P6', 44, 540, 1125 + dy, a)
        text(cv, 'menggunakan tenaga dengan', 'P6', 44, 540, 1195 + dy, a * eout(p(t, 31.0, .3)))
        hl_text(cv, t, 32.8, 'lebih cekap.', 'P8', 52, 540, 1268 + dy, a, .45, seed=7)
    text(cv, '*dalam keadaan penggunaan tertentu. graf ialah ilustrasi.', 'T', 22, 540, 1395 + oy, A * eout(p(t, 27.6, .4)) * .75, WHITE)


def prod_state(t):
    if t < 34.1: return None
    a = eout(p(t, 34.1, .45))
    if t < 39.6:
        y = 830; sc = lerp(.55, 1, eback(p(t, 34.1, .55))) * (1 + .05 * eio(p(t, 34.8, 4.6)))
    elif t < 48.75:
        k = eio(p(t, 39.6, .7)); y = lerp(830, 330, k); sc = lerp(1.05, .62, k)
    elif t < 56.0:
        k = eio(p(t, 48.75, .7)); y = lerp(330, 645, k); sc = lerp(.62, .7, k)
    else:
        k = eio(p(t, 56.0, .7)); y = lerp(645, 720, k); sc = lerp(.7, .78, k)
    y += 4 * math.sin(t * 1.4)
    return y, sc, a


def product(cv, t):
    st = prod_state(t)
    if not st: return
    y, sc, a = st
    im = photo('prod', 940, -2., seed=13, tapes=((.08, 0, -18), (.92, 0, 16)))
    put(cv, im, 540, y, sc=sc, a=a)
    # red hand-drawn circle around the 'inverter' marking (scene 5)
    k = p(t, 37.95, .5); out = 1 - p(t, 39.3, .3)
    if k > 0 and out > 0:
        pw = 940 - 24 - 52
        rx_, ry_ = 26 + 12 + pw * .893 - 470, 26 + 12 + pw * 358 / 847 * .70 - (pw * 358 / 847 + 76) / 2
        cx, cy = 540 + rx_ * sc, y + (ry_ + 14) * sc
        pts = ell_pts(cx, cy, 95 * sc, 42 * sc, 60, -200, -200 + 380 * eio(k))
        d = ImageDraw.Draw(cv, 'RGBA')
        d.line([v * S for xy in pts for v in xy], fill=C(RED, out), width=int(7 * S), joint='curve')
        sc2, a2 = pop(t, 38.3)
        put(cv, label('INVERTER', 'M', 34, bg=WHITE, fg=RED), cx - 40, cy + 150 * sc, sc=sc2, a=a2 * out)
    if 34.1 < t < 39.6:
        text(cv, 'gambar: Coway F-Series Inverter Air Conditioner', 'T', 22, 540, y + 285 * sc, a * (1 - p(t, 39.3, .3)) * .75, WHITE)


def s5(cv, t, A, oy):
    dy, a = card(cv, t, 34.2, 960, 300, 540, 290, A, oy, seed=14)
    if a:
        text(cv, 'PILIHAN UNTUK DIPERTIMBANGKAN', 'T', 28, 540, 185 + dy, a, GREY)
        text(cv, 'COWAY F-SERIES', 'M', 98, 540, 275 + dy, a * eout(p(t, 36.6, .3)), sc=lerp(.8, 1, eback(p(t, 36.6, .4))))
        hl_text(cv, t, 38.0, 'INVERTER AIR CONDITIONER', 'M', 52, 540, 375 + dy, a, .5, seed=9)


def s6(cv, t, A, oy):
    rows = ((40.0, 590, 'hp', 'pilihan kuasa'), (44.1, 830, 'star', 'penarafan tenaga'), (46.5, 1070, 'shield', 'care service'))
    for i, (t0, y, ic, title) in enumerate(rows):
        dy, a = card(cv, t, t0, 900, 200, 540, y, A, oy, seed=20 + i, tapes=((.5, 0, (-1) ** i * 4),))
        if not a: continue
        sc, a2 = pop(t, t0 + .15)
        put(cv, icon_doodle(ic, 120), 180, y + dy, sc=sc, a=a2 * a)
        text(cv, title, 'K', 46, 270, y - 40 + dy, a, RED, anchor='l')
    for t0, lab, x in ((40.85, '1.0HP', 270), (42.45, '1.5HP', 470)):
        sc, a2 = pop(t, t0)
        put(cv, label(lab, 'M', 48), x, 630 + oy, sc=sc, a=a2 * A, anchor='l')
    for t0, lab, y in ((44.9, 'MENGIKUT MODEL', 870), (47.3, 'MENGIKUT PAKEJ', 1110)):
        sc, a2 = pop(t, t0)
        put(cv, label(lab, 'M', 44), 270, y + oy, sc=sc, a=a2 * A, anchor='l')
    text(cv, '*tertakluk pada model & pakej yang dipilih', 'T', 22, 540, 1215 + oy, A * eout(p(t, 44.5, .4)) * .75, WHITE)


def s7(cv, t, A, oy):
    A1 = A * (1 - eio(p(t, 55.65, .35))); oy1 = oy - 40 * eio(p(t, 55.65, .35))
    dy, a = card(cv, t, 48.9, 960, 300, 540, 290, A1, oy1, seed=30)
    if a:
        text(cv, 'JANGAN TENGOK', 'M', 92, 540, 230 + dy, a)
        hl_text(cv, t, 49.8, 'HARGA SAHAJA.', 'M', 92, 540, 345 + dy, a, .5, seed=11)
    dy, a = card(cv, t, 52.1, 860, 450, 540, 1100, A1, oy1, seed=31, tapes=((.5, 0, -3),))
    if a:
        text(cv, 'TENGOK JUGA:', 'M', 56, 540, 945 + dy, a)
        for t0, lab, y in ((52.7, 'teknologi,', 1035), (53.75, 'kecekapan tenaga dan', 1135), (54.85, 'penjagaan jangka panjang.', 1235)):
            k = eout(p(t, t0 - .15, .3)) * a
            put(cv, icon_doodle('box', 70), 185, y + dy, a=k)
            tick(cv, 190, y + dy, 60, p(t, t0, .35), k)
            text(cv, lab, 'K', 48, 240, y + dy, k, anchor='l')
    # CTA
    dy, a = card(cv, t, 56.05, 960, 300, 540, 290, A, oy, seed=32)
    if a:
        text(cv, 'NAK TAHU AIRCOND', 'M', 84, 540, 230 + dy, a)
        hl_text(cv, t, 56.75, 'YANG SESUAI?', 'M', 84, 540, 340 + dy, a, .5, seed=12)
    sc, a2 = pop(t, 57.6)
    if a2:
        pulse = 1 + .035 * math.sin((t - 57.6) * 6)
        put(cv, label('HUBUNGI KAMI', 'M', 84, pad=(40, 14)), 540, 1150 + oy, sc=sc * pulse, a=a2 * A)
        k = p(t, 58.1, .5)
        if k > 0:
            pts = [(930 - 120 * i / 30, 1330 - 110 * (i / 30) ** .6 - 20 * math.sin(i / 30 * 3)) for i in range(31)]
            ink_path(cv, pts, k, YEL, A, 8)
            if k >= 1:
                d = ImageDraw.Draw(cv, 'RGBA')
                ex, ey = pts[-1]
                d.line(R(ex - 4, ey + 34, ex, ey, ex + 34, ey + 10), fill=C(YEL, A), width=int(8 * S), joint='curve')


SC = [(0, 6.25, s1), (6.25, 10.85, s2), (10.85, 26.85, s3), (26.85, 34.0, s4),
      (34.0, 39.6, s5), (39.6, 48.75, s6), (48.75, 99, s7)]


def frame(t):
    cv = BG.copy()
    for a, b, fn in SC:
        if a <= t < b:
            x = eio(p(t, b - .3, .3))
            fn(cv, t, 1 - x, -40 * x)
    product(cv, t)
    captions(cv, t)
    return cv.reduce(2)


if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            frame(float(ts)).save(HERE + f'v2_{float(ts):05.2f}.png')
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3])
        N = int(round(DUR * FPS)); a, b = i * N // n, (i + 1) * N // n
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                               '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                               '-pix_fmt', 'yuv420p', HERE + f'v2seg{i}.mp4'], stdin=subprocess.PIPE)
        for f in range(a, b): ff.stdin.write(frame(f / FPS).tobytes())
        ff.stdin.close(); ff.wait()
