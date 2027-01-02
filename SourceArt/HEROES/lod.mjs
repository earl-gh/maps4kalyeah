// node lod.mjs STATIC OUT : three lighter copies of a hero. Only triangles are dropped, every point that stays is an original point,
// so the recorder can follow exactly these points and the weights of the near copy serve the far ones.
import {MeshoptSimplifier as S} from 'meshoptimizer';import fs from 'fs';
await S.ready;const [,,inp,out]=process.argv,d=JSON.parse(fs.readFileSync(inp)),F=(k,A=Float32Array)=>{const b=Buffer.from(k,'base64');return new A(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
const pos=F(d.a.position[1]),nor=F(d.a.normal[1]),uv=F(d.a.uv[1]),T=F(d.T,Uint32Array),n=pos.length/3;
// share of the triangle budget by part. A pouch of 10,000 triangles is a few dots on a phone
const want={body:5200,leg:0,wear:4200,cloth:2600,hair:3600,gear:900,towel:700,rope:220,pouch:420,sling:900,glass:500,collar:200,cbag:1500,lens:0,tips:0,pads:0};
const skip=new Set(['lens','tips','pads']);if(d.names.includes('bag_root')&&d.grp.some(g=>g[2]=='cbag'))want.body=8200;if(!d.grp.some(g=>g[2]=='wear'))want.body=Math.max(want.body,8200);
const attr=new Float32Array(n*5);for(let i=0;i<n;i++){attr[i*5]=nor[i*3];attr[i*5+1]=nor[i*3+1];attr[i*5+2]=nor[i*3+2];attr[i*5+3]=uv[i*2];attr[i*5+4]=uv[i*2+1]}
const H=Math.max(...pos.filter((_,i)=>i%3==2));
const cut=(ix,t,err)=>{let[r,e]=S.simplifyWithAttributes(ix,pos,3,attr,5,[.35,.35,.35,.8,.8],null,Math.min(t*3,ix.length),err,['ErrorAbsolute']);
 if(r.length>t*3*1.25){const q=S.simplifyWithAttributes(r,pos,3,attr,5,[.2,.2,.2,.2,.2],null,t*3,err*3,['ErrorAbsolute','Permissive','Prune']);if(q[0].length>=30){r=q[0];e=q[1]}}return[r,e]};
const lods=[[],[],[]];let rep='';const k=[1,.36,.12];
for(const[gi,[a,c,nm]]of d.grp.entries()){if(skip.has(nm))continue;let src=T.slice(a,a+c);const line=[nm,c/3];for(let l=0;l<3;l++){const t=Math.round((want[nm]||600)*k[l]);const[r,e]=cut(l?lods[l-1].at(-1).ix:src,t,[1.2,4,12][l]);lods[l].push({gi,nm,ix:r});line.push(r.length/3+' ('+e.toFixed(2)+')')}rep+=line.join(' ')+'\n'}
const used=new Int32Array(n).fill(-1);let m=0;const keep=[];for(const l of lods)for(const g of l)for(const i of g.ix)if(used[i]<0){used[i]=m++;keep.push(i)}
fs.writeFileSync(out,JSON.stringify({keep,lods:lods.map(l=>l.map(g=>({gi:g.gi,nm:g.nm,ix:Array.from(g.ix,i=>used[i])})))}));
console.log(inp,'points',m,'triangles',lods.map(l=>l.reduce((s,g)=>s+g.ix.length/3,0)).join(' / '),'height',H.toFixed(1),'\n'+rep)
