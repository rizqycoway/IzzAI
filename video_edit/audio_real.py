"""Real-recording soundtrack: original voice + CC0 music (Freesound #713517) + CC0 SFX from sfx-library (Openverse/Freesound).
No synthesized sound."""
import numpy as np, subprocess, wave
from scipy import signal
SR = 48000; DUR = 39.3; N = int(SR * DUR)
LIB = "/home/user/IzzAI/sfx-library/openverse/"
MUSIC = "ov/music/713517.mp3"     # "Perspire (Loop)" by JapanYoshiTheGamer, CC0, freesound.org/s/713517
MUSIC_START = 3.073               # band lift (music 16.03 s, on a beat) lands on the 11.4L hit at 12.96 s

def load(path, start=0.0, dur=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path]
    if dur: cmd += ["-t", str(dur)]
    cmd += ["-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
def db(x): return 10 ** (x / 20)
def write_wav(p, a):
    a = np.clip(a, -1, 1); w = wave.open(p, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((a * 32767).astype(np.int16).tobytes()); w.close()
def env_db(x, win=0.4):
    e = np.sqrt(signal.sosfiltfilt(signal.butter(1, 1 / win, "low", fs=SR, output="sos"), (x ** 2).mean(1)).clip(1e-12))
    return 20 * np.log10(e)

# ---------- voice ----------
voice = np.zeros((N, 2), np.float32)
v = load("work/voice_raw.wav"); voice[: min(N, len(v))] = v[:N]
voice = signal.sosfilt(signal.butter(2, 80, "high", fs=SR, output="sos"), voice, axis=0)
speech = env_db(voice, .25)
v_ref = np.percentile(speech[speech > np.percentile(speech, 40)], 70)   # typical speaking level (dB)

# ---------- music ----------
mus = load(MUSIC, MUSIC_START, DUR + 0.1)[:N]
music = np.zeros((N, 2), np.float32); music[: len(mus)] = mus
m_ref = np.percentile(env_db(music, .4), 70)
talking = np.clip((speech - (v_ref - 18)) / 8, 0, 1)                    # 0 = pause, 1 = speaking
talking = signal.sosfiltfilt(signal.butter(1, 3, "low", fs=SR, output="sos"), talking)
music_gain_db = (v_ref - m_ref) - 11 - 7 * talking                        # -11 dB under voice in pauses, -18 under speech
tt = np.arange(N) / SR
fade = np.minimum(1, tt / .05) * np.clip((DUR - tt) / 1.6, 0, 1)
music_gain_db = music_gain_db + 5 * np.clip((0.9 - tt) / 0.3, 0, 1)   # louder hook before the first word
music *= (db(music_gain_db) * fade)[:, None]

# ---------- SFX (real recordings) ----------
sfx = np.zeros((N, 2), np.float32)
def place(file, t, peak_db, anchor="peak", max_len=None, fade_out=.06, hp=None):
    x = load(LIB + file)
    if max_len: x = x[: int(max_len * SR)]
    if hp: x = signal.sosfilt(signal.butter(2, hp, "high", fs=SR, output="sos"), x, axis=0)
    if fade_out and len(x) > int(fade_out * SR):
        n = int(fade_out * SR); x[-n:] *= np.linspace(1, 0, n)[:, None]
    mono = np.abs(x).max(1)
    if anchor == "peak":
        a = int(np.argmax(signal.medfilt(mono, 101)))
    else:   # audible start
        a = int(np.argmax(mono > mono.max() * db(-20)))
    x = x / (np.abs(x).max() + 1e-9) * db(peak_db)
    i = int(t * SR) - a
    s0 = max(0, -i); i = max(0, i); j = min(N, i + len(x) - s0)
    sfx[i:j] += x[s0: s0 + (j - i)]

# transitions (whip pans): peak on the cut
whips = ["swoosh_swoosh_3.mp3", "whoosh_swipe_whoosh.mp3", "swoosh_swoosh_15_windy.mp3", "whoosh_13th_whoosh_swing_sound.mp3"]
for k, t in enumerate((6.6, 9.85, 20.72, 28.5, 29.62, 32.94, 35.24)):
    place(whips[k % 4], t, -11)
# soft zoom cuts
for t in (2.56, 4.8, 15.1):
    place("swoosh_swoosh_wind_09_flac.mp3", t, -17)
# impacts: opening hook, 11.4L (with the music lift), new angle
place("boom_boom_impact_2.mp3", 0.0, -7, anchor="start", max_len=1.6, fade_out=.5)
place("riser_riser.mp3", 12.96, -20, anchor="peak", fade_out=.05)
place("boom_boom_1_wav.mp3", 12.96, -8, anchor="start")
place("boom_boom_1_wav.mp3", 18.5, -14, anchor="start", hp=60)
# pops on text / cards (alternating takes, never a machine gun)
pops = ["pop_pop_5.mp3", "pop_pop_2.mp3", "pop_cartoon_pop_or_drip.mp3", "pop_pop_4.mp3"]
for k, t in enumerate((0.12, 6.62, 7.38, 20.76, 22.96, 24.76, 26.70, 29.24, 29.88, 31.12, 32.06, 33.90, 34.30, 36.24)):
    place(pops[k % 4], t, -18, anchor="start")
# CTA ping
place("notification_notification_sound.mp3", 37.40, -16, anchor="start")

# SFX sit under the voice: duck 5 dB while speaking
sfx *= db(-5 * talking)[:, None]

mix = voice + music + sfx
mix /= max(1.0, np.abs(mix).max() / .98)
write_wav("work/mix_raw.wav", mix)
print("music under voice (speaking): %.1f dB, in pauses: %.1f dB" % (-(18), -(11)))

if __name__ == "__main__":
    def lvl(x, a, b): s = x[int(a * SR):int(b * SR)]; return 10 * np.log10((s ** 2).mean() + 1e-12)
    for a, b, n in [(0, .7, "opening (no speech)"), (10, 12.9, "speech"), (13, 14.5, "11.4L"), (22.5, 28, "speech"), (38.3, 39, "end")]:
        print(f"{n:22} voice {lvl(voice,a,b):6.1f}  music {lvl(music,a,b):6.1f}  sfx {lvl(sfx,a,b):6.1f} dB")
    print("talking share %.0f%%" % (100 * (talking > .5).mean()))
