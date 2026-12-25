s=open('../play/site/film.html').read()
def R(a,b,n=1):
    global s
    assert s.count(a)>=1,a[:80];s=s.replace(a,b)
R('<script src="core.js"></script>','<script src="core.js"></script><script src="narda.js"></script>')
i=s.index("fetch('kid.json')");j=s.index("mesh.castShadow=mesh.receiveShadow=true",i)
s=s[:i]+"""
// a small light room, only for the metal of the glasses: bright windows above and to the sides, dark floor
const studioEnv=()=>{const s=new T3.Scene(),b=(c,k,x,y,z,w,h,d)=>{const m=new T3.Mesh(new T3.BoxGeometry(w,h,d),new T3.MeshBasicMaterial({color:new T3.Color(c).multiplyScalar(k),side:T3.DoubleSide}));m.position.set(x,y,z);s.add(m)};b('#8b929b',.55,0,0,0,20,20,20);b('#ffffff',5,0,0,9.5,9,9,.2);b('#ffffff',3.4,-9.5,-3,3,.2,6,5);b('#ffffff',2.6,9.5,-4,2,.2,4,6);b('#fff',2.2,0,-9.5,5,7,.2,3);b('#23262a',1,0,0,-9.5,19,19,.2);const g=new T3.PMREMGenerator(R);const t=g.fromScene(s,.02).texture;return t};
// real glass: almost clear, turns to a mirror at a flat angle, and shows two slanted window lights that slide when the head turns
const glassMat=()=>new T3.ShaderMaterial({transparent:true,depthWrite:false,side:T3.DoubleSide,vertexShader:`varying vec3 n,p;varying vec2 u;void main(){u=uv;n=normalize(mat3(modelMatrix)*normal);vec4 w=modelMatrix*vec4(position,1.);p=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,fragmentShader:`varying vec3 n,p;varying vec2 u;void main(){vec3 v=normalize(cameraPosition-p),m=normalize(n);if(dot(m,v)<0.)m=-m;float c=dot(m,v),f=.04+.96*pow(1.-c,5.);vec3 r=reflect(-v,m);float s=(u.x*.75+u.y*.28)+dot(m.xy,vec2(.9,.6))+m.z*.8;float q=fract(s*1.05);float w=smoothstep(.10,.13,q)*(1.-smoothstep(.27,.30,q))+.55*smoothstep(.345,.36,q)*(1.-smoothstep(.40,.415,q));float sky=.45+.55*clamp(r.z*.8+.4,0.,1.);vec2 e=min(u,1.-u)*vec2(2.7,1.);float ed=1.-smoothstep(.0,.16,min(e.x,e.y));float a=clamp(.10+f*.8+w*(.42+.22*u.y)*sky+.16*ed,0.,.85);gl_FragColor=vec4(mix(mix(vec3(.62,.78,.92),vec3(.92,.97,1.),ed*.5),vec3(1.),clamp(w*1.2,0.,1.)),a);}`});
fetch('narda.json').then(r=>r.json()).then(async N=>{P=window.P=new KidPlayer(N.K,WORLD);Sk=window.Sk=new NardaHero(N);geo=new T3.BufferGeometry();geo.setAttribute('position',new T3.BufferAttribute(Sk.pos,3).setUsage(T3.DynamicDrawUsage));geo.setAttribute('normal',new T3.BufferAttribute(Sk.nor,3).setUsage(T3.DynamicDrawUsage));geo.setAttribute('uv',new T3.BufferAttribute(Sk.uv,2));if(N.shade){const c=new Float32Array(Sk.n*3).fill(1);for(const[i,v]of N.shade)for(let k=0;k<3;k++)c[i*3+k]=v*(k?1:1.04);geo.setAttribute('color',new T3.BufferAttribute(c,3))}{const c=new Float32Array(Sk.n).fill(1);for(const[i,v]of N.inside||[])c[i]=v;geo.setAttribute('ins',new T3.BufferAttribute(c,1))}geo.setIndex(new T3.BufferAttribute(Sk.T,1));const TL=new T3.TextureLoader(),tx=async(u,c)=>{const t=await TL.loadAsync(u);t.wrapS=t.wrapT=T3.RepeatWrapping;if(c)t.encoding=T3.sRGBEncoding;t.anisotropy=4;return t};const[a,n,p,sl]=await Promise.all([tx('a.png',1),tx('n.png',0),tx('p.png',1),tx('s.png',1)]),po=await tx('pouch.png',1),pon=await tx('pouch_n.png',0),sn=await tx('sn.png',0),hc=await tx('h.png',1),hn=await tx('hn.png',0),rr=await tx('r.png',0),wt=await Promise.all([0,1,2].map(i=>tx('w'+i+'.png',0)));const plain=/clay/.test(location.search),mt=(m,x)=>new T3.MeshStandardMaterial(plain?{color:'#9a9a9a',roughness:.75,side:T3.DoubleSide}:{map:m,roughness:.85,side:T3.DoubleSide,...x}),ms=[mt(a,{normalMap:n,roughnessMap:rr,roughness:1,vertexColors:!!N.shade}),plain?mt(a):new T3.MeshStandardMaterial({color:'#c3c8d0',roughness:.24,metalness:1,envMap:studioEnv(),envMapIntensity:1.15,side:T3.DoubleSide}),mt(p),mt(po,{normalMap:pon,roughness:.92}),mt(sl,{normalMap:sn,roughness:.72}),glassMat(),new T3.MeshStandardMaterial({color:'#23262b',roughness:.38,side:T3.DoubleSide}),new T3.MeshStandardMaterial({color:'#e9e6d8',roughness:.2,transparent:true,opacity:.6,side:T3.DoubleSide}),new T3.MeshStandardMaterial({map:a,roughness:.93,side:T3.DoubleSide}),mt(hc,{normalMap:hn,roughness:.56})];const FU={wA:{value:wt[0]},wB:{value:wt[1]},wC:{value:wt[2]},fA:{value:new T3.Vector3()},fB:{value:new T3.Vector3()},fC:{value:new T3.Vector3()}};if(!/nofold/.test(location.search)){if(plain)ms[0]=new T3.MeshStandardMaterial({color:'#9a9a9a',map:a,normalMap:n,roughness:.8,side:T3.DoubleSide});ms[9].onBeforeCompile=q=>{q.fragmentShader=q.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
 if(!gl_FrontFacing)diffuseColor.rgb*=.5;`).replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
 reflectedLight.directSpecular*=.3;reflectedLight.indirectSpecular*=.3;`).replace('#include <dithering_fragment>',`if(!gl_FrontFacing)gl_FragColor.rgb=min(gl_FragColor.rgb,vec3(.13,.095,.075));
#include <dithering_fragment>`)};ms[0].onBeforeCompile=q=>{Object.assign(q.uniforms,FU);q.vertexShader=`attribute float ins;varying float vIns;\n`+q.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>\nvIns=ins;`);q.fragmentShader=`varying float vIns;\n`+`uniform sampler2D wA,wB,wC;uniform vec3 fA,fB,fC;float fH(vec2 u){return 1.2*(dot(texture2D(wA,u).rgb-.498,fA)+dot(texture2D(wB,u).rgb-.498,fB)+dot(texture2D(wC,u).rgb-.498,fC));}\n`+q.fragmentShader.replace('#include <map_fragment>',plain?'':'#include <map_fragment>').replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>\n{float h=fH(vUv);vec2 d=vec2(fH(vUv+dFdx(vUv))-h,fH(vUv+dFdy(vUv))-h);vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition),r1=cross(sy,normal),r2=cross(normal,sx);float e=dot(sx,r1)*faceDirection;vec3 g=sign(e)*(d.x*r1+d.y*r2);normal=normalize(abs(e)*normal-g);diffuseColor.rgb*=1.-.42*clamp(-h/.4,0.,1.);if(!gl_FrontFacing)diffuseColor.rgb*=vIns;}`)}}window.foldsOn=()=>{const w=Sk.fw;if(w){FU.fA.value.set(w[0],w[1],w[2]);FU.fB.value.set(w[3],w[4],w[5]);FU.fC.value.set(w[6],w[7],Sk.frw||0)}};N.grp.forEach((g,k)=>geo.addGroup(g[0],g[1],k));mesh=window.nm=new T3.Mesh(geo,ms);for(const nq of['lens','glass','tips','pads']){const li=N.grp.findIndex(g=>g[2]==nq),g2=new T3.BufferGeometry();for(const q in geo.attributes)g2.setAttribute(q,geo.attributes[q]);g2.setIndex(geo.index);g2.setDrawRange(N.grp[li][0],N.grp[li][1]);geo.groups=geo.groups.filter(g=>g.materialIndex!=li);const lm=new T3.Mesh(g2,ms[li]);lm.frustumCulled=false;lm.castShadow=false;mesh.add(lm)}      // clear glass throws no shadow
for(const o of[...SL,...BD])o.scale.set(0,0,0);"""+s[j:]
s=s.replace("window.setup=c=>{P.reset();","window.setup=c=>{P.reset();Sk.skirt.reset();Sk.hair.reset();")
open('site/film.html','w').write(s)
s=open('site/film.html').read()
s=s.replace("Sk.run(P.B);","Sk.run(P.B,dt,(x,y,z)=>P.gz(x,y,z));window.foldsOn&&foldsOn();").replace("SL.forEach((s,i)=>{","0&&SL.forEach((s,i)=>{").replace("put(BD[0],t1,pull);put(BD[1],t2,pull);","").replace("s.visible=!P.hold","s.visible=false").replace("$('play').textContent='Could not load, reload the page'","console.error('LOAD '+e.stack)")
open('site/film.html','w').write(s)
s=open('site/film.html').read()
s=s.replace("window.shoot2=","window.S_=S;window.R_=R;window.camAt=(a,z,d,cx,cy)=>{cx=cx||0;cy=cy||0;a*=Math.PI/180;cam2.aspect=innerWidth/innerHeight;cam2.fov=30;cam2.updateProjectionMatrix();cam2.position.set(cx+Math.sin(a)*d,cy-Math.cos(a)*d,z+d*.08);cam2.up.set(0,0,1);cam2.lookAt(cx,cy,z);sun.position.set(cx+Math.sin(a-.6)*500,cy-Math.cos(a-.6)*500,700);sun.target.position.set(cx,cy,60);sun.target.updateMatrixWorld();R.render(S,cam2)};window.shoot2=")
open('site/film.html','w').write(s)

