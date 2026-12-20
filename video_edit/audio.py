import numpy as np, wave
from scipy import signal
SR = 48000; DUR = 39.3; N = int(SR * DUR)
rng = np.random.default_rng(7)

def read_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return a.reshape(-1, w.getnchannels())
def write_wav(p, a):
    a = np.clip(a, -1, 1); w = wave.open(p, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((a * 32767).astype(np.int16).tobytes()); w.close()
def db(x): return 10 ** (x / 20)
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "high", fs=SR, output="sos"), x)
def nf(m): return 440 * 2 ** ((m - 69) / 12)

# ---------------- music: bright, upbeat commercial pop (I-V-vi-IV), 112 BPM ----------------
BPM = 112; beat = 60 / BPM; bar = 4 * beat
L = np.zeros(N); R = np.zeros(N)
def add(buf, x, t, g=1.0):
    i = int(t * SR); j = min(N, i + len(x))
    if i < N and j > i: buf[i:j] += x[: j - i] * g
chords = [[60, 64, 67], [55, 59, 62, 67], [57, 60, 64], [53, 57, 60, 65]]
roots = [36, 43, 45, 41]
nbars = int(DUR / bar) + 2
for b in range(nbars):
    t0 = b * bar; ch = chords[b % 4]; rt = roots[b % 4]
    # pad (detuned additive saw, soft attack)
    n = int(bar * SR) + int(.4 * SR); tt = np.arange(n) / SR
    env = np.minimum(1, tt / .25) * np.exp(-np.maximum(0, tt - bar) / .15)
    pad_l = np.zeros(n); pad_r = np.zeros(n)
    for m in ch:
        for k in range(1, 6):
            pad_l += np.sin(2 * np.pi * nf(m) * 1.003 * k * tt) / k
            pad_r += np.sin(2 * np.pi * nf(m) * 0.997 * k * tt) / k
    add(L, lp(pad_l * env, 2200), t0, .035); add(R, lp(pad_r * env, 2200), t0, .035)
    # bass: eighths
    for e in range(8):
        n = int(beat / 2 * SR); tt = np.arange(n) / SR
        x = np.tanh(1.6 * np.sin(2 * np.pi * nf(rt) * tt)) * np.exp(-tt / .18)
        add(L, x, t0 + e * beat / 2, .16); add(R, x, t0 + e * beat / 2, .16)
    # pluck arp: sixteenths over chord tones (one octave up)
    pat = [0, 1, 2, 1, 2, 0, 1, 2, 0, 2, 1, 2, 0, 1, 2, 1]
    for s in range(16):
        m = ch[pat[s] % len(ch)] + 12 + (12 if s in (6, 14) else 0)
        n = int(.22 * SR); tt = np.arange(n) / SR
        x = (np.sin(2 * np.pi * nf(m) * tt) + .35 * np.sin(4 * np.pi * nf(m) * tt)) * np.exp(-tt / .07)
        pan = .5 + .3 * np.sin(s * 1.3)
        add(L, x, t0 + s * beat / 4, .05 * (1 - pan) * 2); add(R, x, t0 + s * beat / 4, .05 * pan * 2)
    # drums
    for q in range(4):
        n = int(.32 * SR); tt = np.arange(n) / SR
        f = 45 + 90 * np.exp(-tt / .03); ph = 2 * np.pi * np.cumsum(f) / SR
        k = np.sin(ph) * np.exp(-tt / .12)
        add(L, k, t0 + q * beat, .28); add(R, k, t0 + q * beat, .28)
        if q in (1, 3):
            n = int(.2 * SR); tt = np.arange(n) / SR
            c = bp(rng.standard_normal(n), 900, 3500) * np.exp(-tt / .05)
            add(L, c, t0 + q * beat, .10); add(R, c, t0 + q * beat, .10)
    for e in range(8):
        n = int(.05 * SR); tt = np.arange(n) / SR
        h = hp(rng.standard_normal(n), 7000) * np.exp(-tt / .012)
        g = .05 if e % 2 else .025
        add(L, h, t0 + e * beat / 2, g * .8); add(R, h, t0 + e * beat / 2, g * 1.2)
music = np.stack([L, R], 1)
tt = np.arange(N) / SR
music *= np.minimum(1, tt / .4)[:, None] * np.clip((DUR - tt) / 1.5, 0, 1)[:, None]
music /= np.abs(music).max()

# ---------------- voice ----------------
v = read_wav("work/voice_raw.wav")
voice = np.zeros((N, 2)); voice[: min(N, len(v))] = v[:N]
# gentle presence lift + clean low end
voice = hp(voice.T, 80).T
voice = voice / np.abs(voice).max() * db(-1.5)

# ducking: music drops when presenter speaks
env = np.abs(voice).mean(1)
env = signal.sosfiltfilt(signal.butter(1, 6, "low", fs=SR, output="sos"), env)
env = np.clip(env / (np.percentile(env, 90) + 1e-9), 0, 1)
duck = 1 - .55 * env
music_g = db(-19) * duck[:, None]

# ---------------- SFX (short, soft) ----------------
sfx = np.zeros((N, 2))
def put(x, t, g, pan=.5):
    i = int(t * SR); j = min(N, i + len(x))
    if 0 <= i < N: sfx[i:j, 0] += x[: j - i] * g * (1 - pan) * 2; sfx[i:j, 1] += x[: j - i] * g * pan * 2
def whoosh(d=.32):
    n = int(d * SR); tt = np.arange(n) / SR; x = rng.standard_normal(n)
    sweep = np.zeros(n); seg = 64
    for i in range(0, n, n // seg):
        fc = 400 + 3500 * np.sin(np.pi * i / n) ** 2
        sweep[i:i + n // seg] = bp(x[i:i + n // seg + 200], fc * .7, fc * 1.4)[: len(sweep[i:i + n // seg])]
    return sweep * np.sin(np.pi * tt / d) ** 2
def pop_s():
    n = int(.08 * SR); tt = np.arange(n) / SR
    f = 1300 * np.exp(-tt / .03) + 500; ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt / .022)
def impact():
    n = int(.9 * SR); tt = np.arange(n) / SR
    f = 30 + 70 * np.exp(-tt / .06); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt / .3) + lp(rng.standard_normal(n), 1800) * np.exp(-tt / .06) * .5
def shimmer():
    n = int(1.2 * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for m in (84, 88, 91, 96):
        x += np.sin(2 * np.pi * nf(m) * tt) * np.exp(-tt / .4)
    return x * np.minimum(1, tt / .01)
W = whoosh()
for t in (6.6, 9.85, 20.72, 28.5, 29.62, 32.94, 35.24): put(W, t - .16, .30, .5)
for t in (2.56, 4.8, 15.1): put(W[: len(W) // 2], t - .08, .16, .5)
put(impact(), 0.0, .45); put(shimmer(), 0.05, .05)
put(impact(), 12.96, .35); put(impact()[: SR // 3], 18.5, .22); put(impact()[: SR // 3], 2.56, .2)
for i, t in enumerate((0.12, 6.62, 7.38, 20.76, 22.96, 24.76, 26.70, 29.24, 29.88, 31.12, 32.06, 33.90, 34.30, 36.24, 37.40)):
    put(pop_s(), t, .14, .4 + .2 * (i % 2))

mix = voice + music * music_g + sfx * db(-4)
write_wav("work/mix_raw.wav", mix / max(1, np.abs(mix).max() / .98))
print("ok", np.abs(mix).max())
