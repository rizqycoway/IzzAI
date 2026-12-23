"""python render.py SHOT OUTDIR frames(comma or a:b:step, global frame numbers) [--scale 1.0] [--spp 32]"""
import sys,os,time,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,build
a=argparse.ArgumentParser();a.add_argument('shot');a.add_argument('out');a.add_argument('frames');a.add_argument('--scale',type=float,default=1);a.add_argument('--spp',type=int,default=24);a.add_argument('--threads',type=int,default=0);a=a.parse_args()
fr=range(*map(int,a.frames.split(':'))) if ':' in a.frames else [int(x) for x in a.frames.split(',')]
t0=time.time();sc=build.build(a.shot);sc.render.resolution_x=int(1080*a.scale);sc.render.resolution_y=int(1920*a.scale);sc.render.resolution_percentage=100;sc.cycles.samples=a.spp
if a.threads: sc.render.threads_mode='FIXED';sc.render.threads=a.threads
print('BUILD',round(time.time()-t0,1),flush=True);os.makedirs(a.out,exist_ok=True)
for f in fr:
    p=f'{a.out}/{a.shot}_{f:05d}.exr'
    if os.path.exists(p): continue
    t0=time.time();build.set_time(a.shot,f/30);sc.cycles.seed=f;sc.render.filepath=p[:-4]+'.tmp.exr';bpy.ops.render.render(write_still=True)
    os.replace(sc.render.filepath,p);print('FRAME',f,round(time.time()-t0,1),flush=True)
