# The kid's joints as anatomical angles with hard limits. A joint can only do what a real one does, so it can not flip.
import numpy as np
K=np.load('kid.npz');BN=[str(x) for x in K['names']];ix={b:i for i,b in enumerate(BN)};H,T,PA=K['H'],K['T'],K['PA'];h=lambda b:H[ix[b]]
nz=lambda v:np.asarray(v,float)/np.linalg.norm(v)
def rot(a,deg):
    a=nz(a);t=np.radians(deg);X=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);return np.eye(3)+np.sin(t)*X+(1-np.cos(t))*X@X
def eul(lean,tip,turn):return rot((0,0,1),turn)@rot((0,1,0),tip)@rot((1,0,0),lean)
def swing(a,b):
    a,b=nz(a),nz(b);c=np.cross(a,b);n=np.linalg.norm(c);return np.eye(3) if n<1e-8 else rot(c,np.degrees(np.arctan2(n,a@b)))
def wv(v):return nz((v[0],-v[1],v[2]))          # (own left, forward, up) to the scene
def fr(d,b):d=nz(d);b=np.asarray(b,float);b=nz(b-d*(b@d));return np.stack([d,b,np.cross(d,b)],1)
def ang(a,b):return np.degrees(np.arccos(np.clip(nz(a)@nz(b),-1,1)))
LIM=dict(elbow=(3,140),pron=(-85,80),wrist=(-60,60),dev=(-15,25),knee=(2,138),foot=(-50,32),lean=(-25,45),tip=(-25,25),turn=(-38,38),head=(-45,45),hturn=(-65,65),spine_note=(0,0))
HIT=[]
def lim(k,v,why=''):
    a,b=LIM[k];c=float(np.clip(v,a,b))
    if abs(c-v)>1:HIT.append((why+k,round(float(v)),round(c)))
    return c
A={}
for q in 'lr':
    s=1 if q=='l' else -1;u,f=nz(h('lowerarm_'+q)-h('upperarm_'+q)),nz(h('hand_'+q)-h('lowerarm_'+q));ax=nz(np.cross(u,f));k=nz(h('index_01_'+q)-h('pinky_01_'+q));g=nz(h('middle_01_'+q)-h('hand_'+q));pn=nz(np.cross(k,g))*s   # pn: out of the palm
    # thumb side points along the inside of the elbow bend when the forearm is neutral
    R0=lambda p:rot(f,p);ins=nz(-u-f*(-u@f));kk=nz(k-f*(k@f));off=np.degrees(np.arctan2(np.cross(kk,ins)@f,kk@ins))
    k=nz(k-g*(k@g));pn=nz(np.cross(k,g))*s
    A[q]=dict(s=s,u=u,f=f,ax=ax,f0=ang(u,f),k=k,g=g,pn=pn,off=off,L1=np.linalg.norm(h('lowerarm_'+q)-h('upperarm_'+q)),L2=np.linalg.norm(h('hand_'+q)-h('lowerarm_'+q)))
    A[q]['palm_check']=None
SP=['spine_01','spine_02','spine_03'];FN=['index','middle','ring','pinky']
def slerpR(R0,R1,t):
    M=R0.T@R1;a=np.degrees(np.arccos(np.clip((np.trace(M)-1)/2,-1,1)))
    if a<1e-6:return R0
    v=np.array([M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1]])
    return R0 if np.linalg.norm(v)<1e-9 else R0@rot(v,a*t)
def controls(p):
    """authoring values to joint values: arm directions become turns against the chest"""
    c=dict(p);c['hip']=eul(*p['hip']);b=[lim(k,v,'back ') for k,v in zip(('lean','tip','turn'),p['back'])];c['back']=np.array(b);ch=c['hip']@eul(*b);c['look']=eul(*p['look'])
    for q in 'lr':
        d,bow,fl,pr,wr,cu=p['arm_'+q];a=A[q];F=fr(wv(d),wv(bow));F0=fr(a['u'],-nz(a['f']-a['u']*(a['f']@a['u'])));c['up_'+q]=ch.T@F@F0.T;c['an_'+q]=np.array([lim('elbow',fl,q+' '),lim('pron',pr,q+' '),lim('wrist',wr,q+' ')]+list(cu if len(cu)==6 else (cu[0],)*4+tuple(cu[1:])),float);c['sh_'+q]=np.array([p.get('sh_'+q,0.)])
    return c
