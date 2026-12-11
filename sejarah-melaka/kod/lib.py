"""Shared drawing helpers: cairo frame canvas, PIL-built paper cut-out sprites (made at 2x, drawn at 0.5)."""
import math, json, os, random
import numpy as np, cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
F = {k: os.path.join(HERE, 'fonts', v) for k, v in dict(
    anton='Anton.ttf', oswald='Oswald.ttf', elite='SpecialElite.ttf', salt='RockSalt.ttf', slab='RobotoSlab.ttf').items()}

INK = (29, 22, 17); BROWN = (107, 68, 35); DBROWN = (62, 42, 26); MUST = (214, 160, 30)
RED = (170, 38, 30); CREAM = (243, 232, 204); PAPER = (234, 217, 178); OLIVE = (112, 104, 62)
WATER = (128, 146, 134); SEA = (203, 192, 156); LAND = (238, 224, 186)


# ---------- easing ----------
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def eio(x): x = clamp(x); return 4 * x * x * x if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def ein(x): x = clamp(x); return x ** 3
def eback(x, s=1.4):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, p): return a + (b - a) * p
def window(t, t_in, t_out, d_in=0.45, d_out=0.4):
    """(p_in, p_out) eased: p_in 0->1 over [t_in, t_in+d_in], p_out 0->1 over [t_out-d_out, t_out]."""
    return eout(prog(t, t_in, t_in + d_in)), ein(prog(t, t_out - d_out, t_out))


