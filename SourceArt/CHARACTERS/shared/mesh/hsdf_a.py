# the hand as a sculpted form in its own frame: x to the finger tips, y to the thumb side, z to the back of the hand. cm. One plan for both hands
import numpy as np
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
FN=['index','middle','ring','pinky']
K={'index':[7.0,1.98,-.10],'middle':[7.28,.12,.10],'ring':[6.92,-1.62,-.06],'pinky':[6.2,-3.1,-.45]}
LEN={'index':[3.0,1.98,1.80],'middle':[3.3,2.22,1.88],'ring':[3.05,2.06,1.84],'pinky':[2.42,1.50,1.62],'thumb':[3.25,2.55,2.15]}
SC={'index':1.0,'middle':1.03,'ring':.97,'pinky':.86,'thumb':1.0}
# resting bend at the three joints (bind pose), spread at the knuckle: plus is to the thumb
BEND={'index':[14,20,11],'middle':[17,23,12],'ring':[20,25,13],'pinky':[23,24,13]};SPR={'index':4.,'middle':.8,'ring':-3.,'pinky':-8.}
def rot(a,d):
    a=nz(np.array(a,float));t=np.radians(d);c,s=np.cos(t),np.sin(t);x,y,z=a;C=1-c
    return np.array([[c+x*x*C,x*y*C-z*s,x*z*C+y*s],[y*x*C+z*s,c+y*y*C,y*z*C-x*s],[z*x*C-y*s,z*y*C+x*s,c+z*z*C]])
J={};AX={};UP={}
for f in FN:
    # own hinge of every finger: square to its own direction, tipped so that the tips run together when the hand closes
    tip={'index':-7.,'middle':-1.5,'ring':4.,'pinky':9.}[f];R=rot([0,0,1],SPR[f]);d=R@[1.,0,0];ax=rot(d,tip)@(R@[0,1.,0]);u=np.cross(d,ax);p=np.array(K[f]);P=[p];D=[]
    for i in range(3):d=rot(ax,BEND[f][i])@d;D.append(d);p=p+d*LEN[f][i];P.append(p)
    J[f]=np.array(P);AX[f]=ax;UP[f]=[nz(np.cross(d,ax)) for d in D]
t0=np.array([1.35,1.75,-.95]);td=[nz(np.array(v,float)) for v in([.70,.60,-.40],[.86,.36,-.37],[.93,.16,-.33])];P=[t0]
for i in range(3):P.append(P[-1]+td[i]*LEN['thumb'][i])
J['thumb']=np.array(P);na=np.array([-.25,.80,.55]);UP['thumb']=[nz(na-d*(na@d)) for d in td];AX['thumb']=nz(np.cross(UP['thumb'][1],td[1]))
def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def cap(p,a,b,ra,rb):
    a,b=np.array(a,float),np.array(b,float);d=b-a;t=np.clip((p-a)@d/(d@d),0,1);return np.linalg.norm(p-a-np.outer(t,d),axis=1)-(ra+(rb-ra)*t)
def ecap(p,a,b,ra,rb,sq):
    # bar with an oval cut: thinner in z by sq
    q=p*[1,1,1/sq];a=np.array(a,float)*[1,1,1/sq];b=np.array(b,float)*[1,1,1/sq];return cap(q,a,b,ra,rb)*np.where(True,(1+sq)/2,1)
def ell(p,c,r,R=None):
    q=p-np.array(c,float);q=q@R if R is not None else q;r=np.array(r,float);k=np.linalg.norm(q/r,axis=1);return (k-1)*r.min()
def palm(p):
    # four bars from the wrist to the knuckles, the inner ones a little higher: the arch of the back of the hand
    W=[[-.2,.95,-.55],[-.2,.35,-.42],[-.2,-.45,-.45],[-.2,-1.05,-.62]];s=None
    for f,w in zip(FN,W):
        a=ecap(p,w,np.array(K[f])+[-.15,0,-.42],1.12,.98 if f!='pinky' else .88,.86);s=a if s is None else smin(s,a,.7)
    s=smin(s,ecap(p,[-1.2,0,-.55],[.6,0,-.55],1.75,1.85,.80),1.2)
    # ball of the thumb, outer heel of the hand, pads under the fingers
    m=J['thumb'];s=smin(s,cap(p,m[0]+[.15,-.35,-.25],m[1]+[-.1,-.12,-.05],1.22,.92),.75)
    s=smin(s,ell(p,[2.9,-2.15,-1.05],[2.5,1.05,1.05]),.7)
    for f,y in(('index',.0),('middle',0),('ring',0),('pinky',.1)):s=smin(s,ell(p,np.array(K[f])+[-.35,y,-.98],[.85,.85,.62]),.5)
    # skin between thumb and index finger
    s=smin(s,cap(p,[2.9,2.05,-1.0],[5.7,2.05,-.55],.95,.72),.9)
    # hollow of the palm
    h=ell(p,[3.9,-.45,-2.55],[1.9,1.35,.85]);s=-smin(-s,h+.0,.7)
    # knuckles on the back
    for f in FN:s=smin(s,np.linalg.norm(p-(np.array(K[f])+[.0,0,.18]),axis=1)-(.66 if f!='pinky' else .57),.32)
    return s
# half width, height over and under the middle line, along a finger: place (bone, share), w, top, bottom
PRO=[(0,.42,.80,.72,.80),(0,.62,.755,.68,.80),(0,.84,.77,.70,.70),(1,0.,.785,.735,.62),(1,.17,.755,.68,.66),(1,.52,.70,.60,.73),(1,.82,.675,.57,.62),(2,0.,.68,.575,.545),(2,.18,.665,.53,.60),(2,.50,.645,.485,.66),(2,.80,.545,.40,.555),(2,.95,.33,.235,.33)]
PRT=[(0,.93,.97,.88,.90),(1,0.,.95,.88,.80),(1,.14,.90,.80,.84),(1,.50,.83,.70,.88),(1,.84,.86,.70,.76),(2,0.,.875,.71,.68),(2,.16,.865,.64,.76),(2,.46,.85,.57,.84),(2,.78,.70,.46,.68),(2,.95,.42,.27,.40)]
AN=np.radians([135,90,45,0,-45,-90,-135,180])     # over on the thumb side, over, over on the little finger side, side, under ...
def finger(f):
    P=J[f];D=[nz(P[i+1]-P[i]) for i in range(3)];U=UP[f];R=[];C=[]
    for i,t,w,a,b in(PRT if f=='thumb' else PRO):
        d=D[i] if t>.1 or i==0 else nz(D[i]+D[i-1]);d=nz(D[i]*(1-.5*max(0,1-abs(t-1)/.2))+(D[i+1] if i<2 else D[i])*.5*max(0,1-abs(t-1)/.2)) if t>.8 else d
        u=nz(U[i]-d*(U[i]@d));s=np.cross(d,u)*1.;s=s if s@[0,1.,0]<0 else -s
        if f=='thumb':s=np.cross(u,d);s=s if s@(-AX['thumb'])>0 else -s
        c=P[i]+D[i]*LEN[f][i]*t;k=SC[f]*.95;p_=2.35;r=[]
        for an in AN:
            cs,sn=np.cos(an),np.sin(an);x=np.sign(cs)*abs(cs)**(2/p_)*w*k;z=np.sign(sn)*abs(sn)**(2/p_)*(a if sn>0 else b)*k;r.append(c+s*x+u*z)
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
    print('hand length straight',7.28+sum(LEN['middle']))
