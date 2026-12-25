import shutil
for f in('core.js','narda.js','drape.js','berry.js','three.min.js','p.png','pouch.png','pouch_n.png','s.png','sn.png','clips_nf.js'):shutil.copy('../nrd/site/'+f,'site/'+f)
s=open('../nrd/site/film.html').read()
def R(a,b,n=1):
    global s
    assert s.count(a)>=1,a[:90];s=s.replace(a,b)
R('<script src="narda.js"></script>','<script src="narda.js"></script><script src="jumong.js"></script>');R("fetch('narda.json')","fetch('jumong.json')");R("new NardaHero(N).fine('nar')","new JumongHero(N).fine('jum')")
R("rr=await tx('r.png',0)","rr=await tx('r.png',0),tw=await tx('t.png',1),twn=await tx('tn.png',0)")
i=s.index("ms=[mt(a,{normalMap:n");j=s.index("const FU=",i);s=s[:i]+"cot=(m,n)=>{/* cotton terry: no hard shine, light goes round the loops, and a pale fuzz at the edge of the shape */const q=mt(m,{normalMap:n,roughness:1});if(plain)return q;q.onBeforeCompile=h=>{h.fragmentShader=h.fragmentShader.replace('#include <lights_fragment_end>',`#include <lights_fragment_end>\nreflectedLight.directSpecular*=0.;reflectedLight.indirectSpecular*=.12;{float f=pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),2.6);reflectedLight.indirectDiffuse+=diffuseColor.rgb*f*.16;}`)};return q},ms=[mt(a,{normalMap:n,roughnessMap:rr,roughness:1}),cot(tw,twn),mt(p),mt(po,{normalMap:pon,roughness:.92}),mt(sl,{normalMap:sn,roughness:.72}),mt(hc,{normalMap:hn,roughness:.5})];"+s[j:]
R('ms[9]','ms[5]');R("of['lens','glass','tips','pads']","of[]");R("vec3(.13,.095,.075)","vec3(.045,.04,.042)");R("(z-34)/6","(z-46)/4")
R('geo=new T3.BufferGeometry();','geo=window.geo=new T3.BufferGeometry();');open('site/film.html','w').write(s)
