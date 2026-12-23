from weights1 import *
from body import *
from scipy.optimize import differential_evolution as DE
import time,sys
def mk(a):
    c0,c1,c2,w0,w1,w2=a;c=c0+c1*o+c2*o*o;w=np.maximum(w0+w1*o+w2*o*o,.6);m=np.clip((s-c)/w+.5,0,1);m=m*m*(3-2*m);Q=W.copy();Q[R]=wu*(1-m[...,None])+wl*m[...,None];return Q
uu=np.unique(tris(FN));mp=np.full(len(V),-1);mp[uu]=range(len(uu));FA=[tuple(mp[list(f)]) for f in FN];VA=V[uu]
def ob(a):return loss(VA,FA,mk(a)[uu])
if __name__=='__main__':
    a_=[0,1,0,2,0,0];ob(a_);print('same answer',round(ob(a_),4),round(loss(V,FN,mk(a_)),4));t=time.time();ob(a_);print('one try',round(time.time()-t,3))
    best=None
    g=DE(ob,[(-2.5,4),(-2,4.5),(-1.5,2),(.3,7),(-2,5),(-2,3)],maxiter=24,popsize=8,seed=int(sys.argv[1]),workers=1,updating='deferred',polish=False,tol=1e-3)
    print('best',g.x.round(2),round(g.fun,2),'seconds',round(time.time()-t));tell('SOLID',V,FN,mk(g.x));show('SOLID',FN,mk(g.x));pickle.dump(mk(g.x),open(f'qr{sys.argv[1]}.pkl','wb'))
    print('old',round(loss(V,FO,W),2))
