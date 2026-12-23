"""Procedural KLCC / Kuala Lumpur scene for Blender (bpy). build(shot) then set_time(shot,t)."""
import bpy,math,numpy as np
from mathutils import Matrix,Vector
from cams import cam,basis
rng=np.random.default_rng(7)
FH=4.2; TX=56.0
TIERS=[(0,252,29,29),(252,311.2,27.2,26.8),(311.2,349,23,21.8),(349,371,17.6,16.2),(371,388,12.6,11)]
# ---------------------------------------------------------------- mesh accumulator
class M:
    def __init__(s): s.v=[];s.q=[];s.uv=[];s.m=[];s.c=[];s.n=0
    def add(s,v,q,uv=None,m=0,c=(0,0,0,0)):
        v=np.asarray(v,np.float32);q=np.asarray(q,np.int32)
        s.v.append(v);s.q.append(q+s.n);s.n+=len(v);k=len(q)
        s.uv.append(np.zeros((k,4,2),np.float32) if uv is None else np.asarray(uv,np.float32))
        s.m.append(np.broadcast_to(np.asarray(m,np.int32),(k,)));s.c.append(np.broadcast_to(np.asarray(c,np.float32),(k,4)))
    def prism(s,poly,z0,z1,m=0,c=(0,0,0,0),cap=True,mcap=None,top=None):
        P=np.asarray(poly,float);n=len(P);T=P if top is None else np.asarray(top,float)
        v=np.vstack([np.c_[P,np.full(n,z0)],np.c_[T,np.full(n,z1)]]);i=np.arange(n);j=(i+1)%n
        L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(P,-1,0)-P,axis=1))]
        uv=np.stack([np.c_[L[:-1],np.full(n,z0)],np.c_[L[1:],np.full(n,z0)],np.c_[L[1:],np.full(n,z1)],np.c_[L[:-1],np.full(n,z1)]],1)
        s.add(v,np.c_[i,j,j+n,i+n],uv,m,c)
        if cap:
            ce=T.mean(0);v=np.vstack([np.c_[T,np.full(n,z1)],[[*ce,z1]]])
            if n==4: s.add(v[:4],[[0,1,2,3]],None,m if mcap is None else mcap,c)
            else:
                e=np.arange(0,n,2);s.add(v,np.c_[e,(e+1)%n,(e+2)%n,np.full(len(e),n)],None,m if mcap is None else mcap,c)
    def beam(s,p,q,t,m=0,c=(0,0,0,0)):
        p=np.array(p,float);q=np.array(q,float);d=q-p;d/=np.linalg.norm(d)+1e-9
        a=np.cross(d,(0,0,1.) if abs(d[2])<.95 else (1.,0,0));a/=np.linalg.norm(a);b=np.cross(d,a);a*=t/2;b*=t/2
        o=np.array([-a-b,a-b,a+b,-a+b])
        s.add(np.vstack([p+o,q+o]),[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[3,2,1,0],[4,5,6,7]],None,m,c)
    def box(s,x,y,z0,w,d,h,a=0,**k):
        c_,s_=math.cos(a),math.sin(a);P=[(x+c_*u*w/2-s_*v*d/2,y+s_*u*w/2+c_*v*d/2) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))];s.prism(P,z0,z0+h,**k)
    def arrays(s): return np.vstack(s.v),np.vstack(s.q),np.vstack(s.uv),np.concatenate(s.m),np.vstack(s.c)
