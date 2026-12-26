# one world with Narda, Jumong and Inggo side by side, and a column of three close cameras on the right. Writes site_trio. Their own pages and files are only read
import os,shutil,json
H=[('nar','../nrd/site','narda',None),('jum','../jum/site','jumong','jumong.js'),('ing','site','inggo','inggo.js')];O='site_trio';shutil.rmtree(O,ignore_errors=True);os.makedirs(O)
for f in('three.min.js','berry.js','core.js','berry0.json','berry1.json','berry_c.png','berry_e.png','berry_i.png','berry_n.png'):shutil.copy('site/'+f,O+'/'+f)
def cut(s,a,b,inc=0):i=s.index(a);j=s.index(b,i);return s[i:j+(len(b) if inc else 0)]
for k,d,js,own in H:
    os.makedirs(f'{O}/{k}')
    for f in os.listdir(d):
        if f.endswith('.png') and not f.startswith('berry') or f==js+'.json':shutil.copy(f'{d}/{f}',f'{O}/{k}/{f}')
    s=open(d+'/film.html').read();src=['core.js','drape.js','narda.js','tone.js']+(['armpit.js'] if own else [])+([own] if own else [])+(['glass.js','goggles.js'] if k=='ing' else [])
    lib=[open(f'{d}/{f}').read() for f in src]
    body=cut(s,'const studioEnv=',f"fetch('{js}.json')")+cut(s,f"P=window.P=new KidPlayer(N.K,WORLD)",'mesh.customDepthMaterial=m}',1)
    body=body.replace('TL.loadAsync(u)','TL.loadAsync(BASE+u)');assert 'BASE+u' in body
    # every file is a function of its own. The names that are known by then come in as plain arguments, so the code stays fast
    open(f'{O}/{k}/hero.json','w').write(json.dumps(lib+['return async N=>{'+body+'\nmesh.castShadow=mesh.receiveShadow=true;mesh.frustumCulled=false;Object.assign(window,{P,Sk,geo,mesh})}']))
s=open('../nrd/site/film.html').read();head=s[:s.index('const studioEnv=')-0];i=head.rindex('// a small light room');head=head[:i]
def R(a,b):
    global head
    assert head.count(a)>=1,a;head=head.replace(a,b)
