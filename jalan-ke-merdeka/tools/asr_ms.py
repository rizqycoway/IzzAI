"""Speech check for the Malay lines: python asr_ms.py lines.json voice_dir [--model small] [--threshold 0.85]
The library's asr_check.py compares Latin-script lines as English; this one transcribes with Whisper forced to Malay ('ms')
and compares word similarity against what was spoken ("say", else "text"; an "asr" field overrides it).
Numbers: digits in the transcript are spelled out in Malay before comparing. Exit 0 = all lines pass, 1 = some differ.
"""
import sys, json, os, re, argparse, difflib
import numpy as np, soundfile as sf

ONES = 'kosong satu dua tiga empat lima enam tujuh lapan sembilan'.split()


def say_num(n):
    n = int(n)
    if n < 10: return ONES[n]
    if n == 10: return 'sepuluh'
    if n == 11: return 'sebelas'
    if n < 20: return ONES[n - 10] + ' belas'
    if n < 100: return ONES[n // 10] + ' puluh' + ('' if n % 10 == 0 else ' ' + ONES[n % 10])
    if n < 1000:
        h = 'seratus' if n // 100 == 1 else ONES[n // 100] + ' ratus'
        return h + ('' if n % 100 == 0 else ' ' + say_num(n % 100))
    if n < 10000:
        th = 'seribu' if n // 1000 == 1 else ONES[n // 1000] + ' ribu'
        return th + ('' if n % 1000 == 0 else ' ' + say_num(n % 1000))
    return str(n)


def norm(s):
    s = s.lower().replace('-', ' ')
    s = re.sub(r'\d+', lambda m: ' ' + say_num(m.group()) + ' ', s)
    return re.sub(r'[^a-z ]', ' ', s).split()


def year_variants(words):
    """'sembilan belas lima puluh tujuh' and 'seribu sembilan ratus lima puluh tujuh' are the same year"""
    return ' '.join(words).replace('seribu sembilan ratus', 'sembilan belas')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('lines'); ap.add_argument('vdir')
    ap.add_argument('--model', default=os.environ.get('WHISPER_MODEL', 'small')); ap.add_argument('--threshold', type=float, default=.85)
    a = ap.parse_args()
    from faster_whisper import WhisperModel
    m = WhisperModel(a.model, device='cpu', compute_type='int8')
    bad = 0
    for L in json.load(open(a.lines, encoding='utf-8')):
        y, sr = sf.read(os.path.join(a.vdir, L['id'] + '.wav'), dtype='float32')
        pad = np.zeros(int(.6 * sr), dtype='float32'); y = np.concatenate([pad, y, pad])
        segs, _ = m.transcribe(y if sr == 16000 else __import__('soxr').resample(y, sr, 16000), language='ms', beam_size=5)
        heard = ' '.join(s.text for s in segs).strip()
        exp = L.get('asr', L.get('say', L['text']))
        r = difflib.SequenceMatcher(None, year_variants(norm(exp)), year_variants(norm(heard))).ratio()
        ok = r >= a.threshold; bad += not ok
        print(('ok  ' if ok else 'BAD ') + f"{L['id']} {r:.2f} | {heard}")
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
