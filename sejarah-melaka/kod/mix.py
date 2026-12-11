"""Audio: edited voice-over + composed harp/strings bed (earshot notes) + soft paper/stamp SFX + low waves."""
import os, math, subprocess, numpy as np, soundfile as sf, librosa
from timing import CUTS, TEMPO, LEAD, DUR
import render as R

HERE = os.path.dirname(os.path.abspath(__file__)); AUD = os.path.join(HERE, 'aud')
SR = 48000; N = int(DUR * SR)


def load(p, sr=SR):
    a, s = sf.read(p, dtype='float32', always_2d=True)
    a = a.mean(1)
    if s != sr: a = librosa.resample(a, orig_sr=s, target_sr=sr)
    return a


def db(x): return 10 ** (x / 20)
def rms(a): return float(np.sqrt(np.mean(a ** 2)) + 1e-12)


def add(buf, a, t, g=1.0):
    i = int(round(t * SR))
    if i < 0: a = a[-i:]; i = 0
    n = min(len(a), len(buf) - i)
    if n > 0: buf[i:i + n] += a[:n] * g


# ---------------- voice ----------------
v = load(os.path.join(HERE, 'vo.wav'))
keep, last = [], 0.0
for a, b in CUTS:
    if a > last: keep.append((last, a))
    last = b
keep.append((last, len(v) / SR))
parts = []
fd = int(0.012 * SR)
for a, b in keep:
    seg = v[int(a * SR):int(b * SR)].copy()
    seg[:fd] *= np.linspace(0, 1, fd); seg[-fd:] *= np.linspace(1, 0, fd)
    parts.append(seg)
ved = np.concatenate(parts)
tmp_in, tmp_out = os.path.join(AUD, '_v_in.wav'), os.path.join(AUD, '_v_out.wav')
sf.write(tmp_in, ved, SR)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp_in, '-af', f'atempo={TEMPO}', tmp_out], check=True)
ved = load(tmp_out)
# gentle tidy: high-pass rumble, normalise
ved = ved / max(1e-6, np.abs(ved).max()) * 0.89
voice = np.zeros(N, np.float32); add(voice, ved, LEAD)
print('voice ends at %.2f s' % (LEAD + len(ved) / SR))

# ---------------- music ----------------
BEAT = 60 / 84; BAR = 4 * BEAT
CH = {'Am': (['A3', 'E4', 'A4', 'C5', 'A4', 'E4', 'C4', 'E4'], ['A3', 'C4', 'E4'], 'A1'),
      'F': (['C4', 'F4', 'A4', 'C5', 'A4', 'F4', 'C4', 'F4'], ['F3', 'A3', 'C4'], 'F1'),
      'C': (['C4', 'G4', 'C5', 'E5', 'C5', 'G4', 'E4', 'G4'], ['E3', 'G3', 'C4'], 'C2'),
      'G': (['B3', 'D4', 'G4', 'B4', 'D5', 'B4', 'G4', 'D4'], ['G3', 'B3', 'D4'], 'G1'),
      'Dm': (['D4', 'F4', 'A4', 'D5', 'A4', 'F4', 'D4', 'F4'], ['F3', 'A3', 'D4'], 'D2'),
      'E': (['B3', 'E4', 'G#4', 'B4', 'G#4', 'E4', 'B3', 'E4'], ['E3', 'G#3', 'B3'], 'E1')}
cache = {}
def note(kind, n):
    k = (kind, n)
    if k not in cache: cache[k] = load(os.path.join(AUD, f'{kind}_{n}.wav'))
    return cache[k]

harpR = np.zeros(N, np.float32); harp = np.zeros(N, np.float32); pad = np.zeros(N, np.float32); bass = np.zeros(N, np.float32); drum = np.zeros(N, np.float32)
rng = np.random.default_rng(4)
nbars = int(DUR / BAR) + 1
for bi in range(nbars):
    t0 = bi * BAR
    if t0 >= DUR: break
    mid = t0 + BAR / 2
    if R.T4 <= mid < R.T5: sec, prog_ = 'tense', ['Am', 'E']
    elif R.T5 <= mid < R.T6: sec, prog_ = 'colonial', ['Dm', 'Am', 'E', 'Am']
    else: sec, prog_ = 'main', ['Am', 'F', 'C', 'G']
    if mid >= R.E['inilah'] - 0.5: prog_ = ['F', 'Am'] if mid < R.E['inilah'] + BAR else ['Am']
    name = prog_[bi % len(prog_)]
    arp, chord, root = CH[name]
    for n in chord:
        pn = note('pad', n)[:int(BAR * 1.25 * SR)].copy(); L = len(pn); tail = max(1, L - int(BAR * SR))
        if L > int(BAR * SR): pn[-tail:] *= np.linspace(1, 0, tail)
        add(pad, pn, t0, 0.33)
    add(bass, note('bass', root), t0, 0.6)
    if sec == 'main':
        add(bass, note('bass', root), t0 + 2 * BEAT, 0.4)
        if t0 > 0.6:   # harp arpeggio, eighths, humanised
            for k, n in enumerate(arp):
                g = (0.5 if k % 2 == 0 else 0.36) * rng.uniform(0.85, 1.0); pn = 0.35 * math.sin(k * 0.8 + bi)
                tt = t0 + k * BEAT / 2 + rng.uniform(-0.008, 0.008)
                add(harp, note('harp', n), tt, g * (1 - pn)); add(harpR, note('harp', n), tt, g * (1 + pn))
    elif sec == 'tense':
        for k in (0, 2):
            add(drum, load(os.path.join(AUD, f'drum_{1 + (bi + k) % 3}.wav')), t0 + k * BEAT, 0.55 if k == 0 else 0.35)
        for k, n in enumerate(arp[::2]):
            add(harp, note('harp', n), t0 + k * BEAT, 0.3)
    else:  # colonial: slower harp quarters
        for k, n in enumerate(arp[::2]):
            add(harp, note('harp', n), t0 + k * BEAT, 0.42)
        add(drum, load(os.path.join(AUD, 'drum_2.wav')), t0, 0.25)
