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
