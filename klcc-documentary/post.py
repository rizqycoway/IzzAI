"""Finishing pass: temporal reprojection to 1080x1920@30, haze, ray-marched clouds, fountains, traffic, bloom, grade.
python post.py EXRDIR OUTDIR a:b[:step] [--step 2]"""
import sys,os,argparse,numpy as np,cv2,OpenEXR
from numba import njit,prange
from cams import cam,basis,SHOTS,W,H
F32=np.float32
def tex(n=96,seed=0):
    """tileable fbm volume"""
    g=np.random.default_rng(seed);f=np.fft.fftfreq(n)*n;k=np.sqrt(f[:,None,None]**2+f[None,:,None]**2+f[None,None,:]**2);k[0,0,0]=1
    a=k**-1.75;a[k<2.5]=0;x=np.fft.ifftn(np.fft.fftn(g.normal(size=(n,)*3))*a).real;x-=x.mean();x/=x.std();return x.astype(F32)
@njit(fastmath=True)
def tri(T,x,y,z):
    n=T.shape[0];ix=int(np.floor(x));iy=int(np.floor(y));iz=int(np.floor(z));fx=x-ix;fy=y-iy;fz=z-iz
    ix%=n;iy%=n;iz%=n;jx=(ix+1)%n;jy=(iy+1)%n;jz=(iz+1)%n
    a=T[ix,iy,iz]*(1-fz)+T[ix,iy,jz]*fz;b=T[ix,jy,iz]*(1-fz)+T[ix,jy,jz]*fz;c=T[jx,iy,iz]*(1-fz)+T[jx,iy,jz]*fz;d=T[jx,jy,iz]*(1-fz)+T[jx,jy,jz]*fz
    return (a*(1-fy)+b*fy)*(1-fx)+(c*(1-fy)+d*fy)*fx
@njit(fastmath=True)
def dens(T,x,y,z,z0,z1,thr,sc,ox,oy):
    h=(z-z0)/(z1-z0)
    if h<=0 or h>=1: return 0.
    s=min(h*5,1.)*min((1-h)*1.6,1.)
    d=tri(T,(x+ox)*sc,(y+oy)*sc,z*sc*1.7)*.62-thr-(1-s)*1.1
    if d<-.45: return 0.
    d+=.33*tri(T,(x+ox)*sc*4.3+17,(y+oy)*sc*4.3,z*sc*5.1+oy*sc)+.13*tri(T,(x+ox)*sc*13.7+5,(y+oy)*sc*13.7,z*sc*15.+31)
    return max(d,0.)
@njit(parallel=True,fastmath=True)
def clouds(T,p,R,U,F,tanv,h,w,depth,z0,z1,thr,sc,ext,ox,oy,sun,sc_c,am_c,far,steps,seed,haze,near):
    out=np.zeros((h,w,4),np.float32)
    for j in prange(h):
        for i in range(w):
            a=((i+.5)/w*2-1)*tanv*w/h;b=(1-(j+.5)/h*2)*tanv
            dx=F[0]+R[0]*a+U[0]*b;dy=F[1]+R[1]*a+U[1]*b;dz=F[2]+R[2]*a+U[2]*b
            D=depth[j,i];t0=near;t1=min(D,far)                        # ray parameter == view-space z
            if abs(dz)<1e-5: dz=1e-5
            ta=(z0-p[2])/dz;tb=(z1-p[2])/dz
            if ta>tb: ta,tb=tb,ta
            t0=max(t0,ta);t1=min(t1,tb)
            if t1<=t0: continue
            L=np.sqrt(dx*dx+dy*dy+dz*dz);cs=(dx*sun[0]+dy*sun[1]+dz*sun[2])/L;ph=.55+.9*max(cs,0.)**6+.35*(cs*.5+.5)
            n=steps;dt=(t1-t0)/n
            v=52.9829189*((.06711056*i+.00583715*j+.754877*(seed%64))%1);t=t0+dt*(v%1);tr=1.;r=g=bb=0.
            for k in range(n):
                x=p[0]+dx*t;y=p[1]+dy*t;z=p[2]+dz*t;d=dens(T,x,y,z,z0,z1,thr,sc,ox,oy)
                if d>0:
                    s=0.
                    for m in range(1,4): q=(z1-z0)*.13*m;s+=dens(T,x+sun[0]*q,y+sun[1]*q,z+sun[2]*q,z0,z1,thr,sc,ox,oy)*(z1-z0)*.13
                    li=np.exp(-s*ext*.55)*.85+.15*np.exp(-s*ext*.12);fa=np.exp(-t*L*haze)
                    al=(1-np.exp(-d*ext*dt*L))*fa;hh=.6+.4*(z-z0)/(z1-z0)
                    r+=tr*al*(li*ph*sc_c[0]+am_c[0]*hh);g+=tr*al*(li*ph*sc_c[1]+am_c[1]*hh);bb+=tr*al*(li*ph*sc_c[2]+am_c[2]*hh);tr*=1-al
                    if tr<.02: break
                t+=dt
            out[j,i,0]=r;out[j,i,1]=g;out[j,i,2]=bb;out[j,i,3]=1-tr
    return out