def mesh_from(name,arr,mats):
    v,q,uv,m,c=arr;me=bpy.data.meshes.new(name);k=len(q)
    me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype(np.float32).ravel())
    me.loops.add(k*4);me.loops.foreach_set('vertex_index',q.astype(np.int32).ravel())
    me.polygons.add(k);me.polygons.foreach_set('loop_start',np.arange(0,k*4,4,dtype=np.int32))
    me.polygons.foreach_set('material_index',m.astype(np.int32))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.astype(np.float32).ravel())
    me.attributes.new('col','FLOAT_COLOR','FACE').data.foreach_set('color',c.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth',np.zeros(k,bool))
    me.update(calc_edges=True)
    for x in mats: me.materials.append(x)
    return me
def obj(name,me,loc=(0,0,0),rz=0,sc=1):
    o=bpy.data.objects.new(name,me);o.location=loc;o.rotation_euler=(0,0,rz);o.scale=(sc,)*3 if np.isscalar(sc) else sc
    bpy.context.scene.collection.objects.link(o);return o
# ---------------------------------------------------------------- node expression helper
class E_:
    def __init__(s,t,k): s.t=t;s.k=k
    def _m(s,op,b=None,c=None):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op
        for i,x in enumerate((s,b,c)):
            if x is None: continue
            if isinstance(x,E_): s.t.links.new(x.k,n.inputs[i])
            else: n.inputs[i].default_value=x
        return E_(s.t,n.outputs[0])
    def __add__(s,b): return s._m('ADD',b)
    __radd__=__add__
    def __mul__(s,b): return s._m('MULTIPLY',b)
    __rmul__=__mul__
    def __sub__(s,b): return s._m('SUBTRACT',b)
    def __rsub__(s,b): return (s*-1.)+b
    def __truediv__(s,b): return s._m('DIVIDE',b)
    def gt(s,b): return s._m('GREATER_THAN',b)
    def lt(s,b): return s._m('LESS_THAN',b)
    def floor(s): return s._m('FLOOR')
    def fract(s): return s._m('FRACT')
    def pow(s,b): return s._m('POWER',b)
    def abs(s): return s._m('ABSOLUTE')
    def exp(s): return s._m('EXPONENT')
    def clamp(s): return s._m('MULTIPLY',1.)._cl()
    def _cl(s): s.k.node.use_clamp=True;return s
class T:
    def __init__(s,name,world=False):
        s.mat=bpy.data.worlds.new(name) if world else bpy.data.materials.new(name)
        s.mat.use_nodes=True
        s.t=s.mat.node_tree;s.t.nodes.clear();s.out=s.n('ShaderNodeOutputWorld' if world else 'ShaderNodeOutputMaterial')
    def n(s,ty,**inp):
        n=s.t.nodes.new(ty)
        for k,v in inp.items(): s.set(n,k.replace('_',' '),v)
        return n
    def set(s,n,k,v):
        i=n.inputs[int(k[1:])] if k[0]=='i' and k[1:].isdigit() else n.inputs[k]
        if isinstance(v,E_): s.t.links.new(v.k,i)
        elif hasattr(v,'node'): s.t.links.new(v,i)
        else: i.default_value=v
    def uv(s):
        n=s.n('ShaderNodeUVMap');x=s.n('ShaderNodeSeparateXYZ',Vector=n.outputs[0]);return E_(s.t,x.outputs[0]),E_(s.t,x.outputs[1])
    def pos(s):
        n=s.n('ShaderNodeNewGeometry');x=s.n('ShaderNodeSeparateXYZ',Vector=n.outputs['Position']);return [E_(s.t,x.outputs[i]) for i in range(3)]
    def col(s):
        n=s.n('ShaderNodeAttribute');n.attribute_name='col';x=s.n('ShaderNodeSeparateColor',Color=n.outputs['Color']);return [E_(s.t,x.outputs[i]) for i in range(3)]+[E_(s.t,n.outputs['Alpha'])]
    def xyz(s,a,b,c): return s.n('ShaderNodeCombineXYZ',X=a,Y=b,Z=c).outputs[0]
    def white(s,a,b,c):
        n=s.n('ShaderNodeTexWhiteNoise');n.noise_dimensions='3D';s.set(n,'Vector',s.xyz(a,b,c));return E_(s.t,n.outputs['Value'])
    def noise(s,scale,vec=None,detail=3.):
        n=s.n('ShaderNodeTexNoise',Scale=scale,Detail=detail)
        if vec is None: vec=s.n('ShaderNodeNewGeometry').outputs['Position']
        s.set(n,'Vector',vec);return E_(s.t,n.outputs[0])
    def mix(s,f,a,b):
        n=s.t.nodes.new('ShaderNodeMix');n.data_type='RGBA'
        I=[i for i in n.inputs if i.enabled]
        for i,v in zip(I,(f,a,b)):
            if isinstance(v,E_): s.t.links.new(v.k,i)
            elif hasattr(v,'node'): s.t.links.new(v,i)
            else: i.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 else v
        return [o for o in n.outputs if o.enabled][0]
    def ramp(s,f,stops):
        n=s.n('ShaderNodeValToRGB',Fac=f);e=n.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for x,(p,c) in zip(e,stops): x.position=p;x.color=(*c,1)
        return n.outputs[0]
    def bsdf(s,base,rough=.5,metal=0.,emit=None,strength=0.,normal=None,spec=.5):
        b=s.n('ShaderNodeBsdfPrincipled')
        s.set(b,'Base Color',(*base,1) if isinstance(base,tuple) and len(base)==3 else base);s.set(b,'Roughness',rough);s.set(b,'Metallic',metal);s.set(b,'Specular IOR Level',spec)
        if emit is not None: s.set(b,'Emission Color',(*emit,1) if isinstance(emit,tuple) else emit);s.set(b,'Emission Strength',strength)
        if normal is not None: s.set(b,'Normal',normal)
        s.t.links.new(b.outputs[0],s.out.inputs[0])
        try: s.mat.cycles.emission_sampling='NONE'
        except Exception: pass
        return s.mat
    def bump(s,h,strength=.2,dist=1.): return s.n('ShaderNodeBump',Strength=strength,Distance=dist,Height=h).outputs[0]
def simple(name,c,r=.6,m=0.,e=None,s=0.): return T(name).bsdf(c,r,m,e,s)
def far(t,D=2600.):
    d=E_(t.t,t.n('ShaderNodeCameraData').outputs['View Distance']);return (d/D).clamp()   # window contrast fades far away -> no shimmer
def mat_city(night):
    t=T('city');u,v=t.uv();r,g,b,a=t.col();f=far(t,5200. if night else 7000.)
    cu=(u/(2.3 if night else 3.0)+r*17.);cv=v/3.7;fu=cu.fract();fv=cv.fract()
    win=fu.gt(.16)*fu.lt(.84)*fv.gt(.30)*fv.lt(.86)
    ribbon=fv.gt(.36);glassy=b.gt(.55);w=(win*(1.-glassy)+ribbon*glassy)
    w=w*(1.-f)+f*.6
    wn=t.white(cu.floor(),cv.floor(),r*91.)
    wall=t.ramp(g,[(0,(.46,.42,.37)),(.25,(.33,.31,.29)),(.45,(.52,.50,.47)),(.6,(.24,.26,.29)),(.8,(.42,.33,.26)),(1,(.55,.54,.52))])
    glass=t.ramp(r,[(0,(.03,.07,.11)),(.4,(.05,.11,.13)),(.7,(.04,.06,.08)),(1,(.09,.13,.17))])
    base=t.mix(w,wall,glass);rough=.62-w*.5
    if not night:
        dirt=t.noise(.045,detail=5.);wall2=t.mix((dirt*1.3-.25).clamp(),wall,(.20,.18,.16));pane=t.mix((wn*.75).clamp(),glass,(.16,.21,.25));m=t.mix(w,wall2,pane)
        return t.bsdf(m,.75-w*(.66-wn*.12),w*.55,spec=.8)
    lit=wn.gt(.84-a*.22)*(.25+t.white(cv.floor(),cu.floor(),r*37.)*1.1)
    lit=lit*(1.-f)+f*.11
    warm=t.ramp(t.white(cu.floor(),r*13.,cv.floor()),[(0,(1,.55,.2)),(.55,(1,.72,.38)),(.8,(1,.9,.72)),(1,(.55,.8,1))])
    return t.bsdf(base,rough,w*.35,warm,lit*w*.70+.004,spec=.7)
def mat_steel(night):
    t=T('steel');x,y,z=t.pos()
    if not night:
        n=t.noise(.35);return t.bsdf(t.mix(n,(.62,.64,.66),(.80,.81,.82)),.27,.92)
    g=None
    for z0,k,L,b in((0,1.1,55.,.10),(252,2.6,26.,.55),(311.2,3.0,20.,1.1),(349,3.3,16.,1.8),(371,3.4,16.,2.3),(388,3.5,40.,2.6)):
        z1=dict(zip((0,252,311.2,349,371,388),(252,311.2,349,371,388,999)))[z0]
        e=(((z-z0)*(-1./L)).exp()*k+b)*z.gt(z0-.05)*z.lt(z1-.04)
        g=e if g is None else g+e
    nx=t.n('ShaderNodeSeparateXYZ',Vector=t.n('ShaderNodeNewGeometry').outputs['Normal']);nx=E_(t.t,nx.outputs[0])
    side=.75+nx.abs().pow(3.)*.9
    return t.bsdf((.7,.72,.74),.3,.9,(.80,.93,1.),g*side*.165)
def mat_glass(night):
    t=T('tglass');u,v=t.uv();cu=u/2.6;mull=cu.fract().gt(.07)
    if not night:
        w=t.white(cu.floor(),(v/FH).floor(),1.);return t.bsdf(t.mix(mull,(.45,.47,.48),t.mix(w,(.03,.075,.095),(.07,.13,.15))),.07+w*.07,.55,spec=1.)
    wn=t.white((u/5.2).floor(),(v/FH).floor(),3.);wf=t.white((v/FH).floor(),5.,2.)
    return t.bsdf((.03,.06,.08),.12,.4,t.mix(wn,(1,.52,.15),(1,.70,.32)),mull*(v/FH).fract().gt(.46)*(v/FH).fract().lt(.80)*((wn*.7+wf*.5).gt(.66)*(.45+wn*.7)+.03),spec=1.)
def mat_water(night):
    t=T('water');n=t.noise(.35,detail=4.)
    return t.bsdf((.012,.03,.035) if night else (.03,.075,.07),.04,0.,normal=t.bump(n,.12,1.),spec=1.)
def mat_ground(site=False,night=False):
    t=T('ground');n=t.noise(.011,detail=8.);n2=t.noise(.028,detail=12.)
    if site: return t.bsdf(t.mix(((n2-.33)*2.6).clamp(),(.085,.040,.022),(.27,.135,.072)),.95,normal=t.bump(t.noise(.5,detail=8.),.7,.8))
    return t.bsdf(t.ramp(n,[(.36,(.020,.045,.012)),(.5,(.045,.065,.026)),(.62,(.12,.115,.10))]),.95,0.,(1,.5,.2),.012 if night else 0.)
def mat_road(night):
    t=T('road');u,v=t.uv();dash=(u-.5).abs().lt(.012)*(v/9.).fract().lt(.5);edge=(u-.5).abs().gt(.44)
    pt=t.noise(.11,detail=5.);base=t.mix(dash,t.mix(edge,t.mix(pt,(.028,.028,.03),(.075,.073,.07)),(.17,.165,.15)),(.5,.5,.48))
    pool=((v/32.).fract()-.5).abs()
    return t.bsdf(base,.7,0.,(1,.52,.18),(1.-pool*1.6)*.17 if night else 0.)
def mat_leaf(night):
    t=T('leaf');oi=t.n('ShaderNodeObjectInfo');r=E_(t.t,oi.outputs['Random']);n=t.noise(.6)
    x,y,z=t.pos()
    return t.bsdf(t.mix((r*.6+n*.5).clamp(),(.010,.030,.008),(.052,.092,.020)),.7,0.,(.55,.60,.16),((z*-.16).exp()*.045 if night else 0.),spec=.25)
# ---------------------------------------------------------------- towers
def plan(n=160,R=1.):
    th=np.arange(n)*2*np.pi/n+np.pi/n*0
    def sq(a): a=(a+np.pi/4)%(np.pi/2)-np.pi/4;return math.cos(np.pi/4)/np.cos(a)      # square, corner radius 1
    star=np.maximum(sq(th),sq(th+np.pi/4)); th2=(th)%(np.pi/4)                             # points every 45deg starting at 0
    d=np.cos(np.pi/4)/np.cos(np.pi/8);rad=.185;ph=th2-np.pi/8;h=d*np.sin(ph)
    arc=np.where(np.abs(h)<rad,d*np.cos(ph)+np.sqrt(np.maximum(rad**2-h**2,0)),0)
    r=np.maximum(star,arc);a=th+np.pi/8                                                    # arc lobe faces the bridge axis
    return np.c_[r*np.cos(a),r*np.sin(a)]*R
PL=plan()
def ring_stack(rings,mats,mm,pl=PL,off=(0,0)):
    """rings: list of (z,scale metres); mats[i] = material of band i->i+1"""
    n=len(pl);nr=np.linalg.norm(pl,axis=1);i=np.arange(n);j=(i+1)%n
    V=np.vstack([np.c_[pl*r+np.array(off),np.full(n,z)] for z,r in rings]);per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(pl,-1,0)-pl,axis=1))]*29
    for k in range(len(rings)-1):
        a=k*n;z0,z1=rings[k][0],rings[k+1][0]
        uv=np.stack([np.c_[per[:-1],np.full(n,z0)],np.c_[per[1:],np.full(n,z0)],np.c_[per[1:],np.full(n,z1)],np.c_[per[:-1],np.full(n,z1)]],1)
        mm.add(np.vstack([V[a:a+n],V[a+n:a+2*n]]),np.c_[i,j,j+n,i+n],uv,mats[k])