# ---------- PIL <-> cairo ----------
def pil2surf(im):
    im = im.convert('RGBA'); w, h = im.size
    a = np.asarray(im).astype(np.uint16)
    al = a[..., 3:4]
    pm = ((a[..., :3] * al + 127) // 255).astype(np.uint8)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    buf = np.ndarray((h, s.get_stride() // 4, 4), np.uint8, buffer=s.get_data())
    buf[:, :w, 0] = pm[..., 2]; buf[:, :w, 1] = pm[..., 1]; buf[:, :w, 2] = pm[..., 0]; buf[:, :w, 3] = a[..., 3]
    s.mark_dirty()
    return s


def surf2pil(s):
    s.flush(); w, h = s.get_width(), s.get_height()
    buf = np.ndarray((h, s.get_stride() // 4, 4), np.uint8, buffer=s.get_data())[:, :w]
    a = buf[..., 3:4].astype(np.uint16)
    rgb = np.where(a > 0, (buf[..., [2, 1, 0]].astype(np.uint16) * 255 + a // 2) // np.maximum(a, 1), 0).clip(0, 255)
    return Image.fromarray(np.dstack([rgb.astype(np.uint8), buf[..., 3]]), 'RGBA')


class Spr:
    """A sprite: PIL RGBA made at k x resolution, drawn scaled by 1/k."""
    def __init__(self, im, k=2.0):
        self.im = im; self.k = k; self.s = pil2surf(im)
        self.w = im.width / k; self.h = im.height / k


def put(ctx, spr, cx, cy, scale=1.0, rot=0.0, alpha=1.0, ax=0.5, ay=0.5):
    if alpha <= 0.003 or scale <= 0.001: return
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(scale / spr.k, scale / spr.k)
    ctx.translate(-ax * spr.im.width, -ay * spr.im.height)
    ctx.set_source_surface(spr.s, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(min(1.0, alpha)); ctx.restore()


def cairo_draw(w, h, fn):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(w), int(h)); c = cairo.Context(s)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    fn(c); return surf2pil(s)


def rgb(c, a=None):
    c = tuple(v / 255 for v in c); return c if a is None else c + (a,)


# ---------- fonts / text ----------
_fc = {}
def font(name, size, wght=None):
    key = (name, size, wght)
    if key not in _fc:
        f = ImageFont.truetype(F[name], size)
        if wght is not None:
            try: f.set_variation_by_axes([wght])
            except Exception: pass
        _fc[key] = f
    return _fc[key]


def text_im(txt, fname, size, fill, wght=None, stroke=0, stroke_fill=None, spacing=0):
    f = font(fname, size, wght)
    d = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    if spacing:
        widths = [d.textlength(ch, font=f) + spacing for ch in txt]
        tw = int(sum(widths) - spacing + 2 * stroke + 4)
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    w = (tw if spacing else bb[2] - bb[0]) + 8; h = bb[3] - bb[1] + 8
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    if spacing:
        x = 4 - bb[0]
        for ch, cw in zip(txt, widths):
            dr.text((x, 4 - bb[1]), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill); x += cw
    else:
        dr.text((4 - bb[0], 4 - bb[1]), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im


def wrap(txt, fname, size, maxw, wght=None):
    f = font(fname, size, wght); d = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    lines, cur = [], ''
    for wd in txt.split():
        nx = (cur + ' ' + wd).strip()
        if d.textlength(nx, font=f) <= maxw or not cur: cur = nx
        else: lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines


# ---------- paper ----------
def noise(w, h, scale, seed):
    r = np.random.default_rng(seed)
    sw, sh = max(2, int(w / scale)), max(2, int(h / scale))
    n = Image.fromarray((r.random((sh, sw)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(n).astype(np.float32) / 255


def paper_tex(w, h, seed, strength=1.0):
    """multiplicative texture ~1.0 around, as float array (h,w)"""
    r = np.random.default_rng(seed)
    t = 1 - strength * (0.06 * noise(w, h, 90, seed) + 0.05 * noise(w, h, 18, seed + 1) + 0.05 * r.random((h, w)))
    return t


def texturize(im, seed, strength=1.0):
    a = np.asarray(im).astype(np.float32)
    t = paper_tex(im.width, im.height, seed, strength)[..., None]
    a[..., :3] *= t
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')


def add_shadow(im, off=(6, 9), blur=9, alpha=0.38, pad=None):
    pad = pad or (blur * 2 + max(abs(off[0]), abs(off[1])))
    w, h = im.size
    out = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('L', out.size, 0); sh.paste(im.getchannel('A'), (pad + off[0], pad + off[1]))
    sh = sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha))
    out.paste(Image.new('RGBA', out.size, (40, 25, 12, 255)), (0, 0), sh)
    out.alpha_composite(im, (pad, pad))
    return out


def torn_poly(w, h, seed, jag=5, step=9, m=0):
    r = random.Random(seed); pts = []
    def j(): return r.uniform(-jag, jag)
    x = m
    while x < w - m: pts.append((x, m + abs(j()) * 0.7)); x += step * r.uniform(0.6, 1.3)
    y = m
    while y < h - m: pts.append((w - m - abs(j()), y)); y += step * r.uniform(0.6, 1.3)
    x = w - m
    while x > m: pts.append((x, h - m - abs(j()) * 0.7)); x -= step * r.uniform(0.6, 1.3)
    y = h - m
    while y > m: pts.append((m + abs(j()), y)); y -= step * r.uniform(0.6, 1.3)
    return pts


def torn_strip(w, h, fill, seed, jag=7, tex=1.0, edge=True):
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon(torn_poly(w, h, seed, jag), fill=fill + (255,))
    if edge:  # light fibrous rim along torn edge
        rim = Image.new('RGBA', im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(rim)
        dr.polygon(torn_poly(w, h, seed, jag), outline=(255, 248, 230, 110), width=3)
        im.alpha_composite(rim)
    return texturize(im, seed, tex)


def label(txt, fname, size, fg, bg, seed, padx=34, pady=18, wght=None, jag=7, shadow=True, spacing=0):
    t = text_im(txt, fname, size, fg, wght, spacing=spacing)
    im = torn_strip(t.width + 2 * padx, t.height + 2 * pady, bg, seed, jag)
    im.alpha_composite(t, (padx, pady))
    return add_shadow(im) if shadow else im


def stamp(lines, color=RED, sizes=(120,), seed=3, fname='anton', box=True):
    ims = [text_im(l, fname, sizes[min(i, len(sizes) - 1)], color + (255,)) for i, l in enumerate(lines)]
    tw = max(i.width for i in ims); th = sum(i.height for i in ims) + 10 * (len(ims) - 1)
    pad = 46; w, h = tw + 2 * pad, th + 2 * pad
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if box:
        d.rounded_rectangle((8, 8, w - 8, h - 8), 26, outline=color + (255,), width=10)
        d.rounded_rectangle((26, 26, w - 26, h - 26), 16, outline=color + (255,), width=4)
    y = pad
    for i in ims: im.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height + 10
    # grunge: knock out speckles
    n = noise(w, h, 5, seed) * 0.55 + noise(w, h, 40, seed + 9) * 0.45
    a = np.asarray(im.getchannel('A')).astype(np.float32) * np.clip((n - 0.18) * 3.2, 0, 1) * 0.92
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im


def tape(w=150, h=46, seed=1, color=(222, 196, 120)):
    im = torn_strip(w, h, color, seed, jag=4, tex=0.5, edge=False)
    a = np.asarray(im.getchannel('A')).astype(np.float32) * 0.78
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im


def note(lines_txt, w, size=34, seed=5, bg=(247, 236, 200), tag=None, tag_color=RED, fname='elite', fg=INK, lined=True):
    lines = []
    for para in lines_txt.split('\n'): lines += wrap(para, fname, size, w - 70)
    lh = int(size * 1.32)
    top = 40 + (int(size * 1.6) if tag else 0)
    h = top + lh * len(lines) + 34
    im = torn_strip(w, h, bg, seed, jag=3)
    d = ImageDraw.Draw(im)
    if lined:
        for i in range(len(lines)):
            y = top + lh * (i + 1) - 6
            d.line((24, y, w - 24, y), fill=(160, 140, 110, 90), width=2)
    if tag:
        tg = text_im(tag, 'anton', int(size * 1.05), tag_color + (255,), spacing=3)
        im.alpha_composite(tg, (32, 26))
    f = font(fname, size)
    for i, l in enumerate(lines):
        d.text((36, top + lh * i), l, font=f, fill=fg + (255,))
    tp = tape(140, 42, seed + 7)
    im2 = Image.new('RGBA', (w, h + 22), (0, 0, 0, 0)); im2.alpha_composite(im, (0, 22))
    tp = tp.rotate(r_ang(seed), expand=True, resample=Image.BICUBIC)
    im2.alpha_composite(tp, ((w - tp.width) // 2, 0))
    return add_shadow(im2)


def r_ang(seed): return random.Random(seed).uniform(-6, 6)


def warm(im, amt=0.35, contrast=1.0):
    im = im.convert('RGB')
    g = ImageOps.grayscale(im)
    sep = ImageOps.colorize(g, (40, 26, 14), (246, 230, 196))
    out = Image.blend(im, sep, amt)
    if contrast != 1.0:
        from PIL import ImageEnhance
        out = ImageEnhance.Contrast(out).enhance(contrast)
    return out


def background(seed=11):
    w, h = W * 2, H * 2
    base = np.zeros((h, w, 3), np.float32); base[:] = (242, 226, 186)
    t = paper_tex(w, h, seed, 0.9)
    blot = noise(w, h, 500, seed + 3)
    base *= (t * (0.96 + 0.07 * blot))[..., None]
    # vignette to brown
    yy, xx = np.mgrid[0:h, 0:w]; dx = (xx - w / 2) / (w / 2); dy = (yy - h / 2) / (h / 2)
    v = np.clip((np.sqrt(dx ** 2 * 1.1 + dy ** 2 * 0.9) - 0.55) / 0.6, 0, 1) ** 1.6
    base = base * (1 - v[..., None] * 0.35) + np.array(BROWN) * v[..., None] * 0.3
    im = Image.fromarray(base.clip(0, 255).astype(np.uint8)).convert('RGBA')
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); r = random.Random(seed)
    for _ in range(900):  # fibres
        x, y = r.uniform(0, w), r.uniform(0, h); a = r.uniform(0, math.pi); L = r.uniform(6, 30)
        d.line((x, y, x + L * math.cos(a), y + L * math.sin(a)), fill=(120, 90, 55, r.randint(14, 34)), width=1)
    for _ in range(4):  # faint stains
        x, y, rad = r.uniform(0, w), r.uniform(0, h), r.uniform(120, 260)
        d.ellipse((x - rad, y - rad, x + rad, y + rad), outline=(140, 100, 55, 10), width=5)
    im.alpha_composite(ov)
    return Spr(im)
