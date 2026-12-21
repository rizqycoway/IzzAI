import sys, math, subprocess, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = '/tmp/claude-0/s/806181289798/scratchpad'
U = '/root/.claude/uploads/8e61b5ef-bdc6-5271-b165-b27d4ed77b28'
SRC = f'{U}/a9ddbd7e-4615.mp4'
PROD = f'{U}/2c8ebdc5-image.png'
FONT = f'{S}/fonts/Montserrat.ttf'
W, H, FPS = 1080, 1920, 30
T0 = float(sys.argv[1]) if len(sys.argv) > 1 else 0
T1 = float(sys.argv[2]) if len(sys.argv) > 2 else 39.8
OUT = sys.argv[3] if len(sys.argv) > 3 else f'{S}/video_noaudio.mp4'

YEL = (255, 210, 31); NAVY = (10, 27, 70); DARK = (12, 22, 52)
CYAN = (30, 155, 232); WHITE = (255, 255, 255); GREEN = (34, 197, 94)
RED = (239, 68, 68); ORANGE = (249, 140, 30)

# ---------- easing ----------
def clamp(x, a=0, b=1): return max(a, min(b, x))
def prog(t, a, d): return clamp((t - a) / d)
def eo(x): return 1 - (1 - x) ** 3
def eio(x): return 0.5 - 0.5 * math.cos(math.pi * x)
def eback(x, s=1.9):
    x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2

# ---------- fonts / text sprites (drawn 2x, downsampled) ----------
@functools.lru_cache(None)
def font(size, weight=b'Black'):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_name(weight); return f

def down(im):
    return im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)

def to_np(im):
    return np.asarray(im.convert('RGBA')).astype(np.float32) / 255.0

