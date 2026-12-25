# Puts a connected hero into the gray film world. Run: python3 page_any.py film.html site_folder [plain]
# site_folder needs core.js, hero.js, hero.json, three.min.js and a.png (the color map). "plain" draws the hero gray, to judge form and bends
import sys
s=open(sys.argv[1]).read();site=sys.argv[2];plain='plain' in sys.argv
def R(a,b,n=1):
    global s
    assert s.count(a)>=1,('page changed, look for',a[:80]);s=s.replace(a,b)
R('<script src="core.js"></script>','<script src="core.js"></script><script src="hero.js"></script>')
i=s.index("fetch('kid.json')");j=s.index("mesh.castShadow=mesh.receiveShadow=true",i)
mat="color:'#a7abb0',roughness:.8" if plain else "map:tx,roughness:.85"
s=s[:i]+"""Promise.all([fetch('hero.json').then(r=>r.json()),new Promise((y,n)=>new T3.TextureLoader().load('a.png',y,undefined,n))]).then(([N,tx])=>{tx.encoding=T3.sRGBEncoding;tx.anisotropy=8;P=window.P=new KidPlayer(N.K,WORLD);Sk=window.Sk=new AnyHero(N);geo=new T3.BufferGeometry();geo.setAttribute('position',new T3.BufferAttribute(Sk.pos,3).setUsage(T3.DynamicDrawUsage));geo.setAttribute('normal',new T3.BufferAttribute(Sk.nor,3).setUsage(T3.DynamicDrawUsage));geo.setAttribute('uv',new T3.BufferAttribute(Sk.uv,2));geo.setIndex(new T3.BufferAttribute(Sk.T,1));N.grp.forEach((g,k)=>geo.addGroup(g[0],g[1],k));mesh=new T3.Mesh(geo,N.grp.map((g,k)=>new T3.MeshStandardMaterial(g[2]=='body'?{"""+mat+""",side:T3.DoubleSide}:{color:'#8a6a42',roughness:.9})));for(const o of[...SL,...BD])o.scale.set(0,0,0);"""+s[j:]
R("Sk.run(P.B);","Sk.run(P.B,dt,(x,y,z)=>P.gz(x,y,z));")
R("SL.forEach((s,i)=>{","0&&SL.forEach((s,i)=>{");R("put(BD[0],t1,pull);put(BD[1],t2,pull);","");R("s.visible=!P.hold","s.visible=false");R("$('play').textContent='Could not load, reload the page'","console.error('LOAD '+e.stack)")
# close camera for checks, and a warm start so the springs settle before the first picture
R("window.shoot2=","window.R_=R;window.camAt=(a,z,d,cx,cy)=>{a*=Math.PI/180;cam2.aspect=innerWidth/innerHeight;cam2.fov=30;cam2.updateProjectionMatrix();cam2.position.set(cx+Math.sin(a)*d,cy-Math.cos(a)*d,z+d*.08);cam2.up.set(0,0,1);cam2.lookAt(cx,cy,z);R.render(S,cam2)};{const s0=window.setup;window.setup=c=>{s0(c);Sk.reset();for(let i=0;i<150;i++)stepGame(1/60,{mx:0,my:0,yaw:0,pitch:-7})}}window.shoot2=")
open(site+'/film.html','w').write(s);print('page ready in',site)
