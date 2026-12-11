"""SEJARAH MELAKA — 60 s vertical motion documentary. python render.py [--still t1,t2,..] [--seg i n]"""
import sys, os, math, subprocess, argparse
import numpy as np, cairo
from PIL import Image
from lib import *
import art
from art import MapView, map_label, compass, torn_mask, _shadow_only, draw_flag
from timing import words, chunks, vt, DUR

IMG = os.path.join(HERE, 'img')
WX, WY, WW, WH = 50, 470, 980, 820          # main visual window
WCX, WCY = WX + WW / 2, WY + WH / 2

# ---------------------------------------------------------------- timing
WS = words()
def wt(word, n=1):
    k = 0
    for a, b, w, s in WS:
        if w.rstrip('.,?!').lower() == word.lower():
            k += 1
            if k == n: return a
    raise KeyError(word)

T1 = 0.0
T2 = wt('Sekitar') - 0.1           # scene 2  ~11.1
T3 = wt('Kedudukannya') - 0.1      # scene 3  ~18.8
T4 = wt('Namun') - 0.1             # scene 4  ~28.5
T5 = wt('Kemudian') - 0.1          # scene 5  ~34.5
T6 = wt('Hari') + 0.1              # scene 6  ~42.8
E = dict(
    q=wt('Pernahkah'), y1400=wt('1400'), para=wt('Parameswara'), lokasi=wt('lokasi'), selat=wt('Selat'),
    china=wt('China'), india=wt('India'), arab=wt('Arab'), pelbagai=wt('pelbagai'),
    berkembang=wt('berkembang'), islam=wt('Islam'),
    portugis=wt('Portugis'), y1511=wt('1511'),
    belanda=wt('Belanda'), y1641=wt('1641'), british=wt('British'), y1824=wt('1824'),
    famosa=wt('Famosa'), stadt=wt('Stadthuys'), saksi=wt('saksi'),
    pada=wt('Pada', 4), y2008=wt('2008'), unesco=wt('UNESCO'), george=wt('George Town'), inilah=wt('Inilah'))
SCENES = [T1, T2, T3, T4, T5, T6, DUR]