# final rolled chord on "Inilah Melaka"
for k, n in enumerate(['A3', 'C4', 'E4', 'A4', 'C5', 'E5']):
    add(harp, note('harp', n), R.E['inilah'] + k * 0.06, 0.45)

harpL = harp.copy(); harpR = harpR + 0  # notes added to only one buffer stay centred
for b_ in (harpL,): pass
d13 = int(0.013 * SR); padR = np.r_[np.zeros(d13, np.float32), pad[:-d13]]
mono_rest = bass * 0.9 + drum * 0.8
# notes added only to `harp` (tense/colonial/final) are centred: copy them into R as well
centred = harp - 0  # placeholder
musicL = harpL + pad * 1.0 + mono_rest
musicR = np.where(harpR != 0, harpR, harpL) + padR * 1.0 + mono_rest
music = (musicL + musicR) / 2
MUSIC_FILE = os.environ.get('MUSIC_FILE')
if MUSIC_FILE:   # Openverse track: use its last 60 s so the film ends on the music's own ending
    tr, tsr = sf.read(MUSIC_FILE, dtype='float32', always_2d=True)
    if tr.shape[1] == 1: tr = np.repeat(tr, 2, 1)
    tr = np.stack([librosa.resample(tr[:, c], orig_sr=tsr, target_sr=SR) for c in (0, 1)], 1)
    tr = tr[-N:] if len(tr) >= N else np.r_[tr, np.zeros((N - len(tr), 2), np.float32)]
    musicL, musicR = tr[:, 0].copy(), tr[:, 1].copy()
# fades 1 s in, 1.5 s out
for m_ in (musicL, musicR): m_[:SR] *= np.linspace(0, 1, SR); m_[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))
music = (musicL + musicR) / 2
# soft duck under the voice (about -4 dB while speaking)
env = np.abs(voice)
w = int(0.05 * SR); env = np.convolve(env, np.ones(w) / w, 'same')
spk = np.clip(env / 0.02, 0, 1)
k = int(0.25 * SR); spk = np.convolve(spk, np.ones(k) / k, 'same')
duck = (1 - 0.37 * np.clip(spk, 0, 1)); music *= duck; musicL *= duck; musicR *= duck
gm = db(-20) / rms(music[int(2 * SR):int(55 * SR)]) * rms(voice[voice != 0]) / db(-20) * db(-19)  # music ~19 dB under voice RMS
music *= gm; musicL *= gm; musicR *= gm

# ---------------- SFX ----------------
sfx = np.zeros(N, np.float32)
def S(name, t, g_db, peak=0.0):
    add(sfx, load(os.path.join(AUD, name)), t - peak, db(g_db))
E = R.E
S('slide_1.wav', 0.30, -20, 0.24); S('slide_2.wav', 0.75, -20, 0.24)
for i, t0 in enumerate(R.SCENES[1:6]): S(f'slide_{1 + i % 3}.wav', t0 + 0.12, -21, 0.24)
for i, ev in enumerate([E['y1400'], E['berkembang'] + 0.3, E['y1511'], E['y1641'], E['y1824'], E['y2008']]):
    S(f'stamp_{1 + i % 3}.wav', ev + 0.18, -16)
for i, ev in enumerate([R.T4 + 1.0, E['portugis'] - 0.1, E['stadt'] - 0.3, E['saksi'] - 0.3]):
    S(f'page_{1 + i % 3}.wav', ev, -22, 0.34)
S('page_2.wav', R.T6 + 0.3, -22, 0.34)
S('slide_3.wav', E['unesco'] - 0.2, -20, 0.24)
S('slide_1.wav', E['inilah'] - 0.05, -20, 0.24); S('slide_2.wav', E['inilah'] + 0.4, -20, 0.24)
# low waves bed for the port scenes
wv = load(os.path.join(AUD, 'waves.wav')); wv = np.concatenate([wv, wv])
a0, a1 = R.T2 - 0.5, R.T4 + 0.3
seg = wv[:int((a1 - a0) * SR)].copy(); f = SR
seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
add(sfx, seg / rms(seg) * db(-38), a0)

mixd = np.stack([voice + musicL + sfx, voice + musicR + sfx], 1)
pre = os.path.join(AUD, '_mix_pre.wav'); sf.write(pre, mixd, SR, subtype='FLOAT')
sf.write(os.path.join(AUD, 'music_only.wav'), music, SR); sf.write(os.path.join(AUD, 'sfx_only.wav'), sfx, SR)
# loudness: -14 LUFS, true peak -1.5 (two-pass)
import json, re
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', pre, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
m = json.loads(re.findall(r'\{[^{}]*\}', r.stderr)[-1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
      f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', pre, '-af', af, '-ar', str(SR), '-t', str(DUR), os.path.join(HERE, 'mix.wav')], check=True)
print('mix done', m['input_i'])
