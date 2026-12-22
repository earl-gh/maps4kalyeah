# Hand-set key poses turned into clips. Hands are placed from the chest, feet are planted, fingers come from her own best hand poses.
from rig import *
from scipy.interpolate import PchipInterpolator
def hr(q):
    h=REST[IX['hand_'+q]][:3,3];f=REST[IX['middle_01_'+q]][:3,3]-h;f/=np.linalg.norm(f);s=REST[IX['index_01_'+q]][:3,3]-REST[IX['pinky_01_'+q]][:3,3];n=np.cross(s,f)*(1 if q=='r' else -1);n/=np.linalg.norm(n);return np.stack([f,n,np.cross(f,n)],1)
HR={q:hr(q) for q in'lr'}     # finger direction and palm direction at rest
def hframe(f,n):
    f=np.asarray(f,float);f/=np.linalg.norm(f);n=np.asarray(n,float);n=n-f*(n@f);n/=np.linalg.norm(n);return np.stack([f,n,np.cross(f,n)],1)
def read(p):
    """All pose controls of an existing pose."""
    c={};c['pel']=p.pos('pelvis');c['pq']=m2q(p.R('pelvis')@REST[IX['pelvis']][:3,:3].T);C=p.pos('spine_05');c['cq']=m2q(p.R('spine_05')@REST[IX['spine_05']][:3,:3].T);c['hq']=m2q(p.R('head')@REST[IX['head']][:3,:3].T)
    for q in'lr':
        c['h'+q]=p.pos('hand_'+q)-C;H=p.R('hand_'+q)@REST[IX['hand_'+q]][:3,:3].T@HR[q];c['f'+q]=H[:,0];c['n'+q]=H[:,1]
        S=p.pos('upperarm_'+q);E=p.pos('lowerarm_'+q);W=p.pos('hand_'+q);u=(W-S)/np.linalg.norm(W-S);e=E-S-u*((E-S)@u);c['e'+q]=e/max(np.linalg.norm(e),1e-4)
        Rf=p.R('foot_'+q)@REST[IX['foot_'+q]][:3,:3].T;fd=Rf@np.array([0,-1.,0]);yaw=np.degrees(np.arctan2(fd[0],-fd[1]));pit=-np.degrees(np.arcsin(np.clip(fd[2],-1,1)));c['t'+q]=np.r_[p.pos('ball_'+q),pit,yaw]
        c['g'+q]=p.Q[[IX[n] for n in FING[q]]].copy();c['cl'+q]=p.Q[IX['clavicle_'+q]].copy()
    return c
def pose(c,base=None):
    p=Pose() if base is None else base.copy();p.setR('pelvis',q2m(c['pq'])@REST[IX['pelvis']][:3,:3]);p.setpos('pelvis',c['pel'])
    now=p.R('spine_05')@REST[IX['spine_05']][:3,:3].T;spine(p,q2m(c['cq'])@now.T);p.setR('head',q2m(c['hq'])@REST[IX['head']][:3,:3]);p.Q[IX['neck_02']]=[1,0,0,0];p.fk()
    n=p.R('spine_05')@REST[IX['spine_05']][:3,:3].T;hq=q2m(c['hq']);p.setR('neck_01',q2m(slerp(m2q(n),m2q(hq),.45))@REST[IX['neck_01']][:3,:3]);p.setR('head',hq@REST[IX['head']][:3,:3]);C=p.pos('spine_05')
    for q in'lr':
        p.Q[IX['clavicle_'+q]]=c['cl'+q];p.fk();p.limb('upperarm_'+q,'lowerarm_'+q,'hand_'+q,C+c['h'+q],c['e'+q]);p.Q[[IX[n] for n in FING[q]]]=c['g'+q];p.setR('hand_'+q,hframe(c['f'+q],c['n'+q])@HR[q].T@REST[IX['hand_'+q]][:3,:3])
        t=c['t'+q];leg(p,q,t[:3],t[3],t[4])
    return p
def Eq(*e):return m2q(eul(*e))
QK=('pq','cq','hq','gl','gr','cll','clr')
def play(keys,n,over=None,breathe=0):
    """keys: list of (frame, controls). Every control may be keyed on its own frames. Smooth, with no overshoot."""
    base=dict(keys[0][1]);K={k:[] for k in base}
    for f,c in keys:
        for k,v in c.items():K[k].append((f,np.asarray(v,float)))
    out=[]
    F=np.arange(1,n+1)
    V={}
    for k,l in K.items():
        t=[a for a,_ in l];v=np.array([b for _,b in l])
        if len(t)==1:V[k]=np.repeat(v,n,0);continue
        if k in QK:
            for i in range(1,len(v)):
                d=(v[i]*v[i-1]).sum(-1);v[i]=np.where((d<0)[...,None] if d.ndim else d<0,-v[i],v[i])
        t=[t[0]-1]+t+[t[-1]+1];v=np.concatenate([v[:1],v,v[-1:]]);V[k]=PchipInterpolator(t,v,axis=0,extrapolate=False)(np.clip(F,t[1],t[-2]))
        if k in QK:V[k]/=np.linalg.norm(V[k],axis=-1,keepdims=True)
    return [{k:V[k][i] for k in V} for i in range(n)]
