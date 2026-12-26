import shutil
for f in('core.js','narda.js','drape.js','berry.js','three.min.js','p.png','pouch.png','pouch_n.png','s.png','sn.png','clips_nf.js','berry0.json','berry1.json','berry_c.png','berry_e.png','berry_i.png','berry_n.png'):shutil.copy(('../nrd/site/' if not(f=='clips_nf.js' or f.startswith('berry') and f!='berry.js') else '../jum/site/')+f,'site/'+f)
s=open('../nrd/site/film.html').read()
def R(a,b):
    global s
    assert s.count(a)>=1,a[:90];s=s.replace(a,b)
R('<script src="narda.js"></script>','<script src="narda.js"></script><script src="jopay.js"></script>');R("fetch('narda.json')","fetch('jopay.json')");R("new NardaHero(N).fine('nar')","new JopayHero(N).fine('jop')")
i=s.index("ms=[mt(a,{normalMap:n");j=s.index("const FU=",i);s=s[:i]+"bc=await tx('b.png',1),bn=await tx('bn.png',0),br=await tx('br.png',0),ms=[mt(a,{normalMap:n,roughnessMap:rr,roughness:1}),mt(p),mt(po,{normalMap:pon,roughness:.92}),mt(sl,{normalMap:sn,roughness:.72}),mt(hc,{normalMap:hn,roughness:.62}),mt(bc,{normalMap:bn,roughnessMap:br,roughness:1,vertexColors:true,alphaTest:.1,side:T3.FrontSide})];"+s[j:]
R('ms[9]','ms[4]');R("of['lens','glass','tips','pads']","of[]");R("vec3(.13,.095,.075)","vec3(.05,.047,.046)");R("(z-34)/6","(z-43)/4")
R("geo.setIndex(new T3.BufferAttribute(Sk.DP.T,1))","{const f=new Float32Array(Uint8Array.from(atob(N.fur),c=>c.charCodeAt(0)).buffer),c=new Float32Array(Sk.n*4).fill(1);c.set(f,N.cb.o*4);geo.setAttribute('color',new T3.BufferAttribute(c,4));window.FURN=[N.cb.o,f]}geo.setIndex(new T3.BufferAttribute(Sk.DP.T,1))");R("geo.setAttribute('ns',","for(let i=0;i<FURN[1].length/4;i++)if(FURN[1][i*4+3]<50&&FURN[1][i*4+3]!=1)a[FURN[0]+i]=1;geo.setAttribute('ns',")
R('geo=new T3.BufferGeometry();','geo=window.geo=new T3.BufferGeometry();');open('site/film.html','w').write(s)
for f in('drape.js','jopay.js'):shutil.copy(f,'site/'+f)

s=open('site/core.js').read();a='c=j==2?X(v[21],0,8)';assert s.count(a)==1;open('site/core.js','w').write(s.replace(a,'c=D.stiff?0:j==2?X(v[21],0,8)'))      # her palm is one stiff plate
