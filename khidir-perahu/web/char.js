// Watak pengguna (character/asal.png) dijadikan boneka: kepala, badan, mata & kening asal; lengan, mulut dilukis ikut gaya sama.
const GO='#d9a63c',SK='#fee8d0',IMG={};
const loadRig=()=>Promise.all(Object.entries(RIG).map(async([k,v])=>{const i=new Image();i.src=v.src;await i.decode();IMG[k]={i,x:v.x,y:v.y}}));
const H0=[-172,-392,'fist'],H1=[172,-392,'fist'],mir=h=>[-h[0],h[1],h[2],-(h[3]||0)];
const POSE={hang:{L:H0,R:H1},open:{L:[-345,-545,'open'],R:H1},openR:{L:H0,R:[345,-545,'open']},
 pointR:{L:H0,R:[362,-808,'point']},pointL:{L:[-362,-808,'point'],R:H1},upR:{L:H0,R:[338,-835,'open']},upL:{L:[-338,-835,'open'],R:H1},
 shrug:{L:[-285,-520,'open'],R:[285,-520,'open']},shock:{L:[-318,-800,'open'],R:[326,-800,'open']},
 one:{L:[-312,-815,'point'],R:H1},oneR:{L:H0,R:[318,-815,'point']},thumb:{L:[-318,-800,'thumb'],R:H1}};
function hand(c,x,y,type,side,ang){at(c,x,y,type=='fist'?1.12:1.3,ang,()=>{const f=SK,K='#000';c.scale(side,1);
  if(type=='point'){box(c,-2,-62,22,56,11,f,8,K);circ(c,0,0,29,f,8,K);c.fillStyle=f;c.fillRect(2,-32,14,20)}
  else if(type=='open'){for(const a of[-.55,-.12,.3])at(c,0,0,1,a,()=>box(c,-10,-56,20,52,10,f,7,K));box(c,-46,-14,34,19,9,f,7,K);circ(c,0,0,27,f,7,K);c.fillStyle=f;for(const a of[-.55,-.12,.3])at(c,0,0,1,a,()=>c.fillRect(-6,-34,12,20))}
  else if(type=='thumb'){box(c,-12,-60,22,50,11,f,8,K);box(c,-30,-24,58,50,20,f,8,K);c.fillStyle=f;c.fillRect(-7,-32,12,20);for(const k of[-4,10])poly(c,[[8,k],[26,k]],0,5,'#8a4a32',false)}
  else if(type=='flat'){box(c,-84,-18,110,36,17,f,8,K);poly(c,[[-60,2],[-22,2]],0,4,'#8a4a32',false)}
  else if(type=='chin'){box(c,-34,-50,20,46,10,f,7,K);circ(c,0,0,28,f,8,K);c.fillStyle=f;c.fillRect(-28,-20,14,14)}
  else{ell(c,0,4,29,33,f,9,K);c.beginPath();c.moveTo(-14,-2);c.quadraticCurveTo(-12,16,2,20);ink(c,0,5,'#a5533a')}})}
