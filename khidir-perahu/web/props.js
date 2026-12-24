function sky(c,...cs){c.fillStyle=vg(c,0,1150,...cs);c.fillRect(-300,-300,W+600,H+600)}
function cloud(c,x,y,s,f,a=1,lw=4){c.save();c.globalAlpha*=a;at(c,x,y,s,0,()=>path(c,'M -90,20 C -130,18 -128,-30 -84,-28 C -78,-70 -20,-78 0,-46 C 30,-70 76,-48 68,-18 C 108,-20 112,20 80,20 Z',f,lw));c.restore()}
function sun(c,x,y,r,f,t){glow(c,x,y,r*3.4,f,.55);circ(c,x,y,r,f,5)}
function birds(c,x,y,t){for(let i=0;i<4;i++){const a=x+i*62+t*9,b=y+(i%2)*32+Math.sin(t+i)*5,f=7+Math.sin(t*6+i*2)*6;c.beginPath();c.moveTo(a-17,b-f);c.quadraticCurveTo(a-6,b-f-2,a,b);c.quadraticCurveTo(a+6,b-f-2,a+17,b-f);ink(c,0,4)}}
function hills(c,y,f,seed,amp=60,lw=4){const r=rng(seed);c.beginPath();c.moveTo(-300,y+400);c.lineTo(-300,y);let x=-300;while(x<W+300){const w=200+r()*180,h=amp*(.5+r());c.quadraticCurveTo(x+w/2,y-h*2,x+w,y);x+=w}c.lineTo(x,y+400);ink(c,f,lw)}
function sea(c,y0,y1,t,a,b,lt='#ffffff'){c.fillStyle=vg(c,y0,y1,a,b);c.fillRect(-300,y0,W+600,y1-y0);poly(c,[[-300,y0],[W+300,y0]],0,4,INK,false);
  const r=rng(7);const n=Math.floor((y1-y0)/34);for(let i=0;i<n;i++){const y=y0+26+i*34,k=.4+i/n;for(let j=0;j<4;j++){const x=((r()*1500+t*(14+20*k)*(i%2?1:-1))%1500+1500)%1500-200,w=(34+r()*60)*k;c.globalAlpha=.16+.2*k;c.beginPath();const yy=y+Math.sin(t*1.6+i+j)*4;c.moveTo(x-w,yy);c.quadraticCurveTo(x-w/2,yy-10*k,x,yy);c.quadraticCurveTo(x+w/2,yy-10*k,x+w,yy);ink(c,0,4+2*k,lt)}}c.globalAlpha=1}
function wave(c,y,t,f,amp=12,len=150,lw=5){c.beginPath();c.moveTo(-300,H+300);c.lineTo(-300,y);for(let x=-300;x<=W+300;x+=12)c.lineTo(x,y+Math.sin(x/len*TAU+t*1.7)*amp+Math.sin(x/len*2.7+t)*amp*.4);c.lineTo(W+300,H+300);c.closePath();ink(c,f,lw)}
function shore(c,y,f,d,t,foam=true){const e=(k,o)=>{c.beginPath();c.moveTo(-300,H+300);c.lineTo(-300,y+o);for(let x=-300;x<=W+300;x+=20)c.lineTo(x,y+o+Math.sin(x/210+k)*14+Math.sin(x/83)*5);c.lineTo(W+300,H+300);c.closePath()};
  if(foam){e(0,-20+Math.sin(t*1.2)*9);ink(c,'#ffffff',0)}e(0,0);ink(c,f,5);const r=rng(5);for(let i=0;i<26;i++)ell(c,r()*W*1.2-100,y+60+r()*330,5+r()*9,3+r()*3,d,0);for(let i=0;i<4;i++){const x=90+i*290+r()*60,yy=y+110+r()*200;ell(c,x,yy,26+r()*18,13,mix(d,'#777777',.5),4)}}
function palm(c,x,y,s,t){at(c,x,y,s,0,()=>{const w=Math.sin(t*1.1)*8;path(c,`M -16,0 C -6,-140 10,-260 ${40+w},-380 L ${62+w},-376 C 40,-250 26,-130 26,0 Z`,'#8b6440',5);for(let k=1;k<8;k++)poly(c,[[-12+k*5,-k*46],[24+k*4,-k*46-6]],0,4,'#5b3f27',false);
  for(const [a,l] of[[-2.9,190],[-2.35,190],[-1.7,150],[-.9,180],[-.25,200],[.25,150],[2.9,150]])at(c,52+w,-380,1,a+Math.sin(t*1.3+a)*.05,()=>path(c,`M 0,0 Q ${l*.5},-52 ${l},16 Q ${l*.5},4 0,0 Z`,'#3f8a55',5));
  circ(c,40+w,-366,15,'#7a4b2a',4);circ(c,66+w,-362,15,'#7a4b2a',4)})}
