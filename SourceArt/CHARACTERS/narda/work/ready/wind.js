// is a leg point inside the skirt (closed at the waist)? angle sum over all cloth faces. Points that belong under the cloth: height at rest over 46. Writes _v<clip>.json
require('./core.js');require('./narda.js');const fs=require('fs'),N=JSON.parse(fs.readFileSync('./narda.json')),C=require('./clips_nf.js'),ev=+(process.argv[2]||6),L=require('./lab.json');for(const a of(process.env.SK||'').split(',').filter(Boolean)){const[k,v]=a.split('=');NardaSkirt[k]=+v}
const H0=new NardaHero(N),cs=new Set(L.cloth),ls=new Set(L.legs),T=H0.T,nb=N.grp[0][1],SK=[],V0=H0.V.slice();for(let t=0;t<nb;t+=3){const v=[T[t],T[t+1],T[t+2]];if(v.every(i=>cs.has(H0.src[i])))SK.push(v)}
// waist cap: border edges near the top close to the middle point
const id={},key=i=>[0,1,2].map(k=>V0[i*3+k].toFixed(2)).join(),ec={};SK.forEach(v=>{for(let e=0;e<3;e++){const a=key(v[e]),b=key(v[(e+1)%3]);id[a]=v[e];id[b]=v[(e+1)%3];const k=a<b?a+'|'+b:b+'|'+a;ec[k]=ec[k]?0:[v[e],v[(e+1)%3]]}});const cap=Object.values(ec).filter(e=>e&&V0[e[0]*3+2]>76&&V0[e[1]*3+2]>76);
const seen={},LV=[];for(let i=0;i<H0.n;i++)if(ls.has(H0.src[i])&&!seen[H0.src[i]]&&V0[i*3+2]>+(process.env.Z0||46)){seen[H0.src[i]]=1;LV.push(i)}
const only=process.env.ONLY.split(',').map(Number),out=[],per={};
for(const c of C){if(!only.includes(c.i))continue;const P=new KidPlayer(N.K,[]),H=new NardaHero(N),st=i=>{P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},i),1/60);H.bones(P.B,1/60,(x,y,z)=>P.gz(x,y,z));H.arms(1/60)};for(let f=0;f<150;f++)st({});let n=0,bad=0,w=[0,0];
 for(let f=0;f<c.T*60;f++){st(c.fn(f/60+1e-7));if(f%ev)continue;H.skin();n++;const q=H.pos,m=[0,0,0];cap.forEach(e=>{for(let k=0;k<3;k++)m[k]+=q[e[0]*3+k]/cap.length});let b=0;
  const sol=(p,A,B,D)=>{const a=[A[0]-p[0],A[1]-p[1],A[2]-p[2]],b=[B[0]-p[0],B[1]-p[1],B[2]-p[2]],c=[D[0]-p[0],D[1]-p[1],D[2]-p[2]],la=Math.hypot(...a),lb=Math.hypot(...b),lc=Math.hypot(...c),det=a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0]);return 2*Math.atan2(det,la*lb*lc+(a[0]*b[0]+a[1]*b[1]+a[2]*b[2])*lc+(b[0]*c[0]+b[1]*c[1]+b[2]*c[2])*la+(c[0]*a[0]+c[1]*a[1]+c[2]*a[2])*lb)},g=i=>[q[i*3],q[i*3+1],q[i*3+2]],Tq=[...SK.map(v=>v.map(g)),...cap.map(e=>[g(e[1]),g(e[0]),m])];
  for(const i of LV){const p=g(i);let s=0;for(const t of Tq)s+=sol(p,t[0],t[1],t[2]);s=Math.abs(s/4/Math.PI);if(s<.45){b++;out.push([H.src[i],+s.toFixed(2),c.i,f])}}
  if(b)bad++;if(b>w[0])w=[b,f]}per[c.n]=[+(bad/n*100).toFixed(0),...w]}
fs.writeFileSync('_v'+only[0]+'.json',JSON.stringify({out,per}))
