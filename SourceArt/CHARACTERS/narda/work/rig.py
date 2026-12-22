# Pose tools in plain numpy. All positions are in model units (1.00 tall); the game scale is 1.3.
import numpy as np,json
D=dict(np.load('/opt/kalyeah-hero-study/narda/work/clips0.npz',allow_pickle=True))
import os
if os.path.exists('/opt/kalyeah-hero-study/narda/work/weights.npz') and not os.environ.get('OLDW'):_w=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz');D['wi']=_w['wi'];D['ww']=_w['ww']
BN=[str(x) for x in D['names']];IX={n:i for i,n in enumerate(BN)};PAR=D['parent'];REST=D['rest'];NB=len(BN)
RINV=np.linalg.inv(REST);LOC=np.array([REST[i] if PAR[i]<0 else RINV[PAR[i]]@REST[i] for i in range(NB)])
def _dep(i):
    k=0
    while PAR[i]>=0:i=PAR[i];k+=1
    return k
ORDER=sorted(range(NB),key=_dep)
def q2m(q):
    q=q/np.linalg.norm(q,axis=-1,keepdims=True);w,x,y,z=np.moveaxis(q,-1,0)
    return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],-1),np.stack([2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],-1),np.stack([2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)],-1)],-2)
def m2q(m):
    m=np.asarray(m);t=np.trace(m)
    if t>0:s=np.sqrt(t+1)*2;q=[s/4,(m[2,1]-m[1,2])/s,(m[0,2]-m[2,0])/s,(m[1,0]-m[0,1])/s]
    else:
        i=int(np.argmax(np.diag(m)));j,k=(i+1)%3,(i+2)%3;s=np.sqrt(max(m[i,i]-m[j,j]-m[k,k]+1,1e-12))*2;q=[0]*4;q[0]=(m[k,j]-m[j,k])/s;q[i+1]=s/4;q[j+1]=(m[j,i]+m[i,j])/s;q[k+1]=(m[k,i]+m[i,k])/s
    q=np.array(q);return q/np.linalg.norm(q)
def qmul(a,b):
    a0,a1,a2,a3=np.moveaxis(a,-1,0);b0,b1,b2,b3=np.moveaxis(b,-1,0)
    return np.stack([a0*b0-a1*b1-a2*b2-a3*b3,a0*b1+a1*b0+a2*b3-a3*b2,a0*b2-a1*b3+a2*b0+a3*b1,a0*b3+a1*b2-a2*b1+a3*b0],-1)
def slerp(a,b,t):
    a,b=np.asarray(a,float),np.asarray(b,float);d=(a*b).sum(-1,keepdims=True);b=np.where(d<0,-b,b);d=np.abs(d).clip(0,1);th=np.arccos(d);s=np.sin(th);t=np.asarray(t,float)
    while t.ndim<a.ndim:t=t[...,None]
    r=np.where(s<1e-4,a*(1-t)+b*t,(np.sin((1-t)*th)*a+np.sin(t*th)*b)/np.maximum(s,1e-6));return r/np.linalg.norm(r,axis=-1,keepdims=True)
def ax(v,deg):
    v=np.asarray(v,float);v=v/np.linalg.norm(v);h=np.radians(deg)/2;return np.r_[np.cos(h),v*np.sin(h)]
def rot(v,deg):return q2m(ax(v,deg))
def eul(x=0,y=0,z=0):
    """Armature-space turn: x+ leans forward (toward -Y), y+ tips to her left (+X), z+ turns her to her left."""
    return rot((0,0,1),z)@rot((0,1,0),y)@rot((1,0,0),x)