def fing(clipn,f,q):return clip(clipn)[f].Q[[IX[n] for n in FING[q]]].copy()
def twist(P):
    """Share the turn of the wrist and shoulder along the arm, so sleeves and forearms do not pinch."""
    for p in P:
        for q in'lr':
            a=2*np.degrees(np.arctan2(p.Q[IX['hand_'+q]][2],p.Q[IX['hand_'+q]][0]));a=(a+180)%360-180;a=np.clip(a,-110,110)
            p.Q[IX['lowerarm_twist_01_'+q]]=ax((0,1,0),a*.62);p.Q[IX['lowerarm_twist_02_'+q]]=ax((0,1,0),a*.3)
            a=2*np.degrees(np.arctan2(p.Q[IX['upperarm_'+q]][2],p.Q[IX['upperarm_'+q]][0]));a=(a+180)%360-180;a=np.clip(a,-100,100)
            p.Q[IX['upperarm_twist_01_'+q]]=ax((0,1,0),-a*.7);p.Q[IX['upperarm_twist_02_'+q]]=ax((0,1,0),-a*.33)
        p.fk()
    return P
I=lambda:read(clip('Idle')[0])
def foot(x,y,z=.021,pit=0,yaw=0):return np.array([x,y,z,pit,yaw])
def P0(c,dx=0,dy=0,dz=0):return c['pel']+np.array([dx,dy,dz])
def grounded(c):
    for q in'lr':
        t=c['t'+q].copy();t[2]=max(t[2],.021);t[3]=0 if t[2]<.03 else t[3];c['t'+q]=t
    return c
def piko_throw(n=24,rel=10):
    H=grounded(read(clip('Piko_HoldLoop')[0]));E=grounded(I());op=fing('Piko_Throw',14,'r');gr=H['gr'];k=rel-10
    return [(1,H),
     (max(3,5+k),dict(pel=P0(H,-.012,.022,-.03),pq=Eq(2,0,-14),cq=Eq(5,-3,-32),hq=Eq(4,0,0),hr=[-.175,.15,-.115],fr=[-.15,.55,-.8],nr=[0,-1,.1],er=[-.5,.85,.0],hl=[.12,-.19,-.05],tl=foot(.115,-.12,.06,8,4),tr=foot(-.115,.0,.021,0,-14),gr=gr)),
     (max(4,7+k),dict(pel=P0(H,-.014,.03,-.036),cq=Eq(4,-3,-36),hr=[-.18,.185,-.075],fr=[-.15,.75,-.6],nr=[0,-.8,-.5],tl=foot(.12,-.19,.075,4,4))),
     (rel-1,dict(hr=[-.115,-.05,-.17],fr=[0,-.35,-.95],nr=[0,-1,.2],tl=foot(.12,-.235,.021,-4,4),gr=gr)),
     (rel,dict(pel=P0(H,.012,-.045,-.045),pq=Eq(7,0,8),cq=Eq(17,2,14),hr=[-.075,-.22,-.055],fr=[0,-.95,.1],nr=[0,-.1,1],er=[-.55,.35,-.75],hl=[.2,.02,-.1],gr=slerp(gr,op,.5))),
     (rel+2,dict(pel=P0(H,.016,-.055,-.04),cq=Eq(13,3,26),hq=Eq(0,0,2),hr=[-.03,-.215,.095],fr=[.1,-.55,.8],nr=[.1,.8,.55],hl=[.21,.06,-.1],tr=foot(-.115,.005,.03,22,-14),gr=op)),
     (rel+6,dict(pel=P0(H,.012,-.045,-.03),cq=Eq(9,2,22),hr=[-.04,-.2,.115],fr=[.1,-.45,.9],nr=[.1,.9,.45],tl=foot(.12,-.235),tr=foot(-.115,.005,.03,22,-14))),
     (rel+9,dict(pel=P0(H,0,-.03,-.01),tl=foot(.12,-.13,.05,4,3),tr=foot(-.112,-.02,.021,0,-6),gr=op)),
     (n-1,dict(tl=E['tl'],tr=E['tr'])),(n,E)]