def tower_arrays():
    f=M()
    circ=np.c_[np.cos(np.arange(48)*2*np.pi/48),np.sin(np.arange(48)*2*np.pi/48)]
    for z0,z1,r0,r1 in TIERS:
        nf=round((z1-z0)/FH)
        h=(z1-z0)/nf
        for k in range(nf):
            z=z0+k*h;r=r0+(r1-r0)*k/nf
            # spandrel, sun-shade lip, recessed ribbon glass, second lip
            ring_stack([(z,r),(z+.95,r),(z+1.0,r+.75),(z+1.22,r+.75),(z+1.3,r-.35),(z+3.55,r-.35),(z+3.6,r+.45),(z+3.78,r+.45),(z+h,r)],[0,0,0,0,1,0,0,0],f)
        nxt=dict((a[0],a[2]) for a in TIERS).get(z1,9.2)
        ring_stack([(z1-.02,r1+.9),(z1+1.3,r1+.9),(z1+1.3,nxt-.4)],[0,0],f)      # parapet at each setback
    # crown: stepped rings, ball, mast
    r=9.0;z=388.
    for k in range(9):
        r2=9.0-(k+1)*.80;h=2.75
        ring_stack([(z,r),(z+1.5,r*.98),(z+1.6,r+.45),(z+2.1,r+.45),(z+2.15,r2),(z+h,r2)],[1,0,0,0,0],f,PL if k<5 else circ);z+=h;r=r2
    a=np.linspace(-np.pi/2,np.pi/2,13);ring_stack([(z+2.6+2.9*math.sin(x),max(2.9*math.cos(x),.05)) for x in a],[0]*12,f,circ)
    ring_stack([(z+5,.95),(432,.7),(432,.45),(446,.3),(452,.06)],[0]*4,f,circ)
    # 44-storey bustle on the outer rear
    c=np.array([math.cos(math.radians(62)),math.sin(math.radians(62))])*33
    for k in range(44):
        z=k*FH;r=11.5;ring_stack([(z,r),(z+1.0,r),(z+1.05,r+.6),(z+1.25,r+.6),(z+1.3,r-.3),(z+3.6,r-.3),(z+3.7,r+.35),(z+FH,r)],[0,0,0,0,1,0,0],f,circ,c)
    ring_stack([(44*FH,12.2),(44*FH+1.5,12.2),(44*FH+1.5,.1)],[0,0],f,circ,c)
    v,q,uv,m,c=f.arrays();o=np.argsort(v[q][:,:,2].max(1),kind='stable');return v,q[o],uv[o],m[o],c[o]
def cut(arr,z):
    v,q,uv,m,c=arr;k=np.searchsorted(v[q][:,:,2].max(1),z,side='right') if 'zs' not in cut.__dict__.setdefault(id(arr),{}) else 0
    return v,q[:k],uv[:k],m[:k],c[:k]
def skeleton_arrays():
    s=M();n=16
    for k in range(92):
        z=k*FH;R=9.0
        for z0,z1,r0,r1 in TIERS:
            if z0<=z<z1: R=r0
        if z>388: break
        a=np.arange(n)*2*np.pi/n;p=np.c_[np.cos(a),np.sin(a)]*(R*.84)
        for i in range(n):
            s.beam((*p[i],z),(*p[i],z+FH),1.3 if z<250 else .9,1);s.beam((*p[i],z+FH),(*p[(i+1)%n],z+FH),.8,0)
            if i%2==0: s.beam((*(p[i]),z+FH),(*(p[i]*.4),z+FH),.6,0)
        s.prism(PL*(R*.93),z+FH-.35,z+FH,2)
    v,q,uv,m,c=s.arrays();o=np.argsort(v[q][:,:,2].max(1),kind='stable');return v,q[o],uv[o],m[o],c[o]
def bridge_mesh(mats):
    b=M();L=TX-29*.95;w=5.4;z=169.;h=9.2
    def shell(z0,z1,ww,m): b.box(0,0,z0,2*L,ww,z1-z0,m=m)
    shell(z-1.2,z,w+.9,0);shell(z,z+3.7,w-.25,1);shell(z+3.7,z+4.6,w+.6,0);shell(z+4.6,z+8.3,w-.25,1);shell(z+8.3,z+9.4,w+.9,0)
    b.box(0,0,z+9.4,2*L,w-1.5,.5,m=0);b.box(0,0,z-2.7,7,w+1.3,12.7,m=0)              # centre expansion module
    for sy in(-1,1):
        y=sy*(w/2)
        for x in np.arange(-L,L+.1,2.05): b.beam((x,y,z),(x,y,z+8.3),.22,0)
        for zz in(z+1.1,z+5.7,z+2.9,z+7.5): b.beam((-L,y+sy*.02,zz),(L,y+sy*.02,zz),.13,0)
    for y in(-w/2,w/2): b.beam((-L,y,z-1.9),(L,y,z-1.9),1.1,0)
    for x in np.arange(-L,L,4.1): b.beam((x,-w/2,z-1.9),(x+4.1,w/2,z-1.9),.35,0);b.beam((x,-w/2,z-1.9),(x,w/2,z-1.9),.4,0)
    for sx in(-1,1):
        for y in(-1.75,1.75):
            p=np.array((sx*2.0,y,z-2.4));q=np.array((sx*(TX-26.5),y,z-51));d=(q-p)/np.linalg.norm(q-p)
            e1=np.cross(d,(0,1.,0));e1/=np.linalg.norm(e1);e2=np.cross(d,e1);a=np.arange(16)*2*np.pi/16;st=[0,.03,.06,.94,.97,1];rr=[.35,.55,.62,.62,.5,.3]
            V=np.vstack([p+(q-p)*s+np.outer(np.cos(a),e1)*r+np.outer(np.sin(a),e2)*r for s,r in zip(st,rr)]);i=np.arange(16);j=(i+1)%16
            for k in range(5): b.add(V,np.c_[i,j,j+16,i+16]+k*16,None,0)
        for s in(.25,.5,.75):
            c=np.array((sx*2.,0,z-2.4))*(1-s)+np.array((sx*(TX-26.5),0,z-51))*s;b.beam(c-(0,1.75,0),c+np.array((0,1.75,0)),.45,0)
        b.box(sx*(TX-27),0,z-54,3.5,6,4,m=0)                                            # bearings
    return mesh_from('bridge',b.arrays(),mats)
