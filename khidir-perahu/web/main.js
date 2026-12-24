const cv=document.getElementById('c'),G=cv.getContext('2d'),mk=()=>{const k=new OffscreenCanvas(W,H);return k},A=mk(),B=mk(),CH=mk();
// pencerita: [masa,x,skala]
const L=298,R=782,OUTL=-330,OUTR=1420;
const TX=[[0,L],[3.3,L],[3.9,R],[9.25,R],[9.6,OUTR],[13.2,OUTL],[13.65,L],[17.15,L],[17.75,R],[22.1,R],[22.7,L],[24.8,L],[25.2,OUTL],[28.6,OUTR],[29.1,R],[33.4,R],[34.0,L],[40.1,L],[40.7,R],[43.95,R],[44.5,L],[51,L]];
const PK=[[-9,'one'],[.72,'openR'],[1.25,'shrug'],[1.95,'pointR'],[2.62,'shrug'],[3.55,'open'],[4.1,'upL'],[4.9,'open'],[5.65,'pointL'],[6.5,'open'],[7.4,'pointL'],[8.2,'upL'],[8.7,'pointL'],[13,'shock'],[14.85,'shrug'],[15.45,'upR'],[16.35,'openR'],[17.0,'pointR'],[17.55,'open'],[18.6,'one'],[19.4,'upL'],[20.0,'shrug'],[20.9,'open'],[21.5,'one'],[22.5,'pointR'],[23.4,'openR'],[23.9,'pointR'],[24.4,'openR'],[28.7,'open'],[29.45,'pointL'],[30.2,'shrug'],[30.75,'pointL'],[31.45,'thumb'],[32.2,'open'],[32.7,'upL'],[33.85,'oneR'],[34.6,'openR'],[35.5,'shrug'],[36.45,'upR'],[37.4,'openR'],[37.95,'oneR'],[38.75,'openR'],[39.4,'shrug'],[40.45,'upL'],[41.2,'open'],[42.0,'pointL'],[42.85,'open'],[43.2,'upL'],[44.35,'open'],[45.0,'openR'],[45.9,'upR'],[46.6,'openR'],[47.2,'pointR'],[48.0,'upR'],[48.8,'openR']];
const FK=[[0,{eye:'dot',brow:-.6,look:.5,tilt:.6,mouth:'flat'}],[1.25,{eye:'wide',brow:-.8,look:.4,mouth:'flat'}],[2.6,{eye:'flat',brow:-.5,tilt:-.6,mouth:'sad'}],[3.6,{eye:'dot',look:-.6,mouth:'smile',tilt:-.3}],[5.0,{eye:'happy',look:-.3,mouth:'smile'}],[5.7,{eye:'dot',look:-.7,mouth:'smile'}],[8.2,{eye:'happy',look:-.4,mouth:'smile',tilt:-.4}],[13,{eye:'wide',brow:-1,mouth:'gasp',look:.2}],[15.4,{eye:'dot',brow:-.7,look:.6,mouth:'flat',tilt:.4}],[17.5,{eye:'dot',brow:.3,mouth:'flat',look:-.3}],[18.6,{eye:'shut',brow:.2,mouth:'smile',tilt:-.5}],[20.3,{eye:'flat',brow:-.6,mouth:'flat',look:-.4,tilt:.4}],[22.5,{eye:'wide',brow:-.6,look:.8,mouth:'flat',tilt:.5}],[23.8,{eye:'wide',brow:-1,look:.8,mouth:'flat'}],[28.7,{eye:'dot',look:-.7,mouth:'flat',brow:-.4}],[31.45,{eye:'happy',look:-.4,mouth:'smile',tilt:-.4}],[33.8,{eye:'dot',brow:-.6,lookY:-.6,look:.4,mouth:'sad',tilt:.5}],[35.4,{eye:'flat',brow:-.9,mouth:'sad'}],[36.6,{eye:'wide',look:.6,brow:-.3,mouth:'smile'}],[38,{eye:'shut',mouth:'smile',tilt:.4,brow:-.3}],[39.2,{eye:'happy',mouth:'smile',look:.3}],[40.6,{eye:'dot',mouth:'smile',tilt:-.5}],[42,{eye:'happy',mouth:'smile',look:-.4}],[43.2,{eye:'dot',look:-.6,mouth:'smile'}],[44.4,{eye:'shut',mouth:'smile',tilt:.3}],[45.8,{eye:'dot',look:.6,mouth:'smile'}],[48.9,{eye:'happy',mouth:'smile',tilt:-.3}]];
const HI=/^(khidir|nabi|musa|a\.s|miskin|zalim|raja|melubangkan|hikmah|terselamat|follow|part|3|surah|al-kahfi|71|79)/i;
// kapsyen: bilangan perkataan setiap muka
const PG=[3,2,3,4,3,2,2,2,2,2,3,2,1,1,3,3,3,1,2,2,2,2,2,3,2,1,2,1,2,2,1,2,4,3,2,2,3,2,2,2,4];
const PAGES=[];{let i=0;for(const n of PG){PAGES.push(WORDS.slice(i,i+n));i+=n}if(i!=WORDS.length)throw Error('PG '+i+' != '+WORDS.length)}
function caption(c,t){for(let i=0;i<PAGES.length;i++){const p=PAGES[i],a=p[0][1]-.1,nx=PAGES[i+1],b=nx?Math.min(nx[0][1]-.1,p.at(-1)[2]+.45):p.at(-1)[2]+.6;if(t<a||t>=b)continue;
  const k=i?outC((t-a)/.22):1,o=k*(1-io((t-b+.1)/.1)*(nx&&nx[0][1]-p.at(-1)[2]<.45?0:1));font(c,78);const M=s=>c.measureText(s).width,sp=20;
  const T=p.map(w=>w[0].toUpperCase());let best=[T.length],bw=1e9;for(let n=1;n<=T.length;n++){const w=Math.max(M(T.slice(0,n).join(' ')),n<T.length?M(T.slice(n).join(' ')):0)+(n<T.length?0:0);if(w<bw-1){bw=w;best=n}}
  if(M(T.join(' '))<720)best=T.length;const lines=[[0,best]];if(best<T.length)lines.push([best,T.length]);
  at(c,W/2,lines.length>1?1148:1180,lerp(.9,1,k)*Math.min(1,880/Math.max(bw,1)),0,()=>{c.textBaseline='middle';c.textAlign='left';lines.forEach(([s,e],li)=>{let w=0;for(let j=s;j<e;j++)w+=M(T[j])+(j>s?sp:0);let x=-w/2;const y=li*86;for(let j=s;j<e;j++){const on=cl((t-p[j][1]+.05)/.1);c.save();const ww=M(T[j]);c.translate(x+ww/2,y);const z=1+.07*Math.max(0,1-Math.abs(t-p[j][1]-.07)/.12);c.scale(z,z);c.globalAlpha=o*lerp(.5,1,on);c.lineJoin='round';c.lineWidth=20;c.strokeStyle='rgba(18,14,14,.95)';c.strokeText(T[j],-ww/2,0);c.fillStyle=HI.test(p[j][0])?mix('#b8a468','#ffd84f',on):mix('#b5b2b0','#ffffff',on);c.fillText(T[j],-ww/2,0);c.restore();x+=ww+sp}})})}}
