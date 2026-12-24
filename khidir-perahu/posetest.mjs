// helaian semakan pose: node posetest.mjs out.png
import {createRequire} from 'module';import fs from 'fs';import {execSync} from 'child_process';
const {chromium}=createRequire(execSync('npm root -g').toString().trim()+'/')('playwright');
const b=await chromium.launch(),p=await b.newPage();p.on('pageerror',e=>console.log('ERR',e.message));await p.goto('file://'+process.cwd()+'/web/index.html');
const d=await p.evaluate(async()=>{await window.ready;const k=Object.keys(POSE),c=document.createElement('canvas');c.width=2000;c.height=Math.ceil(k.length/5)*520;const g=c.getContext('2d');g.fillStyle='#8fc4cc';g.fillRect(0,0,2000,c.height);
 k.forEach((n,i)=>{g.save();g.beginPath();g.rect(i%5*400,Math.floor(i/5)*520,400,520);g.clip();at(g,i%5*400+200,Math.floor(i/5)*520+690,.47,0,()=>presenter(g,{t:1,talk:.4,face:{eye:'dot',mouth:'smile'},pose:POSE[n]}));g.restore();font(g,26);g.fillStyle='#000';g.fillText(n,i%5*400+10,Math.floor(i/5)*520+30)});return c.toDataURL()});
fs.writeFileSync(process.argv[2],Buffer.from(d.split(',')[1],'base64'));await b.close();