# ---------------------------------------------------------------- city
def warp(p):
    p=np.asarray(p,float);x,y=p[...,0],p[...,1]
    return np.stack([x+60*np.sin(y/700+.6)+35*np.sin(y/260+x/900),y+55*np.sin(x/620+1.1)+30*np.sin(x/300-y/800)],-1)
GX=[*np.arange(-6136,6137,118)];GY=[*np.arange(-2600,7601,104)]
def in_park(p,m=0): return (-300-m<p[...,0])&(p[...,0]<340+m)&(-440-m<p[...,1])&(p[...,1]<100+m)
XT=[]
def city(kind,night,mats,rmat):
    g=np.random.default_rng(21);g2=np.random.default_rng(77);XT.clear();c=M();trees=[]
    def tower(p,w,d,h,a):
        col=(g.random(),g.random(),g.random(),g.random());ty=g.integers(0,7);x,y=p;k=dict(c=col,mcap=1)
        if p[0]**2+(p[1]+400)**2<1900**2 and ty not in(2,3):
            hh_=h if ty not in(1,5) else 0
            for _ in range(6 if hh_ else 0):
                u_,v_=g.uniform(-.40,.40)*w,g.uniform(-.40,.40)*d*(.5 if ty==4 else 1);c.box(x+math.cos(a)*u_-math.sin(a)*v_,y+math.sin(a)*u_+math.cos(a)*v_,h,g.uniform(1.8,5),g.uniform(1.5,4),g.uniform(1,3.2),a,m=1,c=(0,g.random(),0,0))
        if h<28: c.box(x,y,0,w,d,h,a,**k);return
        if ty==0: c.box(x,y,0,w,d,h,a,**k);c.box(x,y,h,w*.6,d*.6,6,a,**k)
        elif ty==1: c.box(x,y,0,w*1.25,d*1.25,16,a,**k);c.box(x,y,16,w*.85,d*.85,h*.8,a,**k);c.box(x,y,16+h*.8,w*.6,d*.6,h*.2,a,**k)
        elif ty==2:
            t=np.arange(24)*2*np.pi/24;P=np.c_[np.cos(t),np.sin(t)]*min(w,d)*.55+p;c.prism(P,0,h,**k);c.prism(p+(P-p)*.7,h,h+7,**k)
        elif ty==3:
            P=np.array([(-1,-.6),(-.6,-1),(.6,-1),(1,-.6),(1,.6),(.6,1),(-.6,1),(-1,.6)])*[w/2,d/2];R=np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]]);P=P@R+p
            c.prism(P,0,h,**k);c.prism(p+(P-p)*.75,h,h+9,**k,top=p+(P-p)*.45)
        elif ty==4: c.box(x,y,0,w,d*.55,h,a,**k);c.box(x+math.cos(a)*w*.1,y+math.sin(a)*w*.1,0,w*.5,d,h*.9,a,**k)
        elif ty==5: c.box(x,y,0,w,d,h*.72,a,**k);c.box(x,y,h*.72,w*.78,d*.78,h*.18,a,**k);c.box(x,y,h*.9,w*.5,d*.5,h*.1,a,**k);c.beam((x,y,h),(x,y,h*1.12),1.,1)
        else: c.box(x,y,0,w,d,h,a,**k);[c.box(x+u*w*.28,y+v*d*.2,h,w*.25,d*.3,3.5,a,m=1,c=col) for u in(-1,1) for v in(-1,1)]
    for ix in range(len(GX)-1):
        for iy in range(len(GY)-1):
            cx,cy=(GX[ix]+GX[ix+1])/2,(GY[iy]+GY[iy+1])/2;p=warp((cx,cy));r=np.hypot(p[0],p[1]);u=g.random(8)
            if in_park(p,55): continue
            if -420<p[0]<470 and -640<p[1]<-440:
                trees+=[(*(warp((cx+g.uniform(-45,45),cy+g.uniform(-38,38)))),g.uniform(.6,1.1)) for _ in range(4 if night else 60)]
                if night and p[1]<-505:                       # low-rise + greenery, own RNG so the rest of the city stays put
                    q=warp((cx+1,cy))-p;a=math.atan2(q[1],q[0]);full=g2.random()<.62
                    for sx in(-34,0,34):
                        for sy in(-24,24):
                            if full and g2.random()<.85:
                                b=warp((cx+sx,cy+sy));w,d,h=g2.uniform(20,30),g2.uniform(24,36),g2.uniform(8,24);k=dict(c=tuple(g2.random(4)),mcap=1);c.box(b[0],b[1],0,w,d,h,a,**k);c.box(b[0],b[1],h,w*.4,d*.35,3.2,a,m=1,c=k['c'])
                    XT.extend([(*warp((cx+g2.uniform(-47,47),cy+g2.uniform(-40,40)*(1 if not full else 0)+(0 if not full else g2.choice([-41,0,41])))),g2.uniform(.5,1.)) for _ in range(22 if full else 60)])
                continue
            if r>8200 or (3000<r<5200 and u[0]<.25): 
                continue
            q=warp((cx+1,cy))-p;a=math.atan2(q[1],q[0])
            corridor=abs(p[0]-(p[1]+440)*-.12)<520 and p[1]<-440
            core=math.exp(-(r/1300)**2)
            if u[1]<.07: trees+=[(*(warp((cx+g.uniform(-42,42),cy+g.uniform(-35,35)))),g.uniform(.7,1.3)) for _ in range(46)];continue
            hmax=(40+230*core*u[2]**1.4+70*u[3]**4)
            if u[4]<.28+.4*core:
                hh=min(hmax+20,300)
                if corridor: hh=min(hh,30+45*u[5])
                if kind=='s2': hh=min(hh*.45,75)
                two=u[6]<.5
                if two: tower(p+(warp((cx-26,cy))-warp((cx,cy))),34,42,hh,a);tower(p+(warp((cx+26,cy))-warp((cx,cy))),32,38,hh*(.6+.5*g.random()),a)
                else: tower(p,52,46,hh,a)
            else:
                for sx in(-34,0,34):
                    for sy in(-24,24):
                        w,d=g.uniform(20,31),g.uniform(24,38);hh=8+22*g.random()**2+(25*g.random() if g.random()<.2 else 0)
                        tower(warp((cx+sx,cy+sy)),w,d,hh,a)
            if r<2200:
                for _ in range(16): 
                    s=g.choice([-1,1]);trees.append((*warp((cx+s*50,cy+g.uniform(-45,45))),g.uniform(.5,.9)))
    if kind!='s2':                                      # neighbours seen in the reference photo
        k=lambda b,l=.7:dict(c=(g.random(),.6,b,l),mcap=1)
        c.box(-190,70,0,44,34,300,0,**k(.9));c.box(-168,64,0,40,34,170,0,**k(.9));c.box(-190,70,300,40,28,14,0,**k(.9))
        c.box(18,330,0,52,46,205,.1,**k(.9));c.box(-300,150,0,42,42,215,.2,**k(.9));c.box(-370,120,0,40,40,185,0,**k(.3));c.box(330,190,0,40,46,190,.1,**k(.8));c.box(400,170,0,48,40,165,0,**k(.4));c.box(480,120,0,40,40,180,0,**k(.8))
        c.box(175,190,0,38,38,95,0,m=2,c=(.3,.3,.3,1));P=np.array([(-19,-19),(19,-19),(19,19),(-19,19)])*.9+(175,190);c.prism(P,95,112,2,top=(175,190)+(P-(175,190))*.05)
    # Menara KL
    t=np.arange(24)*2*np.pi/24;ci=np.c_[np.cos(t),np.sin(t)];o=np.array((-1014,212));b=60
    for z0,z1,r0,r1,m in((0,b,140,60,3),(b,b+250,8.5,6.5,4),(b+250,b+262,7,17,4),(b+262,b+282,18,18,4),(b+282,b+292,17,9,4),(b+292,b+310,6,5,4),(b+310,b+361,2.4,.4,4)): c.prism(ci*r0+o,z0,z1,m,top=ci*r1+o)
    if kind!='s2':
        o=np.array((-2161,-448));k=dict(c=(.5,.6,.95,.9),mcap=1);P=np.array([(-1,-1),(1,-1),(1,1),(-1,1)])*36.
        c.prism(P+o,0,300,**k,top=P*.86+o);c.prism(P*.8+o,300,500,**k,top=P*.55+o);c.prism(P*.5+o,500,540,**k,top=P*.12+o);c.beam((*o,540),(*o,679),3,4)
    obj('city',mesh_from('city',c.arrays(),mats));return trees
