// node beside.js HERO GAMEDIR POSES OUT.png views : the original (left) and the game copy (right) in the same light.
// POSES: points of Tests/Heroes for poses in the order of SHOTS. Only for looking at.
const {open}=require('./page.js'),fs=require('fs');
(async()=>{const [,,h,dir,poses,out]=process.argv,W=420,H=560,{p,b,done}=await open(h,W,H),b64=f=>fs.readFileSync(f).toString('base64');
for(const f of['clips.js','plant.js'])await p.addScriptTag({path:__dirname+'/'+f});
const SHOTS=JSON.parse(process.env.SHOTS||'[["idle",1.5,20],["idle",1.5,200],["shoot_mid",0.5,40],["run_F",0.1,-60],["slide",0.5,60],["reload",2,15]]');
const pics=await p.evaluate(async([h,SHOTS,bytes,pts,c,n])=>{
 const T3=THREE,u8=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),B=u8(bytes),dv=new DataView(B.buffer);let a=4;const I=()=>{const v=dv.getInt32(a,true);a+=4;return v},nb=I(),nf=I(),nc=I(),txt=()=>{const l=B[a++],s=String.fromCharCode(...B.subarray(a,a+l));a+=l;return s};
 for(let i=0;i<nb;i++){txt();a+=15}a+=12;for(let i=0;i<nc;i++){txt();a+=5;const f=I();a+=4;a+=f*nb*8+f*(nf+1)*6}I();const nv=I(),ni=I(),V=a,X=a+nv*36;
 const geo=new T3.BufferGeometry(),uv=new Float32Array(nv*2),mk=new Float32Array(nv),col=new Float32Array(nv*3),bk=new Float32Array(nv);for(let i=0;i<nv;i++){const o=V+i*36;uv[i*2]=dv.getUint16(o+24,true)/65535;uv[i*2+1]=dv.getUint16(o+26,true)/65535;mk[i]=Math.round(B[o+21]/127.5);bk[i]=B[o+22]/255;col.fill(B[o+20]/255*1.2,i*3,i*3+3)}
 const ix=new Uint16Array(B.buffer.slice(X,X+ni*2));const P6=new Float32Array(u8(pts).buffer),S=window.Sk.D.scale/100;
 geo.setAttribute('uv',new T3.BufferAttribute(uv,2));geo.setAttribute('color',new T3.BufferAttribute(col,3));geo.setIndex(new T3.BufferAttribute(ix,1));geo.setAttribute('position',new T3.BufferAttribute(new Float32Array(nv*3),3));geo.setAttribute('normal',new T3.BufferAttribute(new Float32Array(nv*3),3));
 const tl=new T3.TextureLoader(),tc=await tl.loadAsync('data:image/png;base64,'+c),tn=await tl.loadAsync('data:image/png;base64,'+n);tc.encoding=T3.sRGBEncoding;tc.anisotropy=tn.anisotropy=8;
 const mat=new T3.MeshStandardMaterial({map:tc,normalMap:tn,roughness:.9,side:T3.DoubleSide,vertexColors:true});mat.onBeforeCompile=q=>{q.vertexShader='attribute float bk;varying float vB;\n'+q.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvB=bk;');q.fragmentShader='varying float vB;\n'+q.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\nif(!gl_FrontFacing)diffuseColor.rgb*=vB;')};
 const N=await(await fetch(h+'.json')).json();const pos0=geo.attributes.position;geo.setAttribute('position',new T3.BufferAttribute(new Float32Array(N.part.length*3),3));Tone.apply(T3,geo,N,[mat]);geo.setAttribute('position',pos0);geo.setAttribute('mk',new T3.BufferAttribute(mk,1));geo.setAttribute('bk',new T3.BufferAttribute(bk,1));
 const mine=new T3.Mesh(geo,mat);mine.castShadow=mine.receiveShadow=true;mine.frustumCulled=false;mine.visible=false;S_.add(mine);const out=[],cv=R_.domElement;
 for(let k=0;k<SHOTS.length;k++){const[cn,t1,ang]=SHOTS[k],C=HEROCLIPS.find(x=>x.n==cn);setup({});P.world=[];P.reset();let t=0;const T=C.lead+(C.loop?0:t1);while(t<T-1e-4){stepGame(1/60,Object.assign({mx:0,my:0,yaw:0,pitch:0},C.i(t+1e-6)));t+=1/60}
  const o=P.p,z=o[2]+62/(window.Sk.D.scale||1)*.86,D=330/(window.Sk.D.scale||1)*.86;mine.visible=false;window.nm.visible=true;camAt(ang,z,D,o[0],o[1]);out.push(cv.toDataURL('image/png'));
  const q=pos0.array,nn=geo.attributes.normal.array,e=k*nv*6;for(let i=0;i<nv;i++){const j=e+i*6;q[i*3]=-P6[j]/S+o[0];q[i*3+1]=-P6[j+2]/S+o[1];q[i*3+2]=P6[j+1]/S;nn[i*3]=-P6[j+3];nn[i*3+1]=-P6[j+5];nn[i*3+2]=P6[j+4]}pos0.needsUpdate=true;geo.attributes.normal.needsUpdate=true;
  mine.visible=true;window.nm.visible=false;camAt(ang,z,D,o[0],o[1]);out.push(cv.toDataURL('image/png'));window.nm.visible=true}
 return out},[h,SHOTS,b64(`${dir}/${h}.bytes`),b64(poses),b64(`${dir}/T_${h}_C.png`),b64(`${dir}/T_${h}_N.png`)]);
const pg=await b.newPage({viewport:{width:W*6,height:H*Math.ceil(pics.length/6)}});await pg.setContent('<body style="margin:0;font-size:0">'+pics.map(s=>`<img width=${W} height=${H} src="${s}">`).join(''));await pg.screenshot({path:out});await done()})()
