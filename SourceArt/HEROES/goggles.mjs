// node goggles.mjs OUT : Inggo's goggles and their glass, which the hero page hangs on the head bone as separate models.
// Places are those of extract.js (the hero standing ready). The glass keeps only its domed front.
import {createRequire} from 'module';import {MeshoptSimplifier as M} from 'meshoptimizer';import fs from 'fs';
const {open}=createRequire(import.meta.url)('./page.js');await M.ready;const{p,done}=await open('inggo',64,64);
const r=await p.evaluate(()=>{setup({});for(let i=0;i<60;i++)stepGame(1/60,{mx:0,my:0,yaw:0,pitch:0});S_.updateMatrixWorld(true);const o=[];
 S_.traverse(m=>{if(!m.isMesh||m===window.nm)return;const a=m.geometry.attributes,t=m.material,glass=!!a.lu,wood=t.map&&t.map.image&&/gog_c/.test(t.map.image.src);if(!glass&&!wood)return;
  const n=a.position.count,P=[],N=[],v=new THREE.Vector3(),nm=new THREE.Matrix3().getNormalMatrix(m.matrixWorld);for(let i=0;i<n;i++){v.fromBufferAttribute(a.position,i).applyMatrix4(m.matrixWorld);P.push(v.x,v.y,v.z);v.fromBufferAttribute(a.normal,i).applyMatrix3(nm).normalize();N.push(v.x,v.y,v.z)}
  o.push({glass,P,N,U:Array.from((glass?a.lu:a.uv).array),K:glass?Array.from(a.kind.array):null,I:Array.from(m.geometry.index.array)})});return o});await done();
const out=[];for(const m of r){let I=Uint32Array.from(m.I);const P=Float32Array.from(m.P),N=Float32Array.from(m.N),U=Float32Array.from(m.U),n=P.length/3;
 if(m.glass){const k=[];for(let i=0;i<I.length;i+=3)if(m.K[I[i]]==3&&m.K[I[i+1]]==3&&m.K[I[i+2]]==3)k.push(I[i],I[i+1],I[i+2]);I=Uint32Array.from(k)}
 const at=new Float32Array(n*5);for(let i=0;i<n;i++){at.set(N.subarray(i*3,i*3+3),i*5);at.set(U.subarray(i*2,i*2+2),i*5+3)}
 const l=[];for(const[t,e]of m.glass?[[60,.4],[24,1],[12,3]]:[[1500,.25],[420,1],[120,3]]){let q=M.simplifyWithAttributes(I,P,3,at,5,[.3,.3,.3,.6,.6],null,Math.min(I.length,t*3),e,['ErrorAbsolute'])[0];if(q.length>t*3.6)q=M.simplifyWithAttributes(q,P,3,at,5,[.1,.1,.1,.1,.1],null,t*3,e*4,['ErrorAbsolute','Permissive','Prune'])[0];l.push(Array.from(q))}
 out.push({glass:m.glass,P:m.P,N:m.N,U:m.U,lods:l});console.log(m.glass?'glass':'goggles',n,'points',m.I.length/3,'triangles ->',l.map(q=>q.length/3).join(' / '))}
fs.writeFileSync(process.argv[2],JSON.stringify(out));
