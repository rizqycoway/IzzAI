"""Voice-over edit (cut 'Tajuk', trim 4 long pauses, 1% faster) and the mapping from original to video time."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
CUTS = [(0.0, 0.45), (5.00, 5.35), (11.95, 12.20), (25.50, 25.75), (44.25, 44.60)]
TEMPO = 1.01
LEAD = 0.20          # voice starts 0.2 s into the video
DUR = 60.0


def vt(t):
    """original voice-over time -> video time"""
    cut = sum(min(max(t - a, 0), b - a) for a, b in CUTS)
    return (t - cut) / TEMPO + LEAD


FIX = {'para': 'Parameswara', 'meswara': None, 'Stadkos': 'Stadthuys', 'Georgetown.': 'George Town.', 'A.': 'A', 'selat': 'Selat', 'tapak': 'Tapak', 'warisan': 'Warisan', 'dunia': 'Dunia'}


def words():
    segs = json.load(open(os.path.join(HERE, 'segs.json')))
    out = []
    for si, s in enumerate(segs):
        if si == 0: continue                    # spoken title (shown as the title card instead)
        for a, b, w in s['words']:
            w = w.strip()
            if w in FIX:
                if FIX[w] is None: out[-1][1] = vt(b); continue
                w = FIX[w]
            out.append([vt(a), vt(b), w, si])
    return out


def chunks(maxw=6, maxc=30):
    ws = words(); out = []; cur = []
    for i, w in enumerate(ws):
        cur.append(w)
        txt = ' '.join(x[2] for x in cur)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        end_sent = w[2][-1] in '.?!' or (nxt and nxt[3] != w[3])
        soft = w[2][-1] == ','
        if end_sent or len(cur) >= maxw or len(txt) >= maxc or (soft and len(cur) >= 3):
            out.append(cur); cur = []
    if cur: out.append(cur)
    merged = []
    for c in out:
        if merged and len(c) == 1 and c[0][3] == merged[-1][-1][3]: merged[-1] += c
        else: merged.append(c)
    out = merged
    res = []
    for i, c in enumerate(out):
        t0 = c[0][0] - 0.08
        t1 = min(c[-1][1] + 0.35, out[i + 1][0][0] - 0.1) if i + 1 < len(out) else min(c[-1][1] + 0.9, DUR - 0.05)
        res.append(dict(t0=t0, t1=t1, words=c))
    return res


if __name__ == '__main__':
    for c in chunks(): print(f"{c['t0']:6.2f}-{c['t1']:6.2f}  " + ' '.join(w[2] for w in c['words']))