@njit(parallel=True,fastmath=True)
def splat(img,dep,xy,z,rad,col,tol):
    """additive gaussian sprites, depth tested. bands keep threads apart"""
    h,w=dep.shape;nb=16
    for b in prange(nb):
        y0=b*h//nb;y1=(b+1)*h//nb
        for k in range(len(z)):
            R=rad[k];cx=xy[k,0];cy=xy[k,1];e=int(R*2.6)+1
            if z[k]<2 or cx<-e or cx>w+e or cy+e<y0 or cy-e>=y1: continue
            for j in range(max(y0,int(cy)-e),min(y1,int(cy)+e+1)):
                for i in range(max(0,int(cx)-e),min(w,int(cx)+e+1)):
                    if dep[j,i]+tol[k]<z[k]: continue
                    g=np.exp(-((i+.5-cx)**2+(j+.5-cy)**2)/(R*R))
                    for c in range(3): img[j,i,c]+=g*col[k,c]
class Cam:
    def __init__(s,shot,t,w=W,h=H):
        p,tg,fv=cam(shot,t);s.p=p;s.r,s.u,s.f=basis(p,tg);s.tan=np.tan(np.radians(fv)/2);s.w=w;s.h=h;s.k=h/2/s.tan
    def proj(s,P):
        d=P-s.p;z=d@s.f;zz=np.maximum(z,1e-3);return np.stack([s.w/2+(d@s.r)/zz*s.k,s.h/2-(d@s.u)/zz*s.k],-1),z
