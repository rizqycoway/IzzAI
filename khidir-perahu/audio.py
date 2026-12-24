"""Muzik lembut (sintesis) + bunyi kesan CC0 dari ../sfx-library -> out/audio.wav. Suara asal tidak diubah."""
import numpy as np,subprocess,glob,wave
R=44100
def load(f,ss=0,d=None):
    a=['ffmpeg','-v','error','-ss',str(ss)]+(['-t',str(d)] if d else [])+['-i',f,'-ac','2','-ar',str(R),'-f','f32le','-']
    return np.frombuffer(subprocess.run(a,capture_output=True,check=True).stdout,np.float32).reshape(-1,2).astype(float)
V=load('audio/voice.mp3');N=len(V);T=N/R;t=np.arange(N)/R
rng=np.random.default_rng(4)
hz=lambda m:440*2**((m-69)/12)
def lp(x,fc):
    X=np.fft.rfft(x,axis=0);f=np.fft.rfftfreq(len(x),1/R);g=1/(1+(f/fc)**4);return np.fft.irfft(X*(g[:,None] if x.ndim>1 else g),len(x),axis=0)
def env(a,b,fi=.8,fo=1.2):return np.clip((t-a)/fi,0,1)*np.clip((b-t)/fo,0,1)
mus=np.zeros((N,2))
# (mula, tamat, akord midi, petikan?)
C=[(0,3.4,[50,57,62,65]),(3.4,6.6,[46,53,62,65]),(6.6,9.6,[48,55,60,64]),(9.6,13.4,[50,56,62]),(13.4,17.3,[43,55,58,62]),(17.3,19.9,[50,57,62,65]),(19.9,22.4,[46,53,58,65]),(22.4,25,[45,52,57,61]),(25,28.9,[38,50,53,57]),(28.9,31.4,[46,53,58,62]),(31.4,33.7,[41,53,57,60]),(33.7,36.6,[50,57,60,65]),(36.6,38.5,[46,58,62,65]),(38.5,40.4,[48,55,60,64]),(40.4,42.3,[41,53,57,60]),(42.3,44.2,[48,55,60,64]),(44.2,46.9,[46,53,58,62]),(46.9,T+1,[41,53,57,60,65])]
for a,b,ch in C:
    e=env(a-.4,b+.6)
    for k,m in enumerate(ch):
        for s,d in((0,-.0018),(1,.0018)):
            f=hz(m)*(1+d*(1 if k%2 else -1));mus[:,s]+=e*(np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t+k)+.12*np.sin(6*np.pi*f*t))*(.10 if k else .13)*(1+.12*np.sin(2*np.pi*.23*t+k))
def pluck(m,at,v):
    n=int(R*1.7);f=hz(m);P=int(R/f);b=lp(rng.uniform(-1,1,P),4200);o=np.empty(n);buf=b.copy()
    for i in range(0,n,P):
        q=min(P,n-i);o[i:i+q]=buf[:q];buf=.994*.5*(buf+np.roll(buf,1))
    o*=np.minimum(1,np.arange(n)/90)*np.exp(-np.arange(n)/R*1.6);i=int(at*R)
    if i<N:q=min(n,N-i);pan=.5+.25*np.sin(at*2.1);mus[i:i+q,0]+=o[:q]*v*(1-pan)*1.4;mus[i:i+q,1]+=o[:q]*v*pan*1.4
beat=60/84
for a,b,ch in C:
    if a in(9.6,22.4,25):continue
    p=[c+12 for c in ch[1:]];pat=[0,1,2,1,len(p)-1,2 if len(p)>2 else 1,1,0];k=0;x=a+.05
    while x<min(b,T-.8):pluck(p[pat[k%8]%len(p)],x,.34 if k%4==0 else .24);k+=1;x+=beat/2 if k%8 not in(4,) else beat
mus=lp(mus,5200)
# gema ringkas
for d,g in((.11,.28),(.23,.2),(.37,.13)):
    q=int(d*R);mus[q:]+=mus[:-q][:,::-1]*g
mus*=(np.clip(t/1,0,1)*np.clip((T-t)/1.5,0,1))[:,None]
# bunyi kesan
L='../sfx-library/openverse/';fx=np.zeros((N,2))
def put(name,at,peak,ss=0,d=None,fi=.004,fo=.08,fc=None):
    x=load(glob.glob(L+name+'*.mp3')[0],ss,d)
    if ss==0:
        i=np.argmax(np.abs(x).max(1)>.04*np.abs(x).max());x=x[i:]
    if fc:x=lp(x,fc)
    x=x/np.abs(x).max()*peak;n=len(x);k=np.arange(n)/R;x=x*(np.clip(k/fi,0,1)*np.clip((n/R-k)/fo,0,1))[:,None]
    i=int(at*R);q=min(n,N-i);fx[i:i+q]+=x[:q]
for x in(3.42,13.4,17.3,22.35,24.95,28.8,33.6,40.3,44.1):put('swoosh_swoosh_3',x-.25,.16,fc=5000)
for x in(.42,1.95,4.0,5.6,6.4,7.7,13.75,19.35,20.3,23.9,29.55,32.5,35.6,41.2):put('pop_pop_2',x,.10,fc=6000)
for x in(15.4,46.0,47.2,43.2):put('paper_paper_flip_1',x,.12,d=.5)
put('riser_riser',10.0,.17,fo=.1);put('impact_hit_door_wood_impact',12.0,.42,d=1.3,fo=.5);put('boom_boom_impact_2',12.0,.26,d=2,fo=1)
put('boom_bass_boom',25.9,.26,d=3,fo=1.5);put('boom_bass_boom',22.7,.13,d=2.4,fo=1.2)
for x in(27.2,27.6,27.95):put('footstep_footstep_on_wood',x-.35,.13,d=.4)
put('notification_chime',31.55,.13,d=1.5,fo=.6);put('notification_chime',38.1,.13,d=1.5,fo=.6)
put('rain_rain_thunder',34.9,.2,d=2.2,fo=1,fi=.05);put('click_ui_button',42.38,.2)
put('rain_rain_2',33.5,.12,d=3.9,fi=.5,fo=1.1)
# ombak + air memancut
nz=rng.normal(size=(N,2));low=lp(nz,520);low/=np.abs(low).max();hi=lp(nz[::-1],2600);hi/=np.abs(hi).max()
sea=sum(env(a,b,.5,.5) for a,b in((0,9.5),(13.3,33.6)));fx+=low*(sea*(.055+.03*np.sin(2*np.pi*.21*t)))[:,None];fx+=hi*(.2*env(12.02,13.6,.05,.5))[:,None]
def rms(x):
    b=x[:len(x)//4410*4410].mean(1).reshape(-1,4410);r=np.sqrt((b**2).mean(1));r=r[r>r.max()*.05];return np.sqrt((r**2).mean())
v=rms(V);mus*=v*.13/rms(mus)  # ~ -18 dB bawah suara
pk=np.abs(V).max();fx=np.clip(fx*pk*.9,-.5*pk,.5*pk)
mix=V+mus+fx;print('suara',20*np.log10(v),'muzik rel',20*np.log10(rms(mus)/v),'fx rel',20*np.log10(rms(fx)/v),'puncak',np.abs(mix).max())
mix*=.89*10**(0)/np.abs(mix).max()
w=wave.open('out/audio.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(R);w.writeframes((mix*32767).astype('<i2').tobytes());w.close()
