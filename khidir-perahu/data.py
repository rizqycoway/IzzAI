"""Masa perkataan + kelantangan suara -> web/data.js"""
import json,subprocess,numpy as np
w=json.load(open('audio/words_raw.json'))
merge={11:(12,'a.s.'),21:(22,'tiba-tiba,'),43:(44,'Rupa-rupanya,'),63:(64,'Kadang-kadang'),91:(92,'Al-Kahfi,')}
fix={1:'Khidir',15:'Khidir,',23:'Khidir',34:'Khidir',7:'miskin?',45:'di hadapan',90:'Surah',83:'tunggu',84:'Part'}
out=[];i=0
while i<len(w):
    t,a,b=w[i]
    if i in merge: j,t=merge[i];b=w[j][2];i=j
    out.append([fix.get(i,t) if i not in [m[0] for m in merge.values()] else t,a,b]);i+=1
x=np.frombuffer(subprocess.run('ffmpeg -v error -i audio/voice.mp3 -ac 1 -ar 24000 -f f32le -'.split(),capture_output=True).stdout,np.float32)
n=int(np.ceil(len(x)/24000*30));e=np.array([np.sqrt(np.mean(x[max(0,k*800-200):k*800+900]**2)) for k in range(n)])
e=np.clip(e/np.percentile(e,92),0,1)
open('web/data.js','w').write(f'const WORDS={json.dumps(out)};const ENV={json.dumps([round(float(v),2) for v in e])};const N={n};')
print(n,len(out),' '.join(o[0] for o in out))