R('<script src="drape.js"></script><script src="narda.js"></script>','');R('s*1400-60,s*1400+60','s*2700-60,s*2700+60');R('[-2100,-1700,','[-3700,-3300,');R('[1700,2100,','[3300,3700,')
R('left:-190,right:190,top:190,bottom:-190','left:-300,right:300,top:300,bottom:-300')
open(O+'/film.html','w').write(head+r"""
const fill=new T3.DirectionalLight('#ffffff',.55);S.add(fill);S.add(fill.target);const fillGame=()=>{fill.position.set(-300,-900,500);fill.target.position.set(0,0,0);fill.target.updateMatrixWorld();fill.intensity=.55};fillGame();
// left to right on the screen. The name, place beside the middle, and the close camera: height over the head bone, distance
const HS=[['nar','narda','Narda',100,8,112],['jum','jumong','Jumong',0,10,120],['ing','inggo','Inggo',-100,14,132]].map(([k,f,name,off,up,d])=>({k,f,name,off,up,d}));window.HS=HS;
const oc=document.createElement('canvas'),ox=oc.getContext('2d'),LENS=4.2,camS=new T3.PerspectiveCamera(2*Math.atan(Math.tan(15*Math.PI/180)/LENS)*180/Math.PI,1,60,9000);camS.up.set(0,0,1);let CZ=null,C0=null;
(async()=>{for(const h of HS){const w=Object.create(window),df=o=>{for(const k in o)Object.defineProperty(w,k,{value:o[k],writable:true,configurable:true,enumerable:true})};for(const n of['atob','btoa','fetch','matchMedia','setTimeout','clearTimeout','requestAnimationFrame','addEventListener'])df({[n]:window[n].bind(window)});df({location,document,performance,navigator,window:w,T3,R,S,WORLD,M,U,D2,cl,mix,sm,K,SL,BD,BASE:h.k+'/',P:null,Sk:null,geo:null,mesh:null,foldsOn:null,lF:{value:0}});const before=new Set(S.children);let last;for(const src of await(await fetch(h.k+'/hero.json')).json()){const ks=Object.keys(w).filter(k=>k!='window');last=new Function('window',...ks,src)(w,...ks.map(k=>w[k]))}const N=await(await fetch(h.k+'/'+h.f+'.json')).json();h.z=130/N.S;h.g=new T3.Group();h.g.scale.setScalar(h.z);S.add(h.g);await last(N);S.add(w.mesh);h.w=w;h.P=w.P;h.Sk=w.Sk;h.obj=[...S.children].filter(o=>!before.has(o)&&o!=h.g&&!o.isLight&&!o.target);for(const o of h.obj)h.g.add(o);h.obj=[h.g]}
 {let L=null;S.traverse(o=>{if(o.isDirectionalLight&&(!L||o.intensity>L.intensity))L=o});await Berry.load(L)}for(const h of HS){h.BR=Berry.make(0);h.BR.visible=false;h.g.add(h.BR)}R.shadowMap.autoUpdate=false;size();window.ready=true})().catch(e=>{console.error('LOAD '+e.stack);window.err=e.stack});
const shootB=h=>{const d=h.Sk.shotDir,o=h.Sk.shotTip,b=Berry.make(1);Berry.pose(b,o,[-d[0]*.3-.2,-d[1]*.3,1],d);let far=2600;for(let t=60;t<2600;t+=10)if(o[2]+d[2]*t<0){far=t;break}shot(o,M.add(o,M.mul(d,far)),3400/h.z,b);h.g.add(b);const f=fx[fx.length-1];fx[fx.length-1]=dt=>{const e=f(dt);if(e)h.g.remove(b);return e}};
const stepH=(h,i,dt)=>{const P=h.P,Sk=h.Sk,q=Object.assign({},i);P.update(q,dt);const E=P.events;P.events=[];Sk.run(P.B,dt,(x,y,z)=>P.gz(x,y,z));h.w.foldsOn&&h.w.foldsOn();h.w.geo.attributes.position.needsUpdate=h.w.geo.attributes.normal.needsUpdate=true;h.BR.visible=!!Sk.berry;if(Sk.berry)Berry.pose(h.BR,Sk.berry.p,Sk.berry.z,Sk.berry.x);for(const e of E)if(e.k=='shoot')shootB(h);
 // the close camera: always his or her front, softly turned, toward the right side for a shot
 const B=P.B.P,s=P.sh||{},rl=s.s==5&&s.t<3.1?1:0,ai=s.s>=1&&s.s<=4?1:0,u=h.u||(h.u={q:0,g:0});u.q+=(rl-u.q)*.06;u.g+=(ai-u.g)*.09;const w=P.cy+14-26*u.q-50*u.g*(1-u.q),c=[B.pelvis[0]*.12+B.head[0]*.88,B.pelvis[1]*.12+B.head[1]*.88,B.pelvis[2]*.12+B.head[2]*.88+h.up].map(x=>x*h.z);u.y=u.y==null?w:u.y+(((w-u.y+540)%360+360)%360-180)*.12;u.m=u.m?[c[0]*.8+u.m[0]*.2,c[1]*.8+u.m[1]*.2,u.m[2]+(c[2]-u.m[2])*.65]:c};
window.stepAll=(i,dt=1/60)=>{for(const h of HS)stepH(h,i,dt);Berry.U.uTime.value+=dt;fx=fx.filter(f=>!f(dt));const c=[0,1,2].map(k=>HS.reduce((s,h)=>s+h.P.p[k]*h.z,0)/3);CZ=CZ==null?c[2]:CZ+(c[2]-CZ)*.10;
 // the game camera behind the middle: it lets them run a little ahead
 C0=C0||c.slice();C0=[C0[0]+(c[0]-C0[0])*.34,C0[1]+(c[1]-C0[1])*.22,0];const m=[C0[0],C0[1],CZ*.7];cam.position.set(m[0]-27,m[1]+350,m[2]+150);cam.lookAt(m[0],m[1]-60,m[2]+80);sun.position.set(c[0]+380,c[1]+520,c[2]+900);sun.target.position.set(c[0],c[1],c[2]);sun.target.updateMatrixWorld()};
window.resetCam=()=>{CZ=C0=null};
// one hero from near, from any side, for a look at a picture of the take
window.cl_=(a,up,ds)=>{const h=HS[0],B=h.P.B.P,c=[0,1].map(i=>(B.head[i]*.8+B.spine_03[i]*.2)*h.z);c.push((B.head[2]+up)*h.z);const y=(h.P.cy+a)*Math.PI/180,Lz=4.2;sun.position.set(c[0]+380,c[1]+520,c[2]+900);sun.target.position.set(...c);sun.target.updateMatrixWorld();const b=y-.6;fill.position.set(c[0]+Math.sin(b)*700,c[1]-Math.cos(b)*700,c[2]+420);fill.target.position.set(...c);fill.target.updateMatrixWorld();fill.intensity=.56;camS.position.set(c[0]+Math.sin(y)*ds*Lz,c[1]-Math.cos(y)*ds*Lz,c[2]+ds*.35);camS.lookAt(...c);R.shadowMap.needsUpdate=true;R.setViewport(0,0,innerWidth,innerHeight);R.render(S,camS);return document.getElementById('c').toDataURL('image/jpeg',.93)};
window.setupAll=a=>{fx=[];CZ=C0=null;for(const h of HS){const P=h.P;P.reset();h.Sk.skirt.reset();h.Sk.hair.reset();P.terr=null;P.p[0]=(a.at[0]+h.off)/h.z;P.p[1]=a.at[1]/h.z;P.p[2]=0;P.t=a.t0||0;h.u=null;for(let i=0;i<40;i++)P.update({mx:0,my:0,yaw:0,pitch:-7},1/60);P.events=[]}for(let i=0;i<45;i++)stepAll({mx:0,my:0,yaw:0,pitch:-7})};
window.grabAll=(label,sub)=>{const W=innerWidth,H=innerHeight,z=Math.round(H/3),X=W-z,g=Math.max(2,Math.round(H/240)),u=H/720,pr=R.getPixelRatio();R.setScissorTest(true);fillGame();R.shadowMap.needsUpdate=true;cam.aspect=X/H;cam.fov=41;cam.updateProjectionMatrix();R.setViewport(0,0,X,H);R.setScissor(0,0,X,H);R.render(S,cam);
 HS.forEach((h,k)=>{const vis=[];for(const q of HS)if(q!=h)for(const o of q.obj){vis.push([o,o.visible]);o.visible=false}const m=h.u.m,a=h.u.y*D2;camS.position.set(m[0]+Math.sin(a)*h.d*h.z*LENS,m[1]-Math.cos(a)*h.d*h.z*LENS,m[2]-3.5*LENS);camS.lookAt(...m);{const b=a-.6;fill.position.set(m[0]+Math.sin(b)*700,m[1]-Math.cos(b)*700,m[2]+420);fill.target.position.set(...m);fill.target.updateMatrixWorld();fill.intensity=.56}R.setViewport(X,H-(k+1)*z,z,z);R.setScissor(X+g,H-(k+1)*z+(k<2?g:0),z-g,z-(k<2?g:0));R.render(S,camS);for(const[o,v]of vis)o.visible=v});R.setScissorTest(false);
 const c=$('c'),w=oc.width=c.width,hh=oc.height=c.height,p=w/W;ox.drawImage(c,0,0);ox.fillStyle='#fff';ox.fillRect(X*p,0,g*p,hh);for(const k of[1,2])ox.fillRect(X*p,(k*z-g)*p,z*p,g*p);
 const tag=(t,x,y,f,s2)=>{ox.font=`700 ${f*p*u}px Inter,Arial,sans-serif`;let tw=ox.measureText(t).width;if(s2){ox.font=`500 ${f*.63*p*u}px Inter,Arial,sans-serif`;tw=Math.max(tw,ox.measureText(s2).width)}const pd=f*.45*p*u;ox.fillStyle='#17191bd0';ox.fillRect(x*p,y*p,tw+2*pd,f*(s2?2.35:1.55)*p*u);ox.fillStyle='#fff';ox.font=`700 ${f*p*u}px Inter,Arial,sans-serif`;ox.fillText(t,x*p+pd,y*p+f*1.13*p*u);if(s2){ox.fillStyle='#d5d8da';ox.font=`500 ${f*.63*p*u}px Inter,Arial,sans-serif`;ox.fillText(s2,x*p+pd,y*p+f*2.0*p*u)}};
 tag(label,22*u,20*u,32,sub);HS.forEach((h,k)=>tag(h.name,X+g+7*u,k*z+7*u,18));return oc.toDataURL('image/jpeg',.94)};
}
</script></body></html>""")