# ---------------------------------------------------------------- assets
class A: pass
def build():
    a = A()
    a.bg = background()
    a.map = MapView()
    a.wmask = torn_mask(WW, WH, 77)
    a.wshadow, a.wpad = _shadow_only(Image.new('RGBA', (WW, WH), (0, 0, 0, 255)))
    a.wedge = Spr(_win_edge(), 1.0)
    a.compass = compass(170)
    # titles
    a.t_sejarah = Spr(label('SEJARAH', 'anton', 300, CREAM + (255,), RED, 1, padx=60, pady=26, spacing=10))
    a.t_melaka = Spr(label('MELAKA', 'anton', 420, MUST + (255,), INK, 2, padx=70, pady=24, spacing=14))
    a.t_sub1 = Spr(label('Dari Perkampungan Kecil', 'oswald', 96, INK + (255,), CREAM, 3, wght=600, padx=44, pady=14))
    a.t_sub2 = Spr(label('ke Pelabuhan Terkenal Dunia', 'oswald', 96, INK + (255,), MUST, 4, wght=600, padx=44, pady=14))
    a.header = Spr(label('SEJARAH MELAKA', 'anton', 76, INK + (255,), MUST, 5, padx=40, pady=12, spacing=6))
    chips = ['', 'KEMUNCULAN MELAKA', 'ZAMAN KEGEMILANGAN', 'KEDATANGAN PORTUGIS', 'BELANDA & BRITISH', 'WARISAN SEJARAH']
    a.chips = [None] + [Spr(label(c, 'anton', 112, CREAM + (255,), INK if i % 2 else RED, 10 + i, padx=48, pady=14, spacing=4)) for i, c in enumerate(chips[1:], 1)]
    # timeline
    a.years = [1400, 1511, 1641, 1824, 2008]
    a.tl_x = [140 + i * 200 for i in range(5)]
    a.tl_lbl = [Spr(text_im(str(y), 'anton', 64, DBROWN + (255,))) for y in a.years]
    a.tl_lbl_on = [Spr(text_im(str(y), 'anton', 64, RED + (255,))) for y in a.years]
    # map labels
    a.ml = {k: map_label(*v) if isinstance(v, tuple) else map_label(v) for k, v in dict(
        smj=('SEMENANJUNG', 30), tm=('TANAH MELAYU', 30), sum_=('SUMATERA', 32), selat=('SELAT MELAKA', 30, BROWN, True),
        lcs=('LAUT CHINA SELATAN', 24, BROWN, True), lh=('LAUTAN HINDI', 26, BROWN, True)).items()}
    a.pin_lbl = Spr(label('MELAKA', 'anton', 88, CREAM + (255,), RED, 21, padx=30, pady=8, spacing=4))
    a.origin = {k: Spr(label(k, 'anton', 70, CREAM + (255,), INK, 30 + i, padx=26, pady=8, spacing=3)) for i, k in enumerate(['CHINA', 'INDIA', 'ARAB', 'NUSANTARA'])}
    # ships
    a.junk = art.ship_junk(0.55); a.dhow = art.ship_dhow(0.55); a.dhow2 = art.ship_dhow(0.5, (232, 210, 150))
    a.junkB = art.ship_junk(0.85); a.dhowB = art.ship_dhow(0.85); a.junkC = art.ship_junk(0.6, (150, 60, 40))
    a.sampan = art.sampan(0.8); a.sampan2 = art.sampan(0.6, False)
    a.carrack = art.ship_carrack(0.5)
    a.v = art.village_layers(False); a.vb = art.village_layers(True)
    # scene 2 extras
    a.st1400 = Spr(stamp(['SEKITAR', '1400'], RED, (70, 150), 3))
    a.para = Spr(label('PARAMESWARA', 'anton', 92, CREAM + (255,), INK, 40, padx=36, pady=10, spacing=4))
    a.para_sub = Spr(label('pengasas Melaka · ilustrasi', 'elite', 46, INK + (255,), CREAM, 41, padx=26, pady=8))
    a.legend = Spr(note('Menurut Sejarah Melayu, nama "Melaka" diambil daripada pokok tempat Parameswara berehat.', 820, 62, 42, tag='LEGENDA'))
    a.fig = Spr(add_shadow(outline_im(cairo_draw(260, 480, lambda c: art.figure(c, 130, 466, 440, INK, 'tengkolok', 0.5)), 7, CREAM), (5, 7), 6, 0.35))
    a.inset_lbl = Spr(label('LALUAN KAPAL TIMUR–BARAT', 'oswald', 54, CREAM + (255,), RED, 43, wght=600, padx=24, pady=8))
    # scene 3 extras
    a.st15 = Spr(stamp(['ABAD KE-15'], RED, (110,), 5))
    a.spices = art.spices()
    a.spice_lbl = Spr(label('lada · cengkih · pala', 'elite', 46, INK + (255,), CREAM, 44, padx=24, pady=8))
    a.n_trade = Spr(note('Tomé Pires (±1512–1515) mencatat sehingga 84 bahasa dan dialek dituturkan di Melaka.', 800, 60, 45, tag='FAKTA', tag_color=BROWN))
    a.n_islam = Spr(label('PUSAT PENYEBARAN ISLAM', 'anton', 84, CREAM + (255,), BROWN, 46, padx=34, pady=10, spacing=3))
    a.n_dagang = Spr(label('PUSAT PERDAGANGAN', 'anton', 84, INK + (255,), MUST, 47, padx=34, pady=10, spacing=3))
    # scene 4
    a.p_lukis = photo(os.path.join(IMG, 'lukisan_pelabuhan.jpg'), 820, 540, 'Gambaran pelukis: orang Portugis tiba di Melaka', 51)
    a.p_mural = photo(os.path.join(IMG, 'mural_1511.jpg'), 780, 470, 'Mural: gambaran serangan Portugis ke atas Melaka, 1511', 52)
    a.st1511 = Spr(stamp(['1511'], RED, (230,), 7))
    a.n1511 = Spr(note('Ogos 1511: Afonso de Albuquerque menawan Melaka. Sultan Mahmud Shah berundur.', 800, 60, 53, tag='FAKTA', tag_color=BROWN))
    a.goa = Spr(label('armada Portugis dari Goa', 'elite', 60, INK + (255,), CREAM, 54, padx=22, pady=8))
    # scene 5
    a.p_ukir = photo(os.path.join(IMG, 'ukiran_kota.jpg'), 900, 520, 'Ukiran lama Kota Melaka (era kolonial)', 61, warm_amt=0.25)
    a.st1641 = Spr(stamp(['1641'], RED, (170,), 8)); a.st1824 = Spr(stamp(['1824'], RED, (170,), 9))
    a.fl = {k: Spr(label(t, 'anton', 64, CREAM + (255,), c, 60 + i, padx=22, pady=6, spacing=3)) for i, (k, t, c) in enumerate(
        [('pt', 'PORTUGIS', INK), ('nl', 'BELANDA', BROWN), ('gb', 'BRITISH', RED)])}
    a.fl_y = {k: Spr(text_im(t, 'anton', 76, DBROWN + (255,))) for k, t in [('pt', '1511'), ('nl', '1641'), ('gb', '1824')]}
    a.n1641 = Spr(note('1641: Belanda (VOC) bersekutu dengan Johor menawan Melaka daripada Portugis.', 760, 58, 62, tag='FAKTA', tag_color=BROWN))
    a.n1824 = Spr(note('1824: Perjanjian Inggeris–Belanda. Melaka diserahkan kepada British.', 760, 58, 63, tag='FAKTA', tag_color=BROWN))
    # scene 6
    a.p_famosa = photo(os.path.join(IMG, 'afamosa.jpg'), 420, 260, 'A Famosa (1511)', 71, warm_amt=0.15, cap_size=46)
    a.p_stadt = photo(None, 420, 260, 'Stadthuys (±1650)', 72, im=art.stadthuys(), cap_size=46)
    a.p_paul = photo(None, 420, 260, 'Bukit St. Paul (1521)', 73, im=art.stpaul(), cap_size=46)
    a.p_river = photo(None, 420, 260, 'Sungai Melaka', 74, im=art.river(), cap_size=46)
    a.unesco1 = Spr(label('TAPAK WARISAN DUNIA', 'anton', 120, CREAM + (255,), INK, 80, padx=40, pady=14, spacing=4))
    a.unesco2 = Spr(label('UNESCO', 'anton', 200, INK + (255,), MUST, 81, padx=50, pady=10, spacing=16))
    a.unesco3 = Spr(note('Melaka dan George Town, Bandar Bersejarah Selat Melaka — disenaraikan bersama.', 860, 60, 82, tag='FAKTA', tag_color=BROWN))
    a.st2008 = Spr(stamp(['7 JULAI', '2008'], RED, (110, 170), 10))
    a.t_inilah = Spr(label('INILAH', 'anton', 220, CREAM + (255,), RED, 90, padx=50, pady=18, spacing=10))
    a.t_melaka2 = Spr(label('MELAKA', 'anton', 360, MUST + (255,), INK, 91, padx=60, pady=20, spacing=14))
    # subtitles
    a.subs = [sub_block(c) for c in chunks()]
    return a


def outline_im(im, r, col):
    from PIL import ImageFilter
    a = im.getchannel('A').filter(ImageFilter.MaxFilter(2 * r + 1))
    out = Image.new('RGBA', im.size, col + (0,)); out.putalpha(a); out.alpha_composite(im)
    return texturize(out, 3, 0.6)


