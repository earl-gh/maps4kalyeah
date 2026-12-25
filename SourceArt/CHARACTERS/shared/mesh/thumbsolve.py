# the thumb of a half closed hand: rests on the side of the pointing finger, never inside a finger, all joints inside real limits
import json,sys
import numpy as np
from scipy.optimize import least_squares
import hpose as H,hsdf as S,haudit as A
from hsdf import FN,nz
PO=json.load(open('poses.json'));LO=np.array([8,-4,-21,2,4.]);HI=np.array([56,50,0,40,58.])
def terms(n,x):
    p=dict(PO[n],thumb=list(x));g=A.segs(H.fk(p));o=[];gap=[];pd=0
    for f in FN:
        for a in range(3):
            for b in(1,2):
                d,s,t=A.segseg(*g[f][a][:2],*g['thumb'][b][:2]);k=np.interp(s,[0,1],A.RAD[f][a])+np.interp(t,[0,1],A.RAD['thumb'][b])-d;o.append(5*max(k-.02,0))
                if b==2 and f in('index','middle') and a>0:
                    q=g[f][a][0]+s*(g[f][a][1]-g[f][a][0]);u=g['thumb'][2][0]+t*(g['thumb'][2][1]-g['thumb'][2][0]);gap.append((-k,-(nz(q-u)@g['thumb'][2][2])))
    m=min(gap);o.append(1.6*max(m[0],0));o.append(.8*(1-m[1]))                      # touches, and with the pad
    c=np.array([40,20,-6-.22*x[0],14,26.]);o+=list((x-c)/np.array([26,24,9,20,26.])*.32);return np.array(o),m
if __name__=='__main__':
    r=np.random.default_rng(1)
    for n in sys.argv[1].split(','):
        X=[r.uniform(LO,HI) for _ in range(120)]+[np.clip(np.array(PO[n]['thumb'],float),LO+.1,HI-.1)];X.sort(key=lambda x:(terms(n,x)[0]**2).sum());B=min((least_squares(lambda x:terms(n,x)[0],x,bounds=(LO,HI),diff_step=.004,max_nfev=60) for x in X[:6]),key=lambda q:q.cost)
        o,m=terms(n,B.x);print(n,B.x.round(1).tolist(),'cost',round(B.cost,3),'gap',round(m[0],2),'pad faces the finger',round(m[1],2),flush=True);json.dump(B.x.round(1).tolist(),open('_t_'+n+'.json','w'))
