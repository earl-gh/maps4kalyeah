# Moving cycles at the true game speed: a planted foot travels backward exactly as fast as she runs.
from rig import *
def curve(keys,x):
    """Smooth closed or open curve through (time,value) keys, monotone enough for feet."""
    from scipy.interpolate import PchipInterpolator
    k=np.array(keys,float);return PchipInterpolator(k[:,0],k[:,1:],axis=0)(x)
def cycle(src,n,speed,d,duty,hip,bob,front,lift,kick,base=.052,yaw=0,lean=0,sink=0,toeoff=52,land=-10,upper=1.,pel=.5,lphase=0.,ymid=0.,step_in=0.,chest=0,armamp=1.,total=None,once=None):
    """src: clip that gives back, arms and head. n: frames in the loop. speed: game m/s. d: travel direction (x,y). duty: share of the loop a foot is planted."""
    v=speed/1.3;T=n/30;S=v*duty*T;d=np.asarray(d,float);d/=np.linalg.norm(d);S0=clip(src);b0=np.array([p.pos('ball_l') for p in S0[:-1]]);bz=b0[:,2]
    # line up the source: middle of its left foot contact goes to my left foot contact
    m=len(S0)-1;u=np.exp(2j*np.pi*np.arange(m)/m);g=bz<bz.min()+.02;mid=(np.angle((u*g).sum())/(2*np.pi)*m)%m
    P=[];short=0;side=abs(d[0])>.5
    if once is not None:U_=clip(once) if isinstance(once,str) else once
    for f in range((total or n)+1):
        ph=f/n;s=at(S0,(ph+lphase)*m+mid-duty/2*m,True) if once is None else at(U_,f*(len(U_)-1)/(total or n));p=s.copy()
        # hips: own height, softer source sway, turned toward travel when she runs sideways
        h=hip-bob*np.cos(4*np.pi*(ph-duty/2))
        R0=p.R('pelvis');P0=REST[IX['pelvis']][:3,:3];sway=np.array([S_.pos('pelvis')[0] for S_ in(s,)])[0]
        p.setR('pelvis',P0);p.setR('pelvis',q2m(slerp(m2q(P0),m2q(R0),pel)));p.turn('pelvis',eul(lean,0,yaw));
        c=np.mean([q.pos('pelvis')[:2] for q in (S0 if once is None else U_)],0);p.setpos('pelvis',[(s.pos('pelvis')[0]-c[0])*(.6 if once is None else 0),ymid,h])
        # chest keeps facing the aim
        C0=s.R('spine_05');keep=C0@REST[IX['spine_05']][:3,:3].T;now=p.R('spine_05')@REST[IX['spine_05']][:3,:3].T
        spine(p,eul(chest,0,0)@keep@now.T);p.setR('head',s.R('head'))
        for q,o in(('l',0.),('r',.5)):
            t=(ph-o)%1;sd=1 if q=='l' else -1;home=np.array([base*sd,ymid])
            fr=S*front                                  # how far ahead of the hip the foot lands
            if t<duty:
                k=t/duty;a=fr-S*k;z=.021;pit=land*(1-ease(k/.22)) if k<.22 else toeoff*max(0,(k-.45)/.55)**1.6;tk=None
            else:
                k=(t-duty)/(1-duty);b=fr-S
                a=float(curve([(-.12,b+.12*(1-duty)*T*v),(0,b),(.13,b-.035*S/.45),(.38,b+S*.38),(.68,fr*.92),(.88,fr*1.12+.015),(1,fr),(1.12,fr-.12*(1-duty)*T*v)],k)[0])
                z=float(curve([(0,.021),(.2,.021+kick*.72),(.4,.021+kick),(.65,.021+lift),(.88,.021+lift*.35),(1,.021)],k)[0]);pit=float(curve([(0,toeoff),(.2,toeoff*1.25),(.45,toeoff*.95),(.7,8),(.9,land),(1,land)],k)[0]);
            xy=home+d*a
            if side:xy=xy+np.array([0,step_in*(1 if q=='l' else -1)*(np.sin(np.pi*(t-duty)/(1-duty)) if t>=duty else 0)])
            fd=d if d[1]<=.3 else -d;L=pit if not side else pit*.6
            if d[1]>.5:L=(toeoff*.55*(1-ease(t/duty/.45)) if t<duty else float(curve([(0,land),(.3,18),(.7,toeoff*.8),(1,toeoff*.55)],(t-duty)/(1-duty))[0]))
            ftyaw=yaw*.75+sd*7;zz=z
            short=max(short,leg(p,q,[xy[0],xy[1],zz],L,ftyaw))
        P.append(p)
    return P,short,S