@njit(parallel=True,fastmath=True)
def reproj(col,dep,ap,ar,au,af,ak,bp,br,bu,bf,bk,W,H,guess,own):
    """Resample key frame A into output view B. fixed-point search for the A pixel that lands on each B pixel."""
    h,w=dep.shape;s=H/h;out=np.zeros((H,W,6),np.float32)               # rgb, depth in B, confidence
    for j in prange(H):
        for i in range(W):
            x=i+.5;y=j+.5;qx=x;qy=y;err=1e9;zb=0.;D=0.
            for it in range(7):
                ii=min(max(int(qx/s),0),w-1);jj=min(max(int(qy/s),0),h-1);D=dep[jj,ii]
                if it==0 and own: err=0.;zb=D;break
                D=min(D,30000.)
                a=(qx-W/2)/ak;b=-(qy-H/2)/ak
                X=ap[0]+(af[0]+ar[0]*a+au[0]*b)*D-bp[0];Y=ap[1]+(af[1]+ar[1]*a+au[1]*b)*D-bp[1];Z=ap[2]+(af[2]+ar[2]*a+au[2]*b)*D-bp[2]
                zb=X*bf[0]+Y*bf[1]+Z*bf[2]
                if zb<1: break
                px=W/2+(X*br[0]+Y*br[1]+Z*br[2])/zb*bk;py=H/2-(X*bu[0]+Y*bu[1]+Z*bu[2])/zb*bk;ex=x-px;ey=y-py;err=ex*ex+ey*ey
                if err<.004: break
                qx+=ex;qy+=ey
            if qx<-1 or qy<-1 or qx>W+1 or qy>H+1: err=1e3
            # Catmull-Rom sample
            u=qx/s-.5;v=qy/s-.5;iu=int(np.floor(u));iv=int(np.floor(v));fu=u-iu;fv=v-iv
            wx=(-.5*fu+fu*fu-.5*fu**3,1-2.5*fu*fu+1.5*fu**3,.5*fu+2*fu*fu-1.5*fu**3,-.5*fu*fu+.5*fu**3);wy=(-.5*fv+fv*fv-.5*fv**3,1-2.5*fv*fv+1.5*fv**3,.5*fv+2*fv*fv-1.5*fv**3,-.5*fv*fv+.5*fv**3)
            for c in range(4):
                S=0.;lo=1e9;hi=-1e9
                for m in range(4):
                    yy=min(max(iv-1+m,0),h-1)
                    for n in range(4):
                        q=col[yy,min(max(iu-1+n,0),w-1),c];S+=q*wx[n]*wy[m]
                        if 0<m<3 and 0<n<3: lo=min(lo,q);hi=max(hi,q)
                out[j,i,c if c<3 else 5]=min(max(S,lo),hi)
            out[j,i,3]=min(zb,30000.);out[j,i,4]=1/(1+err*3)
    return out
@njit(parallel=True,fastmath=True)
def fuse(A,wg):
    n,H,W,_=A.shape;o=np.zeros((H,W,5),np.float32)
    for j in prange(H):
        for i in range(W):
            z=1e9;bw=0.;                                                     # nearest confident surface wins
            for k in range(n):
                if A[k,j,i,4]>.45 and A[k,j,i,3]<z and wg[k]>=.99: z=A[k,j,i,3]
            if z>1e8:
                for k in range(n):
                    if A[k,j,i,4]*wg[k]>bw: bw=A[k,j,i,4]*wg[k];z=A[k,j,i,3]
            s=0.;r=g=b=al=0.;s2=0.
            for k in range(n):
                q=wg[k]*A[k,j,i,4]
                if abs(A[k,j,i,3]-z)>z*.012+.8: q*=.02
                q=q*q+1e-9;s2+=q;al+=q*A[k,j,i,5]
                q/=(.35+max(A[k,j,i,0],A[k,j,i,1],A[k,j,i,2]));s+=q;r+=q*A[k,j,i,0];g+=q*A[k,j,i,1];b+=q*A[k,j,i,2]
            o[j,i,0]=r/s;o[j,i,1]=g/s;o[j,i,2]=b/s;o[j,i,3]=z;o[j,i,4]=al/s2
    return o
_c={}
def load(d,shot,f):
    k=(shot,f)
    if k not in _c:
        fn=f'{d}/{shot}_{f:05d}.exr'
        if not os.path.exists(fn): return None
        x=OpenEXR.File(fn);c=x.parts[0].channels['ViewLayer.Combined'].pixels[...,:4].astype(F32);z=np.minimum(x.parts[1].channels['ViewLayer.Depth.Z'].pixels.astype(F32),30000)
        if len(_c)>8: _c.pop(next(iter(_c)))
        _c[k]=(np.ascontiguousarray(c),np.ascontiguousarray(z))
    return _c[k]