// siluet badan (dalam): garis lengan disembunyikan di sini supaya bahu bersambung kemas
const inTorso=(x,y)=>{x=Math.abs(x);return y>-726&&(y<-735+38?x<112:y<-640?x<124:x<112)&&y<-600};
function arm(c,side,[hx,hy,type,rot]){
  const sx=side*92,sy=-688;let dx=hx-sx,dy=hy-sy;const d=Math.min(Math.hypot(dx,dy),335),a=Math.atan2(dy,dx),raise=cl((-392-hy)/150);
  const X=sx+Math.cos(a)*d,Y=sy+Math.sin(a)*d; // tangan
  // lengkung lembut: siku jatuh sedikit ke bawah/luar
  const bend=lerp(4,30,raise),mx=(sx+X)/2+side*-Math.sin(a)*bend*side*(Math.cos(a)*side>0?1:.2)*1,my=(sy+Y)/2+Math.abs(Math.cos(a))*bend;
  const B=q=>[(1-q)**2*sx+2*q*(1-q)*(2*mx-(sx+X)/2)+q*q*X,(1-q)**2*sy+2*q*(1-q)*(2*my-(sy+Y)/2)+q*q*Y];
  const n=26,E=1-32/d,P=[];for(let i=0;i<=n;i++){const q=i/n*E,p=B(q),u=B(q+.01),v=B(q-.01),l=Math.hypot(u[0]-v[0],u[1]-v[1]);P.push([p[0],p[1],-(u[1]-v[1])/l,(u[0]-v[0])/l,lerp(38,45,i/n)])}
  const e=B(1),e0=B(.94),wa=Math.atan2(e[1]-e0[1],e[0]-e0[0]);
  const along=wa+Math.PI/2,nm=Math.atan2(Math.sin(along),Math.cos(along));
  const ha=type=='fist'?(nm>0?nm-Math.PI:nm+Math.PI)*.8:type=='point'?nm*(Math.abs(hx)<335?.3:.95):type=='thumb'?0:nm*.62;
  hand(c,X,Y,type,side,ha+(rot||0));
  const off=(q,i0=0)=>P.slice(i0).map(([x,y,nx,ny,w])=>[x+nx*w*q,y+ny*w*q]),L=off(1),Rr=off(-1),cap=[],a0=Math.atan2(P[0][3],P[0][2]);
  for(let i=0;i<=16;i++){const t=a0+Math.PI*i/16;cap.push([sx+Math.cos(t)*38,sy+Math.sin(t)*38])} // L[0] -> Rr[0] melalui belakang
  const out=[...L.slice().reverse(),...cap,...Rr];
  const g=c.createLinearGradient(sx,sy,X,Y);g.addColorStop(0,'#1d1b1a');g.addColorStop(.18,'#1d1b1a');g.addColorStop(.45,'#272323');g.addColorStop(1,'#272323');poly(c,out,g,0);
  // jalur cahaya di sisi luar/atas, bayang di sisi dalam
  const up=side>0?-1:1,strip=(q0,q1,col,i0)=>{const A=off(q0,i0),Z=off(q1,i0);c.beginPath();c.moveTo(...off(q0*.98,i0)[0]);for(const p of A)c.lineTo(...p);for(const p of Z.reverse())c.lineTo(...p);c.closePath();c.fillStyle=col;c.fill()};
  const g2=c.createLinearGradient(sx,sy,X,Y);g2.addColorStop(.12,'rgba(68,62,63,0)');g2.addColorStop(.35,'rgba(68,62,63,1)');strip(up,up*.6,g2,2);
  const g3=c.createLinearGradient(sx,sy,X,Y);g3.addColorStop(.25,'rgba(24,21,21,0)');g3.addColorStop(.5,'rgba(24,21,21,1)');strip(-up*.4,-up,g3,5);
  // garis luar
  c.lineWidth=10;c.strokeStyle='#000';c.lineCap=c.lineJoin='round';let pen=false;c.beginPath();
  for(let i=0;i<out.length;i++){const[x,y]=out[i],arc=Math.min(Math.abs(i-(n)),Math.abs(i-(n+18)));const near=i>n-9&&i<n+18+9;if(near&&inTorso(x,y)){pen=false;continue}pen?c.lineTo(x,y):c.moveTo(x,y);pen=true}
  c.stroke();poly(c,[L.at(-1),Rr.at(-1)],0,10,'#000',false);
}
const ROT=-.2; // paksi muka dalam lukisan asal
function face(c,F,t,talk){
  const bl=(t*.31+.2)%1,b2=(t*.23+.55)%1;let open=1;for(const[q,r]of[[bl,.31],[b2,.23]]){const s=q/r;if(s<.2)open=Math.min(open,Math.abs(s-.1)/.1)}
  const e=F.eye||'dot';if(e=='flat')open*=.78;const cl0=e=='shut'||e=='happy'||F.blink||open<.3;
  for(const[k,x,y,s]of[['L',424,556,-1],['R',630,514,1]]){const I=IMG['eye'+k];
    if(cl0)at(c,x,y+6,1,ROT,()=>{c.beginPath();if(e=='happy'&&!F.blink){c.moveTo(-54,18);c.quadraticCurveTo(0,-50,54,18)}else{c.moveTo(-58,-4);c.quadraticCurveTo(0,38,58,-4);c.moveTo(s*58,-4);c.lineTo(s*72,-12);c.moveTo(s*44,10);c.lineTo(s*56,20)}ink(c,0,13,'#000')});
    else at(c,x,y,1,ROT,()=>{const z=e=='wide'?1.13:1;c.translate(0,(1-open)*18);c.scale(z,z*open);c.rotate(-ROT);c.drawImage(I.i,I.x-x,I.y-y)});
    const B=IMG['brow'+k],bx=k=='L'?416:616,by=k=='L'?476:432;at(c,bx,by-(e=='wide'?17:0)-(F.up||0)*6,1,-s*(F.brow||0)*.16,()=>c.drawImage(B.i,B.x-bx,B.y-by))}
  c.globalAlpha=.3;for(const[x,y]of[[392,622],[676,566]])ell(c,x,y,25,14,'#f58f7c',0,0,0,ROT);c.globalAlpha=1;
  at(c,548,628,1,ROT,()=>{const o=talk;
    if(F.mouth=='gasp'){ell(c,0,4,20,25+o*7,'#b34a48',9,'#000');ell(c,0,18,12,9,'#ee7d78',0)}
    else if(o>.14){const w=26+o*16,h=16+o*34,sm=F.mouth=='smile'?0:4;c.beginPath();c.moveTo(-w,-10);c.quadraticCurveTo(0,-10-sm*2,w,-10);c.bezierCurveTo(w,h*.55,w*.45,h,0,h);c.bezierCurveTo(-w*.45,h,-w,h*.55,-w,-10);c.closePath();ink(c,'#b34a48',9,'#000');c.save();c.clip();ell(c,0,h,w*.85,h*.62,'#ee7d78',0);c.restore();c.beginPath();c.moveTo(-w,-10);c.quadraticCurveTo(0,-10-sm*2,w,-10);c.bezierCurveTo(w,h*.55,w*.45,h,0,h);c.bezierCurveTo(-w*.45,h,-w,h*.55,-w,-10);c.closePath();ink(c,0,9,'#000')}
    else{const k=F.mouth=='smile'?19:F.mouth=='sad'?-14:3;c.beginPath();c.moveTo(-28,-k*.3);c.quadraticCurveTo(0,k,28,-k*.3);ink(c,0,9,'#000')}});
}
function presenter(c,P){const t=P.t,br=Math.sin(t*2.1);c.save();
  c.save();c.scale(1-br*.004,1+br*.006);c.translate(-547,-1478);
  // leher
  c.fillStyle='#000';c.fillRect(518,640,70,66);c.fillStyle='#fbbd96';c.fillRect(529,640,48,58);
  c.drawImage(IMG.body.i,IMG.body.x,IMG.body.y);c.restore();
  const tilt=.05+(P.face.tilt||0)*.075+Math.sin(t*1.3)*.014+P.talk*.014;
  c.save();c.translate(0,-790+br*-2.5-P.talk*4);c.rotate(tilt);c.translate(-547,-688);c.drawImage(IMG.head.i,IMG.head.x,IMG.head.y);face(c,P.face,t,P.talk);c.restore();
  arm(c,-1,P.pose.L);arm(c,1,P.pose.R);c.restore()}
