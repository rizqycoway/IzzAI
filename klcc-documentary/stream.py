"""python stream.py EXRDIR OUTDIR : finish frames as soon as every key frame they need exists; exits when all 1200 are done."""
import os,sys,time,cv2
from post import frame,SHOTS,STEP
d,o=sys.argv[1:3];os.makedirs(o,exist_ok=True);N=1200
KEYS={'s1':range(0,252,3),'s2':range(230,492,2),'s3':range(470,732,2),'s4':range(711,1203,3)}
def need(f):
    r=[]
    for s,(a,b) in SHOTS.items():
        if a-1e-6<=f/30<b-1e-6:
            q=STEP[s];lo=f-f%q;r+=[(s,k) for k in (lo-q,lo,lo+q,lo+2*q) if k in KEYS[s]]
    return r
todo=[f for f in range(N) if not os.path.exists(f'{o}/{f:05d}.png')]
while todo:
    n=0
    for f in list(todo):
        if all(os.path.exists(f'{d}/{s}_{k:05d}.exr') for s,k in need(f)):
            p=f'{o}/{f:05d}.png';cv2.imwrite(p[:-4]+'.tmp.png',frame(d,f)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]);os.replace(p[:-4]+'.tmp.png',p);todo.remove(f);n+=1
    print('left',len(todo),flush=True)
    if not n: time.sleep(10)
print('ALL FRAMES DONE')
