"""Camera paths shared by the Blender render and the post pass. Units: metres, seconds. +Y = away from KLCC Park."""
import numpy as np
W,H=1080,1920
FPS=30
# shot: (global start, global end) including the cross-fade handles
SHOTS={'s1':(0.0,8.3),'s2':(7.7,16.3),'s3':(15.7,24.3),'s4':(23.7,40.0)}
def spline(keys,t):
    """Catmull-Rom through (t, vec) keys, zero-ish end velocity handled by duplicated ends."""
    T=np.array([k[0] for k in keys],float);P=np.array([k[1] for k in keys],float)
    from scipy.interpolate import PchipInterpolator,CubicSpline
    t=np.clip(t,T[0],T[-1])
    return CubicSpline(T,P,axis=0,bc_type='natural')(t) if len(T)>2 else P[0]+(P[1]-P[0])*((t-T[0])/(T[1]-T[0]))
def cam(shot,t):
    """t = global time. returns position, target, vertical fov (deg)"""
    if shot=='s1':
        k=[(0,(-560,-1750,520,0,0,200,46)),(4,(-330,-1130,400,0,0,215,46)),(8.3,(-120,-640,275,0,0,232,48))]
    elif shot=='s2':
        k=[(7.7,(-150,-500,95,0,0,40,52)),(10.5,(-120,-500,100,0,0,95,52)),(13.5,(-75,-510,108,0,0,190,53)),(16.3,(-40,-520,115,0,0,232,54))]
    elif shot=='s3':
        k=[(15.7,(-14,-88,62,0,4,176,58)),(18.5,(-2,-106,104,0,2,172,54)),(21.5,(26,-118,160,0,0,168,50)),(24.3,(62,-122,206,0,0,166,50))]
    else:
        k=[(23.7,(-175,-505,40,0,0,150,63)),(27,(-55,-560,78,0,0,160,61)),(30,(120,-590,150,0,0,172,58)),(32.5,(240,-690,245,0,0,185,55)),(36,(325,-1120,430,0,0,188,51)),(40,(345,-1700,650,0,40,185,48))]
    v=spline([(a,b) for a,b in k],t)
    return v[:3],v[3:6],float(v[6])
def basis(p,tg):
    f=tg-p;f=f/np.linalg.norm(f);r=np.cross(f,(0,0,1.));r/=np.linalg.norm(r);u=np.cross(r,f)
    return r,u,f