# warm start: the springs of arms and skirt settle before the first picture
s=open('site/film.html').read()
s=s.replace("window.camAt=","{const s0=window.setup;window.setup=c=>{s0(c);for(let i=0;i<150;i++)stepGame(1/60,{mx:0,my:0,yaw:0,pitch:-7})}}window.camAt=",1)
open('site/film.html','w').write(s)

# film shadows: a sharper map near the hero and a small push, so small parts such as fingers cast clean shadows without dots
import re
s=open('site/film.html').read()
s=s.replace("shadow.mapSize.set(touch?1024:2048,touch?1024:2048)","shadow.mapSize.set(4096,4096)").replace("left:-420,right:420,top:420,bottom:-420","left:-190,right:190,top:190,bottom:-190").replace("shadow.bias=-.0006","shadow.bias=-.0005").replace("shadow.normalBias=1.2","shadow.normalBias=.35")
open('site/film.html','w').write(s)

# real shots: the berry lies in the pouch of the slingshot and flies along the bands. No flash, no trail
s=open('site/film.html').read()
def RR(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:80]);s=s.replace(a,b)
RR("shoot(){snd.play('shoot');shot(P.pinch(),aimAt(),5200,ball(2,'#f4efe4'),p=>{burst(p,'#ffffff',14);hitPost(p,40)})}","shoot(){const d=Sk.shotDir,o=Sk.shotTip;let far=2600;for(let t=60;t<2600;t+=10){const x=o[0]+d[0]*t,y=o[1]+d[1]*t,z=o[2]+d[2]*t;if(z<0||WORLD.some(b=>x>b[0]&&x<b[1]&&y>b[2]&&y<b[3]&&z<b[4])){far=t;break}}const b=Berry.make(1);Berry.pose(b,o,[-d[0]*.3-.2,-d[1]*.3,1],d);shot(o,M.add(o,M.mul(d,far)),3400,b)}")
RR("held.visible=!!(ac&&ac.k=='toss'&&!ac.done)||nock;held.position.set(...pin);","held.visible=false;if(window.BR){BR.visible=!!Sk.berry;Berry.U.uTime.value+=1/60;if(Sk.berry)Berry.pose(BR,Sk.berry.p,Sk.berry.z,Sk.berry.x)}")
open('site/film.html','w').write(s)

