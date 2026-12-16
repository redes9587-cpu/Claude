const {chromium}=require('playwright');const {spawn}=require('child_process');
const SPEED=1.1, END=45.0, FPS=30, N=Math.round(END/SPEED*FPS);
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file://'+__dirname+'/page.html');await p.evaluate(()=>document.fonts.ready);
const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-',
 '-i','voz.mp3','-filter_complex',`[1:a]atrim=0:${END},afade=t=out:st=${END-0.06}:d=0.06,atempo=${SPEED},loudnorm=I=-14:TP=-1.5:LRA=11[a]`,
 '-map','0:v','-map','[a]','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-r',String(FPS),
 '-c:a','aac','-b:a','192k','-ar','48000','-shortest','-movflags','+faststart','episodio1_longyearbyen.mp4'],{stdio:['pipe','inherit','inherit']});
for(let i=0;i<N;i++){const t=i/FPS*SPEED;
 const d=await p.evaluate(t=>{render(t);return document.getElementById('c').toDataURL('image/jpeg',0.93)},t);
 if(!ff.stdin.write(Buffer.from(d.split(',')[1],'base64'))) await new Promise(r=>ff.stdin.once('drain',r));
 if(i%150==0)console.log('frame',i,'/',N);}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log('done');})();
