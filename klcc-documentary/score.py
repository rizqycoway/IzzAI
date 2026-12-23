"""Original orchestral score (FluidR3 GM samples through fluidsynth) + SFX + the user's narration -> mix.wav, exactly 40 s."""
import numpy as np,subprocess,sys,soundfile as sf,struct,os
from scipy.signal import butter,sosfiltfilt,fftconvolve
SR=48000;D=40.0;N=int(SR*D);W=sys.argv[1];NARR=sys.argv[2];LIB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sfx-library','openverse');rng=np.random.default_rng(4)
# ---- score: D major, 90 bpm, 3 beats = 2 s, each scene = 4 bars of 2 s
ev=[]  # (time,bytes)
def note(ch,p,t,d,v): ev.append((t,bytes([0x90|ch,p,int(v)])));ev.append((t+d,bytes([0x80|ch,p,0])))
for ch,pr in enumerate((48,48,60,0,46,52,47,42,61)): ev.append((0,bytes([0xC0|ch,pr])));ev.append((0,bytes([0xB0|ch,91,75])))
CH=[ # one chord per 2 s: (bass, triad)
 (38,(57,62,66)),(38,(57,62,66)),(43,(59,62,67)),(45,(57,61,64)),
 (47,(59,62,66)),(43,(59,62,67)),(38,(57,62,66)),(45,(57,61,64)),
 (43,(59,62,67)),(45,(61,64,69)),(42,(57,61,66)),(47,(59,62,66)),
 (40,(59,64,67)),(43,(59,62,67)),(38,(57,62,66)),(45,(57,61,64)),
 (43,(59,62,67)),(45,(61,64,69)),(38,(62,66,69)),(38,(62,66,69))]
dyn=np.interp(np.arange(20),[0,3,4,7,8,11,12,15,16,18,19],[44,56,60,86,58,72,54,68,84,104,104])
for i,(b,tr) in enumerate(CH):
    t=i*2.;v=dyn[i];L=2.12 if i<18 else (2.1 if i==18 else 1.7)
    for p in tr: note(0,p,t,L,v*.8)
    note(1,b,t,L,v*.9);note(7,b+12,t,L,v*.7)
    if i>=6 and i not in(8,9,12,13): [note(5,p+0,t,L,v*.55) for p in tr]
    if 4<=i<8 or i>=16:                                       # pulsing low strings
        for k in range(8): note(7,b+(12 if k%2 else 0),t+k*.25,.2,v*(.85 if k%4==0 else .6))
    arp=[tr[0]+12,tr[1]+12,tr[2]+12,tr[1]+12]*2
    if i<4 or 8<=i<16:
        for k,p in enumerate(arp): note(3 if i<4 or i>=12 else 4,p,t+k*.25,1.2,38+10*(k==0)+v*.12)
    if i in(4,6,16,18): note(6,38 if i!=16 else 43,t,1.8,v)
    if i in(7,17):
        for k in range(16): note(6,45,t+k*.125,.12,30+k*4.5)
    if i>=17: [note(8,p-12,t,L,v*.7) for p in tr]
mel=[(2,66,1.5),(3.5,69,.5),(4,71,1.5),(5.5,69,.5),(6,64,2),(10,71,1),(11,74,1),(12,69,1.5),(13.5,66,.5),(14,69,2),(16,74,2),(18,73,1.5),(19.5,69,.5),(20,69,2),(22,66,2),(26,71,1.5),(27.5,74,.5),(28,69,2),(30,69,1),(31,73,1),(32,74,1.5),(33.5,71,.5),(34,76,2),(36,74,3.4)]
for t,p,d in mel: note(2,p-(0 if t>=32 else 0),t,d+.05,54+.38*np.interp(t,np.arange(20)*2,dyn));
for t,p,d in mel:
    if t>=26: note(0,p+12,t,d+.05,58+.3*np.interp(t,np.arange(20)*2,dyn))
ev.sort(key=lambda e:(e[0],e[1][0]&0xF0!=0x80))
def vl(n):
    o=[n&127];n>>=7
    while n:o.insert(0,(n&127)|128);n>>=7
    return bytes(o)