def _win_edge():
    from PIL import ImageDraw
    im = Image.new('RGBA', (WW, WH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon(torn_poly(WW, WH, 77, jag=9, step=12), outline=(250, 240, 215, 200), width=4)
    return im


def photo(path, w, h, caption, seed, warm_amt=0.3, im=None, cap_size=44):
    """photo/paper card: frame (with caption + shadow) and inner image for Ken Burns"""
    src = im if im is not None else Image.open(path)
    src = warm(src, warm_amt).convert('RGBA')
    k = 2; bw = 18; capw = w - 2 * bw
    lines = wrap(caption, 'elite', cap_size * k, capw * k)
    ch = int(len(lines) * cap_size * 1.3) + 26
    fw, fh = w + 2 * bw, h + 2 * bw + ch
    fr = torn_strip(fw * k, fh * k, (246, 238, 218), seed, jag=3)
    from PIL import ImageDraw
    d = ImageDraw.Draw(fr)
    for i, l in enumerate(lines):
        d.text((bw * k + 6, (bw + h + 12) * k + i * cap_size * 1.3 * k), l, font=font('elite', cap_size * k), fill=INK + (255,))
    frs = add_shadow(fr, (8, 12), 12, 0.42)
    pad = (frs.width - fr.width) // 2
    t1 = tape(150, 44, seed + 3).rotate(-12, expand=True, resample=Image.BICUBIC)
    t2 = tape(150, 44, seed + 4).rotate(10, expand=True, resample=Image.BICUBIC)
    top = Image.new('RGBA', frs.size, (0, 0, 0, 0))
    top.alpha_composite(t1, (pad - 40, pad - 16)); top.alpha_composite(t2, (frs.width - pad - t2.width + 40, pad - 16))
    o = A(); o.frame = Spr(frs); o.tape = Spr(top); o.img = Spr(src, 1.0); o.pad = pad / k
    o.w, o.h, o.bw = w, h, bw; o.fw, o.fh = fw, fh
    return o


def draw_photo(ctx, p, cx, cy, t, kb=(1.0, 1.12), kbt=(0, 1), pan=(0, 0), rot=0.0, alpha=1.0, scale=1.0):
    """frame centred at cx,cy; inner image cover-fit with Ken Burns zoom"""
    if alpha <= 0.003: return
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(scale, scale)
    ctx.push_group()
    put(ctx, p.frame, 0, 0)
    x0, y0 = -p.fw / 2 + p.bw, -p.fh / 2 + p.bw
    ctx.save(); ctx.rectangle(x0, y0, p.w, p.h); ctx.clip()
    z = lerp(kb[0], kb[1], eio(prog(t, *kbt)))
    iw, ih = p.img.w, p.img.h
    base = max(p.w / iw, p.h / ih) * z
    ctx.translate(x0 + p.w / 2 + pan[0] * eio(prog(t, *kbt)), y0 + p.h / 2 + pan[1] * eio(prog(t, *kbt)))
    ctx.scale(base, base); ctx.translate(-iw / 2, -ih / 2)
    ctx.set_source_surface(p.img.s, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint()
    ctx.restore()
    ctx.rectangle(x0, y0, p.w, p.h); ctx.set_source_rgba(*rgb(INK, 0.6)); ctx.set_line_width(2); ctx.stroke()
    put(ctx, p.tape, 0, 0)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha); ctx.restore()


# ---------------------------------------------------------------- subtitles
SUB_SIZE = 58; SUB_MAXW = 800; SUB_CY = 1425
def sub_block(c):
    k = 2; f = font('oswald', SUB_SIZE * k, 600)
    from PIL import ImageDraw
    dr = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    sp = dr.textlength(' ', font=f)
    words_ = c['words']; lines = [[]]; lw = 0
    for w in words_:
        ww = dr.textlength(w[2], font=f)
        if lines[-1] and lw + sp + ww > SUB_MAXW * k: lines.append([]); lw = 0
        lw += (sp if lines[-1] else 0) + ww; lines[-1].append((w, ww))
    lh = SUB_SIZE * 1.32 * k
    asc = f.getbbox('Ag')
    o = A(); o.t0, o.t1 = c['t0'], c['t1']; o.items = []
    widest = max(sum(ww for _, ww in L) + sp * (len(L) - 1) for L in lines)
    bw, bh = widest + 70 * k, len(lines) * lh + 34 * k
    o.box = Spr(add_shadow(torn_strip(int(bw), int(bh), CREAM, int(o.t0 * 10), jag=5), (4, 6), 6, 0.35))
    o.bw, o.bh = bw / k, bh / k
    for li, L in enumerate(lines):
        tot = sum(ww for _, ww in L) + sp * (len(L) - 1); x = (bw - tot) / 2
        for w, ww in L:
            s0 = Spr(text_im(w[2], 'oswald', SUB_SIZE * k, INK + (255,), 600)); s1 = Spr(text_im(w[2], 'oswald', SUB_SIZE * k, RED + (255,), 600))
            o.items.append((w[0], w[1], s0, s1, (x - 4) / k, (17 * k + li * lh - asc[1] * 0 + 0) / k))
            x += ww + sp
    return o


def draw_subs(ctx, a, t):
    for j, o in enumerate(a.subs):
        nxt = a.subs[j + 1].t0 if j + 1 < len(a.subs) else 1e9
        if not (o.t0 - 0.1 <= t < min(o.t1 + 0.12, nxt - 0.1)): continue
        pin = eout(prog(t, o.t0 - 0.1, o.t0 + 0.06)); pout = prog(t, o.t1, o.t1 + 0.12)
        al = pin * (1 - pout)
        if al <= 0: continue
        cx, cy = W / 2, SUB_CY + (1 - pin) * 14
        ctx.save(); ctx.translate(cx, cy); ctx.rotate(-0.008)
        ctx.push_group()
        put(ctx, o.box, 0, 0)
        x0, y0 = -o.bw / 2, -o.bh / 2
        for (w0, w1, s0, s1, x, y) in o.items:
            on = w0 - 0.05 <= t < w1 + 0.05
            put(ctx, s1 if on else s0, x0 + x, y0 + y, ax=0, ay=0)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(al); ctx.restore()


# ---------------------------------------------------------------- shared chrome
def draw_header(ctx, a, t):
    p = eout(prog(t, 4.3, 5.0))
    if p > 0: put(ctx, a.header, W / 2, 150 - (1 - p) * 40, rot=-0.02, alpha=p)
    # scene chip
    for i in range(1, 6):
        t0 = SCENES[i]; t1 = SCENES[i + 1]
        if not (t0 - 0.3 <= t <= t1 + 0.4): continue
        pin = eback(prog(t, t0 + 0.08, t0 + 0.55), 1.2); pout = eio(prog(t, t1 - 0.3, t1 + 0.08)) if i < 5 else 0
        if pin <= 0 or pout >= 1: continue
        x = W / 2 + (1 - pin) * 900 - pout * 1100
        put(ctx, a.chips[i], x, 268, rot=(0.018 if i % 2 else -0.018) * (1 + (1 - pin) * 3))


def era_pos(t):
    """continuous index on the timeline"""
    keys = [(0, 0), (T4, 0), (E['y1511'] - 0.3, 1), (E['y1641'] - 0.2, 2), (E['y1824'] - 0.2, 3), (E['y2008'] - 0.2, 4)]
    v = 0.0
    for (ta, va), (tb, vb) in zip(keys, keys[1:]):
        if t >= ta: v = lerp(va, vb, eio(prog(t, max(ta, tb - 0.8), tb)))
    return v


def draw_timeline(ctx, a, t):
    p = eout(prog(t, T2 - 0.2, T2 + 0.5))
    if p <= 0: return
    y = 380 - (1 - p) * 30
    ctx.save(); ctx.push_group()
    xs = a.tl_x; v = era_pos(t)
    mx = lerp(xs[int(math.floor(v))], xs[min(4, int(math.floor(v)) + 1)], v - math.floor(v))
    ctx.set_line_width(5); ctx.set_source_rgba(*rgb(DBROWN, 0.55)); ctx.set_dash([10, 9])
    ctx.move_to(xs[0] - 40, y); ctx.line_to(xs[-1] + 40, y); ctx.stroke(); ctx.set_dash([])
    ctx.set_line_width(8); ctx.set_source_rgb(*rgb(RED)); ctx.move_to(xs[0] - 40, y); ctx.line_to(mx, y); ctx.stroke()
    for i, x in enumerate(xs):
        on = v >= i - 0.02
        ctx.arc(x, y, 11, 0, 2 * math.pi); ctx.set_source_rgb(*rgb(RED if on else CREAM)); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb(DBROWN)); ctx.set_line_width(3); ctx.stroke()
        put(ctx, a.tl_lbl_on[i] if on else a.tl_lbl[i], x, y + 42)
    ctx.arc(mx, y, 18, 0, 2 * math.pi); ctx.set_source_rgb(*rgb(RED)); ctx.fill_preserve()
    ctx.set_source_rgb(*rgb(CREAM)); ctx.set_line_width(4); ctx.stroke()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(p); ctx.restore()


def window_begin(ctx):
    ctx.push_group()


def window_end(ctx, a, alpha=1.0):
    pat = ctx.pop_group()
    put(ctx, a.wshadow, WX - a.wpad, WY - a.wpad, ax=0, ay=0, alpha=alpha)
    ctx.save(); ctx.set_source(pat); ctx.mask_surface(a.wmask, WX, WY); ctx.restore()
    put(ctx, a.wedge, WX, WY, ax=0, ay=0, alpha=alpha)


def pin(ctx, x, y, t, t0, a, lbl=True, scale=1.0):
    p = eback(prog(t, t0, t0 + 0.45))
    if p <= 0: return
    for k in range(2):
        ph = ((t - t0) * 0.8 + k * 0.5) % 1.0
        ctx.arc(x, y, (14 + ph * 60) * scale, 0, 2 * math.pi); ctx.set_source_rgba(*rgb(RED, 0.5 * (1 - ph) * p)); ctx.set_line_width(4); ctx.stroke()
    ctx.arc(x, y, 14 * p * scale, 0, 2 * math.pi); ctx.set_source_rgb(*rgb(RED)); ctx.fill_preserve()
    ctx.set_source_rgb(*rgb(CREAM)); ctx.set_line_width(4); ctx.stroke()
    if lbl: put(ctx, a.pin_lbl, x + 26 * scale, y - 34 * scale, scale=p * scale, rot=-0.03, ax=0, ay=1)


def dashed_arrow(ctx, pts, p, col=RED, lw=6, dash=(18, 12), head=True):
    """quadratic bezier p0->p2 via p1, drawn up to fraction p"""
    if p <= 0: return None
    (x0, y0), (x1, y1), (x2, y2) = pts
    n = 60; m = max(2, int(n * p))
    P = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * x1 + u * u * x2, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * y1 + u * u * y2) for u in [p * i / (m - 1) for i in range(m)]]
    ctx.save(); ctx.set_source_rgba(*rgb(col)); ctx.set_line_width(lw); ctx.set_dash(list(dash))
    ctx.move_to(*P[0])
    for q in P[1:]: ctx.line_to(*q)
    ctx.stroke(); ctx.set_dash([])
    if head:
        (ax, ay), (bx, by) = P[-2], P[-1]; ang = math.atan2(by - ay, bx - ax)
        ctx.translate(bx, by); ctx.rotate(ang)
        ctx.move_to(8, 0); ctx.line_to(-20, -13); ctx.line_to(-14, 0); ctx.line_to(-20, 13); ctx.close_path(); ctx.fill()
    ctx.restore()
    return P[-1], math.atan2(P[-1][1] - P[-2][1], P[-1][0] - P[-2][0])


