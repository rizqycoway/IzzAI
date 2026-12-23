"""python cover.py WORKDIR : one-off 3D cover still with its own camera (render, then finish)."""
import sys,os,numpy as np
import cams
cams.cam=lambda shot,t:(np.array((0.,-760.,120.)),np.array((0.,0.,254.)),68.5)
import bpy,build,post,cv2
d=sys.argv[1];os.makedirs(d,exist_ok=True);f=849;p=f'{d}/s4_{f:05d}.exr'
if not os.path.exists(p):
    sc=build.build('s4');sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100;sc.cycles.samples=40;sc.cycles.adaptive_threshold=.02
    build.set_time('s4',f/30);sc.render.filepath=p;bpy.ops.render.render(write_still=True)
post.SHOTS={'s4':(23.7,40.)};post.STEP['s4']=1;cv2.imwrite(f'{d}/cover_bersih.png',post.frame(d,f)[...,::-1])
