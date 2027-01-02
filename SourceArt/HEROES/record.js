// node record.js HERO LOD OUTDIR [part parts] : plays every clip with the hero's own code, 30 pictures a second, and keeps
// the turn and place of every bone and the place of every point of the lighter copy. Root travel is taken out: the game moves the hero.
const {open}=require('./page.js'),fs=require('fs');
(async()=>{const [,,h,lod,dir,k=0,n=1]=process.argv,{p,done}=await open(h,64,64),keep=JSON.parse(fs.readFileSync(lod)).keep;
for(const f of['clips.js','plant.js'])await p.addScriptTag({path:__dirname+'/'+f});
const list=(await p.evaluate(()=>HEROCLIPS.map(c=>c.n))).filter((_,i)=>i%n==k&&(!process.env.ONLY||process.env.ONLY.split(',').includes(_)));
for(const c of list){const t0=Date.now();const r=await p.evaluate(([c,keep])=>{
 const C=HEROCLIPS.find(x=>x.n==c),b64=a=>{const u=new Uint8Array(a.buffer);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)};
 const gz=(x,y,z)=>P.gz(x,y,z),pos=[],bone=[],info=[],nb=Sk.D.names.length;let t=0;
 const sim=skin=>{for(let q=0;q<2;q++){P.update(Object.assign({mx:0,my:0,yaw:0,pitch:0},C.i(t+1e-6)),1/60);t+=1/60;if(C.plant)PLANT(P,C.lift===undefined?14:C.lift);if(skin)Sk.run(P.B,1/60,gz)}}; // body and cloth take turns at 60 a second as on the film page: they push each other, and any other rhythm makes the arms shake
 const snap=()=>{const o=P.p,q=new Float32Array(keep.length*3),b=new Float32Array(nb*12);for(let i=0;i<keep.length;i++){const j=keep[i]*3;q[i*3]=Sk.pos[j]-o[0];q[i*3+1]=Sk.pos[j+1]-o[1];q[i*3+2]=Sk.pos[j+2]-o[2]}
  for(let i=0;i<nb;i++){b.set(Sk.R[i],i*12);const e=Sk.P[i];b[i*12+9]=e[0]-o[0];b[i*12+10]=e[1]-o[1];b[i*12+11]=e[2]-o[2]}pos.push(q);bone.push(b);
  const S=P.sh;info.push({ph:P.ph,z:o[2],g:P.ground,v:Math.hypot(P.v[0],P.v[1]),s:S?S.s:0,pl:C.plant?PLANTAT:null,y:Sk.berry?Sk.berry.p.map((v,a)=>v-o[a]):null})};
 WORLD_CLEAR();P.reset();Sk.skirt&&Sk.skirt.reset&&Sk.skirt.reset();Sk.hair&&Sk.hair.reset&&Sk.hair.reset();
 function WORLD_CLEAR(){P.world=[]}
 if(C.ammo)C.set=0;
 while(t<C.lead-1e-4){sim(t>C.lead-.8);if(C.ammo&&P.sh&&!C.set&&t>.9){P.sh.n=C.ammo;C.set=1}}
 if(C.loop){ // go on to the next start of the cycle, then a cycle and a bit
  let l=P.ph;for(let i=0;i<60;i++){l=P.ph;sim(1);if(P.ph<l-.3)break}
  let w=0,x=0;for(let i=0;i<70;i++){snap();l=P.ph;sim(1);if(P.ph<l-.3)w++;if(w>=1&&++x>5)break}}
 else if(C.cycle){for(let i=0;i<(C.cycle+.5)*30;i++){snap();sim(1)}}
 else{const N=Math.round(C.once*30);for(let i=0;i<N;i++){if(C.plant){C.lift=14*(1-i/(N-1))}if(C.ammo&&P.sh&&t<1.1)P.sh.n=C.ammo;snap();sim(1)}}
 const all=new Float32Array(pos.length*keep.length*3),ab=new Float32Array(pos.length*nb*12);pos.forEach((q,i)=>all.set(q,i*keep.length*3));bone.forEach((q,i)=>ab.set(q,i*nb*12));
 return{f:pos.length,info,pos:b64(all),bone:b64(ab)}},[c,keep]).catch(e=>({e:e.message}));
 if(r.e){console.log(h,c,'FAILED',r.e.slice(0,400));process.exitCode=1;continue}
 fs.writeFileSync(`${dir}/${h}.${c}.pos`,Buffer.from(r.pos,'base64'));fs.writeFileSync(`${dir}/${h}.${c}.bone`,Buffer.from(r.bone,'base64'));fs.writeFileSync(`${dir}/${h}.${c}.json`,JSON.stringify(r.info));
 const v=r.info.map(i=>i.v);console.log(h,c,r.f,'frames',((Date.now()-t0)/1000).toFixed(0)+'s','speed',(v.reduce((a,b)=>a+b,0)/v.length).toFixed(0),'phase',r.info[0].ph.toFixed(2),r.info.at(-1).ph.toFixed(2))}
await done()})()
