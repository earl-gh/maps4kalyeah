s=open('../pose_dummy/play/site/film.html').read()
def R(a,b,n=1):
    global s
    assert s.count(a)>=1,a[:80];s=s.replace(a,b)
R('<script src="core.js"></script>','<script src="core.js"></script><script src="narda.js"></script>')
i=s.index("fetch('kid.json')");j=s.index("mesh.castShadow=mesh.receiveShadow=true",i)
s=s[:i]+"""fetch('narda.json').then(r=>r.json()).then(async N=>{P=window.P=new KidPlayer(N.K,WORLD);Sk=window.Sk=new NardaHero(N);geo=new T3.BufferGeometry();geo.setAttribute('position',new T3.BufferAttribute(Sk.pos,3).setUsage(T3.DynamicDrawUsage));geo.setAttribute('normal',new T3.BufferAttribute(Sk.nor,3).setUsage(T3.DynamicDrawUsage));geo.setAttribute('uv',new T3.BufferAttribute(Sk.uv,2));geo.setIndex(new T3.BufferAttribute(Sk.T,1));const TL=new T3.TextureLoader(),tx=async(u,c)=>{const t=await TL.loadAsync(u);t.wrapS=t.wrapT=T3.RepeatWrapping;if(c)t.encoding=T3.sRGBEncoding;t.anisotropy=4;return t};const[a,n,p,sl]=await Promise.all([tx('a.png',1),tx('n.png',0),tx('p.png',1),tx('s.png',1)]);const plain=/clay/.test(location.search),mt=(m,x)=>new T3.MeshStandardMaterial(plain?{color:'#9a9a9a',roughness:.75,side:T3.DoubleSide}:{map:m,roughness:.85,side:T3.DoubleSide,...x}),ms=[mt(a,{normalMap:n}),mt(p),mt(p),mt(sl)];N.grp.forEach((g,k)=>geo.addGroup(g[0],g[1],k));mesh=window.nm=new T3.Mesh(geo,ms);for(const o of[...SL,...BD])o.scale.set(0,0,0);"""+s[j:]
s=s.replace("window.setup=c=>{P.reset();","window.setup=c=>{P.reset();Sk.skirt.reset();")
open('site/film.html','w').write(s)
s=open('site/film.html').read()
s=s.replace("Sk.run(P.B);","Sk.run(P.B,dt,(x,y,z)=>P.gz(x,y,z));").replace("SL.forEach((s,i)=>{","0&&SL.forEach((s,i)=>{").replace("put(BD[0],t1,pull);put(BD[1],t2,pull);","").replace("s.visible=!P.hold","s.visible=false").replace("$('play').textContent='Could not load, reload the page'","console.error('LOAD '+e.stack)")
open('site/film.html','w').write(s)
s=open('site/film.html').read()
s=s.replace("window.shoot2=","window.camAt=(a,z,d,cx,cy)=>{cx=cx||0;cy=cy||0;a*=Math.PI/180;cam2.aspect=innerWidth/innerHeight;cam2.fov=30;cam2.updateProjectionMatrix();cam2.position.set(cx+Math.sin(a)*d,cy-Math.cos(a)*d,z+d*.08);cam2.up.set(0,0,1);cam2.lookAt(cx,cy,z);sun.position.set(cx+Math.sin(a-.6)*500,cy-Math.cos(a-.6)*500,700);sun.target.position.set(cx,cy,60);sun.target.updateMatrixWorld();R.render(S,cam2)};window.shoot2=")
open('site/film.html','w').write(s)

# warm start: the springs of arms and skirt settle before the first picture
s=open('site/film.html').read()
s=s.replace("window.camAt=","{const s0=window.setup;window.setup=c=>{s0(c);for(let i=0;i<150;i++)stepGame(1/60,{mx:0,my:0,yaw:0,pitch:-7})}}window.camAt=",1)
open('site/film.html','w').write(s)