// perahu orang miskin; y = garis air
function boat(c,o){const t=o.t||0,b=Math.sin(t*1.5+(o.ph||0));at(c,o.x,o.y+b*6,o.s||1,(o.rot||0)+Math.sin(t*1.1)*.022,()=>{
  const hull='M -262,-128 C -214,-76 -160,-66 -110,-62 L 120,-62 C 176,-66 224,-84 272,-140 C 256,-10 190,40 110,42 L -110,42 C -196,38 -250,-10 -262,-128 Z';
  path(c,'M -236,-104 C -120,-90 120,-92 246,-116 L 120,-56 L -110,-56 Z','#5b3a22',5);
  if(o.inside)o.inside();
  path(c,hull,'#a8703c',7);c.save();c.clip(new Path2D(hull));
  c.fillStyle='#8c5a2e';c.fillRect(-300,-2,600,60);for(const y of[-34,-4,22]){c.beginPath();c.moveTo(-280,y-16);c.quadraticCurveTo(0,y+22,290,y-20);ink(c,0,4,'#5b3a22')}
  for(const[x,y]of[[-150,-40],[-60,-14],[60,-36],[150,-14],[-190,-20],[10,14]])poly(c,[[x,y-2],[x+1,y+20]],0,4,'#5b3a22',false);
  at(c,140,-26,1,-.12,()=>{box(c,-34,-20,68,40,3,'#c99a5e',4);for(const[x,y]of[[-26,-12],[26,-12],[-26,12],[26,12]])circ(c,x,y,3,INK,0)});
  c.restore();
  c.beginPath();c.moveTo(-262,-128);c.bezierCurveTo(-214,-76,-160,-66,-110,-62);c.lineTo(120,-62);c.bezierCurveTo(176,-66,224,-84,272,-140);ink(c,0,20);ink(c,0,10,'#d3a15f');
  const h=o.hole||0;if(h>0){at(c,-34,-14,h,0,()=>{poly(c,[[-50,-6],[-30,-22],[-22,-40],[-4,-28],[18,-42],[24,-20],[50,-12],[32,4],[38,26],[12,20],[-8,34],[-18,16],[-42,20]],'#1c120c',6);for(const l of[[[-50,-6],[-84,-20],[-104,-10]],[[50,-12],[78,-26],[100,-20]],[[12,22],[22,40]]])poly(c,l,0,5,INK,false)})
    if(o.fixed)at(c,-34,-14,o.fixed,-.08,()=>{for(const y of[-22,4]){box(c,-66,y,132,24,3,'#dcb377',5);for(const x of[-54,54])circ(c,x,y+12,4,INK,0)}})}
  if(o.leak){for(let i=0;i<8;i++){const k=(t*1.3+i/8)%1;ell(c,-34-18+i*5-k*26,-6+k*k*70,6,9,'#bfe6f5',3)}}
  });
  // air depan
  if(o.water){const s=o.s||1;c.save();c.globalAlpha=.86;c.beginPath();c.moveTo(o.x-330*s,o.y+12*s);for(let x=-330;x<=330;x+=15)c.lineTo(o.x+x*s,o.y+(20+Math.sin(x/52+t*2)*7-14*Math.cos(x/330*1.5))*s);c.quadraticCurveTo(o.x+240*s,o.y+88*s,o.x,o.y+88*s);c.quadraticCurveTo(o.x-240*s,o.y+88*s,o.x-330*s,o.y+12*s);c.fillStyle=o.water;c.fill();c.restore();
    c.beginPath();for(let x=-250;x<=250;x+=15){const X=o.x+x*s,Y=o.y+(20+Math.sin(x/52+t*2)*7-14*Math.cos(x/330*1.5))*s;x==-250?c.moveTo(X,Y):c.lineTo(X,Y)}ink(c,0,7*s,'#f3fbff')}}