def flick(side,n=22,rel=8):
    H=grounded(read(clip('PitikBulag_HoldLoop')[0]));E=grounded(I());s=1 if side=='L' else -1;op=fing('PitikBulag_Flick'+side,11,'r');pin=H['gr']
    if s>0:w=dict(hr=[-.17,-.05,.10],fr=[-.35,-.5,.8],nr=[.8,-.5,.1],er=[-.8,.35,-.5]);r=dict(hr=[.03,-.225,.075],fr=[.75,-.65,.1],nr=[-.2,-.3,-.95],er=[-.65,-.1,-.75]);o=dict(hr=[.085,-.185,.06],fr=[.95,-.3,.05])
    else:w=dict(hr=[.02,-.135,.115],fr=[.55,-.55,.6],nr=[-.5,-.2,-.8],er=[-.75,-.2,-.6]);r=dict(hr=[-.235,-.19,.085],fr=[-.75,-.65,.1],nr=[.2,-.4,-.9],er=[-.4,.6,-.7]);o=dict(hr=[-.285,-.115,.075],fr=[-.97,-.2,.05])
    return [(1,H),
     (rel-3,dict(pel=P0(H,-.01,.03,-.02),pq=Eq(-1,0,-8*s),cq=Eq(-3,0,-30*s),hq=Eq(3,-6*s,0),hl=[.17,-.1,-.13],tl=foot(.12,-.12,.045,5,4),gr=pin,**w)),
     (rel-2,dict(cq=Eq(-3,0,-33*s),gr=pin,**w)),
     (rel,dict(pel=P0(H,.006,-.045,-.035),pq=Eq(5,0,8*s),cq=Eq(11,0,24*s),hq=Eq(2,3*s,3*s),hl=[.2,.03,-.13],tl=foot(.12,-.185),tr=foot(-.12,.0,.03,18,-12),gr=op,**r)),
     (rel+2,dict(cq=Eq(9,0,33*s),pel=P0(H,.008,-.05,-.03),**o)),
     (rel+7,dict(cq=Eq(5,0,24*s),pel=P0(H,.006,-.035,-.018),hr=np.array(o['hr'])*.96,fr=o['fr'],gr=op,tl=foot(.12,-.185),tr=foot(-.12,.0,.03,18,-12))),
     (rel+10,dict(tl=foot(.12,-.11,.045,4,3),tr=foot(-.115,-.02,.021,0,-6))),(n-1,dict(tl=E['tl'],tr=E['tr'])),(n,E)]
def challenge(n=22,rel=8):
    H=grounded(read(clip('Ult_BatoPik_HoldLoop')[0]));E=grounded(I());fist=H['gr']
    return [(1,H),
     (rel-4,dict(pel=P0(H,-.035,.03,-.02),pq=Eq(-3,3,-16),cq=Eq(-9,3,-38),hq=Eq(3,0,0),hr=[-.17,.075,.225],fr=[.1,-.3,.95],nr=[.7,-.6,-.2],er=[-.75,.6,-.1],hl=[.1,-.2,-.02],tl=foot(.12,-.17,.10,6,2),tr=foot(-.125,.02,.021,0,-18))),
     (rel-2,dict(pel=P0(H,-.03,.02,-.015),cq=Eq(-10,3,-42),hr=[-.165,.09,.235],tl=foot(.12,-.25,.085,0,2),gr=fist)),
     (rel,dict(pel=P0(H,.012,-.085,-.075),pq=Eq(9,0,12),cq=Eq(22,-2,24),hq=Eq(-2,0,0),hr=[-.02,-.235,.045],fr=[.05,-1,-.05],nr=[.95,0,-.1],er=[-.7,.2,-.7],hl=[.215,.075,-.05],tl=foot(.125,-.275),tr=foot(-.125,.03,.035,30,-18),gr=fist)),
     (rel+2,dict(cq=Eq(20,-2,30),hr=[0,-.24,.03],pel=P0(H,.012,-.09,-.08))),
     (rel+6,dict(cq=Eq(18,-2,28),hr=[-.005,-.235,.035],pel=P0(H,.012,-.08,-.07),gr=fist,tl=foot(.125,-.275),tr=foot(-.125,.03,.035,30,-18))),
     (rel+10,dict(tl=foot(.12,-.14,.055,5,3),tr=foot(-.115,.0,.021,0,-8),pel=P0(E,0,-.02,-.025))),(n-1,dict(tl=E['tl'],tr=E['tr'])),(n,E)]
