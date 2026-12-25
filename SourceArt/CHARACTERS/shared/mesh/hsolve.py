# every finger placed by contact, not by one curl number. Fingers first: pads on the palm. Then the thumb: pad on its target, nail away from it, nothing cut
import json,sys
import numpy as np
from scipy.optimize import least_squares
import hpose as H,hsdf as S
from hsdf import FN,nz
import haudit as A
RD=A.RAD
def cpt(g,f,x,t):a,b,u=g[f][x];return a+(b-a)*t
def sample(g,f,x,n=5):return [(cpt(g,f,x,t),np.interp(t,[0,1],RD[f][x])) for t in np.linspace(.1,1,n)]
def cut(P,r,g,f,x):
    a,b,_=g[f][x];t=np.clip((P-a)@(b-a)/((b-a)@(b-a)),0,1);return np.linalg.norm(P-a-t*(b-a))-r-np.interp(t,[0,1],RD[f][x])
def fingers(goal,cup,palm=True,tight=.0):
    # goal: joints wanted. The solver moves them only as far as contact needs it
    x0=np.array([goal[f] for f in FN],float).ravel();lo=np.tile([-12,0,0,-10],4).astype(float);hi=np.tile([92,112,80,10],4).astype(float);x0=np.clip(x0,lo+.1,hi-.1);tp={'index':[1.,.1],'middle':[1,0],'ring':[1,0],'pinky':[1,0]}
    def cost(x):
        p={f:list(x[i*4:i*4+4]) for i,f in enumerate(FN)};p['thumb']=[23.5,40.6,0,0,0];p['cup']=cup;g=A.segs(H.fk(p));o=[]
        for i,f in enumerate(FN):
            q=np.array([c for c,r in sample(g,f,2)]);r=np.array([r for c,r in sample(g,f,2)]);s=S.palm(q)-r;o+=list(3*np.minimum(s+.05,0))
            q=np.array([c for c,r in sample(g,f,1)]);r=np.array([r for c,r in sample(g,f,1)]);s1=S.palm(q)-r;o+=list(2*np.minimum(s1+.05,0))
            if palm:o.append(1.5*max(s.min()-.02,0))
            if i<3:
                for k in range(3):
                    for l in range(3):
                        if k==l==0:continue
                        for c,r in sample(g,f,k,3):o.append(2.5*min(cut(c,r,g,FN[i+1],l)+.10,0))
        o+=list(.012*(x-x0)*np.tile([1,1,1,2.],4));return np.array(o)
    r=least_squares(cost,x0,bounds=(lo,hi),max_nfev=60,diff_step=1e-3);x=r.x;return {f:list(x[i*4:i*4+4]) for i,f in enumerate(FN)}
def thumb(p,tg,x0,side=None,w=1.,to=None):
    """tg: list of (finger, bone, share): the pad lies on the middle of these. side: the way the thumb pad must look, None: straight at the bone"""
    g0=A.segs(H.fk({**p,'thumb':[23.5,40.6,0,0,0]}));c=np.mean([cpt(g0,f,b,t) for f,b,t in tg],0);n=nz(np.array(side,float)) if side is not None else None
    rr=np.mean([np.interp(t,[0,1],RD[f][b]) for f,b,t in tg]);L_=H.LIM;lo,hi=[np.array([L_[k][i] for k in('lift','side','roll','tm','ti')],float) for i in(0,1)];hi=hi-[1,1,0,2,5];x0=np.clip(np.array(x0,float),lo+.1,hi-.1);rng=np.array([60,45,50,55,70.])
    def cost(x):
        g=A.segs(H.fk({**p,'thumb':list(x)}));a,b,u=g['thumb'][2];pad=-u;q=a+(b-a)*.50+pad*.62;s=n if n is not None else nz(c-q);o=list(1.6*w*(q-(c-s*rr*.95)))+list(1.1*w*(pad-s))+([] if to is None else list(1.7*(nz(b-a)-nz(np.array(to,float)))))
        for k in(0,1,2):
            for cc,r in sample(g,'thumb',k,5):
                if k==0 and True:
                    for f in FN:
                        for l in(1,2):o.append(3*min(cut(cc,r,g,f,l)+.06,0))
                    continue
                for f in FN:
                    for l in(0,1,2):o.append(4*min(cut(cc,r,g,f,l)+.06,0))
            if k==2:
                Q=np.array([cc for cc,r in sample(g,'thumb',k,5)]);o+=list(3*np.minimum(S.palm(Q)-.6,0))
        o+=list(.10*(x-x0)/rng*4);o.append(.05*(x[2]-np.clip(-(.35*(x[0]-23.5)+.22*(40.6-x[1])),-23,6)));o.append(.02*max(x[4]-1.6*max(x[3],0)-28,0));return np.array(o)
    best=None
    rg=np.random.default_rng(3);st=[x0]+[lo+(hi-lo)*rg.random(5) for _ in range(160)];st=sorted(st,key=lambda t:(cost(t)**2).sum())[:6]+[x0]
    for t0 in st:
        r=least_squares(cost,np.clip(np.array(t0,float),lo+.1,hi-.1),bounds=(lo,hi),max_nfev=40,diff_step=1e-3)
        if best is None or r.cost<best.cost:best=r
    return list(best.x),best.cost