tk=b'\x00\xff\x51\x03'+(500000).to_bytes(3,'big');last=0
for t,b in ev: T=int(round(t*960));tk+=vl(T-last)+b;last=T
tk+=b'\x00\xff\x2f\x00';open(f'{W}/score.mid','wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(tk))+tk)
subprocess.run(['fluidsynth','-ni','-q','-g','.5','-r',str(SR),'-F',f'{W}/score.wav','/usr/share/sounds/sf2/FluidR3_GM.sf2',f'{W}/score.mid'],check=True,stdout=subprocess.DEVNULL)
def fit(x):
    x=x if x.ndim==2 else np.c_[x,x];o=np.zeros((N,2));k=min(N,len(x));o[:k]=x[:k];return o
def filt(x,kind,f,o=2): return sosfiltfilt(butter(o,f,kind,fs=SR,output='sos'),x,axis=0)
mus=fit(sf.read(f'{W}/score.wav')[0])
ir=rng.normal(size=(int(SR*2.6),2))*np.exp(-np.arange(int(SR*2.6))/SR*2.6)[:,None];ir=filt(filt(ir,'low',5200),'high',180);ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(mus[:,c],ir[:,c])[:N] for c in(0,1)],1);mus=mus+.38*wet
mus/=np.sqrt((mus**2).mean())
# ---- effects
t=np.arange(N)/SR
def env(a,b,fi=.6,fo=.6): return np.clip((t-a)/fi,0,1)*np.clip((b-t)/fo,0,1)
def nz(): return rng.normal(size=(N,2))
def lib(name,at,gain,dur=None,rate=1.):
    p=f'{LIB}/{name}.mp3';x=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(int(SR/rate)),'-f','f32le','-'],capture_output=True,check=True).stdout;x=np.frombuffer(x,np.float32).reshape(-1,2).astype(float)
    if dur: x=x[:int(dur*SR)]
    x=x/(np.abs(x).max()+1e-9);k=min(len(x),int(.05*SR));x[-k:]*=np.linspace(1,0,k)[:,None];o=np.zeros((N,2));i=int(at*SR);m=min(len(x),N-i);o[i:i+m]=x[:m]*gain;return o
slow=lambda f,p:.5+.5*np.sin(2*np.pi*f*t+p)
wind=filt(nz(),'band',(120,650));wind/=wind.std()
fx=wind*((.010+.012*slow(.13,0))*(env(0,8.2)+1.2*env(16,24.2,.8,.8)+.8*env(33,40,2,1)))[:,None]
f=filt(nz(),'band',(700,7000));f/=f.std();fx+=f*(.013*(.7+.3*slow(.4,1))*env(23.8,34,.8,4))[:,None]              # fountain spray
rum=filt(nz(),'band',(40,170));rum/=rum.std();fx+=rum*(.02*env(8.2,15.4)*(.7+.3*slow(1.1,0)))[:,None]                  # site machinery
for k in range(11):                                                                                                # hammer on steel, far away
    a=8.7+k*.57+rng.uniform(-.12,.12);u=np.clip(t-a,0,None);h=sum(np.sin(2*np.pi*q*u)*np.exp(-u*d) for q,d in((523*(1+.05*(k%3)),16),(1410,22),(2730,34),(4120,50)))*(t>=a);pan=rng.uniform(.25,.75);fx+=np.c_[h*(1-pan),h*pan]*.011
for at in(7.45,15.45,23.45): fx+=lib('swoosh_swoosh_15_windy',at,.10,2.)
fx+=lib('boom_bass_boom',32.0,.16,3.)+lib('boom_boom_impact_2',36.0,.10,3.)
# ---- narration: 5 scene lines, tempo-matched so all of it fits in 40 s
segs=[(0.0,6.83,.45),(7.30,16.64,7.15),(17.23,25.36,16.1),(25.87,32.60,24.35),(33.0,42.34,30.95)];TEMPO=1.075
nar=np.zeros(N);NX,NSR=sf.read(NARR)
for i,(a,b,at) in enumerate(segs):
    sf.write(f'{W}/cut{i}.wav',NX[int(a*NSR):int(b*NSR)],NSR);subprocess.run(['ffmpeg','-v','error','-y','-i',f'{W}/cut{i}.wav','-af',f'atempo={TEMPO},highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,aresample={SR}','-ac','1',f'{W}/n{i}.wav'],check=True)
    x=sf.read(f'{W}/n{i}.wav')[0];k=int(.012*SR);x[:k]*=np.linspace(0,1,k);x[-k:]*=np.linspace(1,0,k);j=int(at*SR);print('line',i+1,round(at,2),'->',round(at+len(x)/SR,2));assert at+len(x)/SR<=39.8
    nar[j:j+len(x)]+=x
nar*=10**(-17.5/20)/np.sqrt((nar[np.abs(nar)>.01]**2).mean())
lv=np.sqrt(np.maximum(filt(nar**2,'low',2.2,1),0));duck=1-.52*np.clip(lv/.07,0,1)
mfade=np.clip(t/1.,0,1)*np.clip((D-t)/1.3,0,1)
mix=mus*(.062*duck*mfade)[:,None]+fx*(.55+.45*duck)[:,None]*np.clip((D-t)/.8,0,1)[:,None]+nar[:,None]
pk=np.abs(mix).max();mix=np.tanh(mix*1.15)/1.15 if pk>.85 else mix;sf.write(f'{W}/mix_raw.wav',mix,SR,subtype='PCM_24')
subprocess.run(['ffmpeg','-v','error','-y','-i',f'{W}/mix_raw.wav','-af','loudnorm=I=-15:TP=-1.5:LRA=9','-ar',str(SR),'-t','40',f'{W}/mix.wav'],check=True)
r=lambda x:round(20*np.log10(np.sqrt((x**2).mean())+1e-9),1)
print('music',r(mus*.062*(duck*mfade)[:,None]),'fx',r(fx),'nar',r(nar[np.abs(nar)>.01]))
for i in range(20): print(i*2,r(mus[i*2*SR:(i+1)*2*SR]*.062),end=' | ')