def fingers(R,kid,q,cus,th,sp):
    a=A[q];s=a['s']
    for j,fn in enumerate(FN):
        cu=float(np.clip(cus[j],0,1))
        for i,m in enumerate((94,112,58)):
            b=f'{fn}_0{i+1}_{q}';p=BN[PA[ix[b]]];kid(b,R[p]@(rot(a['pn'],s*(1.5-j)*(7*sp*(1-cu)-3.0*cu)) if i==0 else np.eye(3))@rot(a['k'],-s*m*cu))
    d0=nz(h('thumb_02_'+q)-h('thumb_01_'+q));S_=swing(d0,nz(d0*(1-th)+nz(a['g']*.86-a['k']*.05-a['pn']*.62)*th+1e-6));kid('thumb_01_'+q,R['hand_'+q]@S_);t0=S_.T@nz(-a['k']+a['g']*.0);dd=nz(h('thumb_03_'+q)-h('thumb_02_'+q));axx=nz(np.cross(dd,t0))
    kid('thumb_02_'+q,R['thumb_01_'+q]@rot(axx,52*th));kid('thumb_03_'+q,R['thumb_02_'+q]@rot(axx,42*th))
def solve(c):
    R={};P={};R['Root']=np.eye(3);P['Root']=h('Root');R['pelvis']=c['hip'];P['pelvis']=h('pelvis')+np.array([c['pel'][0],-c['pel'][1],c['pel'][2]])
    def kid(b,M):
        p=BN[PA[ix[b]]];R[b]=M;P[b]=P[p]+R[p]@(h(b)-h(p))
    for i,b in enumerate(SP):kid(b,c['hip']@eul(*(c['back']*(i+1)/3)))
    ch=R['spine_03'];lk=ch.T@c['look'];a=np.degrees(np.arccos(np.clip((np.trace(lk)-1)/2,-1,1)));lk=slerpR(np.eye(3),lk,min(1,70/max(a,1e-6)));kid('neck_01',ch@slerpR(np.eye(3),lk,.45));kid('head',ch@lk);TW={}
    for q in 'lr':
        a=A[q];s=a['s'];U=c['up_'+q];d=U@a['u'];el=np.degrees(np.arcsin(np.clip(d[2],-1,1)));fw=-d[1]
        # shoulder girdle: a third of the lift comes from here, and it follows the reach
        ra=rot((0,1,0),-s*np.clip((el+35)*.24+c['sh_'+q][0],-6,32))@rot((0,0,1),-s*np.clip(fw*14,-12,14));kid('clavicle_'+q,ch@ra);G=ch@U;kid('upperarm_'+q,G)
        fl,pr,wr=c['an_'+q][:3];cus=c['an_'+q][3:7];th,sp=c['an_'+q][7:];E=G@rot(a['ax'],fl-a['f0']);kid('lowerarm_'+q,E@rot(a['f'],a['off']-s*pr));M=R['lowerarm_'+q]@rot(a['k'],-s*wr);kid('hand_'+q,M);TW[q]=(G,E,a['off']-s*pr)
        fingers(R,kid,q,cus,th,sp)
        # leg: the foot is placed, the knee is worked out
        bx,by,bz,pit,yaw,kn=c['leg_'+q];Rf=rot((0,0,1),yaw)@rot((1,0,0),pit);ball=np.array([bx,-by,h('ball_'+q)[2]+bz]);an=ball-Rf@(h('ball_'+q)-h('foot_'+q));kid('thigh_'+q,np.eye(3));hp=P['thigh_'+q];l1=np.linalg.norm(h('calf_'+q)-h('thigh_'+q));l2=np.linalg.norm(h('foot_'+q)-h('calf_'+q));v=an-hp;D=np.linalg.norm(v)
        mx=np.sqrt(l1*l1+l2*l2+2*l1*l2*np.cos(np.radians(LIM['knee'][0])))
        if D>mx:HIT.append((q+' leg too short cm',round(D-mx,1),0));an=hp+v/D*mx;v=an-hp;D=mx
        x=(l1*l1-l2*l2+D*D)/(2*D);y=np.sqrt(max(l1*l1-x*x,0));k_=np.array([np.sin(np.radians(kn)),-np.cos(np.radians(kn)),.15]);u=v/D;k_=nz(k_-u*(k_@u));kp=hp+u*x+k_*y
        r1,r2=h('calf_'+q)-h('thigh_'+q),h('foot_'+q)-h('calf_'+q);fw0=np.array([0,-1.,0]);R['thigh_'+q]=fr(kp-hp,k_)@fr(r1,fw0).T;kid('thigh_'+q,R['thigh_'+q]);kid('calf_'+q,fr(an-kp,k_)@fr(r2,fw0).T);kid('foot_'+q,Rf);kid('ball_'+q,rot((0,0,1),yaw)@rot((1,0,0),max(pit-45,0) if bz<1 else pit*.6))
        up=ang(R['calf_'+q]@r2,Rf@(h('ball_'+q)-h('foot_'+q)))-ang(r2,h('ball_'+q)-h('foot_'+q));kf=ang(kp-hp,an-kp)
        if up>LIM['foot'][1]+2:HIT.append((q+' foot up',round(up),LIM['foot'][1]))
        if up<LIM['foot'][0]-2:HIT.append((q+' foot down',round(up),LIM['foot'][0]))
        if kf>LIM['knee'][1]:HIT.append((q+' knee',round(kf),LIM['knee'][1]))
    return R,P,TW