# ---------------------------------------------------------------- scenes (content inside window)
MELAKA = (102.25, 2.2)


def scene1(ctx, a, t):
    # camera on the map
    k1 = eio(prog(t, 4.6, 10.4))
    clon = lerp(100.6, 101.9, k1); clat = lerp(3.0, 2.9, k1); ppd = lerp(52, 150, k1) * (1 + 0.04 * prog(t, 0, 4.6))
    g = a.map.draw(ctx, WX, WY, WW, WH, clon, clat, ppd)
    lab = lambda key, lon, lat, t0, rot=0.0, sc=1.0: put(ctx, a.ml[key], *g(lon, lat), scale=sc * ppd / 100 * eout(prog(t, t0, t0 + 0.5)) ** 0.3, rot=rot, alpha=eout(prog(t, t0, t0 + 0.5)))
    lab('smj', 101.6, 4.95, 5.0); lab('tm', 101.6, 4.45, 5.15)
    lab('sum_', 100.3, 0.3, 5.4)
    lab('selat', 99.9, 3.25, 5.8, rot=0.68)
    lab('lcs', 105.9, 5.2, 6.1)
    lab('lh', 94.5, 4.0, 6.3)
    # shipping route through the strait
    pr = eio(prog(t, 6.0, 8.6))
    if pr > 0:
        dashed_arrow(ctx, [g(95.5, 6.6), g(99.8, 3.9), g(103.8, 1.2)], pr, col=BROWN, lw=4, dash=(14, 10))
    pin(ctx, *g(*MELAKA), t, 7.9, a)
    put(ctx, a.compass, WX + 110, WY + 120, alpha=0.9, rot=-0.06)