def swing(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b
    if c<-.9999:return rot(np.cross(a,[1,0,.1]),180)
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
class Pose:
    """One frame: local quaternions and local offsets per bone, with world matrices on demand."""
    def __init__(s,Q=None,L=None):
        s.Q=np.tile([1.,0,0,0],(NB,1)) if Q is None else Q.copy();s.L=np.zeros((NB,3)) if L is None else L.copy();s.fk()
    def copy(s):return Pose(s.Q,s.L)
    def fk(s,only=None):
        R=q2m(s.Q);W=np.zeros((NB,4,4)) if only is None else s.W
        for i in ORDER:
            if only is not None and i not in only:continue
            B=np.eye(4);B[:3,:3]=R[i];B[:3,3]=s.L[i];p=PAR[i];W[i]=(LOC[i]@B) if p<0 else W[p]@LOC[i]@B
        s.W=W;return s
    def pos(s,n):return s.W[IX[n]][:3,3].copy()
    def R(s,n):return s.W[IX[n]][:3,:3].copy()
    def setR(s,n,R,fk=True):
        """Give a bone this armature-space rotation."""
        i=IX[n];p=PAR[i];B=(LOC[i][:3,:3] if p<0 else s.W[p][:3,:3]@LOC[i][:3,:3]).T@R;s.Q[i]=m2q(B)
        if fk:s.fk()
    def turn(s,n,R):s.setR(n,R@s.R(n))
    def setpos(s,n,P):
        i=IX[n];p=PAR[i];M=LOC[i] if p<0 else s.W[p]@LOC[i];s.L[i]=M[:3,:3].T@(np.asarray(P,float)-M[:3,3]);s.fk()
    def limb(s,a,b,c,target,pole):
        """Two-bone reach: a to b to c, bending toward pole. Returns how far short it falls."""
        A=s.pos(a);T=np.asarray(target,float);l1=np.linalg.norm(s.pos(b)-A);l2=np.linalg.norm(s.pos(c)-s.pos(b));v=T-A;d=np.linalg.norm(v);short=max(0,d-(l1+l2)*.9995);d_=np.clip(d,abs(l1-l2)+1e-4,(l1+l2)*.9995);u=v/max(d,1e-9)
        x=(l1*l1-l2*l2+d_*d_)/(2*d_);h=np.sqrt(max(l1*l1-x*x,0));p=np.asarray(pole,float);p=p-u*(p@u);p/=np.linalg.norm(p)+1e-9;K=A+u*x+p*h
        # keep the bend plane: turn the upper bone so its own bend side faces the pole
        s.setR(a,s.frame_from(a,b,c,K-A,p));Kp=s.pos(b);s.setR(b,s.frame_from2(b,c,A+u*d_-Kp,p));return short
    def frame_from(s,a,b,c,dirn,p):
        ra,rb,rc=REST[IX[a]][:3,3],REST[IX[b]][:3,3],REST[IX[c]][:3,3];d0=rb-ra;d0/=np.linalg.norm(d0);n0=POLE[a]-d0*(POLE[a]@d0);n0/=np.linalg.norm(n0)
        return s._fr(dirn,p)@np.stack([d0,n0,np.cross(d0,n0)],1).T@REST[IX[a]][:3,:3]
    def frame_from2(s,b,c,dirn,p):
        rb,rc=REST[IX[b]][:3,3],REST[IX[c]][:3,3];d0=rc-rb;d0/=np.linalg.norm(d0);n0=POLE[b]-d0*(POLE[b]@d0);n0/=np.linalg.norm(n0)
        return s._fr(dirn,p)@np.stack([d0,n0,np.cross(d0,n0)],1).T@REST[IX[b]][:3,:3]
    def _fr(s,d,p):
        d=d/np.linalg.norm(d);n=p-d*(p@d)
        if np.linalg.norm(n)<1e-6:n=np.array([0,-1.,0])-d*(-d[1])
        n/=np.linalg.norm(n);return np.stack([d,n,np.cross(d,n)],1)
# which way each joint bends at rest: knees forward (-Y), elbows back (+Y)
POLE={}
for q in'lr':
    POLE['thigh_'+q]=POLE['calf_'+q]=np.array([0,-1.,0]);POLE['upperarm_'+q]=POLE['lowerarm_'+q]=np.array([0,1.,.15])
def clip(n):return [Pose(q,l) for q,l in zip(D['Q_'+n],D['L_'+n])]
def nclip(n):
    z=np.load('/opt/kalyeah-hero-study/narda/work/new.npz');return [Pose(q,l) for q,l in zip(z['Q_'+n],z['L_'+n])]
def pack(P):
    Q=np.array([p.Q for p in P]);
    for f in range(1,len(Q)):
        d=(Q[f]*Q[f-1]).sum(1)<0;Q[f][d]*=-1
    return Q,np.array([p.L for p in P])
def mix(a,b,t,bones=None):
    """Blend two poses; t may be one number or a dict of numbers per bone."""
    T=np.full(NB,float(t)) if bones is None else np.array([t if n in bones else 0. for n in BN]);return Pose(slerp(a.Q,b.Q,T),a.L*(1-T[:,None])+b.L*T[:,None])
def at(P,x,loop=False):
    n=len(P)-1
    if loop:x=x%n
    x=min(max(x,0),n);i=min(int(x),n-1) if n else 0;return mix(P[i],P[i+1],x-i) if n and x>i else P[i].copy()
def ease(t):t=np.clip(t,0,1);return t*t*(3-2*t)
FOOT={}
for q in'lr':
    b,a=REST[IX['ball_'+q]][:3,3],REST[IX['foot_'+q]][:3,3];FOOT[q]=(b-a)
SPINE=['spine_01','spine_02','spine_03','spine_04','spine_05']
ARM={q:[n for n in BN if n.endswith('_'+q) and any(k in n for k in('clavicle','arm','hand','index','middle','ring','pinky','thumb'))] for q in'lr'}
FING={q:[n for n in ARM[q] if any(k in n for k in('index','middle','ring','pinky','thumb'))] for q in'lr'}
LEG={q:['thigh_'+q,'calf_'+q,'foot_'+q,'ball_'+q] for q in'lr'}
def leg(p,q,ball,pitch=0,yaw=0,toe=None,pole=None):
    """Plant a foot: ball position, heel lift (pitch degrees), turn (yaw). Toes stay flat up to 50 degrees unless told otherwise."""
    Rf=rot((0,0,1),yaw)@rot((1,0,0),pitch);an=np.asarray(ball)-Rf@FOOT[q]
    py=p.R('pelvis')@REST[IX['pelvis']][:3,:3].T;f=py@np.array([0,-1.,0]) if pole is None else np.asarray(pole,float);sd=1 if q=='l' else -1
    if pole is None:f=f+py@np.array([.18*sd,0,0]);f=f+.35*(rot((0,0,1),yaw)@np.array([0,-1.,0]))
    s=p.limb('thigh_'+q,'calf_'+q,'foot_'+q,an,f);p.setR('foot_'+q,Rf@REST[IX['foot_'+q]][:3,:3]);tp=-np.clip(pitch,0,50) if toe is None else toe
    p.setR('ball_'+q,rot((0,0,1),yaw)@rot((1,0,0),pitch+tp)@REST[IX['ball_'+q]][:3,:3]);return s
def spine(p,R,w=(.15,.2,.25,.2,.2)):
    """Turn the whole back by R (armature space), spread along the spine. The head keeps its own direction."""
    H=p.R('head');q=m2q(R)
    for n,k in zip(SPINE,w):p.turn(n,q2m(slerp(np.array([1.,0,0,0]),q,k)))
    N=p.R('neck_01');p.setR('head',H)
def lbs(p,ids=None):
    M=np.array([p.W[i]@RINV[i] for i in range(NB)]);co=D['co'] if ids is None else D['co'][ids];wi=D['wi'] if ids is None else D['wi'][ids];ww=D['ww'] if ids is None else D['ww'][ids]
    A=(M[wi]*ww[...,None,None]).sum(1);return (A[:,:3,:3]@co[:,:,None])[...,0]+A[:,:3,3]
