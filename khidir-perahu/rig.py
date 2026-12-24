"""character/asal.png -> web/rig.js : kepala (muka dikosongkan), badan tanpa lengan, mata, kening (base64)"""
import numpy as np,io,base64,json
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as nd
im=Image.open('character/asal.png').convert('RGB');a=np.asarray(im).astype(float);H,W=a.shape[:2]
l,n=nd.label(a.min(2)>236);ring=l==1+np.argmax(nd.sum(l>0,l,range(1,n+1)))
o,_=nd.label(~ring);fig=~ring&(o!=o[5,5]);l,n=nd.label(fig);fig=l==1+np.argmax(nd.sum(fig,l,range(1,n+1)))
fig=nd.binary_erosion(fig,iterations=2);al=nd.gaussian_filter(fig.astype(float),.8)
def poly(p,soft=.7):
    m=Image.new('L',(W,H));ImageDraw.Draw(m).polygon(p,fill=255);return nd.gaussian_filter(np.asarray(m)/255.,soft)
yy,xx=np.mgrid[:H,:W]
cut=np.interp(np.arange(W),[0,490,495,530,575,590,605,612,W],[705,705,694,692.5,687,684,680,704,704])[None,:]
hm=al*np.clip(cut-yy+.5,0,1);bm=al*np.clip(yy-696,0,1)
# buang lengan
bm*=1-poly([(300,1160),(300,744),(429,744),(419,775),(421,805),(434,840),(436,860),(435,920),(427,1000),(417,1070),(409,1120),(403,1160)])
bm*=1-poly([(800,1160),(800,744),(665,744),(675,775),(673,805),(650,840),(647,860),(648,920),(657,1000),(668,1070),(677,1120),(686,1160)])
sk=np.array([254,232,208.])
P=dict(eyeL=[(346,547),(380,512),(430,492),(486,500),(499,530),(498,570),(482,602),(430,614),(370,598),(350,574)],
 eyeR=[(551,494),(590,455),(640,458),(698,462),(699,500),(693,545),(664,562),(625,572),(588,562),(560,522)],
 browL=[(346,505),(352,493),(366,485),(380,472),(400,457),(430,452),(464,457),(483,476),(484,491),(430,488),(387,495),(354,512)],
 browR=[(545,468),(546,438),(568,419),(610,405),(652,403),(685,419),(685,430),(650,431),(610,437),(578,455),(555,475)],
 mouth=[(505,614),(587,601),(590,625),(577,652),(545,660),(520,650),(505,626)])
head=a.copy();out={}
def enc(rgb,A,bx):
    r=np.dstack([rgb,A*255]).clip(0,255).astype('uint8')[bx[1]:bx[3],bx[0]:bx[2]];b=io.BytesIO();Image.fromarray(r,'RGBA').save(b,'PNG');return dict(x=bx[0],y=bx[1],src='data:image/png;base64,'+base64.b64encode(b.getvalue()).decode())
for k,p in P.items():
    m=poly(p,1.2)
    if k!='mouth':
        d=np.abs(a-sk).sum(2);A=poly(p,.6)*np.clip((d-16)/40,0,1)
        if k[:3]=='eye':
            A=A*(1-(nd.gaussian_filter(nd.binary_dilation(poly(P['brow'+k[3]])>.05,iterations=6).astype(float),.8)))
            yc=(a[...,0]>150)&(a[...,0]-a[...,2]>70);A=np.where(yc&(yy<(505 if k=='eyeL' else 490))&((xx>440) if k=='eyeL' else (xx<600)),0,A) # lipatan kelopak
        xs,ys=zip(*p);out[k]=enc(a,A,(min(xs)-3,min(ys)-3,max(xs)+3,max(ys)+3))
    head=head*(1-m[...,None])+sk*m[...,None]
out['head']=enc(head,hm,(170,95,820,710));out['body']=enc(a,bm,(320,670,780,1485))
open('web/rig.js','w').write('const RIG='+json.dumps(out)+';')