def village(ctx, t, L, t0, t1, push=0.07, pan=40):
    p = (t - t0) / max(0.1, t1 - t0)
    z = 1 + push * eio(p)
    for key, depth in (('sky', 0.2), ('hills', 0.45), ('sea', 0.7), ('land', 1.0)):
        dx = -pan * depth * eio(p)
        put(ctx, L[key], WCX + dx, WCY + 20 * depth * eio(p), scale=z * (1 + (depth - 0.5) * 0.04 * eio(p)))


def scene2(ctx, a, t):
    village(ctx, t, a.v, T2, T3)
    # boats on river / sea
    bob = math.sin(t * 2.2) * 3
    put(ctx, a.sampan, WX + 300 + (t - T2) * 10, WY + 640 + bob)
    put(ctx, a.junk, WX + 840 - (t - T2) * 6, WY + 560 + math.sin(t * 1.7) * 3, alpha=0.95)
    # Parameswara silhouette + name
    pp = eout(prog(t, E['para'] - 0.2, E['para'] + 0.4))
    if pp > 0:
        put(ctx, a.fig, WX + 400, WY + WH - 10 + (1 - pp) * 260, ax=0.5, ay=1)
    # inset: strategic location (circle map)
    pi_ = eback(prog(t, E['lokasi'] - 0.1, E['lokasi'] + 0.45), 1.1)
    if pi_ > 0:
        cx, cy, R = WX + WW - 210, WY + 200, 170
        ctx.save()
        ctx.arc(cx + 6, cy + 9, R * pi_, 0, 2 * math.pi); ctx.set_source_rgba(0.15, 0.1, 0.05, 0.35); ctx.fill()
        ctx.arc(cx, cy, R * pi_, 0, 2 * math.pi); ctx.clip()
        g = a.map.draw(ctx, cx - R, cy - R, 2 * R, 2 * R, 100.8, 3.2, 26)
        dashed_arrow(ctx, [g(93, 8), g(99.5, 4.6), g(106, 0.3)], eio(prog(t, E['lokasi'] + 0.3, E['selat'] + 0.6)), RED, 4, (10, 8))
        ctx.restore()
        ctx.arc(cx, cy, R * pi_, 0, 2 * math.pi); ctx.set_source_rgb(*rgb(DBROWN)); ctx.set_line_width(6); ctx.stroke()
        if pi_ > 0.5:
            ctx.arc(cx, cy, R * pi_ - 10, 0, 2 * math.pi); ctx.set_source_rgb(*rgb(CREAM)); ctx.set_line_width(2); ctx.stroke()
        pin(ctx, *g(*MELAKA), t, E['lokasi'] + 0.2, a, lbl=False, scale=0.7)


def scene2_over(ctx, a, t):
    """elements drawn over the window frame in scene 2"""
    al = 1 - prog(t, T3 - 0.3, T3)
    ps = prog(t, E['y1400'] - 0.05, E['y1400'] + 0.25)
    if ps > 0:
        put(ctx, a.st1400, WX + WW - 200, WY + WH - 150, scale=lerp(1.9, 1.0, eout(ps)) * 0.95, rot=-0.16, alpha=min(1, ps * 3) * al)
    pp = eout(prog(t, E['para'] - 0.1, E['para'] + 0.45))
    if pp > 0:
        put(ctx, a.para, WX + 60 - (1 - pp) * 500, WY + WH - 100, ax=0, rot=-0.025, alpha=al)
        put(ctx, a.para_sub, WX + 90 - (1 - pp) * 500, WY + WH - 32, ax=0, rot=0.01, alpha=al)
    pl = eout(prog(t, E['para'] + 1.1, E['para'] + 1.6)) * (1 - prog(t, E['lokasi'] + 0.6, E['lokasi'] + 1.0))
    if pl > 0:
        put(ctx, a.legend, WX + 330, WY + 240 + (1 - pl) * 60, rot=0.03, alpha=pl * al)
    if prog(t, E['lokasi'] + 0.8, E['lokasi'] + 1.2) > 0:
        pz = eout(prog(t, E['lokasi'] + 0.8, E['lokasi'] + 1.2))
        put(ctx, a.inset_lbl, WX + WW - 210, WY + 410, scale=pz, rot=-0.02, alpha=al)


