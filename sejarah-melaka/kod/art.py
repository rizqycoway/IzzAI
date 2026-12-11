"""Assets: old-style map, illustrations (village / harbour, ships, flags, buildings), all paper cut-out."""
import math, json, random, os
import numpy as np, cairo
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from lib import *

# ---------------- MAP ----------------
LON0, LON1, LAT0, LAT1, PPD = 86.0, 116.0, -8.0, 14.0, 130.0


def build_map():
    cache = os.path.join(HERE, 'cache_map.png')
    if os.path.exists(cache): return Image.open(cache).convert('RGBA')
    w, h = int((LON1 - LON0) * PPD), int((LAT1 - LAT0) * PPD)
    polys = json.load(open(os.path.join(HERE, 'geo', 'region.json')))
    mask = Image.new('L', (w, h), 0); d = ImageDraw.Draw(mask)
    for p in polys:
        d.polygon([((x - LON0) * PPD, (LAT1 - y) * PPD) for x, y in p], fill=255)
    m = np.asarray(mask) > 127
    dsea = ndimage.distance_transform_edt(~m)   # distance into sea
    dland = ndimage.distance_transform_edt(m)   # distance into land
    img = np.zeros((h, w, 3), np.float32)
    img[:] = SEA
    tex = paper_tex(w, h, 21, 1.2)[..., None]
    land = np.array(LAND, np.float32)
    img[m] = land
    # inner shading on land near coast (engraved look)
    sh = np.clip(1 - dland / 16, 0, 1) * m
    img = img * (1 - 0.22 * sh[..., None]) + np.array(BROWN) * 0.22 * sh[..., None]
    # sea ripple rings
    rings = np.zeros((h, w), np.float32)
    for r_, a_ in [(9, 0.55), (19, 0.38), (31, 0.24), (46, 0.14)]:
        rings = np.maximum(rings, np.clip(1.3 - np.abs(dsea - r_), 0, 1) * a_)
    rings *= ~m
    img = img * (1 - rings[..., None]) + np.array(BROWN) * rings[..., None]
    # coastline
    coast = np.clip(2.6 - dsea, 0, 1) * (~m) + np.clip(1.6 - dland, 0, 1) * m
    img = img * (1 - coast[..., None]) + np.array(DBROWN) * coast[..., None]
    img *= tex
    im = Image.fromarray(img.clip(0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(im)
    for lon in range(int(LON0), int(LON1) + 1, 2):  # dashed graticule
        x = (lon - LON0) * PPD
        for y in range(0, h, 26): d.line((x, y, x, y + 13), fill=(110, 80, 50, 90), width=2)
    for lat in range(int(LAT0), int(LAT1) + 1, 2):
        y = (LAT1 - lat) * PPD
        for x in range(0, w, 26): d.line((x, y, x + 13, y), fill=(110, 80, 50, 90), width=2)
    im.save(cache)
    return im


def geo_px(lon, lat): return (lon - LON0) * PPD, (LAT1 - lat) * PPD


class MapView:
    def __init__(self):
        self.im = build_map(); self.s = pil2surf(self.im)

    def draw(self, ctx, x, y, w, h, clon, clat, ppd, alpha=1.0):
        """draw map into rect (x,y,w,h) with centre lon/lat, zoom ppd. Returns geo->screen fn."""
        k = ppd / PPD
        mx, my = geo_px(clon, clat)
        ctx.save(); ctx.rectangle(x, y, w, h); ctx.clip()
        ctx.set_source_rgb(*rgb(SEA)); ctx.paint_with_alpha(alpha)
        ctx.translate(x + w / 2, y + h / 2); ctx.scale(k, k); ctx.translate(-mx, -my)
        ctx.set_source_surface(self.s, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(alpha); ctx.restore()
        return lambda lon, lat: (x + w / 2 + (lon - clon) * ppd, y + h / 2 - (lat - clat) * ppd)


def map_label(txt, size=34, color=DBROWN, italic=False, spacing=6, fname='slab', wght=600):
    im = text_im(txt, fname, size * 2, color + (255,), wght=wght, spacing=spacing * 2)
    # soft paper halo for legibility
    a = im.getchannel('A').filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4))
    halo = Image.new('RGBA', im.size, LAND + (0,)); halo.putalpha(a.point(lambda v: int(v * 0.75)))
    pad = Image.new('RGBA', im.size, (0, 0, 0, 0)); pad.alpha_composite(halo); pad.alpha_composite(im)
    if italic: pad = pad.transform(pad.size, Image.AFFINE, (1, 0.22, -0.11 * pad.height, 0, 1, 0), Image.BICUBIC)
    return Spr(pad)


def compass(size=220):
    s = size * 2
    def fn(c):
        c.translate(s / 2, s / 2)
        c.set_source_rgba(*rgb(DBROWN, 0.85)); c.set_line_width(4)
        c.arc(0, 0, s * 0.36, 0, 2 * math.pi); c.stroke()
        c.set_line_width(2); c.arc(0, 0, s * 0.31, 0, 2 * math.pi); c.stroke()
        for i in range(8):
            a = i * math.pi / 4; L = s * (0.46 if i % 2 == 0 else 0.26); wd = s * 0.07
            for side, col in ((1, DBROWN), (-1, MUST if i % 2 == 0 else BROWN)):
                c.move_to(0, 0); c.line_to(L * math.sin(a), -L * math.cos(a))
                c.line_to(wd * math.sin(a + side * math.pi / 2), -wd * math.cos(a + side * math.pi / 2)); c.close_path()
                c.set_source_rgba(*rgb(col, 0.9)); c.fill()
    im = cairo_draw(s, s, fn)
    t = text_im('U', 'anton', 44, DBROWN + (255,))
    out = Image.new('RGBA', (s, s + 30), (0, 0, 0, 0)); out.alpha_composite(t, ((s - t.width) // 2, 0)); out.alpha_composite(im, (0, 30))
    return Spr(out)


def torn_mask(w, h, seed):
    """alpha mask image (cairo A8-compatible ARGB) for a torn-edge window"""
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon(torn_poly(w, h, seed, jag=9, step=12), fill=(255, 255, 255, 255))
    return pil2surf(im)


def frame_shadow(w, h, seed):
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon(torn_poly(w, h, seed, jag=9, step=12), fill=(0, 0, 0, 255))
    return add_shadow(Image.new('RGBA', (1, 1)), pad=0) if False else _shadow_only(im)


def _shadow_only(im, off=(8, 12), blur=14, alpha=0.45):
    pad = 40
    out = Image.new('L', (im.width + 2 * pad, im.height + 2 * pad), 0)
    out.paste(im.getchannel('A'), (pad + off[0], pad + off[1]))
    out = out.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha))
    sh = Image.new('RGBA', out.size, (40, 25, 12, 0)); sh.putalpha(out)
    return Spr(sh, 1.0), pad


# ---------------- ILLUSTRATION PRIMITIVES (cairo, coordinates at 2x) ----------------
def poly(c, pts, col, a=1.0, stroke=None, lw=4):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path()
    c.set_source_rgba(*rgb(col, a))
    if stroke: c.fill_preserve(); c.set_source_rgba(*rgb(stroke)); c.set_line_width(lw); c.stroke()
    else: c.fill()


def wobble_line(pts, seed, amp=4):
    r = random.Random(seed); return [(x + r.uniform(-amp, amp), y + r.uniform(-amp, amp)) for x, y in pts]


def hill_pts(w, base, top, seed, n=7):
    r = random.Random(seed); pts = [(0, base)]
    for i in range(n + 1):
        x = w * i / n; pts.append((x, top + r.uniform(-1, 1) * (base - top) * 0.35))
    pts.append((w, base)); return pts


def smooth_poly(c, pts, col, a=1.0, stroke=None, lw=4):
    """closed catmull-rom-ish curve through pts"""
    n = len(pts); c.move_to(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c.curve_to(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
                   p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])
    c.close_path(); c.set_source_rgba(*rgb(col, a))
    if stroke: c.fill_preserve(); c.set_source_rgba(*rgb(stroke)); c.set_line_width(lw); c.stroke()
    else: c.fill()


def stilt_house(c, x, y, s=1.0, wall=BROWN, roof=INK, seed=0):
    """rumah panggung: x,y = ground centre"""
    r = random.Random(seed)
    w, hh, st = 170 * s, 90 * s, 70 * s
    c.set_source_rgba(*rgb(DBROWN)); c.set_line_width(7 * s)
    for i in range(5):
        px = x - w / 2 + 12 * s + i * (w - 24 * s) / 4
        c.move_to(px, y); c.line_to(px, y - st); c.stroke()
    poly(c, [(x - w / 2, y - st), (x + w / 2, y - st), (x + w / 2, y - st - hh), (x - w / 2, y - st - hh)], wall, stroke=INK, lw=4 * s)
    # wall planks
    c.set_source_rgba(*rgb(INK, 0.35)); c.set_line_width(2 * s)
    for i in range(1, 7):
        px = x - w / 2 + i * w / 7; c.move_to(px, y - st); c.line_to(px, y - st - hh); c.stroke()
    poly(c, [(x - 22 * s, y - st - 8 * s), (x + 22 * s, y - st - 8 * s), (x + 22 * s, y - st - 62 * s), (x - 22 * s, y - st - 62 * s)], DBROWN)
    # thatch roof
    ry = y - st - hh
    poly(c, [(x - w / 2 - 34 * s, ry + 10 * s), (x + w / 2 + 34 * s, ry + 10 * s), (x + w * 0.18, ry - 95 * s), (x - w * 0.18, ry - 95 * s)], roof, stroke=INK, lw=3 * s)
    c.set_source_rgba(*rgb(MUST, 0.35)); c.set_line_width(2.5 * s)
    for i in range(14):
        px = x - w / 2 - 20 * s + i * (w + 40 * s) / 13
        c.move_to(px, ry + 6 * s); c.line_to(px + (x - px) * 0.35, ry - 80 * s); c.stroke()
    # ladder
    c.set_source_rgba(*rgb(DBROWN)); c.set_line_width(4 * s)
    lx = x + w / 2 - 30 * s
    c.move_to(lx, y); c.line_to(lx + 26 * s, y - st); c.stroke(); c.move_to(lx + 22 * s, y); c.line_to(lx + 48 * s, y - st); c.stroke()


def palm(c, x, y, h, seed, col=OLIVE, lean=0.0):
    r = random.Random(seed)
    tx, ty = x + lean * h, y - h
    c.set_source_rgba(*rgb(DBROWN)); c.set_line_width(h * 0.05)
    c.move_to(x, y); c.curve_to(x, y - h * 0.4, tx - lean * h * 0.2, ty + h * 0.3, tx, ty); c.stroke()
    for i in range(8):
        a = -math.pi / 2 + (i - 3.5) * 0.42 + r.uniform(-0.1, 0.1)
        L = h * r.uniform(0.38, 0.5)
        ex, ey = tx + L * math.cos(a) * 1.3, ty + L * math.sin(a) * 0.5 + L * 0.45
        c.move_to(tx, ty); c.curve_to(tx + (ex - tx) * 0.4, ty - L * 0.35, ex, ey - L * 0.2, ex, ey)
        c.curve_to(ex - 6, ey - L * 0.2 + 18, tx + (ex - tx) * 0.4, ty - L * 0.2, tx, ty + 6)
        c.set_source_rgba(*rgb(col)); c.fill_preserve(); c.set_source_rgba(*rgb(INK, 0.6)); c.set_line_width(2); c.stroke()


def tree(c, x, y, h, seed, col=OLIVE):
    r = random.Random(seed)
    c.set_source_rgba(*rgb(DBROWN)); c.set_line_width(h * 0.06)
    c.move_to(x, y); c.line_to(x + r.uniform(-8, 8), y - h * 0.55); c.stroke()
    for i in range(7):
        cx, cy = x + r.uniform(-0.28, 0.28) * h, y - h * r.uniform(0.6, 0.92); rr = h * r.uniform(0.2, 0.27)
        c.arc(cx, cy, rr, 0, 2 * math.pi)
        c.set_source_rgba(*rgb(tuple(int(v * (0.8 + 0.06 * i)) for v in col))); c.fill_preserve()
        c.set_source_rgba(*rgb(INK, 0.45)); c.set_line_width(2.5); c.stroke()


def figure(c, x, y, h, col=INK, hat='tengkolok', arm=0.0):
    """simple standing silhouette (no face)"""
    s = h / 200
    c.set_source_rgba(*rgb(col))
    c.arc(x, y - 178 * s, 17 * s, 0, 2 * math.pi); c.fill()
    if hat == 'tengkolok':
        poly(c, [(x - 20 * s, y - 186 * s), (x + 22 * s, y - 186 * s), (x + 12 * s, y - 210 * s), (x - 8 * s, y - 206 * s)], col)
    elif hat == 'turban':
        c.arc(x, y - 190 * s, 21 * s, math.pi, 2 * math.pi); c.fill()
    elif hat == 'cap':
        c.arc(x, y - 186 * s, 18 * s, math.pi, 2 * math.pi); c.fill()
    poly(c, [(x - 30 * s, y - 158 * s), (x + 30 * s, y - 158 * s), (x + 38 * s, y - 70 * s), (x + 44 * s, y), (x - 44 * s, y), (x - 38 * s, y - 70 * s)], col)
    c.set_line_width(13 * s); c.set_source_rgba(*rgb(col))
    c.move_to(x + 26 * s, y - 150 * s); c.line_to(x + 26 * s + 70 * s * math.cos(-0.3 - arm), y - 150 * s + 70 * s * math.sin(0.9 - arm * 2.2)); c.stroke()
    c.move_to(x - 26 * s, y - 150 * s); c.line_to(x - 36 * s, y - 80 * s); c.stroke()


# ships ---------------------------------------------------------------
def ship_junk(scale=1.0, sail=RED):
    s = 2 * scale
    def fn(c):
        c.scale(s, s)
        poly(c, [(10, 120), (230, 120), (250, 92), (200, 140), (40, 140), (0, 90)], DBROWN, stroke=INK, lw=3)
        for mx, mh, sw in ((80, 110, 60), (150, 130, 70), (205, 80, 40)):
            c.set_source_rgba(*rgb(INK)); c.set_line_width(3); c.move_to(mx, 115); c.line_to(mx, 115 - mh); c.stroke()
            poly(c, [(mx - sw * 0.2, 108 - mh * 0.05), (mx + sw * 0.8, 104), (mx + sw * 0.75, 112 - mh), (mx - sw * 0.1, 115 - mh * 1.02)], sail, stroke=INK, lw=2.5)
            c.set_source_rgba(*rgb(INK, 0.7)); c.set_line_width(2)
            for k in range(1, 5):
                yy = 108 - mh * k / 5; c.move_to(mx - sw * 0.17, yy); c.line_to(mx + sw * 0.8, yy - 4); c.stroke()
    return Spr(texturize(cairo_draw(260 * s, 150 * s, fn), 7, 0.6))


def ship_dhow(scale=1.0, sail=CREAM):
    s = 2 * scale
    def fn(c):
        c.scale(s, s)
        poly(c, [(0, 92), (220, 100), (195, 128), (30, 128)], BROWN, stroke=INK, lw=3)
        c.set_source_rgba(*rgb(INK)); c.set_line_width(3); c.move_to(110, 100); c.line_to(105, 10); c.stroke()
        c.move_to(30, 60); c.line_to(190, 6); c.stroke()
        poly(c, [(34, 60), (188, 8), (170, 92), (60, 90)], sail, stroke=INK, lw=2.5)
        c.set_source_rgba(*rgb(BROWN, 0.5)); c.set_line_width(2)
        for k in range(1, 4): c.move_to(34 + k * 38, 60 - k * 13); c.line_to(60 + k * 28, 90); c.stroke()
    return Spr(texturize(cairo_draw(230 * s, 135 * s, fn), 8, 0.6))


def ship_carrack(scale=1.0):
    """European ship silhouette (used only from 1511 onwards)"""
    s = 2 * scale
    def fn(c):
        c.scale(s, s)
        poly(c, [(0, 100), (40, 112), (200, 112), (240, 86), (210, 140), (30, 140)], DBROWN, stroke=INK, lw=3)
        for mx, mh in ((70, 120), (135, 140), (195, 90)):
            c.set_source_rgba(*rgb(INK)); c.set_line_width(3); c.move_to(mx, 110); c.line_to(mx, 110 - mh); c.stroke()
            poly(c, [(mx - 34, 100 - mh * 0.75), (mx + 34, 100 - mh * 0.75), (mx + 30, 108 - mh * 0.3), (mx - 30, 108 - mh * 0.3)], CREAM, stroke=INK, lw=2.5)
            poly(c, [(mx - 24, 112 - mh), (mx + 24, 112 - mh), (mx + 22, 98 - mh * 0.75), (mx - 22, 98 - mh * 0.75)], CREAM, stroke=INK, lw=2.5)
        # red cross on main sail
        c.set_source_rgba(*rgb(RED)); c.rectangle(131, -10 + 20, 8, 28); c.fill(); c.rectangle(121, 18, 28, 8); c.fill()
    return Spr(texturize(cairo_draw(250 * s, 150 * s, fn), 9, 0.6))


def sampan(scale=1.0, person=True):
    s = 2 * scale
    def fn(c):
        c.scale(s, s)
        poly(c, [(0, 50), (140, 50), (125, 68), (15, 68)], DBROWN, stroke=INK, lw=3)
        if person:
            figure(c, 70, 52, 60, INK, 'cap')
            c.set_source_rgba(*rgb(INK)); c.set_line_width(3); c.move_to(95, 10); c.line_to(120, 78); c.stroke()
    return Spr(cairo_draw(150 * s, 90 * s, fn))


# village / harbour layers ---------------------------------------------
VW, VH = 1180, 900   # illustration layer size (1x), drawn into 980x820 window with parallax


def village_layers(busy=False):
    s = 2
    L = {}
    def sky(c):
        g = cairo.LinearGradient(0, 0, 0, VH * s)
        g.add_color_stop_rgb(0, *rgb((246, 226, 170))); g.add_color_stop_rgb(0.7, *rgb((240, 226, 190)))
        c.set_source(g); c.paint()
        c.arc(VW * s * 0.7, VH * s * 0.2, 80 * s, 0, 2 * math.pi); c.set_source_rgba(*rgb(MUST, 0.9)); c.fill()
        c.set_source_rgba(*rgb(MUST, 0.35)); c.set_line_width(5 * s)
        for i in range(16):
            a = i * math.pi / 8
            c.move_to(VW * s * 0.7 + 100 * s * math.cos(a), VH * s * 0.2 + 100 * s * math.sin(a))
            c.line_to(VW * s * 0.7 + 135 * s * math.cos(a), VH * s * 0.2 + 135 * s * math.sin(a)); c.stroke()
    L['sky'] = texturize(cairo_draw(VW * s, VH * s, sky), 31, 0.8)

    def hills(c):
        c.scale(s, s)
        smooth_poly(c, [(-50, 560), (-20, 330), (150, 260), (330, 300), (520, 380), (640, 470), (700, 560)], (150, 128, 82), stroke=DBROWN, lw=3)
        smooth_poly(c, [(500, 560), (650, 430), (820, 400), (1000, 420), (1230, 380), (1250, 560)], (170, 150, 100), stroke=DBROWN, lw=3)
    L['hills'] = add_shadow(texturize(cairo_draw(VW * s, VH * s, hills), 32), (4, 6), 6, 0.3, pad=0)

    def sea(c):
        c.scale(s, s)
        # sea at back right, river from left hills curving to sea
        poly(c, [(560, 520), (1180, 470), (1180, 900), (300, 900)], WATER, stroke=DBROWN, lw=3)
        smooth_poly(c, [(-40, 610), (200, 580), (420, 590), (600, 530), (720, 540), (560, 640), (320, 690), (60, 700), (-40, 720)], WATER, stroke=DBROWN, lw=3)
        c.set_source_rgba(*rgb(CREAM, 0.55)); c.set_line_width(3)
        r = random.Random(4)
        for i in range(40):
            x, y = r.uniform(560, 1170), r.uniform(560, 880); c.move_to(x, y); c.curve_to(x + 10, y - 6, x + 20, y - 6, x + 30, y); c.stroke()
    L['sea'] = texturize(cairo_draw(VW * s, VH * s, sea), 33, 0.7)

    def land(c):
        c.scale(s, s)
        smooth_poly(c, [(-60, 690), (150, 660), (330, 680), (520, 640), (700, 700), (760, 900), (-60, 900)], (196, 168, 110), stroke=DBROWN, lw=3)
        smooth_poly(c, [(-60, 540), (120, 520), (320, 560), (470, 575), (560, 560), (520, 600), (240, 600), (-60, 600)], (186, 160, 104), stroke=DBROWN, lw=3)
        houses = [(170, 598, 0.55), (340, 590, 0.52), (480, 586, 0.46), (250, 800, 0.85), (500, 790, 0.78)]
        if busy: houses += [(60, 596, 0.5), (700, 770, 0.7), (420, 588, 0.42)]
        for i, (x, y, k) in enumerate(sorted(houses, key=lambda h: h[1])):
            stilt_house(c, x, y, k, seed=i)
        palm(c, 40, 700, 230, 1, lean=0.1); palm(c, 640, 720, 260, 2, lean=-0.15); palm(c, 560, 590, 150, 3, lean=0.1)
        tree(c, 110, 720, 210, 5)   # pokok Melaka (legend), drawn as a plain leafy tree
        c.set_source_rgba(*rgb(DBROWN)); c.set_line_width(4)
        c.move_to(560, 760); c.line_to(820, 760); c.stroke()   # jetty
        for i in range(7): c.move_to(570 + i * 40, 760); c.line_to(570 + i * 40, 800); c.stroke()
    L['land'] = add_shadow(texturize(cairo_draw(VW * s, VH * s, land), 34), (5, 7), 7, 0.35, pad=0)
    return {k: Spr(v) for k, v in L.items()}


# heritage drawings --------------------------------------------------
def card_draw(w, h, fn, seed):
    im = cairo_draw(w * 2, h * 2, fn)
    return texturize(im, seed, 0.8)


def stadthuys(w=420, h=300):
    def fn(c):
        c.scale(2, 2)
        c.set_source_rgb(*rgb((236, 222, 190))); c.paint()
        c.rectangle(0, h * 0.78, w, h); c.set_source_rgb(*rgb((180, 160, 120))); c.fill()
        red = (150, 40, 32)
        poly(c, [(30, h * 0.8), (w - 30, h * 0.8), (w - 30, h * 0.32), (30, h * 0.32)], red, stroke=INK, lw=3)
        poly(c, [(20, h * 0.33), (w - 20, h * 0.33), (w - 60, h * 0.18), (60, h * 0.18)], (110, 30, 25), stroke=INK, lw=3)
        poly(c, [(w * 0.38, h * 0.8), (w * 0.62, h * 0.8), (w * 0.62, h * 0.12), (w * 0.38, h * 0.12)], red, stroke=INK, lw=3)
        poly(c, [(w * 0.36, h * 0.13), (w * 0.64, h * 0.13), (w * 0.5, h * 0.02)], (110, 30, 25), stroke=INK, lw=3)
        for i in range(8):
            x = 45 + i * (w - 90) / 7.5
            if w * 0.37 < x < w * 0.6: continue
            for yy in (h * 0.42, h * 0.6):
                c.rectangle(x, yy, 18, 28); c.set_source_rgb(*rgb(CREAM)); c.fill_preserve(); c.set_source_rgb(*rgb(INK)); c.set_line_width(2); c.stroke()
        c.arc(w * 0.5, h * 0.66, 20, math.pi, 0); c.line_to(w * 0.5 + 20, h * 0.8); c.line_to(w * 0.5 - 20, h * 0.8); c.close_path()
        c.set_source_rgb(*rgb(INK)); c.fill()
        palm(c, w - 18, h * 0.86, 150, 9, lean=-0.1)
    return card_draw(w, h, fn, 41)


def stpaul(w=420, h=300):
    def fn(c):
        c.scale(2, 2)
        c.set_source_rgb(*rgb((236, 222, 190))); c.paint()
        smooth_poly(c, [(-30, h), (-20, h * 0.75), (w * 0.3, h * 0.48), (w * 0.7, h * 0.46), (w + 20, h * 0.7), (w + 30, h)], (150, 140, 90), stroke=DBROWN, lw=3)
        # roofless church ruin
        bx, by, bw, bh = w * 0.3, h * 0.48, w * 0.42, h * 0.22
        poly(c, [(bx, by), (bx + bw, by), (bx + bw, by - bh), (bx, by - bh)], (200, 120, 80), stroke=INK, lw=3)
        poly(c, [(bx + bw * 0.72, by - bh), (bx + bw, by - bh), (bx + bw, by - bh * 1.55), (bx + bw * 0.86, by - bh * 1.75), (bx + bw * 0.72, by - bh * 1.55)], (200, 120, 80), stroke=INK, lw=3)
        for i in range(4):
            x = bx + 14 + i * bw * 0.17
            c.arc(x + 8, by - bh * 0.55, 8, math.pi, 0); c.line_to(x + 16, by - 6); c.line_to(x, by - 6); c.close_path(); c.set_source_rgb(*rgb(INK)); c.fill()
        tree(c, w * 0.15, h * 0.8, 110, 3); tree(c, w * 0.88, h * 0.78, 120, 4)
        c.set_source_rgba(*rgb(DBROWN)); c.set_line_width(3)
        for i in range(8): c.move_to(w * 0.46 + i * 4, h - i * 18); c.line_to(w * 0.54 + i * 4, h - i * 18); c.stroke()
    return card_draw(w, h, fn, 42)


def river(w=420, h=300):
    def fn(c):
        c.scale(2, 2)
        c.set_source_rgb(*rgb((236, 222, 190))); c.paint()
        smooth_poly(c, [(w * 0.38, -20), (w * 0.55, -20), (w * 0.7, h * 0.5), (w * 0.95, h + 20), (w * 0.05, h + 20), (w * 0.35, h * 0.5)], WATER, stroke=DBROWN, lw=3)
        for side in (0, 1):
            for i in range(4):
                x = (w * 0.14 if side == 0 else w * 0.86) + (i % 2) * (14 if side == 0 else -14) - (i * 6 if side == 0 else -i * 6)
                y = h * 0.25 + i * h * 0.17; bw = 46 + i * 12
                cols = [(196, 92, 60), (214, 170, 80), (150, 60, 45), (226, 200, 150)]
                poly(c, [(x - bw / 2, y + bw * 0.5), (x + bw / 2, y + bw * 0.5), (x + bw / 2, y), (x - bw / 2, y)], cols[(i + side) % 4], stroke=INK, lw=2.5)
                poly(c, [(x - bw / 2 - 5, y), (x + bw / 2 + 5, y), (x, y - bw * 0.35)], (120, 40, 30), stroke=INK, lw=2.5)
        poly(c, [(w * 0.42, h * 0.72), (w * 0.62, h * 0.72), (w * 0.6, h * 0.79), (w * 0.44, h * 0.79)], DBROWN, stroke=INK, lw=2.5)
        c.set_source_rgba(*rgb(CREAM, 0.6)); c.set_line_width(2.5)
        for i in range(10):
            x, y = w * 0.35 + (i * 37) % (w * 0.3), h * 0.4 + (i * 53) % (h * 0.5); c.move_to(x, y); c.line_to(x + 18, y); c.stroke()
    return card_draw(w, h, fn, 43)


# flags ------------------------------------------------------------------
def draw_flag(c, kind, x, y, fw, fh, t, pole=300):
    """flag on pole; top-left of cloth at (x,y); waving with t"""
    c.save()
    c.set_source_rgb(*rgb(DBROWN)); c.set_line_width(6); c.move_to(x, y - 12); c.line_to(x, y + pole); c.stroke()
    c.arc(x, y - 14, 7, 0, 2 * math.pi); c.set_source_rgb(*rgb(MUST)); c.fill()
    n = 14
    def wave(u): return math.sin(u * 5.0 - t * 5.0) * 7 * u
    def P(u, v): return (x + u * fw, y + v * fh + wave(u))
    top = [P(i / n, 0) for i in range(n + 1)]; bot = [P(1 - i / n, 1) for i in range(n + 1)]
    def path():
        c.move_to(*top[0])
        for p in top[1:] + bot: c.line_to(*p)
        c.close_path()
    path(); c.clip()
    def band(v0, v1, col):
        c.move_to(*P(0, v0))
        for i in range(1, n + 1): c.line_to(*P(i / n, v0))
        for i in range(n, -1, -1): c.line_to(*P(i / n, v1))
        c.close_path(); c.set_source_rgb(*rgb(col)); c.fill()
    if kind == 'pt':   # white with cross of the Order of Christ
        band(0, 1, (245, 240, 228))
        cx, cy = P(0.5, 0.5); s = fh * 0.34
        c.set_source_rgb(*rgb(RED))
        for a in range(4):
            c.save(); c.translate(cx, cy); c.rotate(a * math.pi / 2)
            c.move_to(-s * 0.18, 0); c.line_to(-s * 0.35, -s); c.line_to(s * 0.35, -s); c.line_to(s * 0.18, 0); c.close_path(); c.fill(); c.restore()
        c.set_source_rgb(1, 1, 1); c.set_line_width(3); c.move_to(cx - s * 0.5, cy); c.line_to(cx + s * 0.5, cy); c.move_to(cx, cy - s * 0.5); c.line_to(cx, cy + s * 0.5); c.stroke()
    elif kind == 'nl':  # tricolour with VOC monogram
        band(0, 1 / 3, (174, 40, 40)); band(1 / 3, 2 / 3, (245, 240, 228)); band(2 / 3, 1, (33, 70, 139))
        cx, cy = P(0.5, 0.5)
        c.set_source_rgb(*rgb(INK)); c.select_font_face('DejaVu Sans', 0, 1); c.set_font_size(fh * 0.25)
        e = c.text_extents('VOC'); c.move_to(cx - e.width / 2 - e.x_bearing, cy + e.height / 2); c.show_text('VOC')
    elif kind == 'gb':  # Union flag (post-1801)
        band(0, 1, (30, 50, 110))
        def diag(width, col):
            c.set_source_rgb(*rgb(col)); c.set_line_width(width)
            for (u0, v0, u1, v1) in ((0, 0, 1, 1), (0, 1, 1, 0)):
                c.move_to(*P(u0, v0))
                for i in range(1, n + 1):
                    u = u0 + (u1 - u0) * i / n; v = v0 + (v1 - v0) * i / n; c.line_to(*P(u, v))
                c.stroke()
        diag(fh * 0.2, (245, 240, 228)); diag(fh * 0.07, (190, 30, 40))
        band(0.38, 0.62, (245, 240, 228))
        def vband(u0, u1, col):
            c.move_to(*P(u0, 0)); c.line_to(*P(u1, 0)); c.line_to(*P(u1, 1)); c.line_to(*P(u0, 1)); c.close_path(); c.set_source_rgb(*rgb(col)); c.fill()
        vband(0.44, 0.56, (245, 240, 228)); band(0.42, 0.58, (190, 30, 40)); vband(0.465, 0.535, (190, 30, 40))
    # shading folds
    for i in range(n):
        u = i / n; sh = math.cos(u * 5.0 - t * 5.0) * 0.12
        c.move_to(*P(u, 0)); c.line_to(*P(u + 1 / n, 0)); c.line_to(*P(u + 1 / n, 1)); c.line_to(*P(u, 1)); c.close_path()
        c.set_source_rgba(0, 0, 0, max(0, sh)) if sh > 0 else c.set_source_rgba(1, 1, 1, -sh * 0.8); c.fill()
    c.restore()
    path(); c.set_source_rgba(*rgb(INK, 0.8)); c.set_line_width(2.5); c.stroke()


def spices():
    """lada, cengkih, pala as a small cut-out tray"""
    def fn(c):
        c.scale(2, 2)
        r = random.Random(2)
        # lada (pepper)
        for i in range(26):
            x, y = 70 + r.gauss(0, 22), 80 + r.gauss(0, 14); c.arc(x, y, 7, 0, 2 * math.pi)
            c.set_source_rgb(*rgb((40, 30, 25))); c.fill_preserve(); c.set_source_rgba(1, 1, 1, 0.15); c.set_line_width(1.5); c.stroke()
        # cengkih (clove)
        for i in range(12):
            x, y = 210 + r.gauss(0, 24), 80 + r.gauss(0, 14); a = r.uniform(0, math.pi)
            c.save(); c.translate(x, y); c.rotate(a)
            c.set_source_rgb(*rgb((110, 55, 30))); c.set_line_width(5); c.move_to(-16, 0); c.line_to(10, 0); c.stroke()
            c.arc(13, 0, 6, 0, 2 * math.pi); c.fill(); c.restore()
        # pala (nutmeg w/ red mace)
        for i, (x, y) in enumerate(((330, 70), (370, 92), (345, 105))):
            c.arc(x, y, 20, 0, 2 * math.pi); c.set_source_rgb(*rgb((140, 95, 55))); c.fill()
            c.set_source_rgb(*rgb(RED)); c.set_line_width(4)
            for k in range(5): c.move_to(x - 14 + k * 7, y - 16); c.curve_to(x - 20 + k * 9, y, x - 8 + k * 5, y + 6, x - 12 + k * 7, y + 16); c.stroke()
    return Spr(add_shadow(cairo_draw(420 * 2, 150 * 2, fn), (4, 6), 6, 0.35))