def equip(kind,n=16):
    E=grounded(I());hold=dict(Piko='Piko_HoldLoop',Pitik='PitikBulag_HoldLoop',Ult='Ult_BatoPik_HoldLoop')[kind];H=grounded(read(clip(hold)[0]));sn=[(n-1,dict(tl=H['tl'],tr=H['tr'])),(n,H)]
    if kind=='Piko':   # takes the stone from her necklace, small toss
        return [(1,E),(5,dict(hr=[-.012,-.10,.075],fr=[.75,-.1,.6],nr=[-.1,1,.1],er=[-.85,0,-.6],hq=Eq(16,0,0),cq=Eq(5,0,6),gr=slerp(E['gr'],H['gr'],.6))),(7,dict(hr=[-.02,-.115,.07],fr=[.7,-.3,.6],gr=H['gr'],hq=Eq(16,0,0))),(11,dict(hr=[-.115,-.235,-.0],hq=Eq(6,0,0),pel=P0(H,0,.0,-.012),tl=foot(.12,-.075,.035,4,3))),(13,dict(hr=np.array(H['hr'])+[0,0,.022]))]+sn
    if kind=='Pitik':  # pushes her glasses up, then pinches the spark
        return [(1,E),(6,dict(hr=[-.045,-.125,.155],fr=[.45,.15,.9],nr=[.35,.95,0],er=[-.8,-.1,-.6],hq=Eq(6,0,3),cq=Eq(2,0,4),gr=slerp(E['gr'],H['gr'],.75))),(8,dict(hr=[-.045,-.12,.172],hq=Eq(-1,0,3),gr=H['gr'])),(12,dict(hr=np.array(H['hr'])+[.02,-.012,.012],tl=foot(.12,-.08,.035,4,3)))]+sn
    return [(1,E),(5,dict(hr=[-.06,-.17,.09],fr=[.5,-.75,.2],nr=[0,-.1,-1],er=[-.8,.1,-.6],hl=[.07,-.17,-.02],cq=Eq(4,0,4),pel=P0(H,0,0,-.02),gr=H['gr'])),(7,dict(hr=[-.055,-.18,.015],pel=P0(H,0,-.005,-.035))),(10,dict(hr=[-.075,-.165,.12],pel=P0(H,0,0,-.005),tl=foot(.12,-.08,.03,4,3))),(13,dict(hr=np.array(H['hr'])+[0,.01,.02],hl=H['hl']))]+sn
def stand(keys,n):return [pose(c) for c in play(keys,n)]
def onto(keys,n,legs,w=1.):
    """Same cast from the waist up, on top of moving legs, a jump or a crouch."""
    C=play(keys,n);R=[];b0=C[0]
    for f,c in enumerate(C):
        b=read(legs[f]);d=dict(c);dq=qmul(c['cq'],np.r_[b0['cq'][0],-b0['cq'][1:]]);
        d['pel']=b['pel'];d['pq']=b['pq'];
        u=ease(min(f/3.,1))*ease(min((n-1-f)/5.,1));lean=q2m(b['cq'])@np.array([0,0,1.]);L=swing(np.array([0,0,1.]),lean);CQ=m2q(q2m(slerp(np.array([1.,0,0,0]),m2q(L),.8))@q2m(c['cq']))
        d['cq']=slerp(b['cq'],CQ,u);d['hq']=slerp(b['hq'],c['hq'],u*.7)
        for q in'lr':
            for k in('h','f','n','e'):d[k+q]=np.asarray(b[k+q])*(1-u)+np.asarray(c[k+q])*u
            d['g'+q]=slerp(b['g'+q],c['g'+q],u);d['t'+q]=b['t'+q]
        R.append(d)
    out=[]
    for f,d in enumerate(R):
        p=pose(d);
        # legs stay exactly as they were in the moving clip
        q=legs[f].copy()
        for nme in SPINE+['neck_01','neck_02','head']+ARM['l']+ARM['r']:q.Q[IX[nme]]=p.Q[IX[nme]]
        q.fk();out.append(q)
    return out
if __name__=='__main__':
    from pv import *
    import sys
    from concurrent.futures import ProcessPoolExecutor as X
    S=dict(Piko_Throw=(piko_throw(),24),FlickL=(flick('L'),22),FlickR=(flick('R'),22),Challenge=(challenge(),22),EqPiko=(equip('Piko'),16),EqPitik=(equip('Pitik'),16),EqUlt=(equip('Ult'),16))
    rows=[];lb=[]
    for c in sys.argv[1:] or S:
        P=twist(stand(*S[c]));t=np.array([p.pos('index_03_r') for p in P]);print(c,'hand speed',np.round(np.linalg.norm(np.diff(t,axis=0),axis=1)*39,1))
        for az in(50,150):rows.append([draw(P[i],az,w=170,h=230) for i in ([0,2,4,6,7,8,9,11,15,19,21] if len(P)>20 else [0,2,4,5,6,7,8,10,12,14,15])]);lb.append(c)
    sheet(rows,'act.jpg',lb)