# origins for scene 3 arrows: (label, start lonlat, control lonlat, label anchor lonlat, ship sprite)
ROUTES = [('CHINA', (113.5, 12.5), (108, 5.5), 'china', 'junk'), ('INDIA', (88.5, 12.0), (97.5, 7.5), 'india', 'dhow'),
          ('ARAB', (86.8, 6.2), (96.8, 6.0), 'arab', 'dhow2'), ('NUSANTARA', (110.5, -6.6), (106.5, -1.0), 'pelbagai', 'junkC')]


def scene3(ctx, a, t):
    if t < E['berkembang'] - 0.1:
        k = eio(prog(t, T3, T3 + 1.2))
        g = a.map.draw(ctx, WX, WY, WW, WH, lerp(102.0, 100.2, k), lerp(2.6, 3.4, k), lerp(150, 46, k))
        for name, start, ctrl, ev, sh in ROUTES:
            t0 = E[ev] - 0.15
            pr = eio(prog(t, t0, t0 + 1.4))
            if pr <= 0: continue
            res = dashed_arrow(ctx, [g(*start), g(*ctrl), g(*MELAKA)], pr, RED, 6)
            sx, sy = g(*start)
            sx, sy = min(max(sx, WX + 120), WX + WW - 120), min(max(sy, WY + 60), WY + WH - 60)
            put(ctx, a.origin[name], sx, sy, scale=eback(prog(t, t0, t0 + 0.4)), rot=-0.03)
            if res:
                (bx, by), ang = res
                flip = math.cos(ang) < 0
                put(ctx, getattr(a, sh), bx, by - 18 + math.sin(t * 3) * 2, scale=0.75 * (-1 if flip else 1) if False else 0.75, rot=0.0)
        pin(ctx, *g(*MELAKA), t, T3, a)
    else:
        tb = E['berkembang'] - 0.1
        village(ctx, t, a.vb, tb, T4 + 0.3, push=0.05, pan=30)
        ships = [(a.junkB, 760, 560, -8, 0.0), (a.dhowB, 980, 600, -12, 0.3), (a.dhow2, 620, 520, -5, 0.6), (a.junk, 900, 500, -4, 0.9), (a.sampan, 420, 660, 9, 1.2), (a.sampan2, 700, 640, -6, 0.4)]
        for spr, x, y, v, ph in ships:
            put(ctx, spr, WX + x - 100 + (t - tb) * v, WY + y + math.sin(t * 2 + ph * 5) * 3, alpha=eout(prog(t, tb + ph * 0.5, tb + ph * 0.5 + 0.4)))


def scene3_over(ctx, a, t):
    al = 1 - prog(t, T4 - 0.3, T4)
    tb = E['berkembang'] - 0.1
    if t >= tb:
        p1 = eback(prog(t, tb + 0.2, tb + 0.6), 1.1)
        put(ctx, a.n_dagang, WX + 40 - (1 - p1) * 600, WY + 90, ax=0, rot=-0.02, alpha=al * min(1, p1 * 2) if p1 > 0 else 0)
        p2 = eback(prog(t, E['islam'] - 0.6, E['islam'] - 0.2), 1.1)
        put(ctx, a.n_islam, WX + WW - 30 + (1 - p2) * 600, WY + 200, ax=1, rot=0.02, alpha=al if p2 > 0 else 0)
        p3 = eout(prog(t, tb + 0.8, tb + 1.3))
        put(ctx, a.spices, WX + 220, WY + 270 + (1 - p3) * 120, rot=-0.02, alpha=al * p3)
        put(ctx, a.spice_lbl, WX + 220, WY + 345 + (1 - p3) * 120, rot=0.02, alpha=al * p3)
        ps = prog(t, tb + 0.4, tb + 0.65)
        if ps > 0: put(ctx, a.st15, WX + WW - 190, WY + WH - 120, scale=lerp(1.8, 0.85, eout(ps)), rot=0.14, alpha=min(1, ps * 3) * al)


def scene4(ctx, a, t):
    # old map backdrop, dimmed, with Portuguese route from the west
    k = eio(prog(t, T4, T5))
    g = a.map.draw(ctx, WX, WY, WW, WH, lerp(98.0, 99.0, k), 4.0, lerp(40, 46, k))
    ctx.rectangle(WX, WY, WW, WH); ctx.set_source_rgba(*rgb(PAPER, 0.35)); ctx.fill()
    pr = eio(prog(t, T4 + 0.1, T4 + 1.8))
    res = dashed_arrow(ctx, [g(86.0, 13.0), g(92.0, 4.0), g(*MELAKA)], pr, RED, 7)
    if res:
        (bx, by), ang = res
        put(ctx, a.carrack, bx, by - 20 + math.sin(t * 3) * 2, scale=0.9)
    pin(ctx, *g(*MELAKA), t, T4 + 0.2, a, lbl=False)


