const W=1080,H=1920,INK='#191512',TAU=Math.PI*2;
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,p)=>a+(b-a)*p;
const io=p=>{p=cl(p);return p*p*p*(p*(p*6-15)+10)},outC=p=>1-Math.pow(1-cl(p),3);
const back=p=>{p=cl(p);const c=1.6;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)};
const tw=(t,a,b)=>io((t-a)/(b-a)); // 0..1 licin antara masa a dan b
const show=(t,a,b=1e9)=>back((t-a)/.38)*(1-io((t-b)/.25)); // timbul pada a, hilang pada b
const rng=s=>()=>{s=(s*1664525+1013904223)%4294967296;return s/4294967296};
const hex=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
const mix=(a,b,p)=>{a=hex(a);b=hex(b);return '#'+a.map((v,i)=>Math.round(lerp(v,b[i],p)).toString(16).padStart(2,'0')).join('')};
const ink=(c,f,lw=5,s=INK)=>{if(f){c.fillStyle=f;c.fill()}if(lw){c.lineWidth=lw;c.strokeStyle=s;c.lineJoin=c.lineCap='round';c.stroke()}};
const circ=(c,x,y,r,f,lw,s)=>{c.beginPath();c.arc(x,y,r,0,TAU);ink(c,f,lw,s)};
const ell=(c,x,y,a,b,f,lw,s,r=0)=>{c.beginPath();c.ellipse(x,y,a,b,r,0,TAU);ink(c,f,lw,s)};
const box=(c,x,y,w,h,r,f,lw,s)=>{c.beginPath();c.roundRect(x,y,w,h,r);ink(c,f,lw,s)};
const poly=(c,pts,f,lw,s,close=true)=>{c.beginPath();pts.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));if(close)c.closePath();ink(c,f,lw,s)};
const path=(c,d,f,lw,s)=>{const p=new Path2D(d);if(f){c.fillStyle=f;c.fill(p)}if(lw){c.lineWidth=lw;c.strokeStyle=s||INK;c.lineJoin=c.lineCap='round';c.stroke(p)}return p};
const vg=(c,y0,y1,...cs)=>{const g=c.createLinearGradient(0,y0,0,y1);cs.forEach((k,i)=>g.addColorStop(i/(cs.length-1),k));return g};
const glow=(c,x,y,r,col,a=1)=>{const g=c.createRadialGradient(x,y,0,x,y,r);const h=hex(col).join();g.addColorStop(0,`rgba(${h},${a})`);g.addColorStop(.45,`rgba(${h},${a*.35})`);g.addColorStop(1,`rgba(${h},0)`);c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)};
const at=(c,x,y,s,r,fn)=>{c.save();c.translate(x,y);c.rotate(r||0);if(Array.isArray(s))c.scale(...s);else c.scale(s,s);fn();c.restore()};
const font=(c,px,w=900,f='Mont')=>{c.font=`${w} ${px}px ${f}`};
