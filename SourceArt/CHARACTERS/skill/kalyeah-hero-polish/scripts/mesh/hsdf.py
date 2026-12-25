# the hand as a sculpted form in its own frame: x to the finger tips, y to the thumb side, z to the back of the hand. cm. One plan for both hands
import numpy as np
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
FN=['index','middle','ring','pinky']
K={'index':[7.15,1.88,-.10],'middle':[7.40,.12,.10],'ring':[6.98,-1.54,-.06],'pinky':[6.25,-2.95,-.45]}
# bone lengths: mean of three X-ray tables of real hands (PMC13526157), times .778 for a hand of 14.7 cm, .30 for the pad past the bone
LEN={'index':[3.12,1.77,1.64],'middle':[3.47,2.09,1.70],'ring':[3.26,2.00,1.74],'pinky':[2.51,1.40,1.60],'thumb':[3.43,2.33,2.10]}
SC={'index':1.0,'middle':1.03,'ring':.97,'pinky':.86,'thumb':1.0}
# resting bend at the three joints (bind pose), spread at the knuckle: plus is to the thumb
BEND={'index':[14,20,11],'middle':[17,23,12],'ring':[20,25,13],'pinky':[23,24,13]};SPR={'index':4.,'middle':.8,'ring':-3.,'pinky':-8.}
def rot(a,d):
    a=nz(np.array(a,float));t=np.radians(d);c,s=np.cos(t),np.sin(t);x,y,z=a;C=1-c
    return np.array([[c+x*x*C,x*y*C-z*s,x*z*C+y*s],[y*x*C+z*s,c+y*y*C,y*z*C-x*s],[z*x*C-y*s,z*y*C+x*s,c+z*z*C]])
J={};AX={};UP={}
for f in FN:
    # own hinge of every finger: square to its own direction, tipped so that the tips run together when the hand closes
    tip={'index':-5.,'middle':1.,'ring':6.5,'pinky':13.}[f];R=rot([0,0,1],SPR[f]);d=R@[1.,0,0];ax=rot(d,tip)@(R@[0,1.,0]);u=np.cross(d,ax);p=np.array(K[f]);P=[p];D=[]
    for i in range(3):d=rot(ax,BEND[f][i])@d;D.append(d);p=p+d*LEN[f][i];P.append(p)
    J[f]=np.array(P);AX[f]=ax;UP[f]=[nz(np.cross(d,ax)) for d in D]
t0=np.array([1.35,1.75,-.95]);td=[nz(np.array(v,float)) for v in([.70,.60,-.40],[.86,.36,-.37],[.93,.16,-.33])];P=[t0]
for i in range(3):P.append(P[-1]+td[i]*LEN['thumb'][i])
J['thumb']=np.array(P);na=np.array([-.30,.93,.18])   # the thumb sits turned about 80 degrees against the fingers (Cooney 1981)
UP["thumb"]=[nz(na-d*(na@d)) for d in td];AX['thumb']=nz(np.cross(UP['thumb'][1],td[1]))
def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def cap(p,a,b,ra,rb):
    a,b=np.array(a,float),np.array(b,float);d=b-a;t=np.clip((p-a)@d/(d@d),0,1);return np.linalg.norm(p-a-np.outer(t,d),axis=1)-(ra+(rb-ra)*t)
def ecap(p,a,b,ra,rb,sq):
    # bar with an oval cut: thinner in z by sq
    q=p*[1,1,1/sq];a=np.array(a,float)*[1,1,1/sq];b=np.array(b,float)*[1,1,1/sq];return cap(q,a,b,ra,rb)*np.where(True,(1+sq)/2,1)
def ell(p,c,r,R=None):
    q=p-np.array(c,float);q=q@R if R is not None else q;r=np.array(r,float);k=np.linalg.norm(q/r,axis=1);return (k-1)*r.min()
def ptri_(p,a,b,c):
    from geo import ptri
    n=len(p);r=lambda q:np.repeat(np.array(q,float)[None],n,0);q=ptri(p,r(a),r(b),r(c));return q
def web(p,J1=None):
    # skin between thumb and pointing finger: a thin curved sheet with a round free edge, thick where the two muscles lie at its root
    J1=J['thumb'][1] if J1 is None else J1;k=np.array(K['index'],float);Rt=np.array([2.5,1.55,-.62]);A=J1+[.10,-.34,.04];B=k+[-.10,.40,-.40];M=(A+B)/2+(Rt-(A+B)/2)*.26
    s=None
    for a,b in((A,M),(M,B)):
        q=ptri_(p,Rt,a,b);t=np.clip(np.linalg.norm(q-Rt,axis=1)/np.linalg.norm(M-Rt),0,1.2);v=np.linalg.norm(p-q,axis=1)-(.76-.30*np.clip(t,0,1));s=v if s is None else smin(s,v,.25)
    return s