def scene4_over(ctx, a, t):
    al = 1 - prog(t, T5 - 0.3, T5)
    pg = eout(prog(t, T4 + 0.5, T4 + 0.9)) * (1 - prog(t, E['portugis'] - 0.6, E['portugis'] - 0.2))
    if pg > 0: put(ctx, a.goa, WX + 60, WY + 80, ax=0, rot=-0.02, alpha=pg * al)
    # painting card, then mural card
    sw = E['portugis'] - 0.25
    p1 = eout(prog(t, T4 + 0.9, T4 + 1.4)); p1o = ein(prog(t, sw, sw + 0.4))
    if p1 > 0 and p1o < 1:
        draw_photo(ctx, a.p_lukis, WCX + (1 - p1) * 900 - p1o * 900, WCY + 80, t, (1.0, 1.15), (T4 + 0.9, sw + 0.4), (-40, 10), rot=0.03 - p1o * 0.1, alpha=al)
    p2 = eback(prog(t, sw + 0.1, sw + 0.6), 1.1)
    if p2 > 0:
        draw_photo(ctx, a.p_mural, WCX - (1 - p2) * 900, WCY - 70, t, (1.05, 1.25), (sw, T5 + 0.3), (30, -20), rot=-0.025, alpha=al)
    ps = prog(t, E['y1511'] - 0.05, E['y1511'] + 0.22)
    if ps > 0:
        put(ctx, a.st1511, WX + WW - 200, WY + 140, scale=lerp(2.0, 0.85, eout(ps)), rot=0.17, alpha=min(1, ps * 3) * al)
    pn = eout(prog(t, E['y1511'] + 0.3, E['y1511'] + 0.8))
    if pn > 0: put(ctx, a.n1511, WX + WW - 330, WY + WH - 60 + (1 - pn) * 80, rot=-0.025, alpha=pn * al)