def rnd(p):return {k:np.round(v,1).tolist() for k,v in p.items()}
GOAL=dict(
 # name: finger joints [knuckle, middle, end, sideways], cup of ring and little side, do pads reach the palm, thumb: targets, start, way of the pad, way of the bone
 fist=(([84,106,70,1],[88,108,72,0],[90,108,72,-1],[90,104,68,-2]),[7,14],True,[('index',1,.8),('middle',1,.75),('middle',1,.75)],[52,20,-16,30,50],[-.5,-.15,.8],[.25,-.92,-.15]),
 # running: a loose fist round a small egg, the thumb lies bent on the pointing finger
 run=(([46,72,44,1],[54,80,48,0],[60,84,50,-1],[62,80,48,-2]),[5,10],False,[('index',1,.95)],[44,16,-14,14,34],[-.55,-.2,.8],[.40,-.85,-.30]),
 # pinch: thumb pad against the side of the bent pointing finger, holds the pouch of the slingshot
 draw=(([52,62,34,0],[56,72,42,0],[60,78,46,-1],[62,76,46,-2]),[4,8],False,[('index',2,.55)],[48,16,-14,18,30],[-.75,-.45,.45],[.45,-.75,-.45]),
)
# hands that touch nothing: every finger set on its own. Index leads, little finger follows; no two fingers alike
FREE=dict(
 rest=dict(index=[16,27,16,3],middle=[26,36,22,.5],ring=[33,41,25,-2],pinky=[36,40,24,-6],thumb=[27,33,-4,6,14],cup=[2,5]),
 ready=dict(index=[22,42,24,5],middle=[34,50,30,1],ring=[41,54,32,-3],pinky=[42,48,28,-9],thumb=[36,36,-7,10,20],cup=[3,7]),
 open=dict(index=[2,16,8,9],middle=[8,20,11,1],ring=[12,24,13,-6],pinky=[10,24,13,-15],thumb=[24,52,1,2,4],cup=[0,1]),
 air=dict(index=[10,24,13,7],middle=[18,31,18,1],ring=[25,36,21,-4],pinky=[25,34,19,-11],thumb=[28,46,-1,5,10],cup=[1,3]),
 brace=dict(index=[-14,14,9,10],middle=[-10,16,10,1],ring=[-9,17,10,-7],pinky=[-10,18,10,-17],thumb=[12,56,3,2,4],cup=[0,0]),
 stop=dict(index=[34,58,36,2],middle=[46,68,42,0],ring=[54,74,46,-1],pinky=[56,70,43,-3],thumb=[40,28,-10,16,28],cup=[5,10]),
)
def job(n):
    g,cup,palm,tg,x0,side,to=GOAL[n];G=dict(zip(FN,g));p=fingers(G,cup,palm=palm);p['cup']=cup
    p['thumb'],c=thumb(p,tg,x0,side=side,to=to);return n,rnd(p),c
if __name__=='__main__':
    from multiprocessing import Pool
    D=json.load(open('poses.json'));ns=sys.argv[1:] or list(GOAL)
    with Pool(4) as q:
        for n,p,c in q.imap(job,ns):D[n]=p;print(n,round(c,2),p)
    if len(sys.argv)<2:D.update({k:v for k,v in FREE.items()})
    json.dump(D,open('poses.json','w'))
