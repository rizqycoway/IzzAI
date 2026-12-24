// node render.mjs <dir> <a-b | 1,2,3> [workers]
import {createRequire} from 'module';import fs from 'fs';import {execSync} from 'child_process';
const {chromium}=createRequire(execSync('npm root -g').toString().trim()+'/')('playwright');
const [dir,spec,wn='4']=process.argv.slice(2);fs.mkdirSync(dir,{recursive:true});
const F=spec.includes('-')?(([a,b])=>Array.from({length:b-a+1},(_,i)=>a+i))(spec.split('-').map(Number)):spec.split(',').map(Number);
let n=0;await Promise.all(Array.from({length:+wn},async()=>{const b=await chromium.launch(),p=await b.newPage();p.on('pageerror',e=>{console.log('ERR',e.message);process.exit(1)});
 await p.goto('file://'+process.cwd()+'/web/index.html');await p.evaluate(()=>window.ready);
 while(n<F.length){const f=F[n++];const d=await p.evaluate(f=>{renderFrame(f);return document.getElementById('c').toDataURL('image/jpeg',.95)},f);fs.writeFileSync(`${dir}/f${String(f).padStart(4,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'))}await b.close()}));
console.log('siap',F.length);