def scene5(ctx, a, t):
    # engraving fills the window (Ken Burns), paper tint
    p = a.p_ukir
    z = lerp(1.0, 1.12, eio(prog(t, T5, T6)))
    iw, ih = p.img.w, p.img.h
    base = max(WW / iw, WH / ih) * z
    ctx.save(); ctx.translate(WCX - 40 * eio(prog(t, T5, T6)), WCY - 60); ctx.scale(base, base); ctx.translate(-iw / 2, -ih / 2)
    ctx.set_source_surface(p.img.s, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint(); ctx.restore()
    g = cairo.LinearGradient(0, WY + WH * 0.35, 0, WY + WH)
    g.add_color_stop_rgba(0, *rgb(PAPER, 0.0)); g.add_color_stop_rgba(0.45, *rgb(PAPER, 0.85)); g.add_color_stop_rgba(1, *rgb(PAPER, 0.95))
    ctx.rectangle(WX, WY, WW, WH); ctx.set_source(g); ctx.fill()
    # flags timeline inside window bottom
    y = WY + WH - 90
    xs = {'pt': WX + 190, 'nl': WX + 490, 'gb': WX + 790}
    ev = {'pt': T5 - 1, 'nl': E['belanda'] - 0.1, 'gb': E['british'] - 0.1}
    ctx.set_source_rgba(*rgb(DBROWN, 0.8)); ctx.set_line_width(5); ctx.move_to(WX + 80, y); ctx.line_to(WX + WW - 80, y); ctx.stroke()
    for kname in ('pt', 'nl', 'gb'):
        pe = eback(prog(t, ev[kname], ev[kname] + 0.5), 1.2)
        if pe <= 0: continue
        dim = 0.45 if (kname == 'pt' and t > E['belanda'] + 0.3) or (kname == 'nl' and t > E['british'] + 0.3) else 1.0
        ctx.save(); ctx.push_group()
        x = xs[kname]
        ctx.translate(x, y); ctx.scale(1, pe); ctx.translate(-x, -y)
        draw_flag(ctx, kname, x - 4, y - 300, 190, 120, t + (0 if kname == 'pt' else 1.3 if kname == 'nl' else 2.1), pole=300)
        put(ctx, a.fl[kname], x + 90, y - 140, rot=-0.03)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(dim); ctx.restore()
        put(ctx, a.fl_y[kname], x, y + 44, alpha=min(1, pe) * dim)
        ctx.arc(x, y, 12, 0, 2 * math.pi); ctx.set_source_rgb(*rgb(RED)); ctx.fill()


def scene5_over(ctx, a, t):
    al = 1 - prog(t, T6 - 0.3, T6)
    for st, ev, x, y, r in ((a.st1641, E['y1641'], WX + 230, WY + 120, -0.15), (a.st1824, E['y1824'], WX + WW - 230, WY + 120, 0.14)):
        ps = prog(t, ev - 0.05, ev + 0.22)
        if ps > 0: put(ctx, st, x, y, scale=lerp(1.9, 0.8, eout(ps)), rot=r, alpha=min(1, ps * 3) * al)
    n1 = eout(prog(t, E['y1641'] + 0.35, E['y1641'] + 0.8)) * (1 - prog(t, E['british'] - 0.4, E['british']))
    if n1 > 0: put(ctx, a.n1641, WX + 300, WY + 250 + (1 - n1) * 60, rot=-0.03, alpha=n1 * al)
    n2 = eout(prog(t, E['y1824'] + 0.3, E['y1824'] + 0.75))
    if n2 > 0: put(ctx, a.n1824, WX + WW - 300, WY + 250 + (1 - n2) * 60, rot=0.03, alpha=n2 * al)


def scene6(ctx, a, t):
    ctx.rectangle(WX, WY, WW, WH); ctx.set_source_rgb(*rgb((236, 222, 190))); ctx.fill()
    put(ctx, a.compass, WX + WW - 120, WY + WH - 120, alpha=0.25, rot=0.3)


CARDS = [('p_famosa', 'famosa', -232, -198, -0.035), ('p_stadt', 'stadt', 232, -190, 0.03), ('p_paul', 'saksi', -228, 192, 0.028), ('p_river', 'saksi', 232, 198, -0.03)]


def scene6_over(ctx, a, t):
    dimk = eio(prog(t, E['pada'] - 0.3, E['pada'] + 0.3))
    endk = eio(prog(t, E['inilah'] - 0.3, E['inilah'] + 0.4))
    for i, (key, ev, dx, dy, r) in enumerate(CARDS):
        t0 = (T6 + 0.25) if i == 0 else (E[ev] - 0.35 + (0.45 if i == 3 else 0))
        p = eback(prog(t, t0, t0 + 0.5), 1.15)
        if p <= 0: continue
        sc = lerp(1.0, 0.82, dimk)
        draw_photo(ctx, getattr(a, key), WCX + dx * sc + (1 - p) * (700 if dx > 0 else -700), WCY + dy * sc - 30 * dimk, t, (1.0, 1.1), (t0, T6 + 8), (0, 0),
                   rot=r * (1 + (1 - p) * 2), alpha=lerp(1, 0.35, dimk) * (1 - 0.4 * endk), scale=sc)
    # UNESCO
    if t >= E['pada'] - 0.2:
        pu = eback(prog(t, E['pada'] - 0.1, E['pada'] + 0.4), 1.1)
        al = 1 - endk
        put(ctx, a.unesco1, WCX - (1 - pu) * 900, WCY - 230, rot=-0.025, alpha=al)
        pu2 = eback(prog(t, E['unesco'] - 0.35, E['unesco'] + 0.1), 1.3)
        put(ctx, a.unesco2, WCX + 80, WCY - 70, scale=pu2, rot=0.02, alpha=al if pu2 > 0 else 0)
        pn = eout(prog(t, E['george'] - 0.5, E['george'] - 0.05))
        put(ctx, a.unesco3, WCX, WCY + 190 + (1 - pn) * 60, rot=-0.02, alpha=pn * al)
        ps = prog(t, E['y2008'] - 0.05, E['y2008'] + 0.22)
        if ps > 0: put(ctx, a.st2008, WX + 200, WCY + 10, scale=lerp(1.9, 0.78, eout(ps)), rot=-0.16, alpha=min(1, ps * 3) * (1 - endk))
    if endk > 0:
        p1 = eback(prog(t, E['inilah'] - 0.2, E['inilah'] + 0.3), 1.2)
        p2 = eback(prog(t, E['inilah'] + 0.25, E['inilah'] + 0.75), 1.2)
        fl = lerp(1, 1.04, eio(prog(t, E['inilah'], DUR)))
        put(ctx, a.t_inilah, WCX - (1 - p1) * 900, WCY - 120, rot=-0.04, scale=0.8 * fl)
        put(ctx, a.t_melaka2, WCX + (1 - p2) * 900, WCY + 100, rot=0.025, scale=0.9 * fl)


def title_over(ctx, a, t):
    """opening title (0 - 4.9)"""
    out = eio(prog(t, 4.0, 4.8))
    if out >= 1: return
    ys = [WCY - 210, WCY - 10, WCY + 175, WCY + 255]
    sprs = [a.t_sejarah, a.t_melaka, a.t_sub1, a.t_sub2]
    rots = [-0.05, 0.03, -0.02, 0.015]
    starts = [0.15, 0.55, 1.1, 1.35]
    for i, (s, y, r, st) in enumerate(zip(sprs, ys, rots, starts)):
        p = eback(prog(t, st, st + 0.55), 1.2)
        if p <= 0: continue
        side = -1 if i % 2 == 0 else 1
        sc = lerp(1, 0.4, out)
        put(ctx, s, W / 2 + side * (1 - p) * 1100, lerp(y, 150, out), scale=sc, rot=r * (1 + (1 - p) * 4), alpha=1 - out)


# ---------------------------------------------------------------- frame
def frame(a, t):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(s)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    put(ctx, a.bg, W / 2, H / 2)
    # window content with cross-dissolve at scene cuts
    funcs = [scene1, scene2, scene3, scene4, scene5, scene6]
    window_begin(ctx)
    for i, fn in enumerate(funcs):
        t0, t1 = SCENES[i], SCENES[i + 1]
        if not (t0 - 0.3 <= t <= t1 + 0.3): continue
        # outgoing scene stays opaque underneath; the incoming one fades in on top of it
        al = 1.0 if i == 0 else eio(prog(t, t0 - 0.3, t0 + 0.3))
        if al <= 0: continue
        ctx.push_group(); fn(ctx, a, t); ctx.pop_group_to_source(); ctx.paint_with_alpha(al)
    if t < 4.9:  # dim map behind title
        ctx.rectangle(WX, WY, WW, WH); ctx.set_source_rgba(*rgb(PAPER, 0.55 * (1 - eio(prog(t, 4.0, 4.9))))); ctx.fill()
    window_end(ctx, a)
    for i, fn in enumerate([None, scene2_over, scene3_over, scene4_over, scene5_over, scene6_over]):
        if fn and SCENES[i] - 0.05 <= t <= SCENES[i + 1] + 0.05: fn(ctx, a, t)
    title_over(ctx, a, t)
    draw_header(ctx, a, t)
    draw_timeline(ctx, a, t)
    draw_subs(ctx, a, t)
    # gentle fade from/to paper at the very ends
    f = max(1 - prog(t, 0, 0.25), prog(t, DUR - 0.35, DUR))
    if f > 0: ctx.set_source_rgba(*rgb(PAPER, f * 0.9)); ctx.paint()
    s.flush()
    return s


def to_rgb(s):
    buf = np.ndarray((H, s.get_stride() // 4, 4), np.uint8, buffer=s.get_data())[:, :W]
    return buf[..., [2, 1, 0]]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--still'); ap.add_argument('--seg', nargs=2, type=int); ap.add_argument('--out', default='seg')
    args = ap.parse_args()
    a = build()
    if args.still:
        for tt in args.still.split(','):
            Image.fromarray(to_rgb(frame(a, float(tt)))).save(os.path.join(HERE, 'stills', f'f_{float(tt):05.2f}.jpg'), quality=90)
        sys.exit()
    i, n = args.seg; N = int(round(DUR * FPS)); lo, hi = N * i // n, N * (i + 1) // n
    out = os.path.join(HERE, f'{args.out}_{i}.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for fi in range(lo, hi):
        p.stdin.write(np.ascontiguousarray(to_rgb(frame(a, fi / FPS))).tobytes())
    p.stdin.close(); p.wait()
    print('done', i, lo, hi)
