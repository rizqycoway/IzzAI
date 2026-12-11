import numpy as np, subprocess, wave
SR = 48000; DUR = 60.3; N = int(SR * DUR)
LIB = '/home/user/IzzAI/sfx-library/openverse/'
HERE = '/tmp/claude-0/s/125650085093/scratchpad/coway/'
VO = '/root/.claude/uploads/04ffa7c4-1173-5082-a596-5403e21e105e/ff89655e-Generated_Audio_December_11__2026_-_3_24PM.wav'


def load(path, maxlen=None):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    if maxlen:
        a = a[:int(maxlen * SR)]
        f = int(.06 * SR); a[-f:] *= np.linspace(1, 0, f)
    return a


def db(x): return 10 ** (x / 20)


# ---- voice, normalised so peaks sit at -1 dBFS
vo = load(VO)
vo = vo / np.abs(vo).max() * db(-1)
voice = np.zeros(N, np.float32); voice[:min(N, len(vo))] = vo[:N]

# ---- soft music pad (C - Am - F - G, 4 s each)
t = np.arange(N) / SR
chords = [[261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 392.0],
          [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 329.63]]
music = np.zeros(N, np.float32)
seg = 4.0
for i in range(int(DUR / seg) + 1):
    ch = chords[i % 4]
    a, b = int(i * seg * SR), min(N, int((i + 1) * seg * SR + .8 * SR))
    if a >= N: break
    tt = t[a:b] - i * seg
    env = np.minimum(1, tt / 0.8) * np.minimum(1, np.maximum(0, (seg + .8 - tt) / 0.8))
    sig = np.zeros_like(tt)
    for f in ch:
        for det in (-0.6, 0.6):
            sig += np.sin(2 * np.pi * (f + det) * tt) * .5
        sig += .15 * np.sin(2 * np.pi * f * 2 * tt)
    sig += .6 * np.sin(2 * np.pi * ch[0] / 2 * tt)
    music[a:b] += (sig * env).astype(np.float32)
    # gentle plucked arpeggio, 8th notes at 120 bpm
    for j in range(16):
        st = a + int(j * .25 * SR)
        if st >= N: break
        L = min(int(.6 * SR), N - st)
        tp = np.arange(L) / SR
        f = ch[j % 4] * 2
        music[st:st + L] += (.35 * np.sin(2 * np.pi * f * tp) * np.exp(-tp * 7)).astype(np.float32)
# soften (one-pole lowpass)
y = np.zeros_like(music); acc = 0.; k = .12
for i in range(0, N, 1):
    pass
from scipy.signal import lfilter
music = lfilter([k], [1, -(1 - k)], music).astype(np.float32)
# fades
fi, fo = int(1 * SR), int(1.5 * SR)
music[:fi] *= np.linspace(0, 1, fi); music[-fo:] *= np.linspace(1, 0, fo)
# level: music RMS ~20 dB under the voice RMS (speech parts)
vr = np.sqrt(np.mean(voice[np.abs(voice) > .02] ** 2))
music *= (vr * db(-16)) / np.sqrt(np.mean(music ** 2))
# slight duck while voice speaks
envv = np.convolve(np.abs(voice), np.ones(int(.3 * SR)) / (.3 * SR), mode='same')
music *= np.where(envv > .01, db(-3), 1.0).astype(np.float32)
music = np.convolve(music, [1], mode='same')

# ---- real SFX from sfx-library
whoosh = load(LIB + 'paper_paper_flip_1_wav.mp3', .35)
pop = load(LIB + 'pop_pop_2.mp3', .18)
click = load(LIB + 'click_ui_button_click.mp3', .15)
cues = [(w, 'w') for w in (6.2, 10.8, 26.8, 33.95, 39.55, 48.7, 55.95)] + \
       [(p, 'p') for p in (1.1, 6.8, 7.6, 11.0, 27.0, 36.6, 37.9, 40.85, 42.45, 49.8, 57.6)] + \
       [(c, 'c') for c in (9.4, 44.1, 46.5, 52.7, 53.75, 54.85)]
sfx = np.zeros(N, np.float32)
mpk = np.abs(music).max()
for tc, kind in cues:
    s = {'w': whoosh, 'p': pop, 'c': click}[kind]
    s = s / np.abs(s).max() * mpk * {'w': .9, 'p': .8, 'c': .7}[kind]
    a = int(tc * SR); b = min(N, a + len(s))
    sfx[a:b] += s[:b - a]

mix = voice + music + sfx
pk = np.abs(mix).max()
if pk > db(-1): mix *= db(-1) / pk
print('voice rms dB', 20 * np.log10(vr), 'music rms dB', 20 * np.log10(np.sqrt(np.mean(music ** 2))),
      'music peak dB', 20 * np.log10(mpk), 'final peak', 20 * np.log10(np.abs(mix).max()))
st = np.stack([mix, mix], 1)
with wave.open(HERE + 'audio2.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
sfx_only = np.stack([sfx, sfx], 1)
with wave.open(HERE + 'sfx_only2.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(sfx_only, -1, 1) * 32767).astype(np.int16).tobytes())