# second camera on her face and hands, it goes round with her. Stones left and the reload time under the label
s=open('site/film.html').read()
RR("window.aim2=k=>{","window.aim2=k=>{if(k=='front'){const B=P.B.P,S=P.sh||{},rl=S.s==5&&S.t<3.1?1:0,w=P.cy+13-38*(window.iq||0);window.iq=(window.iq||0)+(rl-(window.iq||0))*.07;window.iy=window.iy==null?w:iy+(((w-iy+540)%360+360)%360-180)*.14;const a=iy*D2,h=B.head,q=iq,k=1-q,f=[Math.sin(P.cy*D2)*9,-Math.cos(P.cy*D2)*9],m=[(h[0]+f[0])*k+(B.spine_03[0]*.6+B.pelvis[0]*.4)*q,(h[1]+f[1])*k+(B.spine_03[1]*.6+B.pelvis[1]*.4)*q,(h[2]+2)*k+(B.spine_03[2]+10)*q],d=112+118*q;cam2.position.set(m[0]+Math.sin(a)*d,m[1]-Math.cos(a)*d,m[2]+6+8*q);cam2.lookAt(...m);return}")
RR("inset=c.inset||null;iz=null;","inset=c.inset||null;iz=null;window.iy=null;window.iq=0;if(c.at){P.p[0]=c.at[0];P.p[1]=c.at[1];}")
open('site/film.html','w').write(s)