// cahaya (Nabi Musa a.s. & Khidir: tiada rupa digambarkan)
function orb(c,x,y,s,col,t){glow(c,x,y,190*s,col,.95);at(c,x,y,s,t*.25,()=>{for(let i=0;i<12;i++){c.rotate(TAU/12);const l=(i%2?62:84)+Math.sin(t*3+i)*7;c.globalAlpha=.75;poly(c,[[-5,-38],[5,-38],[0,-l]],'#fffbe6',0)}});c.globalAlpha=1;circ(c,x,y,32*s,'#fffdf0',0);glow(c,x,y,70*s,'#ffffff',.9)}
function chip(c,x,y,txt,col,s,px=36,fg='#fff'){if(s<=0.01)return;at(c,x,y,s,0,()=>{font(c,px);const w=c.measureText(txt).width+px*1.35,h=px*1.75;c.shadowColor='rgba(0,0,0,.4)';c.shadowBlur=14;c.shadowOffsetY=6;box(c,-w/2,-h/2,w,h,h*.42,col,0);c.shadowColor='transparent';box(c,-w/2,-h/2,w,h,h*.42,0,5);box(c,-w/2+6,-h/2+6,w-12,h-12,h*.34,0,2,'rgba(255,255,255,.45)');c.fillStyle=fg;c.textAlign='center';c.textBaseline='middle';c.fillText(txt,0,2)})}
function name(c,x,y,txt,s){chip(c,x,y,txt,'#fff3cf',s,26,'#5b3d08')}
function bubble(c,x,y,txt,s,dir=1){if(s<=0.01)return;at(c,x,y,s,0,()=>{font(c,36,800);const w=c.measureText(txt).width+64;c.beginPath();c.roundRect(-w/2,-44,w,88,30);c.moveTo(dir*30,42);c.lineTo(dir*66,84);c.lineTo(dir*78,42);ink(c,'#fffaf0',6);c.fillStyle='#fffaf0';c.fillRect(Math.min(dir*32,dir*76),34,44,9);c.fillStyle=INK;c.textAlign='center';c.textBaseline='middle';c.fillText(txt,0,2)})}
function wrap(c,txt,w){const o=[];let l='';for(const k of txt.split(' ')){if(l&&c.measureText(l+' '+k).width>w){o.push(l);l=k}else l=l?l+' '+k:k}o.push(l);return o}
function badge(c,txt,s){if(s<=0.01)return;at(c,W/2,205,s,0,()=>{font(c,38,800);const w=c.measureText(txt).width+80;box(c,-w/2,-40,w,80,20,'#15120f',5,GO);c.fillStyle='#f4cf6b';c.textAlign='center';c.textBaseline='middle';c.fillText(txt,0,2)})}
function ayat(c,x,y,w,head,ar,ms,src,s){if(s<=0.01)return;at(c,x,y,s,0,()=>{c.font='50px Amiri';c.direction='rtl';const A=wrap(c,ar,w-70);c.direction='ltr';font(c,29,700);const M=wrap(c,ms,w-70);const h=90+A.length*84+M.length*40+72;
  c.shadowColor='rgba(0,0,0,.5)';c.shadowBlur=30;c.shadowOffsetY=10;box(c,-w/2,-h/2,w,h,24,'#17130f',0);c.shadowColor='transparent';box(c,-w/2,-h/2,w,h,24,0,6,GO);box(c,-w/2+12,-h/2+12,w-24,h-24,16,0,2,'#7d6126');
  c.textAlign='center';c.textBaseline='middle';font(c,31);c.fillStyle='#f4cf6b';c.fillText(head,0,-h/2+52);let yy=-h/2+124;c.fillStyle='#fff';c.font='50px Amiri';c.direction='rtl';for(const l of A){c.fillText(l,0,yy);yy+=84}c.direction='ltr';font(c,29,700);yy-=12;c.fillStyle='#f3ead8';for(const l of M){c.fillText(l,0,yy);yy+=40}font(c,23,600);c.fillStyle='#a89872';c.fillText(src,0,yy+18)})}