const key=(K,t)=>{let i=0;while(i<K.length-1&&t>=K[i+1][0])i++;return i};
function drawChar(t){let i=key(TX,t);const a=TX[i],b=TX[Math.min(i+1,TX.length-1)],p=io((t-a[0])/Math.max(.01,b[0]-a[0])),x=lerp(a[1],b[1],p);if(x<=OUTL+5||x>=OUTR-5||(a[1]==OUTR||a[1]==OUTL)&&(b[1]==OUTR||b[1]==OUTL))return;const mv=a[1]!=b[1]?Math.sin(p*Math.PI):0;
  const j=key(PK,t),q=back((t-PK[j][0])/.42),P0=POSE[PK[Math.max(0,j-1)][1]],P1=POSE[PK[j][1]],m=(u,v,s)=>{const ty=q>.45?v[2]:u[2],act=ty=='fist'?.35:ty=='flat'||ty=='chin'?.25:1,sd=s?1:-1;let e=0;for(let n=-4;n<=4;n++)e+=(ENV[Math.round(t*30)+n]||0)/9;
    return[lerp(u[0],v[0],q)+(Math.sin(t*4.3+s)*11+e*12*sd)*act,lerp(u[1],v[1],q)+(Math.sin(t*5.6+s*1.7)*10-e*38+15)*act,ty,Math.sin(t*7+s)*.12*act]};
  const f=Math.round(t*30),talk=cl(((ENV[f]||0)*1.1-.12))*(FK[key(FK,t)][1].mouth=='gasp'?.6:1),fi=key(FK,t);
  const F={...FK[fi][1]},F0=FK[Math.max(0,fi-1)][1],fq=io((t-FK[fi][0])/.25);for(const n of['look','lookY','tilt','brow'])F[n]=lerp(F0[n]||0,F[n]||0,fq);if(t-FK[fi][0]<.07&&fi)F.blink=1;
  const c=CH.getContext('2d');c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,W,H);
  const S=.82,pop=1+.016*Math.exp(-Math.max(0,t-PK[j][0])*9)*Math.cos((t-PK[j][0])*22);
  const sd=v=>v==R||v==OUTR?-1:1,q2=io((p-.3)/.4);let fl=lerp(sd(a[1]),sd(b[1]),q2);fl=Math.sign(fl||1)*Math.max(.72,Math.abs(fl));
  const Lh=m(P0.L,P1.L,0),Rh=m(P0.R,P1.R,2),pose=fl<0?{L:mir(Rh),R:mir(Lh)}:{L:Lh,R:Rh};if(fl<0)F.tilt*=-1;
  ell(G,x,1750,175,24,'rgba(0,0,0,.3)',0);
  at(c,x,1752-Math.abs(Math.sin(p*Math.PI*3))*26*(mv>0?1:0),[S*(2-pop)*fl,S*pop],0,()=>presenter(c,{t,talk,face:F,pose}));
  // garis putih + cahaya macam lukisan asal
  G.save();G.shadowColor='#fff';G.shadowBlur=5;for(let n=0;n<8;n++){G.shadowOffsetX=Math.cos(n*Math.PI/4)*4;G.shadowOffsetY=Math.sin(n*Math.PI/4)*4;G.drawImage(CH,0,0)}
  G.shadowOffsetX=G.shadowOffsetY=0;G.shadowColor='rgba(255,240,205,.75)';G.shadowBlur=38;G.drawImage(CH,0,0);G.restore();
}
function scene(k,ti,i,t){const c=k.getContext('2d');c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;c.save();SC[i].draw(c,t);c.restore()}
window.renderFrame=f=>{const t=f/30;let i=key(SC.map(s=>[s.t0]),t);const D=.42;G.setTransform(1,0,0,1,0,0);G.globalAlpha=1;G.fillStyle='#000';G.fillRect(0,0,W,H);
  let j=-1,p=0;for(let n=1;n<SC.length;n++)if(t>=SC[n].t0-D/2&&t<SC[n].t0+D/2){j=n;p=io((t-SC[n].t0+D/2)/D)}
  if(j<0){scene(A,0,i,t);G.drawImage(A,0,0)}
  else{scene(A,0,j-1,t);scene(B,0,j,t);if(SC[j].cut=='zoom'){at(G,W/2,900,1+p*.7,0,()=>G.drawImage(A,-W/2,-900));G.globalAlpha=cl(p*1.6-.3);at(G,W/2,900,lerp(.8,1,p),0,()=>G.drawImage(B,-W/2,-900));G.globalAlpha=1}
    else{G.drawImage(A,-p*W,0);G.drawImage(B,(1-p)*W,0);G.fillStyle='rgba(0,0,0,.6)';if(p>0&&p<1)G.fillRect((1-p)*W-3,0,6,H)}}
  // gred + vignet
  const g=G.createRadialGradient(W/2,900,420,W/2,960,1250);g.addColorStop(0,'rgba(20,14,20,0)');g.addColorStop(1,'rgba(20,14,20,.5)');G.fillStyle=g;G.fillRect(0,0,W,H);
  drawChar(t);caption(G,t);
};
window.ready=Promise.all([loadRig(),document.fonts.load('900 40px Mont'),document.fonts.load('700 40px Mont'),document.fonts.load('40px Amiri','ا')]);
