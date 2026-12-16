const {chromium}=require('playwright');const fs=require('fs');
const SPEED=1.1, END=47.6, FPS=30, N=Math.round(END/SPEED*FPS), CHUNK=200;
fs.mkdirSync('frames',{recursive:true});
const f=i=>`frames/f${String(i).padStart(5,'0')}.jpg`;
(async()=>{
 for(let start=0;start<N;start+=CHUNK){
  const todo=[];for(let i=start;i<Math.min(N,start+CHUNK);i++) if(!fs.existsSync(f(i))) todo.push(i);
  if(!todo.length) continue;
  const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
  await p.goto('file://'+__dirname+'/page.html');await p.evaluate(()=>document.fonts.ready);
  for(const i of todo){const d=await p.evaluate(t=>{render(t);return document.getElementById('c').toDataURL('image/jpeg',0.93)},i/FPS*SPEED);
   fs.writeFileSync(f(i)+'.tmp',Buffer.from(d.split(',')[1],'base64'));fs.renameSync(f(i)+'.tmp',f(i));}
  await b.close();console.log('hasta',Math.min(N,start+CHUNK),'/',N);
 }
 console.log('FRAMES_OK',N);
})();
