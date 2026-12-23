from jt import *
import pickle,sys
B1=pickle.load(open('b1.pkl','rb'));V,W=B1['V'],B1['W'];FN=[*B1['keepA'],*B1['AF']];FO=[tuple(t) for t in B1['arm']]
E_,S,H=[REST[IX[b]][:3,3] for b in('lowerarm_r','upperarm_r','hand_r')];du=(E_-S)/np.linalg.norm(E_-S);dl=(H-E_)/np.linalg.norm(H-E_);bk=np.array([0,1.,0]);bk-=du*(bk@du);bk/=np.linalg.norm(bk)
rows=B1['armrows'];R=np.array(rows[1:-1]);X=V[R]
hu=(X-E_)@du/cm;hl=(X-E_)@dl/cm;s=np.where((hu+hl)<0,hu,hl);o=np.clip((X-E_)@bk/cm/3.1,-1,1.6)
UP=[(.12,'upperarm_twist_01_r'),(.5,'upperarm_twist_02_r'),(.85,'upperarm_r')];LO=[(.15,'lowerarm_r'),(.45,'lowerarm_twist_02_r'),(.8,'lowerarm_twist_01_r')]
def part(t,ps):
    w=np.zeros((*t.shape,NB));c=[a for a,_ in ps]
    for j,(a,b) in enumerate(ps):w[...,IX[b]]=np.interp(t,c,np.eye(3)[j])
    return w
wu=part(1+hu*cm/np.linalg.norm(E_-S),UP);wl=part(hl*cm/np.linalg.norm(H-E_),LO)
print('old share of the forearm at the kept rings',[W[rows[k]][:,[IX[b] for b in BN if b.startswith('lowerarm') and b.endswith('_r')]+[IX['hand_r']]].sum(1).round(2) for k in(0,-1)])
far=np.array([0]*(len(R)-1)+[.5])[:,None,None]
def make(c0,c1,w0,w1):
    m=np.clip((s-(c0+c1*o))/np.maximum(w0+w1*o,.2)+.5,0,1);m=m*m*(3-2*m);Q=W.copy();N=wu*(1-m[...,None])+wl*m[...,None];Q[R]=N*(1-far)+W[R]*far;return Q
def score(Q,F=FN):
    t=0
    for d in(60,100,130):
        r=joint(V,F,Q,d);t+=abs(r['volume'])/14+abs(r['tip']-108)/6+max(0,60-r['crush'])/20+max(0,r['sharp']-35)/12+max(0,25-r['crush'])/10+r['cuts']/6
    return t
def obj(a):return score(make(*a))
show=lambda n,F,Q:[print(f'{n:22s}{d:4d} deg: volume {r["volume"]:6.1f}%  elbow point {r["tip"]:4.0f}%  sharpest edge {r["sharp"]:4.0f} deg  most crushed face {r["crush"]:3.0f}%  faces cutting {r["cuts"]:3d}') for d in(60,100,130) for r in[joint(V,F,Q,d)]]
if __name__=='__main__':
    show('old',FO,W);show('new rows, old weights',FN,W);show('BROKEN hard',FN,make(0,0,.2,0));show('BROKEN rubber',FN,make(0,0,14,0));Q=W.copy();Q[R]=.5*wu+.5*wl;show('BROKEN half',FN,Q)
    for near in(4.5,6,8):r=joint(V,FO,W,100,near=near);print('settings check reach',near,{k:round(v,1) for k,v in r.items()})
    from scipy.optimize import differential_evolution as DE
    g=DE(obj,[(-2.5,2.5),(-2.5,2.5),(.5,6),(-2,3)],maxiter=14,popsize=8,seed=1,workers=4,updating='deferred',polish=False);print('best',g.x.round(2),round(g.fun,2),'old scores',round(score(W,FO),2),'new rows old weights',round(score(W),2))
    Q=make(*g.x);show('new',FN,Q);pickle.dump(Q,open('q1.pkl','wb'))
