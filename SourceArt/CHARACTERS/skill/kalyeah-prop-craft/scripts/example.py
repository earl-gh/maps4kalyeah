"""worked example, a hand made fly swatter handle: carved wood, wound rubber grip with a tie, red leather flap, cord loop.  python3 example.py OUT"""
import sys;from propkit import *
rng=np.random.default_rng(4);p=Prop(seed=4)
C=line([(0,0,-6),(.12,.05,-2),(-.10,0,3),(.10,-.05,8),(0,0,11)],.8);r=np.interp(C[:,2],[-6,-5,-1,3,8,11],[.82,1.0,.92,1.04,.88,.74])
p.add('stick',sweep(C,carved(24,8,1.15,1.0,rng),scale=r),'wood')
p.add('wind',coil(C,1.22,1.10,5.2,.62,ra=.34,rb=.12,at=.34),'rubber')
k=V(.25,-1.30,1.55);p.add('knot',knot(k,V(1,0,0),V(0,0,1),V(0,-1,0)),'rubber').add('tail1',tail(k,(.9,0,-.55),(0,-1,0),1.5),'rubber').add('tail2',tail(k,(-.75,0,-.7),(0,-1,0),1.1),'rubber')
F=line([(0,-.95,8.6),(0,-1.05,9.6),(0,-.7,10.9),(0,.0,11.35),(0,.75,10.9),(0,1.0,9.6),(0,.92,8.6)],.45);p.add('flap',band(F,.80,.09,nz(F-V(0,0,9.2))),'leather',density=1.3)
T=C[:5];p.add('tie',coil(C,.98,1.12,2.1,.34,ra=.11,rb=.11,at=.885),'cord')
p.save(sys.argv[1])
