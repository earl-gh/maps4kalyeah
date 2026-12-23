import sys;sys.path[:0]=['/opt/kalyeah-hero-study/narda/work']
from rig import *
S='r'
def fix_twist(p,q=S):
    return p
def elbow(p,deg,q=S):
    P=p.pos('lowerarm_'+q);d=P-p.pos('upperarm_'+q);d/=np.linalg.norm(d);b=np.cross(d,p.R('upperarm_'+q)@REST[IX['upperarm_'+q]][:3,:3].T@POLE['upperarm_'+q]);b/=np.linalg.norm(b);p.turn('lowerarm_'+q,rot(b,-deg));return p
def raise_(p,deg,q=S,share=.33):
    """arm out to the side, collarbone takes a third"""
    s=1 if q=='l' else -1
    for n,k in(('clavicle_'+q,share),('upperarm_'+q,1-share)):p.turn(n,rot((0,1,0),-s*deg*k))
    return p
def fwd(p,deg,q=S,share=.25):
    for n,k in(('clavicle_'+q,share),('upperarm_'+q,1-share)):p.turn(n,rot((1,0,0),-deg*k) if n[0]=='u' else rot((0,0,1),(1 if q=='r' else -1)*deg*k*.6))
    return p
def twist(p,deg,q=S):
    d=p.pos('hand_'+q)-p.pos('lowerarm_'+q)
    for n,k in(('lowerarm_twist_02_'+q,.33),('lowerarm_twist_01_'+q,.66),('hand_'+q,1.)):p.turn(n,rot(d,deg*k))
    return p
POSES={'rest':lambda p:p,'elbow 60':lambda p:elbow(p,60),'elbow 100':lambda p:elbow(p,100),'elbow 130':lambda p:elbow(p,130),'arm up':lambda p:raise_(p,95),'arm forward':lambda p:fwd(p,95),'aim':lambda p:elbow(fwd(p,80),70),'wrist turn 80':lambda p:twist(p,80)}
