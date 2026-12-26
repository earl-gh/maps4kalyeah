import shutil
for f in('core.js','narda.js','drape.js','berry.js','three.min.js','p.png','pouch.png','pouch_n.png','s.png','sn.png','clips_nf.js','berry0.json','berry1.json','berry_c.png','berry_e.png','berry_i.png','berry_n.png'):shutil.copy(('../nrd/site/' if not(f=='clips_nf.js' or f.startswith('berry') and f!='berry.js') else '../jum/site/')+f,'site/'+f)
s=open('../nrd/site/film.html').read()
def R(a,b,n=1):
    global s
    assert s.count(a)>=1,a[:90];s=s.replace(a,b)
R('<script src="narda.js"></script>','<script src="narda.js"></script><script src="inggo.js"></script>');R("fetch('narda.json')","fetch('inggo.json')");R("new NardaHero(N).fine('nar')","new InggoHero(N).fine('ing')")
i=s.index("ms=[mt(a,{normalMap:n");j=s.index("const FU=",i);s=s[:i]+"ms=[mt(a,{normalMap:n,roughnessMap:rr,roughness:1}),mt(p),mt(po,{normalMap:pon,roughness:.92}),mt(sl,{normalMap:sn,roughness:.72}),mt(hc,{normalMap:hn,roughness:.68})];"+s[j:]
R('ms[9]','ms[4]');R("of['lens','glass','tips','pads']","of[]");R("vec3(.13,.095,.075)","vec3(.075,.045,.03)");R("(z-34)/6","(z-43)/4")
R('geo=new T3.BufferGeometry();','geo=window.geo=new T3.BufferGeometry();');open('site/film.html','w').write(s)
shutil.copy('drape.js','site/drape.js');shutil.copy('inggo.js','site/inggo.js')
# goggles: the real glass of Narda's glasses, with the light blue of his sheet. The same window lights slide over it, it is a mirror at a flat angle, and it throws no shadow
s=open('site/film.html').read()
R("float a=clamp(.10+f*.8+","float a=clamp(GA+f*.8+");R("w*(.42+.22*u.y)*sky","w*(.27+.16*u.y)*sky");R("vec3(1.),clamp(w*1.2,0.,1.)","vec3(.86,.96,1.),clamp(w*.9,0.,1.)");R("mix(vec3(.62,.78,.92),vec3(.92,.97,1.),ed*.5)","mix(GC,vec3(.80,.95,1.),ed*.4)")
R("fragmentShader:`varying vec3 n,p;varying vec2 u;void main(){vec3 v=","fragmentShader:`#define GA .42\n#define GC vec3(.26,.70,.88)\nvarying vec3 n,p;varying vec2 u;void main(){vec3 v=")
R("void main(){u=uv;n=normalize(mat3(modelMatrix)*normal)","attribute vec2 lu;void main(){u=lu;n=normalize(mat3(modelMatrix)*normal)")
R("for(const nq of[]){","""{const V=Sk.V0||Sk.V,lu=new Float32Array(Sk.n*2),I=Array.from(geo.index.array),g=geo.groups[0],A=[],L=[],is=i=>N.part[i]=='lens',X=[1e9,-1e9,1e9,-1e9];for(let i=0;i<N.part.length;i++)if(is(i)){const x=Math.abs(V[i*3]),z=V[i*3+2];X[0]=Math.min(X[0],x);X[1]=Math.max(X[1],x);X[2]=Math.min(X[2],z);X[3]=Math.max(X[3],z)}for(let i=0;i<N.part.length;i++)if(is(i)){lu[i*2]=(Math.abs(V[i*3])-X[0])/(X[1]-X[0]);lu[i*2+1]=(V[i*3+2]-X[2])/(X[3]-X[2])}
for(const q of[1,-1]){const J=[],m=[0,0,0];for(let i=0;i<N.part.length;i++)if(is(i)&&V[i*3]*q>0){J.push(i);for(let c=0;c<3;c++)m[c]+=Sk.N0[i*3+c]}const l=Math.hypot(...m);for(const i of J){const e=m.map((v,c)=>v/l*.86+Sk.N0[i*3+c]*.14),k=Math.hypot(...e);for(let c=0;c<3;c++)Sk.N0[i*3+c]=e[c]/k}}
geo.setAttribute('lu',new T3.BufferAttribute(lu,2));for(let t=g.start;t<g.start+g.count;t+=3)(is(I[t])&&is(I[t+1])&&is(I[t+2])?L:A).push(I[t],I[t+1],I[t+2]);window.lensN=L.length/3;[...A,...L].forEach((v,k)=>I[g.start+k]=v);geo.setIndex(new T3.BufferAttribute(new Uint32Array(I),1));g.count=A.length;const g2=new T3.BufferGeometry();for(const q in geo.attributes)g2.setAttribute(q,geo.attributes[q]);g2.setIndex(geo.index);g2.setDrawRange(g.start+A.length,L.length);const lm=new T3.Mesh(g2,glassMat());lm.frustumCulled=false;lm.castShadow=false;mesh.add(lm)}for(const nq of[]){""")
open('site/film.html','w').write(s)