@functools.lru_cache(None)
def headline(text, size=150, fill=YEL, stroke=16, rot=0.0, shadow=14):
    s2 = size * 2; f = font(s2)
    lines = text.split('\n'); st = stroke * 2
    boxes = [f.getbbox(l, stroke_width=st) for l in lines]
    lw = max(b[2] - b[0] for b in boxes); lh = int(s2 * 1.0)
    pad = st + shadow * 2 + 20
    im = Image.new('RGBA', (lw + pad * 2, lh * len(lines) + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, (l, b) in enumerate(zip(lines, boxes)):
        x = pad + (lw - (b[2] - b[0])) / 2 - b[0]; y = pad + i * lh - b[1] + (lh - (b[3]-b[1]))/2
        d.text((x + shadow * 2, y + shadow * 2), l, font=f, fill=(5, 12, 35, 200), stroke_width=st, stroke_fill=(5, 12, 35, 200))
    for i, (l, b) in enumerate(zip(lines, boxes)):
        x = pad + (lw - (b[2] - b[0])) / 2 - b[0]; y = pad + i * lh - b[1] + (lh - (b[3]-b[1]))/2
        d.text((x, y), l, font=f, fill=fill, stroke_width=st, stroke_fill=DARK)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return to_np(down(im))

def rrect(d, box, r, fill, outline=None, width=0):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)

@functools.lru_cache(None)
def pill(text, bg=CYAN, fg=WHITE, size=44, padx=46, pady=22, outline=None):
    f = font(size * 2, b'ExtraBold'); b = f.getbbox(text)
    tw, th = b[2] - b[0], b[3] - b[1]
    w, h = tw + padx * 4, th + pady * 4; m = 24
    im = Image.new('RGBA', (w + m * 2, h + m * 2 + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rrect(d, (m, m + 12, m + w, m + h + 12), h // 2, (0, 0, 0, 90))
    im = im.filter(ImageFilter.GaussianBlur(8)); d = ImageDraw.Draw(im)
    rrect(d, (m, m, m + w, m + h), h // 2, bg, outline, 8 if outline else 0)
    d.text((m + (w - tw) / 2 - b[0], m + (h - th) / 2 - b[1]), text, font=f, fill=fg)
    return to_np(down(im))

# ----- caption chunk: white words w/ dark outline, *word* in yellow box -----
@functools.lru_cache(None)
def caption(text, size=74):
    f = font(size * 2); sp = int(size * 0.55); st = 14
    parts = []
    for tok in text.split(' '):
        hl = tok.startswith('*'); tok = tok.strip('*')
        b = f.getbbox(tok, stroke_width=st); parts.append((tok, hl, b))
    padx, pady = 28, 14
    widths = [(b[2] - b[0]) + (padx * 2 if hl else 0) for _, hl, b in parts]
    tw = sum(widths) + sp * (len(parts) - 1); hh = int(size * 2 * 1.25)
    m = 40; im = Image.new('RGBA', (tw + m * 2, hh + m * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = m; cy = m + hh / 2
    ref = f.getbbox('HAMP', stroke_width=st); th = ref[3] - ref[1]
    for (tok, hl, b), w in zip(parts, widths):
        if hl:
            rrect(d, (x, cy - th / 2 - pady * 2 - 4, x + w, cy + th / 2 + pady * 2 + 4), 22, YEL, DARK, 10)
            d.text((x + padx - b[0], cy - th / 2 - ref[1]), tok, font=f, fill=DARK)
        else:
            d.text((x + 6, cy - th / 2 - ref[1] + 8), tok, font=f, fill=(5, 12, 35, 160), stroke_width=st, stroke_fill=(5, 12, 35, 160))
            d.text((x - b[0], cy - th / 2 - ref[1]), tok, font=f, fill=WHITE, stroke_width=st, stroke_fill=DARK)
        x += w + sp
    return to_np(down(im))

# ---------- icons ----------
def icon_img(kind, size=96):
    s = size * 4; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bg = {'check': GREEN, 'family': CYAN, 'star': CYAN, 'leaf': GREEN, 'shield': CYAN,
          'hot': RED, 'cold': CYAN, 'drop': (90, 110, 140)}[kind]
    d.ellipse((0, 0, s - 1, s - 1), fill=bg)
    c = s / 2; w = WHITE; L = s // 14
    if kind == 'check':
        d.line([(s * .27, s * .52), (s * .44, s * .68), (s * .74, s * .35)], fill=w, width=L, joint='curve')
        for p in [(s * .27, s * .52), (s * .44, s * .68), (s * .74, s * .35)]:
            d.ellipse((p[0] - L / 2, p[1] - L / 2, p[0] + L / 2, p[1] + L / 2), fill=w)
    elif kind == 'family':
        for dx, r, bw in [(-0.2, .09, .15), (0.2, .09, .15), (0, .07, .12)]:
            x = c + dx * s; hy = c - s * (.13 if dx else .02)
            d.ellipse((x - r * s, hy - r * s, x + r * s, hy + r * s), fill=w)
            by = hy + r * s + s * .03
            d.rounded_rectangle((x - bw * s, by, x + bw * s, by + s * (.25 if dx else .18)), int(s * .08), fill=w)
    elif kind == 'star':
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5; r = s * (.32 if i % 2 == 0 else .14)
            pts.append((c + r * math.cos(a), c + r * math.sin(a)))
        d.polygon(pts, fill=w)
    elif kind == 'leaf':
        lf = Image.new('RGBA', (s, s), (0, 0, 0, 0)); ld = ImageDraw.Draw(lf)
        ld.ellipse((s * .33, s * .2, s * .67, s * .8), fill=w)
        ld.line([(s * .5, s * .3), (s * .5, s * .88)], fill=bg, width=L // 2)
        lf = lf.rotate(-35, resample=Image.BICUBIC, center=(c, c))
        im.alpha_composite(lf)
    elif kind == 'shield':
        d.polygon([(c, s * .18), (s * .76, s * .3), (s * .72, s * .58), (c, s * .84), (s * .28, s * .58), (s * .24, s * .3)], fill=w)
        d.line([(s * .37, s * .5), (s * .47, s * .6), (s * .64, s * .4)], fill=bg, width=L, joint='curve')
    elif kind in ('hot', 'cold', 'drop'):
        d.ellipse((s * .33, s * .4, s * .67, s * .74), fill=w)
        d.polygon([(c, s * .18), (s * .35, s * .52), (s * .65, s * .52)], fill=w)
        if kind == 'hot':
            for dx in (-.12, 0, .12):
                pass
    return im.resize((size, size), Image.LANCZOS)

@functools.lru_cache(None)
def card(text, icon, bg=WHITE, fg=DARK, w=820, h=150, check=True, size=48):
    s = 2; im = Image.new('RGBA', ((w + 60) * s, (h + 60) * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rrect(d, (30 * s, 42 * s, (30 + w) * s, (42 + h) * s), 34 * s, (0, 0, 0, 110))
    im = im.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(im)
    rrect(d, (30 * s, 30 * s, (30 + w) * s, (30 + h) * s), 34 * s, bg)
    ic = icon_img(icon, 96 * s // 1); im.alpha_composite(ic, (int(30 * s + 26 * s), int((30 + h / 2) * s - ic.height / 2)))
    f = font(size * s, b'Black'); lines = text.split('\n'); lh = size * s * 1.15
    tx0 = (30 + 26 + 96 + 26) * s; tx1 = (30 + w - (110 if check else 30)) * s
    y0 = (30 + h / 2) * s - lh * len(lines) / 2
    for i, l in enumerate(lines):
        b = f.getbbox(l); d.text((tx0 + (tx1 - tx0 - (b[2] - b[0])) / 2 - b[0], y0 + i * lh + (lh - (b[3]-b[1]))/2 - b[1]), l, font=f, fill=fg)
    return to_np(down(im))

@functools.lru_cache(None)
def check_icon(size=84): return to_np(icon_img('check', size))

# ---------- product still ----------
@functools.lru_cache(None)
def product_card(w=640, h=860):
    p0 = Image.open(PROD).convert('RGBA'); p = Image.new('RGB', p0.size, WHITE); p.paste(p0, mask=p0.split()[3]); a = np.asarray(p).astype(int)
    m = (np.abs(a - 255).sum(2) > 30); ys, xs = np.where(m)
    p = p.crop((xs.min() - 30, ys.min() - 30, xs.max() + 30, ys.max() + 30))
    s = 2; im = Image.new('RGBA', ((w + 80) * s, (h + 80) * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rrect(d, (40 * s, 56 * s, (40 + w) * s, (56 + h) * s), 48 * s, (0, 0, 0, 120))
    im = im.filter(ImageFilter.GaussianBlur(20)); d = ImageDraw.Draw(im)
    rrect(d, (40 * s, 40 * s, (40 + w) * s, (40 + h) * s), 48 * s, WHITE)
    sc = min((w - 60) * s / p.width, (h - 60) * s / p.height)
    pp = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    im.paste(pp, (int((40 + w / 2) * s - pp.width / 2), int((40 + h / 2) * s - pp.height / 2)))
    return to_np(down(im))

# ---------- infographic background ----------
def make_bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    top = np.array([8, 26, 78]) / 255; bot = np.array([30, 80, 190]) / 255
    g = top + (bot - top) * (y ** 0.9)[..., None]
    g = g * np.ones((1, W, 1))
    r = np.sqrt((x - 0.5) ** 2 + ((y - 0.55) * 0.6) ** 2)
    g += (np.clip(0.45 - r, 0, 1) * 0.35)[..., None] * np.array([0.3, 0.5, 1.0])
    im = Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    dots = Image.new('RGBA', (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(dots)
    for yy in range(0, H * 2, 64):
        for xx in range(0, W * 2, 64):
            d.ellipse((xx + 30, yy + 30, xx + 36, yy + 36), fill=(120, 200, 255, 40))
    im.alpha_composite(down(dots))
    return np.asarray(im.convert('RGB')).astype(np.float32) / 255
BG = make_bg()

# ---------- compositing ----------
def blit(canvas, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    h, w = spr.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
    M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]]) @ M.T
    x0 = int(max(0, math.floor(corners[:, 0].min()) - 2)); x1 = int(min(W, math.ceil(corners[:, 0].max()) + 2))
    y0 = int(max(0, math.floor(corners[:, 1].min()) - 2)); y1 = int(min(H, math.ceil(corners[:, 1].max()) + 2))
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    flags = cv2.INTER_AREA if scale < 0.7 else cv2.INTER_LINEAR
    if scale < 0.7:  # pre-shrink for quality
        k = scale / 1.0
        spr = cv2.resize(spr, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA)
        return blit(canvas, spr, cx, cy, 1.0, alpha, rot)
    reg = cv2.warpAffine(spr, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = reg[..., 3:4] * alpha
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - a) + reg[..., :3] * a

SUBLINE = 1650  # burned-in subtitles below this line: always cropped out
BASE = H / SUBLINE

def footage(src, cx, cy, s, punch=1.0):
    k = BASE * s * punch
    ww, hh = W / k, H / k
    cx = clamp(cx * W, ww / 2, W - ww / 2); cy = clamp(cy * H, hh / 2, SUBLINE - hh / 2)
    M = np.array([[k, 0, W / 2 - k * cx], [0, k, H / 2 - k * cy]], np.float32)
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def crop_live(src, cx, cy, side, out_w, out_h):
    sc = out_w / side
    M = np.array([[sc, 0, out_w / 2 - sc * cx * W], [0, sc, out_h / 2 - sc * cy * H]], np.float32)
    return cv2.warpAffine(src, M, (out_w, out_h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)

@functools.lru_cache(None)
def round_mask(w, h, r, circle=False):
    im = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(im)
    if circle: d.ellipse((0, 0, w * 2 - 1, h * 2 - 1), fill=255)
    else: d.rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), r * 2, fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32)[..., None] / 255

def framed(img, r, border, bcol, circle=False):
    h, w = img.shape[:2]; B = border; sh = 26
    out = np.zeros((h + 2 * B + 2 * sh, w + 2 * B + 2 * sh, 4), np.float32)
    # shadow
    m_out = round_mask(w + 2 * B, h + 2 * B, r + B, circle)
    shadow = np.zeros(out.shape[:2], np.float32)
    shadow[sh + 14:sh + 14 + h + 2 * B, sh:sh + w + 2 * B] = m_out[..., 0]
    shadow = cv2.GaussianBlur(shadow, (0, 0), 12) * 0.5
    out[..., 3] = shadow
    reg = out[sh:sh + h + 2 * B, sh:sh + w + 2 * B]
    reg[..., :3] = reg[..., :3] * (1 - m_out) + np.array(bcol, np.float32) / 255 * m_out
    reg[..., 3:4] = np.maximum(reg[..., 3:4], m_out)
    m_in = round_mask(w, h, r, circle)
    inner = reg[B:B + h, B:B + w]
    inner[..., :3] = inner[..., :3] * (1 - m_in) + img * m_in
    return out

# ---------- scene plan ----------
CAPS = [  # (start, end, chunk)
    (1.55, 2.45, 'KAU TENGAH *CARI*'), (2.45, 3.4, '*PENAPIS AIR*'), (3.4, 4.35, 'YANG *PRACTICAL*'), (4.35, 5.45, 'DAN *SESUAI* UNTUK'),
    (12.5, 13.45, 'REKA *BENTUKNYA*'), (13.45, 14.3, '*ELEGANT*'), (14.3, 15.3, 'SESUAI UNTUK'), (15.3, 16.45, '*DAPUR MODERN*'),
    (24.0, 24.75, '*MENARIKNYA*'), (24.75, 26.0, 'ADA *ECO MODE*'),
    (26.0, 26.9, 'MEMBANTU'), (26.9, 27.8, '*MENJIMATKAN*'), (27.8, 28.95, 'PENGGUNAAN *TENAGA*'),
    (36.0, 36.8, '*HUBUNGI* SAYA'), (36.8, 37.5, '*SEKARANG*'), (37.5, 38.4, 'SAYA SEDIA'), (38.4, 39.8, '*MEMBANTU* KORANG'),
]
CAP_Y = 1320

def draw_caption(cv, t):
    for a, b, txt in CAPS:
        if a <= t < b:
            p = prog(t, a, 0.16)
            blit(cv, caption(txt), W / 2, CAP_Y + (1 - eo(p)) * 30, 0.85 + 0.15 * eback(p), clamp(p * 1.6))

# camera keyframes per footage segment: (t0, t1, (cx,cy,s) start, end)
CAM = [
    (0.0, 1.5, (0.40, 0.45, 1.00), (0.40, 0.36, 1.18)),
    (1.5, 5.5, (0.48, 0.40, 1.00), (0.48, 0.36, 1.10)),
    (7.4, 8.0, (0.48, 0.40, 1.12), (0.48, 0.40, 1.05)),
    (8.0, 10.7, (0.50, 0.45, 1.00), (0.55, 0.42, 1.08)),
    (12.4, 14.3, (0.45, 0.40, 1.10), (0.45, 0.38, 1.18)),
    (14.3, 16.5, (0.80, 0.62, 1.75), (0.80, 0.60, 1.95)),
    (21.4, 24.0, (0.55, 0.45, 1.05), (0.55, 0.50, 1.22)),
    (24.0, 26.0, (0.45, 0.40, 1.02), (0.45, 0.38, 1.12)),
    (26.0, 28.25, (0.58, 0.42, 1.10), (0.62, 0.40, 1.32)),
    (28.25, 29.0, (0.45, 0.40, 1.10), (0.45, 0.40, 1.14)),
    (32.0, 36.0, (0.48, 0.45, 1.00), (0.48, 0.40, 1.12)),
    (36.0, 39.9, (0.45, 0.38, 1.10), (0.45, 0.34, 1.30)),
]
CUTS = [1.5, 5.5, 7.4, 9.5 + 1.2, 12.4, 14.3, 16.5, 21.4, 24.0, 26.0, 28.25, 29.0, 32.0, 36.0]

def cam_frame(src, t):
    for a, b, p0, p1 in CAM:
        if a <= t < b:
            u = eio(prog(t, a, b - a))
            cx, cy, s = [p0[i] + (p1[i] - p0[i]) * u for i in range(3)]
            pu = prog(t, a, 0.28); punch = 1 + 0.09 * (1 - eo(pu))
            return footage(src, cx, cy, s, punch)
    return None

def card_in(cv, spr, x, y, t, ta, from_right=True):
    if t < ta: return
    p = prog(t, ta, 0.42)
    dx = (1 - eback(p, 1.4)) * (420 if from_right else 0)
    blit(cv, spr, x + dx, y, 1.0, clamp(p * 2.5))

def check_pop(cv, x, y, t, ta):
    if t < ta: return
    p = prog(t, ta, 0.35); blit(cv, check_icon(), x, y, max(0.01, eback(p, 2.4)), clamp(p * 3))

def live_circle(cv, src, t, ta, face, side=420, d=300, y=1500):
    p = prog(t, ta, 0.45)
    img = crop_live(src, face[0], face[1] + 0.03, side, d, d)
    spr = framed(img, d // 2, 9, YEL, circle=True)
    blit(cv, spr, W / 2, y + (1 - eo(p)) * 80, 0.6 + 0.4 * eback(p, 1.6), clamp(p * 2))

def live_inset(cv, src, t, ta, cx, cy, side_w, w=470, h=640, y=1440):
    p = prog(t, ta, 0.5)
    sc = w / side_w
    M = np.array([[sc, 0, w / 2 - sc * cx * W], [0, sc, h / 2 - sc * cy * H]], np.float32)
    img = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
    spr = framed(img, 44, 10, WHITE)
    blit(cv, spr, W / 2, y + (1 - eo(p)) * 160, 0.8 + 0.2 * eo(p), clamp(p * 2))

def compose(src, t):
    cv = cam_frame(src, t)
    # ---------- 0 - 1.5 HOOK ----------
    if t < 1.5:
        p = prog(t, 0.12, 0.45)
        blit(cv, headline('CARI\nPENAPIS AIR?', 140, rot=4), W / 2, 1150, max(0.01, eback(p, 1.7)), clamp(p * 3))
        p2 = prog(t, 0.55, 0.35)
        blit(cv, pill('COWAY NEO PLUS', size=46), W / 2, 1420 + (1 - eo(p2)) * 40, 1, clamp(p2 * 2))
    # ---------- 5.5 - 7.4 infographic: practical / seisi keluarga ----------
    elif 5.5 <= t < 7.4:
        cv = BG.copy()
        p = prog(t, 5.5, 0.35)
        blit(cv, pill('SESUAI UNTUK', bg=YEL, fg=DARK, size=46), W / 2, 330 - (1 - eo(p)) * 60, 1, clamp(p * 2))
        card_in(cv, card('PRACTICAL', 'star'), W / 2, 520, t, 5.6)
        check_pop(cv, W / 2 + 330, 520, t, 5.85)
        card_in(cv, card('SEISI KELUARGA', 'family'), W / 2, 700, t, 6.05)
        check_pop(cv, W / 2 + 330, 700, t, 6.3)
        live_circle(cv, src, t, 5.6, (0.48, 0.21), side=430, d=320, y=1360)
    # ---------- 7.4 - 10.7 footage, label ----------
    elif 7.4 <= t < 10.7:
        if t >= 9.5:
            p = prog(t, 9.55, 0.3)
            blit(cv, caption('*KENALKAN* INILAH'), W / 2, CAP_Y + (1 - eo(p)) * 30, 0.85 + 0.15 * eback(p), clamp(p * 1.6))
    # ---------- 10.7 - 12.4 product reveal ----------
    elif 10.7 <= t < 12.4:
        cv = BG.copy()
        p = prog(t, 10.7, 0.5); z = 1 + 0.04 * prog(t, 10.7, 1.7)
        blit(cv, pill('COWAY', size=44), W / 2, 250 - (1 - eo(p)) * 60, 1, clamp(p * 2))
        blit(cv, product_card(), W / 2, 800 + (1 - eo(p)) * 200, (0.85 + 0.15 * eo(p)) * z, clamp(p * 2))
        p2 = prog(t, 11.0, 0.4)
        blit(cv, headline('NEO PLUS', 130, rot=3), W / 2, 1330, max(0.01, eback(p2, 1.8)), clamp(p2 * 3))
    # ---------- 16.5 - 21.4 3 pilihan suhu ----------
    elif 16.5 <= t < 21.4:
        cv = BG.copy()
        p = prog(t, 16.5, 0.35)
        blit(cv, pill('3 PILIHAN SUHU AIR', bg=YEL, fg=DARK, size=46), W / 2, 300 - (1 - eo(p)) * 60, 1, clamp(p * 2))
        card_in(cv, card('PANAS', 'hot', w=760, h=128, size=50), W / 2, 470, t, 18.3)
        check_pop(cv, W / 2 + 300, 470, t, 18.5)
        card_in(cv, card('SEJUK', 'cold', w=760, h=128, size=50), W / 2, 630, t, 19.15)
        check_pop(cv, W / 2 + 300, 630, t, 19.35)
        card_in(cv, card('SUHU BIASA', 'drop', w=760, h=128, size=50), W / 2, 790, t, 19.9)
        check_pop(cv, W / 2 + 300, 790, t, 20.1)
        if t < 17.3:
            live_inset(cv, src, t, 16.55, 0.45, 0.40, 860)
        else:
            live_inset(cv, src, t, 16.55, 0.50, 0.42, 760)
    # ---------- 21.4 - 24 memang mudah ----------
    elif 21.4 <= t < 24.0:
        p = prog(t, 21.5, 0.4)
        blit(cv, headline('MEMANG\nMUDAH!', 150, rot=-4), W / 2, 1180, max(0.01, eback(p, 1.8)), clamp(p * 3))
    # ---------- 26 - 28.25 eco close up label ----------
    elif 26.0 <= t < 28.25:
        p = prog(t, 26.15, 0.35)
        blit(cv, pill('ECO MODE', bg=GREEN, size=50, outline=WHITE), W / 2, 330 + (1 - eo(p)) * -50, max(0.01, eback(p, 1.6)), clamp(p * 2))
    # ---------- 29 - 32 ciri-ciri ----------
    elif 29.0 <= t < 32.0:
        cv = BG.copy()
        p = prog(t, 29.0, 0.35)
        blit(cv, pill('CIRI-CIRI MENARIK', bg=YEL, fg=DARK, size=46), W / 2, 300 - (1 - eo(p)) * 60, 1, clamp(p * 2))
        card_in(cv, card('ECO MODE\nJIMAT TENAGA', 'leaf', h=170, size=46), W / 2, 500, t, 29.05)
        check_pop(cv, W / 2 + 330, 500, t, 29.3)
        card_in(cv, card('KESELAMATAN\nKANAK-KANAK', 'shield', h=170, size=46), W / 2, 700, t, 29.75)
        check_pop(cv, W / 2 + 330, 700, t, 30.0)
        live_circle(cv, src, t, 29.1, (0.36, 0.22), side=430, d=320, y=1360)
    # ---------- 32 - 36 nak tahu ----------
    elif 32.0 <= t < 36.0:
        p = prog(t, 32.9, 0.45)
        blit(cv, headline('NAK TAHU\nLEBIH LANJUT?', 120, rot=-3), W / 2, 1180, max(0.01, eback(p, 1.7)), clamp(p * 3))
        p2 = prog(t, 34.2, 0.35)
        blit(cv, pill('COWAY NEO PLUS', size=46), W / 2, 1420 + (1 - eo(p2)) * 40, max(0.01, eback(p2, 1.5)), clamp(p2 * 2))
    # ---------- 36 - end CTA ----------
    elif t >= 36.0:
        p = prog(t, 36.9, 0.4)
        pulse = 1 + 0.035 * math.sin(max(0, t - 37.4) * 2 * math.pi * 1.6) * (t > 37.3)
        blit(cv, pill('HUBUNGI SAYA SEKARANG!', bg=YEL, fg=DARK, size=44, outline=DARK), W / 2, 1490 + (1 - eo(p)) * 60, max(0.01, eback(p, 1.5)) * pulse, clamp(p * 2))
    draw_caption(cv, t)
    return cv

# ---------- render ----------
def main():
    n0, n1 = int(round(T0 * FPS)), int(round(T1 * FPS))
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(T0), '-i', SRC, '-frames:v', str(n1 - n0),
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
    for i in range(n0, n1):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        src = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
        t = i / FPS
        cv = compose(src, t)
        enc.stdin.write((np.clip(cv, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        if i % 60 == 0: print('t', round(t, 1), flush=True)
    enc.stdin.close(); enc.wait()

if __name__ == '__main__':
    if len(sys.argv) > 4 and sys.argv[4] == 'stills':
        times = [float(x) for x in sys.argv[5:]]
        for tt in times:
            out = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(tt), '-i', SRC, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
            src = np.frombuffer(out, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
            cv = compose(src, tt)
            Image.fromarray((np.clip(cv, 0, 1) * 255).astype(np.uint8)).resize((360, 640), Image.LANCZOS).save(f'{S}/st_{tt}.png')
    else:
        main()