def slide(P,speed,d,T=1/30):
    """Measured drift of a planted foot, in game centimetres per step, and lowest foot point."""
    v=speed/1.3*np.asarray(d,float)/np.linalg.norm(d);r=[];lo=9
    for q in'lr':
        B=np.array([p.pos('ball_'+q) for p in P]);g=B[:,2]<B[:,2].min()+.004;lo=min(lo,B[:,2].min());run=[]
        for i in range(len(B)):
            if g[i]:run.append(i)
            if (not g[i] or i==len(B)-1) and run:
                w=B[run][:,:2]+np.outer(np.array(run)*T,v);r.append(np.ptp(w,axis=0).max()*130);run=[]
    return round(max(r),2),round(lo*130,1)
CY=dict(
 RunBoost=dict(src='Run',n=14,speed=6.5,d=(0,-1),duty=.215,hip=.470,bob=.024,front=.40,lift=.10,kick=.185,lean=11,chest=6,pel=.55),
 Run=dict(src='Run',n=15,speed=5.2,d=(0,-1),duty=.24,hip=.478,bob=.020,front=.42,lift=.085,kick=.175,lean=5,pel=.55),
 RunBack=dict(src='WalkBack',n=15,speed=5.2,d=(0,1),duty=.215,hip=.446,bob=.014,front=.62,lift=.05,kick=.10,lean=7,pel=.5,toeoff=46,land=6),
 RunStrafeL=dict(src='StrafeL',n=15,speed=5.2,d=(1,0),duty=.205,hip=.448,bob=.016,front=.5,lift=.07,kick=.12,yaw=48,lean=3,pel=.5,base=.03,step_in=.05),
 RunStrafeR=dict(src='StrafeR',n=15,speed=5.2,d=(-1,0),duty=.205,hip=.448,bob=.016,front=.5,lift=.07,kick=.12,yaw=-48,lean=3,pel=.5,base=.03,step_in=.05),
 Walk=dict(src='Walk',n=15,speed=3.0,d=(0,-1),duty=.36,hip=.470,bob=.008,front=.44,lift=.045,kick=.085,lean=5,pel=.7,toeoff=44,land=-4),
 WalkBack=dict(src='WalkBack',n=15,speed=3.0,d=(0,1),duty=.31,hip=.452,bob=.007,front=.6,lift=.035,kick=.06,lean=4,pel=.7,toeoff=40,land=4),
 StrafeL=dict(src='StrafeL',n=15,speed=3.0,d=(1,0),duty=.31,hip=.455,bob=.007,front=.5,lift=.04,kick=.06,yaw=34,lean=3,pel=.7,base=.045,step_in=.04,toeoff=40),
 StrafeR=dict(src='StrafeR',n=15,speed=3.0,d=(-1,0),duty=.31,hip=.455,bob=.007,front=.5,lift=.04,kick=.06,yaw=-34,lean=3,pel=.7,base=.045,step_in=.04,toeoff=40),
 CrouchWalk=dict(src='CrouchWalk',n=12,speed=2.4,d=(0,-1),duty=.48,hip=.335,bob=.006,front=.55,lift=.04,kick=.06,pel=.9,base=.075,toeoff=42,land=-4),
 CrouchWalkBack=dict(src='CrouchWalkBack',n=12,speed=2.4,d=(0,1),duty=.48,hip=.335,bob=.006,front=.5,lift=.035,kick=.05,pel=.9,base=.075,toeoff=40,land=4),
 CrouchStrafeL=dict(src='CrouchStrafeL',n=12,speed=2.4,d=(1,0),duty=.48,hip=.338,bob=.005,front=.5,lift=.035,kick=.05,yaw=26,pel=.9,base=.075,step_in=.05,toeoff=40),
 CrouchStrafeR=dict(src='CrouchStrafeR',n=12,speed=2.4,d=(-1,0),duty=.48,hip=.338,bob=.005,front=.5,lift=.035,kick=.05,yaw=-26,pel=.9,base=.075,step_in=.05,toeoff=40))
if __name__=='__main__':
    import sys;from pv import *
    rows=[];lb=[]
    for c in (sys.argv[1:] or CY):
        P,sh,S=cycle(**CY[c]);k=CY[c];o=clip(k['src']);print(c.ljust(15),'reach short cm',round(sh*130,1),'planted travel cm',round(S*130),'drift cm, lowest',slide(P,k['speed'],k['d']),'| before',slide(o,k['speed'],k['d']))
        for a in((90,) if abs(k['d'][0])<.5 else(0,)):rows.append(strip(P,a,9));lb.append(c)
    sheet(rows,'loco.jpg',lb)
