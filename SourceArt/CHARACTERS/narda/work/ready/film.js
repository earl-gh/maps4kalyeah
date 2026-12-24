// node film.js out width height fps part parts [sheet]  Draws the clips and pipes them to ffmpeg, one file for each clip
const C=require(process.env.CL||'./clips.js'),{open}=require('./shot.js'),{spawn}=require('child_process');const [,,out,w,h,fps,part,parts,only]=process.argv;
(async()=>{const {b,pg,s}=await open(+w,+h);await pg.addInitScript(()=>{window.film=true});await pg.goto('http://localhost:'+s.address().port+'/film.html');await pg.waitForFunction('window.ready',null,{timeout:60000});await pg.evaluate(()=>{window.film=true});
// longest first keeps the processes even
const L=C.slice().sort((a,b)=>b.T-a.T),load=Array(+parts).fill(0),mine=[];for(const c of L){const k=load.indexOf(Math.min(...load));load[k]+=c.T;if(k==part&&(!only||only.split(',').includes(''+c.i)))mine.push(c)}
for(const c of mine){const arg={posts:c.posts,t0:c.t0,wall:c.wall,terr:c.terr,hold:c.hold,inset:c.inset};const N=Math.round(c.T*60),inp=[];for(let f=0;f<N;f++)inp.push(Object.assign({mx:0,my:0,yaw:0,pitch:-7},c.fn(f/60+1e-7)));
 if(c.flick){const y=await pg.evaluate(async([a,inp])=>{setup(a);for(const i of inp){K.yaw=i.yaw;stepGame(1/60,i);if(P.act&&P.act.t>=.15)return P.p[1]}},[arg,inp]);arg.wall=[-420,-115,y-430,y-385,190];arg.posts=[[-300,y-620]]}
 await pg.evaluate(a=>setup(a),arg);const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-r',fps,'-i','-','-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-r',fps,'-threads','1',`${out}/c${String(c.i).padStart(2,'0')}.mp4`]);const st=60/+fps;
 for(let f=0;f<N;f+=12){const ims=await pg.evaluate(([inp,st,f0,a,b])=>{const o=[];inp.forEach((i,k)=>{K.yaw=i.yaw;stepGame(1/60,i);if((f0+k)%st==0){shoot();o.push(grab(a,b))}});return o},[inp.slice(f,f+12),st,f,c.n,c.sub]);for(const i of ims)if(!ff.stdin.write(Buffer.from(i.slice(23),'base64')))await new Promise(r=>ff.stdin.once('drain',r))}
 ff.stdin.end();await new Promise(r=>ff.on('close',r));console.log('done',c.i,c.n)}
await b.close();s.close()})();
