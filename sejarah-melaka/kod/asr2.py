import json, sys
from faster_whisper import WhisperModel
m = WhisperModel('mobiuslabsgmbh/faster-whisper-large-v3-turbo', device='cpu', compute_type='int8', cpu_threads=4)
import soundfile as sf, librosa
a,sr=sf.read(sys.argv[1],dtype='float32'); a=librosa.resample(a,orig_sr=sr,target_sr=16000)
segs, info = m.transcribe(a, language='ms', word_timestamps=True, beam_size=5, vad_filter=False)
out = []
for s in segs:
    print(f"[{s.start:6.2f}-{s.end:6.2f}] {s.text.strip()}", flush=True)
    out.append({'start': s.start, 'end': s.end, 'text': s.text.strip(), 'words': [[w.start, w.end, w.word] for w in s.words]})
json.dump(out, open('segs.json', 'w'), ensure_ascii=False, indent=1)
