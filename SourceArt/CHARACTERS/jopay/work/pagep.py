import shutil
for f in('core.js','narda.js','drape.js','berry.js','three.min.js','p.png','pouch.png','pouch_n.png','s.png','sn.png','clips_nf.js','berry0.json','berry1.json','berry_c.png','berry_e.png','berry_i.png','berry_n.png'):shutil.copy(('../nrd/site/' if not(f=='clips_nf.js' or f.startswith('berry') and f!='berry.js') else '../jum/site/')+f,'site/'+f)
s=open('../nrd/site/film.html').read()
def R(a,b):
    global s
    assert s.count(a)>=1,a[:90];s=s.replace(a,b)
R('<script src="narda.js"></script>','<script src="narda.js"></script><script src="jopay.js"></script>');R("fetch('narda.json')","fetch('jopay.json')");R("new NardaHero(N).fine('nar')","new JopayHero(N).fine('jop')")
i=s.index("ms=[mt(a,{normalMap:n");j=s.index("const FU=",i);s=s[:i]+"bc=await tx('b.png',1),bn=await tx('bn.png',0),br=await tx('br.png',0),ms=[mt(a,{normalMap:n,roughnessMap:rr,roughness:1}),mt(p),mt(po,{normalMap:pon,roughness:.92}),mt(sl,{normalMap:sn,roughness:.72}),mt(hc,{normalMap:hn,roughness:.62}),mt(bc,{normalMap:bn,roughnessMap:br,roughness:1})];"+s[j:]
R('ms[9]','ms[4]');R("of['lens','glass','tips','pads']","of[]");R("vec3(.13,.095,.075)","vec3(.05,.047,.046)");R("(z-34)/6","(z-43)/4")
R('geo=new T3.BufferGeometry();','geo=window.geo=new T3.BufferGeometry();');open('site/film.html','w').write(s)
for f in('drape.js','jopay.js'):shutil.copy(f,'site/'+f)