STEP={'s1':3,'s2':1,'s3':2,'s4':3}
def beauty(d,shot,f,step):
    step=step or STEP[shot]
    a,b=(int(round(x*30)) for x in SHOTS[shot]);B=Cam(shot,f/30);lo=f-f%step
    ks=[(lo,1.)] if f==lo else [(lo,1.),(lo+step,1.)]
    ks+=[(lo-step,.6),(lo+step*(1 if f==lo else 2),.6)]
    L=[];wg=[]
    for k,q in ks:
        x=load(d,shot,k)
        if x is None: continue
        A=Cam(shot,k/30);L.append(reproj(x[0],x[1],A.p,A.r,A.u,A.f,A.k,B.p,B.r,B.u,B.f,B.k,W,H,0,k==f));wg.append(q)
    if not L: raise SystemExit(f'missing {shot} {f}')
    if len(L)>1 and max(wg)<1: wg=[1.]*len(wg)
    return fuse(np.stack(L),np.array(wg,F32)),B
# ------------------------------------------------------------------ looks
LK={'s1':dict(fog=(.00015,240),fs=(1.55,.80,.34),fa=(.33,.34,.46),ex=1.12,sat=1.30,cl=[(820,1500,.62,.0062,.0045,(2.0,1.02,.46),(.27,.27,.40),13000,64,9),(20,130,.40,.012,.0022,(1.25,.72,.38),(.46,.40,.42),9000,34,6)]),
    's2':dict(fog=(.00013,300),fs=(.95,.76,.52),fa=(.46,.49,.52),ex=.88,sat=.95,cl=[(900,1700,.42,.0058,.0042,(1.5,1.22,.88),(.30,.35,.43),14000,56,130)]),
    's3':dict(fog=(.00013,300),fs=(.95,.82,.64),fa=(.50,.60,.74),ex=.80,sat=1.08,cl=[(1000,1800,.40,.0056,.0040,(1.25,1.05,.82),(.40,.47,.58),16000,52,22)]),
    's4':dict(fog=(.00015,230),fs=(.13,.085,.085),fa=(.075,.060,.095),ex=1.4,sat=1.15,cl=[(850,1700,.30,.0056,.0034,(.035,.035,.055),(.050,.052,.092),15000,52,14)])}
TX=tex()
def suns(shot,t):
    if shot=='s4': return np.array((.2,-.3,.93))
    az,el={'s1':(62,11.5),'s2':(-60+(t-7.7)/8.6*115,30+22*np.sin((t-7.7)/8.6*np.pi)),'s3':(28,30)}[shot];az,el=np.radians((az,el));return np.array((np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)))
def sprites():
    """static night lamps + traffic polylines"""
    from build import warp,GX,GY,in_park,lake_poly
    g=np.random.default_rng(8);L=[]
    for s,n in((1.12,40),(1.40,46),(1.80,60)):
        P=lake_poly(n,s)-(0,(1-s)*-265);L.append(np.c_[P,np.full(n,4.6)])
    lamps=np.vstack(L);ys=np.arange(-2600,5000,20.);xs=np.arange(-3000,3001,20.);R=[]
    for i,x in enumerate(GX):
        if abs(x)<2600: R.append((warp(np.c_[np.full(len(ys),x),ys]),i%4==0))
    for i,y in enumerate(GY):
        if y<4600: R.append((warp(np.c_[xs,np.full(len(xs),y)]),i%4==0))
    cars=[]
    for P,big in R:
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=int(l[-1]/(26 if big else 60))
        for dr in(1,-1): cars.append((P,l,g.uniform(0,l[-1],n),g.uniform(9,17,n),dr,3.6 if big else 2.4))
    q=[]
    for P,big in R:
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];s=np.arange(0,l[-1],38. if big else 52.);x=np.c_[np.interp(s,l,P[:,0]),np.interp(s,l,P[:,1])];x=x[~in_park(x)];q.append(np.c_[x+g.uniform(-8,8,x.shape),np.where(g.random(len(x))<.6,g.uniform(7,11,len(x)),g.uniform(12,48,len(x)))])
    q=np.vstack(q);c=np.where(g.random((len(q),1))<.72,(1.,.55,.20),(.85,.92,1.))*g.uniform(.5,1.5,(len(q),1))
    global STREET;STREET=(q,c)
    return lamps,cars,in_park
