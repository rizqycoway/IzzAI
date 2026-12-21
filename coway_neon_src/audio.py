import numpy as np, soundfile as sf, subprocess
SR=48000; DUR=32.0; N=int(SR*DUR)
U="/root/.claude/uploads/97f62e25-42ba-5cd2-b840-224a4e792a11"
L="/home/user/IzzAI/sfx-library/openverse"
def load(path):
    raw=subprocess.run(["ffmpeg","-v","error","-i",path,"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
    return np.frombuffer(raw,np.float32).astype(np.float64)
def db(x): return 10**(x/20)
def rms(x): return np.sqrt((x**2).mean()+1e-12)
voice=load(f"{U}/7b298bb8-4793.mp4")[:N]; voice=np.pad(voice,(0,N-len(voice)))
voice*= db(-18)/rms(voice[voice!=0]) if True else 1
# --- music: soft pluck + pad + light beat, 112 bpm
t=np.arange(N)/SR; bpm=112; beat=60/bpm
def note(f): return 440*2**((f-69)/12)
chords=[[60,64,67],[55,59,62],[57,60,64],[53,57,60]]  # C G Am F
mus=np.zeros(N)
bar=beat*4
for b in range(int(DUR/bar)+1):
    ch=chords[b%4]; t0=b*bar
    # pad
    i0=int(t0*SR); i1=min(N,int((t0+bar)*SR)); tt=np.arange(i1-i0)/SR
    env=np.minimum(1,tt/0.4)*np.minimum(1,(bar-tt)/0.4)
    for m in ch: mus[i0:i1]+=0.05*env*(np.sin(2*np.pi*note(m)*tt)+0.3*np.sin(2*np.pi*note(m)*2.003*tt))
    mus[i0:i1]+=0.06*env*np.sin(2*np.pi*note(ch[0]-24)*tt)
    # pluck arpeggio 8ths
    seq=[ch[0]+12,ch[1]+12,ch[2]+12,ch[1]+12]*2
    for k,m in enumerate(seq):
        s=t0+k*beat/2; i=int(s*SR)
        if i>=N: break
        ln=min(N-i,int(0.45*SR)); tt=np.arange(ln)/SR
        mus[i:i+ln]+=0.07*np.exp(-tt*9)*(np.sin(2*np.pi*note(m)*tt)+0.25*np.sin(2*np.pi*note(m)*3*tt)*np.exp(-tt*20))
    # soft kick on 1,3 and hat offbeats
    for k in range(4):
        s=t0+k*beat; i=int(s*SR)
        if i>=N: break
        if k%2==0:
            ln=min(N-i,int(0.25*SR)); tt=np.arange(ln)/SR
            mus[i:i+ln]+=0.25*np.sin(2*np.pi*(50+90*np.exp(-tt*30))*tt)*np.exp(-tt*14)
        j=int((s+beat/2)*SR)
        if j<N:
            ln=min(N-j,int(0.06*SR)); rng=np.random.default_rng(j)
            mus[j:j+ln]+=0.03*rng.standard_normal(ln)*np.exp(-np.arange(ln)/SR*70)
mus*=db(-22)/rms(mus)  # music well under the voice (-18 rms)
fade=np.minimum(1,t/1.0)*np.minimum(1,(DUR-t)/1.5); mus*=fade
# duck music a bit under speech
env=np.convolve(np.abs(voice),np.ones(4800)/4800,mode="same"); duck=1-0.35*np.clip(env/ (env.max()*0.3),0,1)
mus*=duck
# --- sfx
sfx=np.zeros(N)
wh=load(f"{L}/whoosh_little_whoosh_3.mp3"); wh=wh[:int(0.3*SR)]*np.linspace(1,0,min(len(wh),int(0.3*SR)))**1.5
pp=load(f"{L}/pop_pop_2.mp3"); pp=pp[:int(0.2*SR)]
wh*=db(-30)/np.abs(wh).max()*1.0; pp*=db(-30)/np.abs(pp).max()
def add(x,at):
    i=int(at*SR); ln=min(len(x),N-i); sfx[i:i+ln]+=x[:ln]
for c in [3.86,7.40,11.0,18.70,23.45,26.40,28.10]: add(wh,c-0.12)
for p in [0.1,4.55,8.02,9.30,19.38,20.45,22.05,24.48,25.50,30.38]: add(pp,p)
mix=voice+mus+sfx
mix/=max(1,np.abs(mix).max()/0.95)
sf.write("audio.wav",np.stack([mix,mix],1).astype(np.float32),SR)
print("peak",np.abs(mix).max(),"voice",20*np.log10(rms(voice)),"music",20*np.log10(rms(mus)))
