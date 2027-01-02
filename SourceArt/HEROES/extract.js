// node extract.js HERO OUT : the finished hero standing ready, as plain arrays: points, normals, texture places, triangles, parts.
// This stand is also the rest pose of the game skeleton (bones.R, bones.P), so every later frame is measured from it.
const {open}=require('./page.js'),fs=require('fs');
(async()=>{const [,,h,out]=process.argv,{p,done}=await open(h,64,64);
const r=await p.evaluate(()=>{const b64=a=>{const u=new Uint8Array(a.buffer,a.byteOffset,a.byteLength);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)};
 setup({});for(let i=0;i<60;i++)stepGame(1/60,{mx:0,my:0,yaw:0,pitch:0});
 const geo=window.nm.geometry,g=geo.attributes,D=Sk.D||Sk.N,o={n:Sk.n,names:D.names,pa:D.pa,H:D.H,scale:D.scale,grp:Sk.rounded?geo.groups.map(q=>[q.start,q.count,Sk.DP.grp[q.materialIndex][2]]):Sk.DP.grp||D.grp,mats:null,a:{}};
 for(const k in g)o.a[k]=[g[k].itemSize,b64(Float32Array.from(g[k].array))];
 o.T=b64(Uint32Array.from(geo.index.array));
 const names=[...new Set(D.part)];o.parts=names;o.part=b64(Uint8Array.from({length:Sk.n},(_,i)=>{const q=names.indexOf(D.part[i]);return q<0?255:q}));
 o.R=D.names.map((b,i)=>Array.from(Sk.R[i]));o.P=D.names.map((b,i)=>Array.from(Sk.P[i]));o.root=Array.from(P.p);
 o.flip=(Array.isArray(mesh_())?mesh_():[mesh_()]).map(m=>m.map?[m.map.image.src.split('/').pop(),m.map.flipY,m.normalMap?m.normalMap.image.src.split('/').pop():null,m.roughnessMap?m.roughnessMap.image.src.split('/').pop():null,m.roughness,m.metalness,m.normalScale.x]:[null,0,null,null,m.roughness,m.metalness,1,m.color&&m.color.getHexString()]);
 function mesh_(){return window.nm.material}
 return o});
fs.writeFileSync(out,JSON.stringify(r));const pc=Object.keys(r.a);console.log(h,r.n,'points',pc.join(),JSON.stringify(r.grp),'\n  ',r.flip.map(f=>f.join(' ')).join(' | '));await done()})()