def strips(night,s2):
    s=M();lines=[]
    ys=np.arange(-2600,7601,40.);xs=np.arange(-6160,6161,40.)
    for i,x in enumerate(GX): lines.append((warp(np.c_[np.full(len(ys),x),ys]),17 if i%4 else 27))
    for i,y in enumerate(GY): lines.append((warp(np.c_[xs,np.full(len(xs),y)]),15 if i%4 else 26))
    for P,w in lines:
        d=np.gradient(P,axis=0);d/=np.linalg.norm(d,axis=1)[:,None];n=np.c_[-d[:,1],d[:,0]]*w/2;k=len(P);ln=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        keep=~(in_park(P,-5));keep=keep[:-1]&keep[1:];i=np.arange(k-1)[keep]
        v=np.vstack([np.c_[P+n,np.full(k,.12 if w%2 else .16)],np.c_[P-n,np.full(k,.12 if w%2 else .16)]])
        uv=np.stack([np.c_[np.zeros(k-1),ln[:-1]],np.c_[np.ones(k-1),ln[:-1]],np.c_[np.ones(k-1),ln[1:]],np.c_[np.zeros(k-1),ln[1:]]],1)[keep]
        s.add(v,np.c_[i,i+k,i+k+1,i+1],uv,0)
    obj('roads',mesh_from('roads',s.arrays(),[mat_road(night)]))
    if not night:                                       # daytime traffic
        g=np.random.default_rng(31);v=M()
        for P,w in lines:
            l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
            for q in g.uniform(0,l[-1]-5,int(l[-1]/(16 if w>20 else 30))):
                a=np.array([np.interp(q,l,P[:,i]) for i in(0,1)]);b=np.array([np.interp(q+4,l,P[:,i]) for i in(0,1)])
                if np.hypot(a[0],a[1]+300)>1900 or in_park(a): continue
                e=(b-a)/4;sd=g.choice([-1,1])*g.choice([2.6,6.] if w>20 else [2.8]);x=a+np.array((e[1],-e[0]))*sd;an=math.atan2(e[1],e[0]);m=int(g.choice(5,p=[.34,.26,.2,.12,.08]));bus=g.random()<.06
                v.box(*x,.45,10 if bus else 4.4,2.4 if bus else 1.8,2.7 if bus else .75,an,m=m)
                if not bus: v.box(*(x-e*.2),1.2,2.4,1.6,.6,an,m=5)
        obj('cars',mesh_from('cars',v.arrays(),[simple('c%d'%i,c,.25,.3) for i,c in enumerate(((.75,.75,.74),(.03,.03,.035),(.35,.36,.38),(.45,.03,.02),(.03,.09,.3),(.02,.025,.03)))]))
def lake_poly(n=96,s=1.):
    a=np.arange(n)*2*np.pi/n;r=1+.10*np.sin(2*a+.5)+.07*np.sin(3*a+1.2)
    return np.c_[125*s*r*np.cos(a),62*s*r*np.sin(a)-265]
def tree_meshes(mat,bark):
    out=[]
    for k in range(4):
        g=np.random.default_rng(k);m=M();cs=[(0,0,8,4.2)]+[(g.uniform(-3,3),g.uniform(-3,3),g.uniform(6,10),g.uniform(2.3,3.4)) for _ in range(6)]
        for x,y,z,r in cs:
            n=300;d=g.normal(size=(n,3));d/=np.linalg.norm(d,axis=1)[:,None];p=np.array((x,y,z))+d*r*g.uniform(.75,1.05,(n,1))*[1,1,.8]
            a=np.cross(d+g.normal(size=(n,3))*.5,g.normal(size=(n,3)));a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(a,d+g.normal(size=(n,3))*.4);b/=np.linalg.norm(b,axis=1)[:,None]
            s=g.uniform(.28,.6,(n,1));V=np.stack([p-a*s-b*s,p+a*s-b*s,p+a*s+b*s,p-a*s+b*s],1).reshape(-1,3);m.add(V,np.arange(n*4).reshape(-1,4),None,0)
        m.beam((0,0,0),(0,0,7),.6,1);out.append(mesh_from('tree%d'%k,m.arrays(),[mat,bark]))
    return out