function heart(c,x,y,s,t){if(s<=0.01)return;circ(c,x,y,92*s,'rgba(255,190,190,.38)',0);at(c,x,y,s*(1+.07*Math.sin(t*6)),0,()=>path(c,'M 0,44 C -78,-6 -50,-58 -14,-46 Q -3,-42 0,-28 Q 3,-42 14,-46 C 50,-58 78,-6 0,44 Z','#e2446b',6))}
// orang kampung ringkas
function folk(c,x,y,s,o){const t=o.t;at(c,x,y+Math.sin(t*2)*2,s,(o.rot||0)+Math.sin(t*1.4)*.02,()=>{
  for(const k of[-1,1]){box(c,k*22-12,-70,24,62,6,'#e8c9a4',5);ell(c,k*26,-6,24,10,'#e8c9a4',5)}
  path(c,'M -48,-196 C -62,-140 -60,-90 -58,-58 L 58,-58 C 60,-90 62,-140 48,-196 Z',o.shirt||'#8a7f6b',6);path(c,'M -58,-92 L 58,-92 L 62,-46 L -62,-46 Z',o.sarong||'#7a4a4a',6);at(c,26,-130,1,.1,()=>box(c,-14,-14,28,28,2,'#b9a67f',4));
  const h=o.arms||0;for(const k of[-1,1]){c.beginPath();c.moveTo(k*46,-180);c.quadraticCurveTo(k*(82+h*10),lerp(-140,-196,h),k*lerp(58,96,h),lerp(-96,-258,h));ink(c,0,30);ink(c,0,19,o.shirt||'#8a7f6b');circ(c,k*lerp(58,96,h),lerp(-94,-262,h),14,'#f2d6b3',5)}
  ell(c,0,-250,62,58,'#f6ddbd',6);
  if(o.mood=='happy')for(const k of[-1,1]){c.beginPath();c.moveTo(k*24-12,-242);c.quadraticCurveTo(k*24,-260,k*24+12,-242);ink(c,0,6)}else for(const k of[-1,1]){ell(c,k*24,-244,6,9,INK,0);poly(c,[[k*12,-268],[k*36,-260]],0,5,INK,false)}
  c.beginPath();const m=o.mood=='happy'?9:-8;c.moveTo(-14,-218-m*.3);c.quadraticCurveTo(0,-218+m,14,-218-m*.3);ink(c,0,6);
  path(c,'M -98,-276 Q 0,-300 98,-276 Q 40,-318 0,-356 Q -40,-318 -98,-276 Z','#e0b865',6);for(const k of[-40,0,40])poly(c,[[0,-350],[k*1.4,-286]],0,3,'#a57c34',false)})}
function crown(c,s=1){at(c,0,0,s,0,()=>{path(c,'M -50,0 L -60,-56 L -28,-30 L 0,-72 L 28,-30 L 60,-56 L 50,0 Z','#f0bd3e',6);for(const[x,y]of[[-60,-60],[0,-76],[60,-60]])circ(c,x,y,8,'#e2446b',4);poly(c,[[-46,-12],[46,-12]],0,5,'#9b6d14',false)})}
function king(c,x,y,s,t,talk=0){at(c,x,y,s,Math.sin(t*1.6)*.02,()=>{
  path(c,`M -70,-210 C -130,-120 ${-150+Math.sin(t*2)*10},-40 -140,0 L 140,0 C ${150+Math.sin(t*2+1)*10},-40 130,-120 70,-210 Z`,'#7d1b2b',7);
  path(c,'M -66,-214 C -86,-130 -84,-60 -80,0 L 80,0 C 84,-60 86,-130 66,-214 Z','#3a2746',7);box(c,-82,-100,164,26,6,'#f0bd3e',6);circ(c,0,-87,15,'#e2446b',5);
  // tangan menuding
  const a=Math.sin(t*5)*5;c.beginPath();c.moveTo(-60,-184);c.lineTo(-128,-168);c.lineTo(-196,-206+a);ink(c,0,46);ink(c,0,32,'#3a2746');box(c,-270,-222+a,52,18,9,'#f6ddbd',5);circ(c,-212,-210+a,21,'#f6ddbd',6);
  c.beginPath();c.moveTo(60,-184);c.lineTo(122,-138);c.lineTo(74,-92);ink(c,0,46);ink(c,0,32,'#3a2746');circ(c,70,-90,20,'#f6ddbd',6);
  path(c,'M -78,-222 C -60,-196 60,-196 78,-222 C 60,-244 -60,-244 -78,-222 Z','#f5efe2',6);
  ell(c,0,-300,96,88,'#f6ddbd',7);path(c,'M -92,-292 C -90,-210 -40,-186 0,-184 C 40,-186 90,-210 92,-292 C 70,-262 40,-268 0,-264 C -40,-268 -70,-262 -92,-292 Z','#2a211d',6);
  ell(c,-6,-240,20,5+talk*10,'#5a1620',4);for(const k of[-1,1]){ell(c,k*36-8,-306,9,11,INK,0);poly(c,[[k*14-6,-318],[k*60-6,-344]],0,11,INK,false)}
  at(c,0,-368,1.15,0,()=>crown(c))})}
