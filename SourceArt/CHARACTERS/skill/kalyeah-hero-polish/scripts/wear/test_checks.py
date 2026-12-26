"""do the checks still find faults? Good ones must give an empty list, planted faults must be named. python3 test_checks.py a|b|c , run the three at the same time"""
import sys;from wearkit import *
s=Skull.egg((0,0,146),(8.6,9.8,10.8));w=sys.argv[1]
def go(f):
    p=Wear(seed=5);hair(p,s,'crop');f(p);p.pack();p.mesh();p.dens=20;return p.hair_check()
def only(p,ok):n={l['name'] for l in p.locks if ok(l)};p.G=[q for q in p.G if not q['name'].startswith('lock') or q['name'] in n];p.locks=[l for l in p.locks if l['name'] in n]
def scales(p):
    only(p,lambda l:0);r=np.random.default_rng(1)
    for i in range(60):
        d=way(r.uniform(-180,180),r.uniform(10,85));C=np.array(flow(s,d,V(0,0,-1),6.,1.));p.add(f'lock{i}',lock(C,1.6,s=s),'hair',center=s.c);p.locks.append(dict(C=even(C,12)[0],w=1.6,L=6.,size='stream',name=f'lock{i}'))
def fl(p):p.locks[0]['C']=p.locks[0]['C']+s.out(p.locks[0]['C'])*2
if w=='a':print('good',go(lambda p:0));print('bare front',go(lambda p:only(p,lambda l:l['C'][len(l['C'])//2][1]>-3)))
if w=='b':print('scales',go(scales));print('floating root',go(fl))
if w=='c':
    B=form([(44,10.4,7.6,0),(34,11,8,0),(18,11.6,8.6,0),(-5,10.6,7.8,0)])
    G=drape(B,40,6,'jersey',ease=1.16);p=Wear(seed=3);p.cloth('jersey',G,'jersey',B);p.pack();p.mesh();print('good cloth',p.cloth_check('jersey',G,B,'jersey'))
    G=drape(B,40,6,'jersey',ease=1.16);G[10:20,10:20]*=[.8,.8,1];p=Wear(seed=3);p.cloth('jersey',G,'jersey',B);p.pack();p.mesh();print('cloth pushed into the body',p.cloth_check('jersey',G,B,'jersey'))