def park(night,st,gl):
    g=np.random.default_rng(3);m=M()
    lt=T('lawn');ln=lt.noise(.035,detail=8.);lawn=lt.bsdf(lt.mix(((ln-.3)*2.2).clamp(),(.022,.050,.012),(.075,.115,.032)),.95);path=simple('path',(.45,.38,.30),.8,0,(1,.55,.2),.10 if night else 0);wt=T('warm');wu,wv=wt.uv();wm=(wu/2.4).fract().gt(.10)*(wv/4.2).fract().gt(.22);warm=wt.bsdf(wt.mix(wm,(.60,.56,.49),(.08,.11,.13)),.25,.1,(1,.62,.26),(wm*(.20+.5*wt.white((wu/2.4).floor(),(wv/4.2).floor(),4.))+.05) if night else 0.)
    m.box(20,-170,0,640,540,.2,m=0)
    for s,z,mi in((1.09,.32,1),(1.0,.40,2)): m.prism(lake_poly(s=s)-(0,(1-s)*-265),.2,z,mi)
    for r in(1.35,1.75): # curved walks
        P=lake_poly(s=r)-(0,(1-r)*-265);Q=lake_poly(s=r+.05)-(0,(1-r-.05)*-265);n=len(P);i=np.arange(n);j=(i+1)%n;m.add(np.vstack([np.c_[P,np.full(n,.3)],np.c_[Q,np.full(n,.3)]]),np.c_[i,j,j+n,i+n],None,1)
    # tower podiums + Suria mall with arched atrium roofs
    for sx in(-1,1):
        m.box(sx*TX,-4,0,96,84,17,m=3);m.box(sx*TX,-4,17,98,86,1.6,m=4)
        for z in(4,8.2,12.4): m.box(sx*TX,-4,z,97,85,.8,m=4)
        m.box(sx*95,-78,0,108,58,21,m=3);m.box(sx*95,-78,21,112,62,1.5,m=4)
        for z in(5,10,15): m.box(sx*95,-78,z,110,60,1.1,m=4)
    for sx in(-1,1):
        for k in range(5): m.box(sx*(52+k*20),-78,22.5,12,34,1.6,m=7)
        for k in range(7): m.box(sx*(TX+g.uniform(-44,44)),30+g.uniform(-8,4),18.6,g.uniform(4,9),g.uniform(3,6),g.uniform(1.5,4),m=4)
    m.box(0,-70,0,84,78,26,m=3)
    for k in range(9): m.beam((-40+k*10,-110,0),(-40+k*10,-110,27),1.2,4)
    a=np.linspace(0,np.pi,25)
    for y0,y1,r,mi in((-109,-32,40,4),(-111,-109,41.5,4),(-109.5,-109.2,31,5)):
        P=np.c_[np.cos(a)*r,np.sin(a)*r*.42+26];n=len(P);i=np.arange(n-1);m.add(np.vstack([np.c_[P[:,0],np.full(n,y0),P[:,1]],np.c_[P[:,0],np.full(n,y1),P[:,1]]]),np.c_[i,i+1,i+n+1,i+n],None,mi)
        e=np.arange(n);m.add(np.vstack([np.c_[P[:,0],np.full(n,y0),P[:,1]],np.c_[P[:,0],np.full(n,y0),np.full(n,26.)]]),np.c_[i,i+1,i+n+1,i+n],None,mi)
    # footbridge over the lake edge
    for k in range(60):
        x0,x1=-128+k*2.2,-128+(k+1)*2.2;y=lambda x:-318-18*math.sin((x+128)/132*np.pi);m.beam((x0,y(x0),3),(x1,y(x1),3),3.2 if k%1==0 else 3,1);m.beam((x0,y(x0)-2,4.6),(x1,y(x1)-2,4.6),.18,6);m.beam((x0,y(x0)+2,4.6),(x1,y(x1)+2,4.6),.18,6);m.beam((x0,y(x0)-2,3),(x0,y(x0)-2,4.6),.12,4)
    obj('park',mesh_from('park',m.arrays(),[lawn,path,mat_water(night),warm,simple('clad',(.62,.60,.56),.45,.25,(.9,.8,.65),.10 if night else 0),simple('purple',(.4,.35,.5),.3,.2,(.55,.18,1),1.2 if night else 0),simple('blue',(.6,.6,.65),.3,.7,(.3,.6,1),1.3 if night else 0),simple('sky',(.10,.16,.2),.1,.5,(1,.75,.45),.35 if night else 0)]))
    tr=[]
    while len(tr)<2700:
        p=np.array((g.uniform(-290,330),g.uniform(-435,-118)));e=(p-(0,-265))/(125,62);r=np.hypot(*e)
        if r<1.22 or 1.3<r<1.46 or 1.70<r<1.86 or g.random()<.25*(r<2.0): continue
        if night and p[1]<-318 and p[0]<240 and g.random()<.93: 
            tr.append((330,-430,.01)) if g.random()<.75 else None;continue
        tr.append((*p,g.uniform(.55,1.45)))
    return tr
def crane(mast=70):
    y=simple('crane',(.85,.42,.03),.5);w=simple('cw',(.45,.45,.44),.9);a=M();b=M();s=1.3
    for k in range(0,mast,3):
        c=[(-s,-s),(s,-s),(s,s),(-s,s)]
        for i in range(4): p,q=c[i],c[(i+1)%4];a.beam((*p,k),(*p,k+3),.34);a.beam((*p,k),(*q,k+3),.2);a.beam((*p,k+3),(*q,k+3),.2)
    for k in range(-6,19):
        x0,x1=k*3,k*3+3
        for yy in(-1,1): b.beam((x0,yy,0),(x1,yy,0),.3);b.beam((x0,yy,0),(x0+1.5,0,1.9),.18);b.beam((x0+1.5,0,1.9),(x1,yy,0),.18)
        b.beam((x0,0,1.9),(x1,0,1.9),.26);b.beam((x0,-1,0),(x0,1,0),.18)
    b.beam((0,0,0),(0,0,10),.8);b.beam((0,0,10),(42,0,2),.14);b.beam((0,0,10),(-16,0,1),.14);b.box(-15,0,-3,5,2.4,3.4,m=1);b.box(1.5,-1.9,-1,2.2,1.8,2.2,m=1)
    b.beam((36,0,0),(36,0,-26),.12);b.box(36,0,-28,6,1.2,1.4,m=1)
    return mesh_from('mast',a.arrays(),[y,w]),mesh_from('jib',b.arrays(),[y,w])
ST={}
def build(shot):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;night=shot=='s4';s2=shot=='s2'
    st,gl=mat_steel(night),mat_glass(night);rt=T('roof');rr,rg_,rb,ra=rt.col();rn=rt.noise(.12,detail=6.);roof=rt.bsdf(rt.mix((rn*1.4-.2).clamp(),rt.ramp(rg_,[(0,(.20,.19,.18)),(.4,(.30,.28,.26)),(.7,(.13,.13,.14)),(.85,(.26,.12,.08)),(1,(.34,.33,.31))]),(.09,.085,.08)),.9);ct=T('conc');cn=ct.noise(.25,detail=7.);conc=ct.bsdf(ct.mix(cn,(.17,.16,.145),(.40,.385,.36)),.92)
    gt=T('gold');gx,gy,gz=gt.pos();gu=((gz/4.6).fract().gt(.42))*(((gx+gy)/3.).fract().gt(.2));gold=gt.bsdf(gt.mix(gu,(.42,.27,.12),(.10,.07,.04)),.35,.3,(1,.40,.07),(gu*.55+.16)*(gz/75.+.35) if night else 0.);ht=T('hill');hn=ht.noise(.0045,detail=10.);green=ht.bsdf(ht.mix(((hn-.32)*2.6).clamp(),(.010,.026,.010),(.045,.075,.026)),1.,normal=ht.bump(hn,1.,90.));white=simple('kl',(.62,.62,.6),.5,0,(.75,.5,1),.7 if night else 0)
    leaf=mat_leaf(night);trees=city(shot,night,[mat_city(night),roof,gold,green,white],roof);strips(night,s2)
    m=M();m.box(0,2000,-1,40000,40000,1,m=0);obj('ground',mesh_from('gr',m.arrays(),[mat_ground(night=night)]))
    # Titiwangsa hills on the horizon
    n=500;K=110;xs=np.linspace(-14000,14000,n);ys=np.linspace(7600,14000,K);X,Y=np.meshgrid(xs,ys);Z=np.zeros_like(X);g=np.random.default_rng(5)
    for o in range(8):
        f=2**o/5200.;a=g.uniform(0,6.3,4);Z+=(np.abs(np.sin(X*f*2+a[0]+np.sin(Y*f+a[1])))*np.abs(np.cos(Y*f*1.7+a[2]+X*f*.6)))/1.75**o
    Z=Z*400*np.clip((Y-7600)/2600,0,1);i=np.arange((K-1)*n).reshape(K-1,n)[:,:-1].ravel();hm=M();hm.add(np.c_[X.ravel(),Y.ravel(),Z.ravel()],np.c_[i,i+1,i+n+1,i+n]);hme=mesh_from('hills',hm.arrays(),[green]);hme.polygons.foreach_set('use_smooth',np.ones(len(hme.polygons),bool));obj('hills',hme)
    bark=simple('bark',(.09,.06,.04),.95);tm=tree_meshes(leaf,bark)
    if s2: ST.update(tw=tower_arrays(),sk=skeleton_arrays());site(st,gl,conc)
    else:
        tw=mesh_from('tower',tower_arrays(),[st,gl]);obj('T2',tw,(TX,0,0));obj('T1',tw,(-TX,0,0),sc=(-1,1,1));obj('bridge',bridge_mesh([st,gl]));trees+=park(night,st,gl)
    trees=trees+XT;rg=np.random.default_rng(1)
    for x,y,s in trees: obj('t',tm[rg.integers(4)],(x,y,0),rg.uniform(0,6.3),s*rg.uniform(.85,1.15))
    light(shot);cd=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cd);sc.collection.objects.link(co);sc.camera=co;cd.sensor_fit='VERTICAL';cd.clip_start=1;cd.clip_end=60000
    sc.render.engine='CYCLES';c=sc.cycles;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=4;c.diffuse_bounces=1 if night else 2;c.glossy_bounces=3;c.transmission_bounces=0;c.caustics_reflective=c.caustics_refractive=False;c.sample_clamp_indirect=3;c.use_adaptive_sampling=True;c.adaptive_threshold=.05
    sc.render.use_persistent_data=not s2;sc.render.film_transparent=True;sc.view_layers[0].use_pass_z=True;sc.render.image_settings.media_type='MULTI_LAYER_IMAGE';sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER';sc.render.image_settings.color_depth='16';sc.render.image_settings.exr_codec='DWAB'
    sc.view_settings.view_transform='Raw';return sc