_s=None
def night(img,dep,C,t):
    global _s
    if _s is None: _s=sprites()
    lamps,cars,ip=_s;P=[];Q=[];S=[]
    P.append(lamps);Q.append(np.tile((1.5,.85,.38),(len(lamps),1)));S.append(np.full(len(lamps),.55))
    for pl,l,o,v,dr,off in cars:
        s=(o+dr*v*t)%l[-1];x=np.c_[np.interp(s,l,pl[:,0]),np.interp(s,l,pl[:,1])];e=np.c_[np.interp(s+2,l,pl[:,0]),np.interp(s+2,l,pl[:,1])]-x;e/=np.linalg.norm(e,axis=1)[:,None]+1e-9
        x=x+np.c_[e[:,1],-e[:,0]]*off*dr;ok=~ip(x);x=x[ok];e=e[ok];tow=((C.p[:2]-x)*e*dr).sum(1)>0
        P.append(np.c_[x,np.full(len(x),1.2)]);Q.append(np.where(tow[:,None],(1.3,1.12,.85),(1.1,.09,.04)));S.append(np.full(len(x),.75))
    P.append(STREET[0]);Q.append(STREET[1]*1.5);S.append(np.full(len(STREET[0]),.62))
    b=(.5+.5*np.sin(t*4.2))**3;P.append(np.array([(-56,0,452.5),(56,0,452.5),(-1014,212,421.),(-2161,-448,680)]));Q.append(np.tile((3.2*b+.3,.12,.08),(4,1)));S.append(np.full(4,1.1))
    P=np.vstack(P);Q=np.vstack(Q);S=np.concatenate(S);xy,z=C.proj(P);px=S/np.maximum(z,1)*C.k;r=np.maximum(px,.85);Q=Q*np.minimum((px/r)**.75,1)[:,None]*np.exp(-np.maximum(z,0)*.00022)[:,None]*1.5
    splat(img,dep,xy.astype(F32),z.astype(F32),r.astype(F32),Q.astype(F32),np.full(len(z),3.,F32))
    # --- Lake Symphony fountains: ballistic droplets, choreographed heights, hue drifting
    G=9.81;rg=np.random.default_rng(11);pp=[];cc=[];vv=[]
    def jet(x,y,hh,lean,ph,hue,n,spr):
        T0=2*np.sqrt(2*45/G);age=rg.uniform(0,1,n)*T0;age=(age+t)%T0;te=t-age;hgt=hh(te,ph);v0=np.sqrt(2*G*np.maximum(hgt,.5))
        j=rg.normal(size=(n,3))*spr;vx=lean[0]+j[:,0];vy=lean[1]+j[:,1];zz=.6+v0*(1+.02*j[:,2])*age-.5*G*age**2;ok=zz>.5
        pp.append(np.c_[x+vx*age,y+vy*age,zz][ok]);h=hue+.07*te[ok]+.015*zz[ok]/10
        c=.5+.5*np.cos(2*np.pi*(h[:,None]+np.array((0,.33,.67))));w=np.clip(zz[ok]/35,0,1)[:,None]*.22+.10;cc.append((c*(1-w)+w)*np.exp(-zz[ok]/60)[:,None])
    big=lambda te,ph:20+16*np.sin(te*1.15+ph)+7*np.sin(te*2.7+ph*2)
    mid=lambda te,ph:9+6.5*np.sin(te*1.9+ph)
    for k in range(5): jet((k-2)*13,-262,big,(0,0),abs(k-2)*.7,.62,2600,.55)
    for k in range(28):
        a=k/28*2*np.pi;jet(46*np.cos(a),-262+21*np.sin(a),mid,(-3.4*np.cos(a),-2.0*np.sin(a)),k*np.pi/7,.85+.5*k/28,520,.34)
    for k in range(18):
        x=-92+k*184/17;jet(x,-247,mid,(2.6*np.sin(t*.9+k*.35),0),k*.55+1,.08,460,.32)
    P=np.vstack(pp).astype(float);Q=np.vstack(cc)
    xy,z=C.proj(P);px=.42/np.maximum(z,1)*C.k;r=np.maximum(px,.8);q=Q*(.34*np.minimum((px/r)**2,1))[:,None]
    splat(img,dep,xy.astype(F32),z.astype(F32),r.astype(F32),q.astype(F32),np.full(len(z),1.,F32))
    M=P.copy();M[:,2]=.8-P[:,2];M[:,0]+=.25*np.sin(P[:,2]*1.7+t*3);xy,z=C.proj(M)                                # mirror image, only where the water is
    d=M-C.p;s=(.4-C.p[2])/np.minimum(d[:,2],-1e-3);hit=C.p+d*s[:,None];e=np.hypot(hit[:,0]/118,(hit[:,1]+265)/56)<1;zw=(hit-C.p)@C.f
    splat(img,dep,xy[e].astype(F32),zw[e].astype(F32),(r[e]*1.5).astype(F32),(q[e]*.22).astype(F32),np.full(int(e.sum()),4.,F32))