V,W=K['V'],K['W'];SEG={}
for q in 'lr':
    for b,c in(('upperarm','lowerarm'),('lowerarm','hand')):
        a,e=h(b+'_'+q),h(c+'_'+q);t=np.clip((V-a)@(e-a)/((e-a)@(e-a)),0,1);SEG[b+'_'+q]=t
BIC={}
for q in 'lr':
    a=A[q];t=SEG['upperarm_'+q];o=V-h('upperarm_'+q);o=o-np.outer(o@a['u'],a['u']);ins=nz(a['f']-a['u']*(a['f']@a['u']));BIC[q]=np.outer(np.clip(o@ins,0,None)*np.exp(-((t-.55)/.2)**2)*W[:,ix['upperarm_'+q]],ins)
def skin(R,P,TW):
    X=np.zeros_like(V)
    for i,b in enumerate(BN):
        w=W[:,i];m=np.where(w>1e-5)[0]
        if not len(m):continue
        L=V[m]-H[i]
        if b in SEG:
            q=b[-1];G,E,tw=TW[q];t=SEG[b][m]
            if b[:5]=='upper':     # shoulder end follows the shoulder, elbow end follows the elbow: the turn is spread
                ch=R['clavicle_'+q];d0=A[q]['u'];S=swing(ch@d0,G@d0)@ch;Q=S.T@G;a_=np.degrees(np.arctan2(np.array([Q[2,1]-Q[1,2],Q[0,2]-Q[2,0],Q[1,0]-Q[0,1]])@d0/2,(np.trace(Q)-1)/2));base,axis,am=S,d0,a_*np.clip(t*1.15,0,1)
                L=L+(BIC[q]*.38*np.clip((ang(G@A[q]['u'],E@A[q]['f'])-30)/90,0,1))[m]          # the biceps swells when the elbow bends
            else:base,axis,am=E,A[q]['f'],tw*np.clip((t-.12)/.88,0,1)
            r=np.radians(am)[:,None];LL=L*np.cos(r)+np.cross(axis,L)*np.sin(r)+axis*(L@axis)[:,None]*(1-np.cos(r));Y=LL@base.T
        else:Y=L@R[b].T
        X[m]+=w[m,None]*(Y+P[b])
    return X
