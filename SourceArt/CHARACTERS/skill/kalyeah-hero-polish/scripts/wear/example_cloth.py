"""worked example, one tube of cloth on a plain round form. python3 example_cloth.py OUT [jersey|plain|denim|ribbed]. On a hero: form() from cuts through his body, one drape for trunk, sleeve or leg"""
import sys;from wearkit import *
f=sys.argv[2] if len(sys.argv)>2 else 'jersey';ease,flare,z1=dict(jersey=(1.16,0,6),plain=(1.06,.50,0),denim=(1.16,0,10),ribbed=(1.08,.0,4))[f];p=Wear(seed=3)
B=form([(44,10.4,7.6,0),(34,11,8,0),(18,11.6,8.6,0),(-5,10.6,7.8,0)]);G=drape(B,40,z1,f,ease=ease,flare=flare);
if f=='jersey':G=clear(pull(G,(10.5,-3,37),(-4,-8,18),depth=.6,n=5,reach=22),B)          # pulled from under the left arm to the other hip
if f=='denim':G=clear(squash(G,(0,-9,22),depth=.7,tall=9),B)                              # sits in folds where the leg bends
p.cloth(f,G,f,B)
t=np.linspace(0,2*np.pi,33);z=np.linspace(41.5,-4,12);a,b,_=B(z);F=np.stack([a[:,None]*np.cos(t),b[:,None]*np.sin(t),np.repeat(z[:,None],33,1)],-1);p.add('form',np.concatenate([np.repeat(F[:1].mean(1,keepdims=True),33,1),F,np.repeat(F[-1:].mean(1,keepdims=True),33,1)]),'skin',base=(150,150,150),density=.3);p.save(sys.argv[1])