def rampv(x,st):
    P=[u for u,_ in st];return np.stack([np.interp(x,P,[c[i] for _,c in st]) for i in range(3)],-1)
def skyc(shot,dirs,sun):
    """same gradients as build.light()"""
    z=np.abs(dirs[...,2])**.6
    if shot=='s4': return rampv(z,[(0,(.085,.055,.10)),(.18,(.050,.085,.23)),(.5,(.014,.045,.17)),(1,(.005,.017,.075))])
    if shot=='s1':
        g=(np.clip((dirs[...,0]*sun[0]+dirs[...,1]*sun[1])*.5+.5,0,1)**2)[...,None]
        return .9*(rampv(z,[(0,(.62,.42,.40)),(.25,(.40,.40,.52)),(.6,(.16,.25,.46)),(1,(.08,.15,.34))])*(1-g)+rampv(z,[(0,(1.5,.72,.28)),(.25,(1.0,.60,.36)),(.6,(.30,.34,.46)),(1,(.1,.17,.36))])*g)
    if shot=='s2': return .95*rampv(z,[(0,(.72,.66,.56)),(.4,(.40,.47,.55)),(1,(.17,.26,.42))])
    return .95*rampv(z,[(0,(.66,.70,.74)),(.35,(.27,.42,.66)),(1,(.07,.17,.42))])
def shade(d,shot,f,step):
    X,C=beauty(d,shot,f,step);img=X[...,:3];dep=X[...,3];al=np.clip(X[...,4],0,1)[...,None];t=f/30;k=LK[shot];sun=suns(shot,t)
    a=((np.arange(W)+.5)/W*2-1)*C.tan*W/H;b=(1-(np.arange(H)+.5)/H*2)*C.tan
    dirs=C.f+C.r*a[None,:,None]+C.u*b[:,None,None];ln=np.sqrt((dirs**2).sum(-1));dz=dirs[...,2]
    dm=np.where(dep>29000,cv2.erode(dep,np.ones((3,3),np.uint8)),dep);bb,hs=k['fog']
    def fog(D):
        q=dz*D/hs;q=np.where(np.abs(q)<1e-3,1e-3,q);return (1-np.exp(-bb*np.exp(-C.p[2]/hs)*D*ln*(1-np.exp(-np.clip(q,-30,60)))/q))[...,None]
    cs=(dirs@sun)/ln;g=(np.clip(cs*.5+.5,0,1)**2.2)[...,None];fc=np.array(k['fa'])*(1-g)+np.array(k['fs'])*g
    bg=skyc(shot,dirs/ln[...,None],sun);fb=fog(26000.);bg=bg*(1-fb)+fc*fb;ff=fog(np.where(dm>29000,26000,dm));img=img*(1-ff)+fc*ff*al
    hw,hh=W//2,H//2;inf=np.full((hh,hw),1e6,F32);dl=np.ascontiguousarray(np.where(dm>29000,1e6,dm)[1::2,1::2].astype(F32))
    for z0,z1,thr,sc,ex,sc_c,am,far,n,wind in k['cl']:
        def cl(D):
            o=clouds(TX,C.p,C.r,C.u,C.f,C.tan,hh,hw,D,z0,z1,thr,sc,ex*4,t*wind+900,t*wind*.35+300,sun,np.array(sc_c),np.array(am),far,n,0,.00004,1500. if z1<400 else 0.)
            return cv2.resize(cv2.GaussianBlur(o,(0,0),1.1),(W,H),interpolation=cv2.INTER_LINEAR)
        o=cl(inf);bg=bg*(1-o[...,3:])+o[...,:3]
        if z1<400: o=cl(dl);img=img*(1-o[...,3:])+o[...,:3]*al
    img=np.ascontiguousarray((img+bg*(1-al)).astype(F32))
    if shot=='s4': night(img,dep,C,t);k=dict(k,ex=k['ex']*(1+.38*sm((t-32)/5)))
    return img,k