MC={'index':np.array([2.2,1.05,-.45]),'middle':np.array([2.7,.25,-.38]),'ring':np.array([2.75,-.45,-.45]),'pinky':np.array([2.5,-1.1,-.6])}   # roots of the palm bones, from the measured lengths
def palm(p):
    # four bars from the wrist to the knuckles, the inner ones a little higher: the arch of the back of the hand
    W=[[-.2,.95,-.55],[-.2,.35,-.42],[-.2,-.45,-.45],[-.2,-1.05,-.62]];s=None
    for f,w in zip(FN,W):
        a=ecap(p,w,np.array(K[f])+[-.15,0,-.42],1.12,.98 if f!='pinky' else .88,.86);s=a if s is None else smin(s,a,.7)
    s=smin(s,ecap(p,[-1.2,0,-.55],[.6,0,-.55],1.75,1.85,.80),1.2)
    # ball of the thumb, outer heel of the hand, pads under the fingers
    m=J['thumb'];s=smin(s,cap(p,m[0]+[.25,-.45,-.30],m[0]+(m[1]-m[0])*.70+[0,-.12,-.05],1.28,.92),.75)
    s=smin(s,ell(p,[2.9,-2.15,-1.05],[2.5,1.05,1.05]),.7)
    for f,y in(('index',.0),('middle',0),('ring',0),('pinky',.1)):s=smin(s,ell(p,np.array(K[f])+[.18,y,-.86],[1.15,.84,.60]),.5)
    # skin between thumb and index finger, and the muscle on its back
    s=smin(s,web(p),.55);s=smin(s,ell(p,[4.1,1.75,-.42],[1.75,.72,.62]),.6)
    # hollow of the palm
    h=ell(p,[3.9,-.45,-2.55],[1.9,1.35,.85]);s=-smin(-s,h+.0,.7)
    # knuckles on the back
    for f in FN:s=smin(s,np.linalg.norm(p-(np.array(K[f])+[.0,0,.08]),axis=1)-(.68 if f!='pinky' else .58),.45)
    return s
# half width, height over and under the middle line, along a finger: place (bone, share), w, top, bottom
PRO=[(0,.40,.850,.74,.82),(0,.63,.800,.68,.83),(0,.84,.795,.70,.73),(1,0.,.800,.735,.64),(1,.17,.780,.68,.69),(1,.52,.735,.60,.76),(1,.82,.705,.57,.65),(2,0.,.700,.575,.565),(2,.18,.685,.53,.62),(2,.50,.660,.485,.67),(2,.80,.550,.40,.565),(2,.95,.33,.235,.33)]
PRT=[(0,.93,.97,.88,.90),(1,0.,.95,.88,.80),(1,.14,.90,.80,.84),(1,.50,.83,.70,.88),(1,.84,.86,.70,.76),(2,0.,.875,.71,.68),(2,.16,.865,.64,.76),(2,.46,.85,.57,.84),(2,.78,.70,.46,.68),(2,.95,.42,.27,.40)]
LEAN={(0,.40):.42,(0,.63):.14}
AN=np.radians([135,90,45,0,-45,-90,-135,180])     # over on the thumb side, over, over on the little finger side, side, under ...
def finger(f):
    P=J[f];D=[nz(P[i+1]-P[i]) for i in range(3)];U=UP[f];R=[];C=[]
    for i,t,w,a,b in(PRT if f=='thumb' else PRO):
        d=D[i] if t>.1 or i==0 else nz(D[i]+D[i-1]);d=nz(D[i]*(1-.5*max(0,1-abs(t-1)/.2))+(D[i+1] if i<2 else D[i])*.5*max(0,1-abs(t-1)/.2)) if t>.8 else d
        u=nz(U[i]-d*(U[i]@d));s=np.cross(d,u)*1.;s=s if s@[0,1.,0]<0 else -s
        if f=='thumb':s=np.cross(u,d);s=s if s@(-AX['thumb'])>0 else -s
        c=P[i]+D[i]*LEN[f][i]*t;k=SC[f]*.95;p_=2.35;r=[]
        for an in AN:
            cs,sn=np.cos(an),np.sin(an);x=np.sign(cs)*abs(cs)**(2/p_)*w*k;z=np.sign(sn)*abs(sn)**(2/p_)*(a if sn>0 else b)*k;r.append(c+s*x+u*z-(D[i]*z*LEAN.get((i,t),0) if f!='thumb' else 0))
        R.append(np.array(r));C.append(c)
    e=P[2]+D[2]*LEN[f][2]-U[2]*.06;return R,e,D[2],U[2]
def fsd(p):
    # rough distance to the fingers' first bones, for the web
    s=np.full(len(p),9.)
    for f in FN:s=np.minimum(s,cap(p,J[f][0],J[f][0]+(J[f][1]-J[f][0])*.5,.80*SC[f],.76*SC[f]))
    return s
def skin(p):return smin(palm(p),fsd(p),.42)
def trace(p,d,f=skin,mx=6.):
    p,d=np.atleast_2d(p).astype(float),nz(np.atleast_2d(d).astype(float));g=np.arange(0,mx,.06);best=np.full(len(p),np.nan)
    v=np.array([f(p+d*t) for t in g]);
    for i in range(len(p)):
        k=np.where((v[:-1,i]<0)&(v[1:,i]>=0))[0]
        if len(k):a,b=v[k[0],i],v[k[0]+1,i];best[i]=g[k[0]]+.06*(-a)/(b-a)
    return best
def onto(p,f=skin,n=8):
    p=p.copy();e=.03
    for _ in range(n):
        v=f(p);G=np.stack([(f(p+np.eye(3)[i]*e)-f(p-np.eye(3)[i]*e))/(2*e) for i in range(3)],1);p-=G*(v/np.maximum((G*G).sum(1),.2))[:,None]*.9
    return p
if __name__=='__main__':
    for f in J:print(f,J[f].round(2).tolist())
    print('hand length straight',K['middle'][0]+sum(LEN['middle']))
