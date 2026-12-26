"""worked example, hair on a plain egg. python3 example_hair.py OUT [crop|swept|spiky|bob|long]. On a hero: Skull.of(points of his scalp, middle of the head) and hair lines traced from the sheet"""
import sys;from wearkit import *
st=sys.argv[2] if len(sys.argv)>2 else 'crop';s=Skull.egg((0,0,146),(8.6,9.8,10.8));p=Wear(seed=5)
u=np.linspace(-90,90,15);p.add('egg',np.array([s.at(way(np.linspace(0,360,25),e)) for e in u]),'skin',density=.4)
hair(p,s,st,part=(28,40) if st in("swept","bob","long") else None,color=dict(crop=(46,42,42),swept=(46,42,42),spiky=(61,35,24),bob=(71,51,37),long=(71,51,37))[st]);p.save(sys.argv[1])
