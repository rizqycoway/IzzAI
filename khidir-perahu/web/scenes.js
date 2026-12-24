// setiap babak: draw(c,t) latar + prop; masa t = saat mutlak (ikut suara)
const cy=(c,t,a,b,z0,z1,fx=W/2,fy=1100)=>{const z=lerp(z0,z1,io((t-a)/(b-a)));c.translate(fx,fy);c.scale(z,z);c.translate(-fx,-fy)};
const DAY=['#6db7c9','#a9d8d3','#f3e6bd'];
const SC=[
{t0:0,draw(c,t){cy(c,t,-1,4,1.0,1.06);sky(c,...DAY);sun(c,830,420,88,'#ffd968',t);cloud(c,220+t*8,330,1.3,'#fffdf2');cloud(c,650+t*6,560,.8,'#fffdf2');birds(c,480,430,t);
  hills(c,985,'#7fae8f',4,50);hills(c,1000,'#5f9a78',11,26);sea(c,1000,1640,t,'#5fb3bd','#2d7f94');
  palm(c,1010,1610,1.25,t);folk(c,960,1500,.0001,{t});
  boat(c,{x:735,y:1490,s:1.08,t,rot:.07,hole:1,leak:1,water:'#358a9d',inside:()=>folk(c,120,-6,.6,{t,arms:0,mood:'sad'})});
  shore(c,1590,'#ecd19a','#d3b277',t);
  chip(c,560,300,'KHIDIR?','#c98a1d',show(t,.42),48);
  chip(c,740,640,'PERAHU ORANG MISKIN','#8a4b2c',show(t,1.95),36);
  const q=show(t,-1);at(c,715,455,q,.12+Math.sin(t*3)*.06,()=>{font(c,180);c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';c.lineWidth=26;c.strokeStyle=INK;c.strokeText('?',0,0);c.fillStyle='#ffd968';c.fillText('?',0,0)})}},
{t0:3.42,draw(c,t){const p=tw(t,6.75,8.0),X=p*1180;cy(c,t,3.3,9.6,1.05,1);sky(c,'#79bfd0','#c5e3d2','#f7e2b0');sun(c,250,420,82,'#ffdf7a',t);cloud(c,700-X*.12+t*6,340,1.4,'#fffdf2');cloud(c,1240-X*.12,520,1,'#fffdf2');birds(c,420-X*.05,560,t);
  c.save();c.translate(-X*.35,0);for(const[x,y,s]of[[60,1010,1],[420,1010,1.4],[900,1010,1.1],[1300,1010,1.3],[1650,1010,1]])path(c,`M ${x-260*s},${y} L ${x-60*s},${y-250*s} L ${x+20*s},${y-190*s} L ${x+90*s},${y-280*s} L ${x+300*s},${y} Z`,'#d6a878',4);c.restore();
  sea(c,1000,1640,t,'#5fb3bd','#2d7f94');
  c.save();c.translate(-X,0);path(c,'M -400,1090 Q 200,960 700,1060 Q 900,1100 1000,1300 L 1080,2300 L -400,2300 Z','#e6bd84',5);path(c,'M -400,1420 Q 160,1290 520,1400 Q 760,1470 1010,1430 L 1016,1490 Q 700,1540 480,1470 Q 160,1370 -400,1500 Z','#f4d9a6',4);
  for(const[x,y,s]of[[90,1210,.7],[610,1170,.55]])at(c,x,y,s,0,()=>{path(c,'M -22,0 L -22,-150 Q -22,-180 0,-180 Q 22,-180 22,-150 L 22,0 Z','#5c9a5a',6);path(c,'M -22,-60 L -60,-60 Q -80,-60 -80,-90 L -80,-120','',0);c.beginPath();c.moveTo(-22,-60);c.quadraticCurveTo(-70,-56,-70,-112);ink(c,0,34);ink(c,0,22,'#5c9a5a');c.beginPath();c.moveTo(22,-84);c.quadraticCurveTo(66,-80,66,-132);ink(c,0,34);ink(c,0,22,'#5c9a5a')});c.restore();
  // perahu menunggu di laut
  const bx=1530-X+0,on=tw(t,7.65,8.35);
  const drawOrbs=()=>{const w=tw(t,3.6,6.9);const gx=lerp(150,390,w),j=Math.sin(on*Math.PI)*170;
    const a=[lerp(gx-X*0,bx-85,on),lerp(1370+Math.abs(Math.sin(t*5))*-14,1330,on)-j],b=[lerp(gx+165,bx+75,on),lerp(1370+Math.abs(Math.sin(t*5+1))*-14,1330,on)-j];
    orb(c,...a,.92,'#ffd35c',t);orb(c,...b,.92,'#8df0c0',t+2);name(c,a[0]-52,Math.max(a[1],1330)+lerp(105,208,on),'NABI MUSA A.S.',show(t,4.0));name(c,b[0]+62,Math.max(a[1],1330)+lerp(105,208,on),'KHIDIR',show(t,6.4))};
  boat(c,{x:bx,y:1455,s:1.1,t,water:'#358a9d'});drawOrbs();
  if(X<1180||1)shoreR(c,t,X);
  chip(c,330,300,'MENGEMBARA','#2f7d73',show(t,5.6,6.9),40);chip(c,330,300,'NAIK PERAHU','#2f6f95',show(t,7.7),40)}},
{t0:9.4,cut:'zoom',draw(c,t){const b=cl((t-12.02)/.6),sh=b>0?Math.exp(-(t-12.02)*5)*26:0;c.translate(Math.sin(t*70)*sh,Math.cos(t*83)*sh);cy(c,t,9.4,11.9,1,1.16,540,790);cy(c,t,12.0,13.6,1,.93,540,790);
  sky(c,'#6fb6cc','#bfe0d6','#dff0da');cloud(c,240+t*6,170,1.2,'#fffdf2');sea(c,300,560,t,'#5fb3bd','#348ca0');
  // dinding dalam perahu
  path(c,'M -300,470 Q 540,590 1380,470 L 1380,2300 L -300,2300 Z','#a56c39',8);
  const cols=['#a56c39','#9a6231','#ae7540','#94602f','#a46a37','#8b5829'];for(let i=0;i<8;i++){const y=520+i*138;c.beginPath();c.moveTo(-300,y-40);c.quadraticCurveTo(540,y+75,1380,y-40);c.lineTo(1380,y+98);c.quadraticCurveTo(540,y+213,-300,y+98);c.closePath();ink(c,cols[i%6],6,'#4d2f1a');const r=rng(i+2);for(let k=0;k<7;k++){const x=r()*1100,yy=y+40+r()*50;c.beginPath();c.moveTo(x,yy);c.quadraticCurveTo(x+60,yy+8,x+90+r()*90,yy+2);ink(c,0,4,'rgba(77,47,26,.45)')}for(const x of[95,985])circ(c,x,y+40,8,'#4d2f1a',0)}
  for(const x of[-10,1090]){box(c,x-46,420,92,1600,20,'#7c4d28',8);}
  c.beginPath();c.moveTo(-300,470);c.quadraticCurveTo(540,590,1380,470);ink(c,0,52);ink(c,0,36,'#d3a15f');
  // retak -> lubang
  const cr=tw(t,11.45,12.0),hx=540,hy=790;const L=[[[0,0],[-70,-30],[-120,10],[-210,-20]],[[0,0],[60,-50],[130,-30],[230,-70]],[[0,0],[-30,70],[20,120],[-10,190]],[[0,0],[80,40],[120,90],[200,100]],[[0,0],[-40,-70],[-20,-130],[-60,-190]]];
  if(cr>0)for(const l of L){const n=l.map(([x,y])=>[hx+x*cr*1.25,hy+y*cr]);poly(c,n,0,11,'#2b170c',false)}
  if(b>0){const k=back((t-12.02)/.35)*1.55;glow(c,hx,hy,420,'#bff0ff',.7);at(c,hx,hy,k,0,()=>{const p=[[-120,-8],[-84,-46],[-60,-92],[-14,-66],[36,-104],[62,-52],[124,-30],[82,8],[104,62],[38,50],[-6,88],[-40,42],[-104,52]];poly(c,p,'#2c8aa3',12);poly(c,p.map(([x,y])=>[x*.8,y*.8]),'#7fd3e2',0)});
    // air memancut
    const g=outC((t-12.05)/.45);c.save();for(const[w,col]of[[150,'#2c8aa3'],[118,'#7fd3e2'],[56,'#e4fbff']]){c.beginPath();const wob=Math.sin(t*17)*10;c.moveTo(hx-w*.6,hy+10);c.bezierCurveTo(hx-w*.7+wob,hy+150*g,hx-w*1.1,hy+420*g,hx-w*1.3,hy+1000*g);c.lineTo(hx+w*1.3,hy+1000*g);c.bezierCurveTo(hx+w*1.1,hy+420*g,hx+w*.7+wob,hy+150*g,hx+w*.6,hy+10);c.quadraticCurveTo(hx,hy-w*.75,hx-w*.6,hy+10);c.closePath();ink(c,col,w==150?8:0)}c.restore();
    const r=rng(21);for(let i=0;i<34;i++){const a=-Math.PI*r(),v=380+r()*760,T=((t-12.02)*(.8+r()*.5))%1.15;const x=hx+Math.cos(a)*v*T,y=hy+Math.sin(a)*v*T+900*T*T;ell(c,x,y,8+r()*12,10+r()*14,'#c8f1fa',4)}
    for(let i=0;i<9;i++){const a=i*.7,v=520+r()*400,T=t-12.02;at(c,hx+Math.cos(a)*v*T,hy+Math.sin(a)*v*T*.8+1100*T*T,1,T*8+i,()=>poly(c,[[-46,-10],[40,-14],[52,4],[-38,12]],'#c08a4d',6))}}
  else{const h=tw(t,10.9,11.5);orb(c,lerp(-160,hx-170,h),lerp(620,730,h)+Math.sin(t*3)*8,1.25,'#8df0c0',t);name(c,lerp(-160,hx-170,h),lerp(620,730,h)-150,'KHIDIR',h)}
  const lv=1610-tw(t,12.2,13.6)*170;wave(c,lv,t,'#2c8aa3',14,230,7);if(b>0)for(let i=0;i<14;i++){const k=(t*1.6+i*.37)%1;circ(c,hx+(i-6.5)*46+Math.sin(i*3)*20,lv+10-Math.sin(k*3.14)*46,16+(i*7%5)*7,'#effcff',5)}c.globalAlpha=.5;wave(c,lv+70,t*1.2+2,'#1f7088',12,190,0);c.globalAlpha=1;
  chip(c,540,310,'TIBA-TIBA...','#7a2430',show(t,10.1,11.7),54);
  const f=cl(1-(t-12.0)/.22)*(t>12);if(f>0){c.globalAlpha=f*.75;c.fillStyle='#fff';c.fillRect(-300,-300,1700,2600);c.globalAlpha=1}}},
{t0:13.4,draw(c,t){cy(c,t,13.2,17.6,1.05,1);sky(c,'#d98a5b','#eebd84','#f9e3b0');sun(c,230,800,100,'#fff0a8',t);cloud(c,200+t*4,470,1.2,'#f9d9b0');cloud(c,900,860,.8,'#f9d9b0');hills(c,995,'#b0705a',14,40);sea(c,1000,1640,t,'#c98f74','#5d6f86','#ffe9c4');
  boat(c,{x:745,y:1478,s:1.05,t,rot:-.09,hole:1,leak:1,water:'#7a7683',inside:()=>{orb(c,-70,-118,.85,'#ffd35c',t);orb(c,90,-118,.85,'#8df0c0',t+2)}});
  shore(c,1610,'#d8a873','#bb8752',t);name(c,745,1560,'NABI MUSA A.S.',show(t,13.75));
  badge(c,'Surah Al-Kahfi, ayat 71',show(t,15.3));
  ayat(c,752,500,590,'AL-KAHFI : 71','أَخَرَقْتَهَا لِتُغْرِقَ أَهْلَهَا','“Patutkah engkau membocorkannya, sedang akibat perbuatan itu menenggelamkan penumpang-penumpangnya?”','Terjemahan: Abdullah Basmeih',show(t,15.45));
  const e=show(t,14.3,15.35);at(c,700,560,e,.1+Math.sin(t*20)*.03,()=>{font(c,280);c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';c.lineWidth=34;c.strokeStyle=INK;c.strokeText('!',0,0);c.fillStyle='#ffd968';c.fillText('!',0,0)})}},
{t0:17.3,draw(c,t){cy(c,t,17.2,22.4,1,1.07,350,1000);sky(c,'#0f1533','#232a5c','#4a4c86');stars(c,t);circ(c,820,370,74,'#f6eab8',5);circ(c,850,350,62,'#20264f',0);glow(c,810,375,230,'#f6eab8',.35);sea(c,1000,1640,t,'#2c3468','#1b2147','#aab6ff');
  const fg=tw(t,19.2,21.2);ship(c,{x:330,y:1130,s:.62+.06*fg,t,sil:'#1a1d42',eyes:.35+.5*fg});
  const r=rng(12);for(let i=0;i<11;i++){const x=((r()*1500+t*(16+r()*22))%1600)-250,y=690+r()*430;c.globalAlpha=.30-.08*fg;for(const[a,b]of[[0,1],[90,.7],[-100,.75]])ell(c,x+a,y+b*12,240*b,62*b,'#8f97cf',0)}c.globalAlpha=1;
  boat(c,{x:330,y:1465,s:.88,t,hole:1,rot:-.05,water:'#232a57',inside:()=>{orb(c,-70,-118,.8,'#ffd35c',t);orb(c,90,-118,.8,'#8df0c0',t+2)}});
  shore(c,1610,'#4b4a77','#393963',t,false);
  chip(c,320,300,'ADA SEBAB...','#c98a1d',show(t,19.35),44);chip(c,320,396,'BELUM DIKETAHUI','#4b5fa8',show(t,20.3),36);
  const q=show(t,20.9);for(const[x,y,s]of[[130,540,.7],[330,585,1],[520,530,.75]])at(c,x,y+Math.sin(t*2.4+x)*10,q*s,Math.sin(t*2+x)*.12,()=>{font(c,150);c.textAlign='center';c.textBaseline='middle';c.lineWidth=22;c.lineJoin='round';c.strokeStyle=INK;c.strokeText('?',0,0);c.fillStyle='#ffe28a';c.fillText('?',0,0)})}},
{t0:22.35,draw(c,t){cy(c,t,22.2,25.1,1,1.12,760,960);sky(c,'#4d1f33','#a8413a','#f0a052');sun(c,740,930,150,'#ffd070',t);cloud(c,170+t*4,470,1.4,'#7d3340');cloud(c,900,610,1.1,'#8e3b41');sea(c,1000,1640,t,'#a24a3f','#43283f','#ffc58a');
  const p=tw(t,22.5,25);ship(c,{x:760,y:lerp(1015,1060,p),s:lerp(.2,.46,p),t,sil:'#2a1220',eyes:.7});c.globalAlpha=.4*(1-p);for(let i=0;i<5;i++)ell(c,i*280-t*20+300,930+i%2*70,300,70,'#d8866a',0);c.globalAlpha=1;
  shore(c,1590,'#7b4238','#5f2f2b',t,false);chip(c,735,320,'DI HADAPAN','#7a2430',show(t,23.9),44)}},
{t0:24.95,draw(c,t){cy(c,t,24.8,29,1.16,.98,600,900);sky(c,'#3d1a2f','#9b3738','#ee9248');sun(c,250,820,120,'#ffcf6b',t);cloud(c,200+t*5,360,1.3,'#7d3340');cloud(c,900+t*3,250,1.2,'#7d3340');sea(c,1010,2100,t,'#9d463d','#2f1c33','#ffc58a');
  const dx=-tw(t,24.8,29)*70;ship(c,{x:640+dx,y:1300,s:1.04,t,water:'#6b3240',king:()=>king(c,-60,-172,.86,t,t>26&&t<27?.6:0)});
  // perahu-perahu dirampas, ditarik tali
  const pl=[[210,1560,.62,27.2],[560,1650,.7,27.6],[900,1570,.6,27.95]];for(const[x,y,s,a]of pl){const k=outC((t-a+.5)/.7);if(k<=0)continue;const X=x+(1-k)*(x<540?-420:520)+dx*.6;c.beginPath();c.moveTo(640+dx+(x-540)*.5,1285);c.quadraticCurveTo((X+600)/2,1480,X,y-70*s);ink(c,0,10);ink(c,0,5,'#d9b27a');boat(c,{x:X,y,s,t,ph:x,rot:Math.sin(t*9+x)*.03,water:'#472a3c'})}
  chip(c,540,300,'RAJA ZALIM','#8d1c2d',show(t,26.0),58);chip(c,540,408,'RAMPAS SETIAP PERAHU','#2a1c1a',show(t,27.2),40,'#ffd36b')}},
{t0:28.8,draw(c,t){cy(c,t,28.6,33.8,1.05,1);sky(c,'#6d9fc4','#b9d3cf','#f6ddb0');sun(c,860,360,78,'#ffe08a',t);cloud(c,180+t*6,360,1.2,'#fffdf2');cloud(c,560+t*6,250,.8,'#fffdf2');hills(c,995,'#7f9f97',14,40);sea(c,1000,1640,t,'#62a9b8','#2b7690');
  const go=tw(t,31.3,33.6);ship(c,{x:lerp(330,-420,go),y:1135,s:.6,t,water:'#5aa1b2'});
  const s1=show(t,29.6,31.1),sx=lerp(330,-420,go);bubble(c,430,560,'Rosak? Tak nak!',show(t,30.75,32.3),-1);
  boat(c,{x:335,y:1490,s:1.08,t,rot:-.05,hole:1,leak:1,water:'#35839a',inside:()=>folk(c,40,-4,.6,{t,arms:tw(t,31.5,31.9)*(.85+.15*Math.sin(t*9)),mood:t>31.5?'happy':'sad'})});
  if(s1>0){c.save();c.globalAlpha=cl(s1);c.setLineDash([18,12]);c.lineDashOffset=-t*30;circ(c,298,1476,82,0,8,'#ff4b4b');c.restore()}
  const g=tw(t,31.5,32);if(g>0){glow(c,335,1420,360*g,'#fff2a8',.45)}
  shore(c,1600,'#ecd19a','#d3b277',t);
  chip(c,330,300,'ROSAK','#a83232',show(t,29.55,31.4),46);chip(c,330,300,'TERSELAMAT ✓','#2f8a55',show(t,31.6),46);chip(c,330,398,'TAK DIRAMPAS','#2f6f95',show(t,32.5),36)}},
{t0:33.6,draw(c,t){const p=tw(t,36.45,37.7);cy(c,t,33.5,40.4,1,1.07,540,1000);sky(c,mix('#2d3547','#62b3d8',p),mix('#4d586c','#b4e2df',p),mix('#7d8794','#fdeab5',p));
  if(p>0){const y=lerp(900,440,outC((t-36.5)/1.8));c.globalAlpha=p;c.save();c.translate(760,y);c.rotate(t*.12);for(let i=0;i<14;i++){c.rotate(TAU/14);poly(c,[[-34,-120],[34,-120],[90,-900],[-90,-900]],'rgba(255,240,170,.14)',0)}c.restore();sun(c,760,y,100,'#ffdc62',t);c.globalAlpha=1}
  hills(c,1010,mix('#4b5f5c','#8cc48a',p),4,90);hills(c,1120,mix('#3d5450','#6fb271',p),9,70);
  path(c,'M -300,1180 Q 400,1070 1400,1200 L 1400,2300 L -300,2300 Z',mix('#33483f','#8cc968',p),5);path(c,'M -300,1560 Q 500,1470 1400,1580 L 1400,2300 L -300,2300 Z',mix('#2b3e37','#76b657',p),5);
  for(let i=0;i<5;i++)cloud(c,[120,430,760,1010,560][i]+(i<2?-1:1)*p*900+Math.sin(t+i)*8,[330,260,350,270,430][i],[2,2.2,2.1,1.9,1.7][i],['#59637a','#667189','#525c72','#6a748b','#5d6880'][i]);
  // tunas -> pokok berbunga
  const g=outC((t-37.0)/1.6);at(c,775,1560,1,0,()=>{ell(c,0,6,90,20,'rgba(0,0,0,.18)',0);const h=lerp(60,330,g);c.beginPath();c.moveTo(0,0);c.quadraticCurveTo(-14,-h/2,Math.sin(t*1.3)*7,-h);ink(c,0,lerp(16,44,g));ink(c,0,lerp(8,30,g),mix('#6a5a44','#8b5e3a',p));
    if(g<.15){at(c,0,-60,1,.5,()=>ell(c,18,0,24,11,'#7d8a5a',5))}else for(const[x,y,r]of[[-88,-20,84],[88,-24,84],[0,-96,104],[0,0,92]])circ(c,x*g+Math.sin(t*1.3)*7,-h+y*g,r*g,'#4fa35c',6);
    if(g>.15){const w=Math.sin(t*1.3)*7;for(const[x,y,r]of[[-88,-20,78],[88,-24,78],[0,-96,96],[0,0,88]])circ(c,x*g+w,-h+y*g,r*g,'#4fa35c',0);const k=show(t,38.1);for(const[x,y]of[[-110,-30],[-40,-110],[50,-130],[110,-10],[20,-30],[-50,10],[70,40]])at(c,x+w,-h+y,k,0,()=>{for(let i=0;i<5;i++){c.rotate(TAU/5);circ(c,0,-11,9,'#ffb3c4',3)}circ(c,0,0,7,'#ffe07a',0)})}});
  rain(c,t,1-tw(t,36.3,37.2));const th=(t>34.95&&t<35.05)||(t>35.15&&t<35.22);if(th){c.globalAlpha=.5;c.fillStyle='#e8efff';c.fillRect(-300,-300,1700,2600);c.globalAlpha=1}
  chip(c,735,640,'NAMPAK BURUK','#4a5468',show(t,35.6,36.7),44);
  chip(c,735,700,'ADA HIKMAH','#c98a1d',show(t,38.0),48);heart(c,735,560,show(t,38.15),t)}},
{t0:40.3,draw(c,t){cy(c,t,40.1,44.3,1.05,1);sky(c,'#26305f','#7b5a8f','#f2a97a');stars(c,t,40,480);sun(c,520,900,90,'#ffd890',t);hills(c,1030,'#4d4a78',14,60);hills(c,1130,'#3c4a62',5,50);
  path(c,'M -300,1240 Q 500,1180 1400,1250 L 1400,2300 L -300,2300 Z','#4c7056',5);path(c,'M 60,2300 Q 300,1640 380,1240 L 470,1240 Q 640,1640 1000,2300 Z','#c9a878',5);
  // rumah kampung
  at(c,230,1420,1.12,0,()=>{for(const x of[-190,-65,65,190])box(c,x-11,-70,22,96,2,'#5d3b22',6);box(c,-220,-250,440,184,4,'#a86f3d',6);for(let k=-4;k<5;k++)poly(c,[[k*48,-248],[k*48,-68]],0,4,'#744a25',false);path(c,'M -280,-240 L -170,-420 L 170,-420 L 280,-240 Z','#7a3b33',6);path(c,'M -170,-420 L -196,-452 M 170,-420 L 196,-452',0,14);for(const x of[-140,90]){box(c,x-6,-214,100,92,4,'#ffd977',6);poly(c,[[x+44,-214],[x+44,-122]],0,5,INK,false)}glow(c,-90,-170,150,'#ffcf6b',.6);glow(c,140,-170,150,'#ffcf6b',.6)});
  palm(c,30,1500,1.2,t);
  const f=show(t,42.0),pr=t>42.4,sq=1-.12*Math.max(0,1-Math.abs(t-42.4)/.09);
  chip(c,345,330,'SIRAH NABI','#2f7d73',show(t,41.2,42.0),46);
  at(c,345,330,f*sq,0,()=>{font(c,56);const s=pr?'FOLLOWING ✓':'+ FOLLOW',w=c.measureText(s).width+90;c.shadowColor='rgba(0,0,0,.4)';c.shadowBlur=20;c.shadowOffsetY=8;box(c,-w/2,-56,w,112,34,pr?'#3b4256':'#ea2f56',0);c.shadowColor='transparent';box(c,-w/2,-56,w,112,34,0,7);c.fillStyle='#fff';c.textAlign='center';c.textBaseline='middle';c.fillText(s,0,3)});
  at(c,lerp(720,440,tw(t,41.9,42.35)),lerp(720,372,tw(t,41.9,42.35))+tw(t,42.6,43)*260,1.6*f*(1-tw(t,42.7,42.95)),-.35,()=>path(c,'M 0,0 L 0,64 L 16,50 L 28,78 L 42,72 L 30,45 L 50,43 Z','#fff',5));
  const k=show(t,43.2);at(c,345,590,k,-.05+Math.sin(t*2.5)*.02,()=>{c.shadowColor='rgba(0,0,0,.45)';c.shadowBlur=24;c.shadowOffsetY=10;box(c,-200,-120,400,240,26,'#17130f',0);c.shadowColor='transparent';box(c,-200,-120,400,240,26,0,7,GO);font(c,40,800);c.fillStyle='#f3ead8';c.textAlign='center';c.textBaseline='middle';c.fillText('AKAN DATANG',0,-62);font(c,100);c.fillStyle='#ffd36b';c.fillText('PART 3',0,28)})}},
{t0:44.1,draw(c,t){cy(c,t,43.9,50.2,1,1.06,700,1000);c.fillStyle=vg(c,0,1400,'#cfe0d6','#f3ead2');c.fillRect(-300,-300,1700,2600);
  for(let i=-2;i<9;i++)poly(c,[[i*170,-300],[i*170,1300]],0,3,'rgba(80,90,80,.22)',false);
  const arch=(w,h)=>`M ${540-w},1290 L ${540-w},${h+260} C ${540-w},${h+110} ${540-w*.35},${h+70} 540,${h} C ${540+w*.35},${h+70} ${540+w},${h+110} ${540+w},${h+260} L ${540+w},1290 Z`;
  path(c,arch(400,330),'#1f6f86',6);path(c,arch(350,385),'#e8c469',5);path(c,arch(325,412),'#17566b',5);c.save();c.clip(new Path2D(arch(325,412)));for(let y=0;y<14;y++)for(let x=-6;x<7;x++)at(c,540+x*62+(y%2?31:0),440+y*62,1,0,()=>{c.globalAlpha=.42;for(const a of[0,Math.PI/4])at(c,0,0,1,a,()=>{c.lineWidth=3;c.strokeStyle='#7fd0d0';c.strokeRect(-16,-16,32,32)});c.globalAlpha=1});glow(c,540,900,420,'#fff0b0',.35);c.restore();
  for(const x of[70,1010]){path(c,`M ${x-62},900 L ${x-62},640 Q ${x-62},560 ${x},530 Q ${x+62},560 ${x+62},640 L ${x+62},900 Z`,'#bfe4ee',6);poly(c,[[x,535],[x,900]],0,5,INK,false);poly(c,[[x-62,720],[x+62,720]],0,5,INK,false)}
  path(c,'M -300,1290 L 1400,1290 L 1400,2300 L -300,2300 Z','#7c2532',6);for(let r=0;r<4;r++){const y=1360+r*r*28+r*90;for(let k=-4;k<=4;k++){const s=.8+r*.32;at(c,540+k*170*s,y,s,0,()=>path(c,'M -40,40 L -40,0 Q -40,-26 0,-44 Q 40,-26 40,0 L 40,40 Z',0,5,'rgba(240,195,110,.4)'))}}
  for(const[x,l]of[[250,210],[830,250]]){poly(c,[[x,-300],[x,l+20]],0,5,INK,false);at(c,x,l+20,1,Math.sin(t*1.1+x)*.04,()=>{glow(c,0,50,190,'#ffd978',.55);path(c,'M -34,0 L 34,0 L 48,34 L 28,96 L -28,96 L -48,34 Z','#ffdf8c',6);path(c,'M -22,0 L 0,-28 L 22,0 Z',GO,5)})}
  // rehal + mushaf
  at(c,770,1530,1.12,0,()=>{glow(c,0,-150,360,'#fff0a8',.75+.12*Math.sin(t*2));for(let i=0;i<12;i++){const k=((t*.35+i/12)%1);c.globalAlpha=Math.sin(k*Math.PI);circ(c,Math.sin(i*2.4+t*.6)*140,-150-k*260,4+i%3*2,'#fff3b8',0)}c.globalAlpha=1;ell(c,0,42,190,24,'rgba(0,0,0,.3)',0);
    for(const s of[-1,1])path(c,`M ${s*160},-120 L ${s*136},-138 L ${-s*112},36 L ${-s*76},40 Z`,'#8a5a30',7);
    for(const s of[-1,1]){path(c,`M 0,-112 C ${s*50},-168 ${s*120},-176 ${s*186},-168 L ${s*176},-128 C ${s*110},-138 ${s*50},-126 0,-76 Z`,'#1f6b4c',7);const o=outC((t-44.1)/.8);path(c,`M 0,-122 C ${s*50},${-182*o-0} ${s*116},${-190} ${s*172},-182 L ${s*162},-142 C ${s*106},-150 ${s*48},-138 0,-90 Z`,'#fffaf0',6);for(let k=0;k<3;k++){c.beginPath();c.moveTo(s*28,-128+k*11);c.quadraticCurveTo(s*80,-172+k*11,s*146,-168+k*10);ink(c,0,3,'#8c8068')}}});
  badge(c,'Surah Al-Kahfi, ayat 71–79',show(t,46.0));
  ayat(c,752,520,590,'AL-KAHFI : 79','وَكَانَ وَرَاءَهُمْ مَلِكٌ يَأْخُذُ كُلَّ سَفِينَةٍ غَصْبًا','“...di belakang mereka nanti ada seorang raja yang merampas tiap-tiap sebuah perahu yang tidak cacat.”','Terjemahan: Abdullah Basmeih',show(t,47.2))}}];
function shoreR(c,t,X){c.save();shore(c,1610,'#ecc88f','#d0a566',t,X>600);c.restore()}