SUN={'s1':(62,11.5),'s2':(40,38),'s3':(28,30)}   # azimuth deg clockwise from -Y toward +X, elevation
def sundir(shot,t=0):
    az,el=SUN[shot]
    if shot=='s2': az=-60+(t-7.7)/8.6*115;el=30+22*math.sin((t-7.7)/8.6*np.pi)
    az,el=math.radians(az),math.radians(el);return np.array((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
def light(shot):
    w=T('w',True);bpy.context.scene.world=w.mat;v=w.n('ShaderNodeSeparateXYZ',Vector=w.n('ShaderNodeTexCoord').outputs['Generated']);z=E_(w.t,v.outputs[2]);x=E_(w.t,v.outputs[0]);y=E_(w.t,v.outputs[1])
    if shot=='s4':
        c=w.ramp(z.abs().pow(.6),[(0,(.085,.055,.10)),(.18,(.050,.085,.23)),(.5,(.014,.045,.17)),(1,(.005,.017,.075))]);s=1.
    elif shot=='s1': 
        d=sundir(shot);g=((x*float(d[0])+y*float(d[1]))*.5+.5).clamp().pow(2.);z1=z.abs().pow(.6)
        c=w.mix(g,w.ramp(z1,[(0,(.62,.42,.40)),(.25,(.40,.40,.52)),(.6,(.16,.25,.46)),(1,(.08,.15,.34))]),w.ramp(z1,[(0,(1.5,.72,.28)),(.25,(1.0,.60,.36)),(.6,(.30,.34,.46)),(1,(.1,.17,.36))]));s=.9
    elif shot=='s2': c=w.ramp(z.abs().pow(.6),[(0,(.72,.66,.56)),(.4,(.40,.47,.55)),(1,(.17,.26,.42))]);s=.95
    else: c=w.ramp(z.abs().pow(.6),[(0,(.66,.70,.74)),(.35,(.27,.42,.66)),(1,(.07,.17,.42))]);s=.95
    w.t.links.new(w.n('ShaderNodeBackground',Color=c,Strength=s).outputs[0],w.out.inputs[0]);w.mat.cycles.sampling_method='MANUAL';w.mat.cycles.sample_map_resolution=256
    if shot=='s4':
        for x,y,z,e,c in((-TX,-60,30,2.2e4,(.8,.93,1)),(TX,-60,30,2.2e4,(.8,.93,1)),(0,0,120,2e4,(.8,.93,1)),(-90,-200,22,2.6e4,(1,.65,.3)),(90,-200,22,2.6e4,(1,.65,.3)),(-190,-300,22,2.6e4,(1,.65,.3)),(190,-300,22,2.6e4,(1,.65,.3)),(0,-365,22,2e4,(1,.65,.3)),(0,-268,9,1.5e4,(.5,.45,1))):
            l=bpy.data.lights.new('l','POINT');l.energy=e;l.color=c;l.shadow_soft_size=5;o=bpy.data.objects.new('l',l);o.location=(x,y,z);o.visible_camera=False;o.visible_glossy=False;bpy.context.scene.collection.objects.link(o)
        return
    l=bpy.data.lights.new('sun','SUN');l.angle=.02;l.energy={'s1':9.5,'s2':5.0,'s3':4.2}[shot];l.color={'s1':(1,.60,.29),'s2':(1,.86,.66),'s3':(1,.84,.62)}[shot]
    o=bpy.data.objects.new('sun',l);bpy.context.scene.collection.objects.link(o);ST['sun']=o
def site(st,gl,conc):
    m=M();g=np.random.default_rng(9);dirt=mat_ground(True);y=simple('mach',(.30,.15,.03),.6);bl=simple('cabin',(.07,.12,.18),.6);wh=simple('wh',(.33,.32,.29),.7)
    nx,ny=380,310;X,Y=np.meshgrid(np.linspace(-320,360,nx),np.linspace(-450,110,ny));Z=np.zeros_like(X)
    for o in range(7):
        f_=.012*2**o;p=g.uniform(0,6.3,6);Z+=(np.sin(X*f_*1.1+p[0]+1.7*np.sin(Y*f_*.8+p[1]))*np.cos(Y*f_+p[2]+1.4*np.sin(X*f_*.7+p[3])))*1.5/1.72**o
    for k in range(34):
        x,y0,R=g.uniform(-270,290),g.uniform(-420,-50),g.uniform(7,20);q=np.exp(-(((X-x)/R)**2+((Y-y0)/(R*g.uniform(.6,1.2)))**2)**1.4);Z+=q*R*g.uniform(.22,.38)*(1+.12*np.sin(X*1.3+Y))
    road=np.clip((np.abs(X+20)-9)/6,0,1);road2=np.clip((np.abs(Y+205+.12*X)-7)/6,0,1);pad=np.clip((np.minimum(np.hypot(X-TX,Y),np.hypot(X+TX,Y))-44)/10,0,1);Z=1.35+Z*road*road2*pad;Z+=-.35*(1-road)*(np.abs(np.abs(X+20)-3.2)<.9)-.35*(1-road2)*(np.abs(np.abs(Y+205+.12*X)-2.6)<.9)
    i=np.arange((ny-1)*nx).reshape(ny-1,nx)[:,:-1].ravel();tm_=M();tm_.add(np.c_[X.ravel(),Y.ravel(),Z.ravel()],np.c_[i,i+1,i+nx+1,i+nx]);tme=mesh_from('terrain',tm_.arrays(),[dirt]);tme.polygons.foreach_set('use_smooth',np.ones(len(tme.polygons),bool));obj('terrain',tme)
    from scipy.interpolate import RegularGridInterpolator as RG
    hz=RG((np.linspace(-450,110,ny),np.linspace(-320,360,nx)),Z,bounds_error=False,fill_value=.9);H_=lambda x,y:float(hz((y,x)))
    m.box(20,-170,0,700,570,.05,m=0);pud=simple('mud',(.13,.075,.045),.07);m.box(20,-170,.05,660,540,-0.0+.02,m=7)      # standing water shows in the low spots
    for sx in(-1,1):
        a=np.arange(48)*2*np.pi/48;P=np.c_[np.cos(a),np.sin(a)];m.prism(P*39+(sx*TX,0),.3,1.7,1)
        for k in range(150): t,r=g.uniform(0,6.28),g.uniform(31,37);m.beam((sx*TX+r*math.cos(t),r*math.sin(t),1.7),(sx*TX+r*math.cos(t),r*math.sin(t),g.uniform(2.6,4.6)),.13,5)
    for k in range(60):
        x,y0,a=g.uniform(-250,270),g.uniform(-400,-55),g.uniform(-.25,.25)+(np.pi/2 if k%2 else 0);z=H_(x,y0)
        for j in range(12): d=np.array((math.cos(a),math.sin(a)));e=np.array((-d[1],d[0]))*(j%6)*.42;m.beam((*(np.array((x,y0))+e),z+.3+.4*(j//6)),(*(np.array((x,y0))+e+d*11),z+.3+.4*(j//6)),.28,5)
    for k in range(3):
        x,y0=(-130,-75,125)[k],(-150,-92,-100)[k];z=H_(x,y0);m.box(x,y0,z-.6,34,22,1.,m=1)
        for f_ in range(2):
            for j in range(30): p=(x-15+(j%6)*6,y0-9+(j//6)*4.5);m.beam((*p,z+f_*4.4),(*p,z+4.2+f_*4.4+(2 if f_ else 0)),.5,1)
            if f_==0: m.box(x,y0,z+4.2,33,21,.4,m=1)
    for k in range(9):                                   # container rows and site cabins
        x,y0,a=g.uniform(-240,260),g.uniform(-400,-90),g.choice([0,np.pi/2])+g.uniform(-.05,.05)
        if abs(x+20)<40: x+=80
        for j in range(int(g.integers(3,8))):
            z=H_(x,y0);dx=np.array((-math.sin(a),math.cos(a)))*j*2.7
            for l in range(1+(g.random()<.35)): m.box(x+dx[0],y0+dx[1],z-.2+l*2.6,12 if k%3 else 6,2.45,2.6,a,m=int(g.choice([2,3,4,5])))
    for k in range(16): m.box(-250+k*13,-405,.8,12,4.5,3 if k%3 else 6,m=3 if k%2 else 4)
    for k in range(-8,9): m.box(k*38,-425,.3,37.5,.4,2.4,m=4)
    obj('site',mesh_from('site',m.arrays(),[dirt,conc,y,bl,wh,simple('rust',(.15,.085,.055),.8),simple('track',(.27,.17,.11),.95),pud]))
    ST['smat']=[st,gl];ST['kmat']=[simple('girder',(.42,.14,.06),.55,.3),conc,simple('slab',(.36,.35,.33),.9)]
    ST['fo']=[obj('f%d'%i,bpy.data.meshes.new('e'),(s*TX,0,0),sc=(-1 if s<0 else 1,1,1)) for i,s in enumerate((-1,1))];ST['ko']=[obj('k%d'%i,bpy.data.meshes.new('e'),(s*TX,0,0)) for i,s in enumerate((-1,1))]
    co=M();co.box(0,0,0,17,17,1,m=0);ST['core']=[obj('core%d'%i,mesh_from('c',co.arrays(),[conc]),(s*TX,0,0)) for i,s in enumerate((-1,1))]
    a,b=crane();ST['cr']=[(obj('m',a),obj('j',b),i,s) for i,s in((0,-1),(0,1),(1,-1),(1,1))];ST['gc']=[(obj('m',a,p,sc=(1,1,s)),obj('j',b,(p[0],p[1],70*s))) for p,s in(((-190,-140,0),1.),((180,-190,0),.8),((10,-120,0),.95))]
    ST['br']=obj('bridge',bridge_mesh([st,gl]));ST['zf']=None
    m=M();m.box(.6,0,1.1,5.4,2.5,1.7,m=0);m.box(-3.1,0,.8,1.9,2.4,2.4,m=1);[m.box(x_,y_,0,1.1,.4,1.1,m=2) for x_ in(-3,1,2.4) for y_ in(-1.05,1.05)];me=mesh_from('truck',m.arrays(),[y,wh,simple('tyre',(.02,.02,.02),.9)]);ST['tr']=[obj('truck',me,(0,0,0)) for _ in range(9)]
def ease(x): x=min(max(x,0),1);return x*x*(3-2*x)
def set_time(shot,t):
    sc=bpy.context.scene;p,tg,fov=cam(shot,t);r,u,f=basis(p,tg);sc.camera.matrix_world=Matrix(((r[0],u[0],-f[0],p[0]),(r[1],u[1],-f[1],p[1]),(r[2],u[2],-f[2],p[2]),(0,0,0,1)));sc.camera.data.angle=math.radians(fov)
    if shot!='s4': ST['sun'].rotation_euler=Vector(sundir(shot,t)).to_track_quat('Z','Y').to_euler()
    if shot!='s2': return
    if ST['zf'] is None: ST['zf']=[ST[k][0][ST[k][1]][:,:,2].max(1) for k in('tw','sk')]
    x=(t-8.6)/6.4
    for i in range(2):
        h=-6+ (.35*x+.65*ease(x))*475-(0 if i else 16)*(1-ease((x-.8)/.2));h=min(max(h,-6),460)
        def cutm(k,zf,z,mats):
            n=np.searchsorted(zf,z,side='right');v,q,uv,mm,c=ST[k]
            return mesh_from(k,(v,q[:max(n,1)],uv[:max(n,1)],mm[:max(n,1)],c[:max(n,1)]),mats)
        for o,me in((ST['fo'][i],cutm('tw',ST['zf'][0],h-10,ST['smat'])),(ST['ko'][i],cutm('sk',ST['zf'][1],min(h+22,388),ST['kmat']))):
            old=o.data;o.data=me;bpy.data.meshes.remove(old)
        H=min(max(h+34,3),372);ST['core'][i].scale=(1 if H<250 else .7 if H<330 else .42,)*2+(H,)
        off=ease((x-.86)/.14);top=min(max(h+34,3),392)*(1-off)
        for mo,jo,ii,s in ST['cr']:
            if ii!=i: continue
            X=(-TX if i==0 else TX)+s*7*(1-.5*ease(h/390));Y=-5*s;zb=max(top-38,0) if off<1 else -200
            if off>.02: zb=-300
            mo.location=(X,Y,zb-0);mo.scale=(1,1,1);jo.location=(X,Y,zb+70);jo.rotation_euler=(0,0,s*(.9+t*1.05)+i*1.7+s)
    for k,(mo,jo) in enumerate(ST['gc']): jo.rotation_euler=(0,0,k*2.1+(1 if k%2 else -1)*t*.75);z=-150*ease((x-.9)/.1);mo.location.z=z;jo.location.z=70*mo.scale[2]+z
    ST['br'].location=(0,0,-168+168*ease((x-.5)/.2)) if x>.5 else (0,0,-400)
    for k,o in enumerate(ST['tr']): s=((t*.16+k/9)%1);o.location=(-23+(k%2)*6,-425+(s if k%2 else 1-s)*360,.9);o.rotation_euler=(0,0,math.pi/2*(1 if k%2 else -1))