def aces(x): return np.clip(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0,1)
def look(img,k,shot):
    s=cv2.resize(img,(W//4,H//4),interpolation=cv2.INTER_AREA);br=s*np.clip((s.max(-1,keepdims=True)-(.75 if shot!='s4' else .30))/.8,0,1);br=np.minimum(br,6)
    gl=sum(w*cv2.GaussianBlur(br,(0,0),r) for w,r in((.45,2),(.30,7),(.22,22),(.12,55)));img=img+cv2.resize(gl,(W,H),interpolation=cv2.INTER_LINEAR)*(.30 if shot!='s4' else .36)
    y=aces(img*k['ex'])**(1/2.2);l=y@np.array((.2126,.7152,.0722),F32);y=l[...,None]+(y-l[...,None])*k['sat']
    if shot=='s2': y=y*np.array((1.03,1.0,.95))
    y=y+(y-.5)*.22*(1-np.abs(2*y-1));return np.clip(y,0,1).astype(F32)
_y,_x=np.mgrid[-1:1:H*1j,-1:1:W*1j];VIG=(1-.20*np.clip((_x**2*.6+_y**2)-.35,0,2))[...,None].astype(F32)
def sm(x): x=np.clip(x,0,1);return x*x*(3-2*x)
def frame(d,f,step=0):
    t=f/30;act=[s for s,(a,b) in SHOTS.items() if a-1e-6<=t<b-1e-6 or(s=='s4' and t>=a)]
    ims=[look(*shade(d,s,f,step),s) for s in act]
    if len(ims)==2:
        a=SHOTS[act[1]][0];e=SHOTS[act[0]][1];x=(t-a)/(e-a);m=sm(x);y=ims[0]**2.2*(1-m)+ims[1]**2.2*m
        warm=np.array((1.,.80,.55) if act[1]!='s4' else (.55,.6,1.));y=(y*(1+.35*np.sin(np.pi*x)*warm))**(1/2.2)                   # dissolve through a breath of light
    else: y=ims[0]
    y=cv2.addWeighted(y.astype(F32),1.28,cv2.GaussianBlur(y.astype(F32),(0,0),1.1),-.28,0)
    y=y*VIG*(.4+.6*sm(t/.6))*(1-sm((t-39.3)/.66));y=y+np.random.default_rng(f).normal(0,.0075,(H,W,1))*(y.mean(-1,keepdims=True)>.004)
    return (np.clip(y,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('exr');a.add_argument('out');a.add_argument('fr');a.add_argument('--step',type=int,default=0);a=a.parse_args();os.makedirs(a.out,exist_ok=True)
    fr=range(*map(int,a.fr.split(':'))) if ':' in a.fr else [int(x) for x in a.fr.split(',')]
    import time
    for f in fr:
        p=f'{a.out}/{f:05d}.png'
        if os.path.exists(p): continue
        t0=time.time();cv2.imwrite(p[:-4]+'.tmp.png',frame(a.exr,f,a.step)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]);os.replace(p[:-4]+'.tmp.png',p);print('POST',f,round(time.time()-t0,1),flush=True)