function ship(c,o){const t=o.t;at(c,o.x,o.y+Math.sin(t*1.1)*7,o.s,Math.sin(t*.9)*.012,()=>{const S=o.sil;
  const f=(a)=>S||a,lw=S?0:7;
  for(const[x,h,w]of[[-150,560,190],[130,640,230]]){box(c,x-9,-h-60,18,h-90,4,f('#4d2f1c'),lw);
    const bl=16+Math.sin(t*1.4+x)*7;path(c,`M ${x-w/2},${-h} Q ${x},${-h+22} ${x+w/2},${-h} Q ${x+w/2+bl},${-h+190} ${x+w/2+8},${-h+320} Q ${x},${-h+282} ${x-w/2-8},${-h+320} Q ${x-w/2+bl},${-h+190} ${x-w/2},${-h} Z`,f('#9c2333'),lw);
    if(!S){for(const k of[-.28,.28]){c.beginPath();c.moveTo(x+w*k,-h+14);c.quadraticCurveTo(x+w*k+bl,-h+180,x+w*k,-h+300);ink(c,0,4,'#6f1422')}at(c,x+4,-h+190,1,0,()=>crown(c,1.05))}
    const fl=Math.sin(t*4+x)*10;path(c,`M ${x},${-h-62} q 40,${-14+fl} 84,${6-fl} l -14,22 l 12,20 q -44,${-14+fl} -82,-6 Z`,f('#f0bd3e'),S?0:5)}
  const d='M -400,-250 L -330,-250 L -316,-176 L 250,-176 L 264,-270 L 400,-286 C 390,-120 340,20 270,40 L -270,40 C -340,0 -380,-120 -400,-250 Z';
  path(c,d,f('#4a2a1d'),S?0:9);if(!S){c.save();c.clip(new Path2D(d));c.fillStyle='#331b13';c.fillRect(-420,-50,840,120);for(const y of[-140,-104,-60,-20])poly(c,[[-420,y],[420,y-8]],0,4,'#241009',false);c.fillStyle=GO;c.fillRect(-420,-170,840,12);c.restore();for(let k=-2;k<3;k++){box(c,k*100-24,-138,48,42,6,'#15090a',6,GO)}circ(c,338,-206,18,'#ffcf5c',6);glow(c,338,-206,90,'#ffb13c',.6)}
  else if(o.eyes)for(let k=-2;k<3;k++)glow(c,k*100,-116,60,'#ff7a3a',o.eyes);
  if(o.king)o.king();})
  if(o.water)at(c,o.x,o.y,o.s,0,()=>{c.globalAlpha=.9;c.beginPath();c.moveTo(-430,20);for(let x=-430;x<=430;x+=15)c.lineTo(x,14+Math.sin(x/60+t*2)*8);c.quadraticCurveTo(300,120,0,120);c.quadraticCurveTo(-300,120,-430,20);c.fillStyle=o.water;c.fill();c.globalAlpha=1;c.beginPath();for(let x=-350;x<=340;x+=15)c.lineTo(x,14+Math.sin(x/60+t*2)*8);ink(c,0,8,'#f3e4e0')})}
function rain(c,t,a,col='#cfe0ff'){if(a<=0)return;const r=rng(3);c.globalAlpha=a*.5;for(let i=0;i<110;i++){const v=1500+r()*700,x=r()*1300-60,y=((r()*2100+t*v)%2100)-100,l=40+r()*36;poly(c,[[x-y*.12,y],[x-y*.12-l*.14,y+l]],0,3.5,col,false)}c.globalAlpha=1}
function stars(c,t,n=80,ymax=850){const r=rng(9);for(let i=0;i<n;i++){const x=r()*W,y=r()*ymax,k=.45+.55*Math.sin(t*1.5+i*1.7)**2;c.globalAlpha=k;circ(c,x,y,1.6+r()*2.4,'#fff7dc',0)}c.globalAlpha=1}