# safeguard against skin through the skirt: knee and thigh are drawn as if they lay 14 cm deeper, so cloth close behind them wins. Not near the floor, where she kneels
s=open('site/film.html').read()
RR("geo.setAttribute('uv',","{const lb=new Float32Array(Sk.n);for(let i=0;i<Sk.n;i++)if(N.part[i]=='leg'){const z=(Sk.V0||Sk.V)[i*3+2],u=Math.min(Math.max((z-34)/6,0),1);lb[i]=u*u*(3-2*u)}geo.setAttribute('lb',new T3.BufferAttribute(lb,1))}geo.setAttribute('uv',")
RR("ms[0].onBeforeCompile=q=>{Object.assign(q.uniforms,FU);","ms[0].onBeforeCompile=q=>{Object.assign(q.uniforms,FU);q.uniforms.lF=window.lF=window.lF||{value:0};q.vertexShader='attribute float lb;uniform float lF;\\n'+q.vertexShader.replace('#include <project_vertex>',`#include <project_vertex>\\n{vec4 q=projectionMatrix*(mvPosition-vec4(0.,0.,14.*lb*smoothstep(8.,20.,position.z-lF),0.));gl_Position.z=q.z/q.w*gl_Position.w;}`);")
RR("window.foldsOn=()=>{","window.foldsOn=()=>{if(window.lF)lF.value=Sk.fl||0;")
open('site/film.html','w').write(s)
# the thin rubber bands throw no shadow: on the arm it reads as a scar
s=open('site/film.html').read()
RR("mesh.castShadow=mesh.receiveShadow=true;mesh.frustumCulled=false;","{const G=Sk.D.sl,a=new Float32Array(Sk.n);for(let i=0;i<G.w.length;i++)if(Math.hypot(G.pu[i*3]-G.co[i*3],G.pu[i*3+1]-G.co[i*3+1],G.pu[i*3+2]-G.co[i*3+2])>.3)a[G.o+i]=1;geo.setAttribute('ns',new T3.BufferAttribute(a,1));const m=new T3.MeshDepthMaterial({depthPacking:T3.RGBADepthPacking});m.onBeforeCompile=q=>{q.vertexShader='attribute float ns;\\n'+q.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\\nif(ns>.5)gl_Position=vec4(0.,0.,9.,1.);')};mesh.customDepthMaterial=m}mesh.castShadow=mesh.receiveShadow=true;mesh.frustumCulled=false;")
open('site/film.html','w').write(s)
# front view as the big picture, game camera in the small window: inset 'swap'
s=open('site/film.html').read()
RR("ox.drawImage(c,0,0);if(inset){aim2(inset);","const sw_=inset=='swap',a1=cam2.aspect,f1=cam2.fov,a0=cam.aspect;if(sw_){const B=P.B.P,S_h=P.sh||{},rl=S_h.s==5&&S_h.t<3.1?1:0;window.iq=(window.iq||0)+(rl-(window.iq||0))*.05;const q=iq*iq*(3-2*iq),a=(P.cy-34+8*q)*D2,d=250-42*q,m=[0,1].map(i=>B.pelvis[i]*.4+B.spine_03[i]*.6);cam2.aspect=w/h;cam2.fov=30;cam2.updateProjectionMatrix();const z=B.pelvis[2]+33-3*q,rx=Math.cos(a)*(26-8*q),ry=Math.sin(a)*(26-8*q);cam2.position.set(m[0]+rx+Math.sin(a)*d,m[1]+ry-Math.cos(a)*d,z+16);cam2.lookAt(m[0]+rx,m[1]+ry,z);R.render(S,cam2);cam.aspect=1;cam.setViewOffset(100,100,-14,27,72,72)}ox.drawImage(c,0,0);if(inset){if(!sw_)aim2(inset);")
RR("R.render(S,cam2);R.setScissorTest(false);","R.render(S,sw_?cam:cam2);R.setScissorTest(false);if(sw_){cam.clearViewOffset();cam.aspect=a0;cam.updateProjectionMatrix();cam2.aspect=a1;cam2.fov=f1;cam2.updateProjectionMatrix()}")
RR("ox.fillStyle='#fff';ox.beginPath();ox.arc(w/2,h/2,2.6*u,0,7);ox.fill();","if(!sw_){ox.fillStyle='#fff';ox.beginPath();ox.arc(w/2,h/2,2.6*u,0,7);ox.fill()}")
open('site/film.html','w').write(s)

# the berry is the ammo of every hero
s=open('site/film.html').read()
RR("mesh.castShadow=mesh.receiveShadow=true;mesh.frustumCulled=false;","{let L=null;S.traverse(o=>{if(o.isDirectionalLight&&(!L||o.intensity>L.intensity))L=o});await Berry.load(L);window.BR=Berry.make(0);BR.visible=false;S.add(BR)}mesh.castShadow=mesh.receiveShadow=true;mesh.frustumCulled=false;")
i=s.index('<script src="narda.js"');s=s[:i]+'<script src="berry.js"></script><script src="drape.js"></script>'+s[i:]
RR("Sk=window.Sk=new NardaHero(N);","Sk=window.Sk=new NardaHero(N).fine('nar');");RR("geo.setIndex(new T3.BufferAttribute(Sk.T,1))","geo.setIndex(new T3.BufferAttribute(Sk.DP.T,1))");RR("N.grp.forEach((g,k)=>geo.addGroup","Sk.DP.grp.forEach((g,k)=>geo.addGroup");RR("g2.setDrawRange(N.grp[li][0],N.grp[li][1])","g2.setDrawRange(Sk.DP.grp[li][0],Sk.DP.grp[li][1])")
open('site/film.html','w').write(s)
