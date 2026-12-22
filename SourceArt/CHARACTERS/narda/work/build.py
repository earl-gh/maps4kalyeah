# Builds every Narda clip: new legs, new casts, solved skirt, shared arm twist, feet never under the floor.
from loco import *;from act import *;from new import plant,rise,pull,kick
from skpy import skirt
import sys,time
from concurrent.futures import ProcessPoolExecutor as X
ALL=[k[2:] for k in D if k.startswith('Q_')]
AIR=('Jump','Fall','Air','Land','Slide','Knockout','PulledIn','Blink','Celebrate','Bounce')
def windof(k):
    d=np.asarray(k['d'],float);v=-d*k['speed']/1.3*.33;return (v[0],v[1],0)
def cyc(k,**e):P,sh,S=cycle(**{**CY[k],**e});return P
def stretch(P,n):return [at(P,i*(len(P)-1)/(n-1)) for i in range(n)]
def floor(P):
    for p in P:
        for q in'lr':
            z=p.pos('ball_'+q)
            if z[2]<.0195:
                t=read(p)['t'+q];leg(p,q,[t[0],t[1],.021],max(t[3],0) if t[3]>6 else 0,t[4])
    return P
def flat(P):
    # duel clips came with feet rolled on their side and sunk in the floor
    for p in P:
        for q in'lr':t=read(p)['t'+q];z=max(t[2],.021);leg(p,q,[t[0],t[1],z],t[3]*float(np.clip((z-.024)/.05,0,1)),t[4])
    return P
def kneesin(P,ramp):
    # knocked out: she sits with knees and feet together, so the skirt covers her legs
    for f,p in enumerate(P):
        u=float(ease((f-ramp[0])/(ramp[1]-ramp[0]))) if ramp else 1.
        if u<=0:continue
        h=p.pos('pelvis');R=p.R('pelvis')@REST[IX['pelvis']][:3,:3].T;g=read(p)
        fw=(p.pos('ball_l')+p.pos('ball_r'))/2-h;fw[2]=0;fw/=np.linalg.norm(fw);sidev=np.array([-fw[1],fw[0],0]);yaw=np.degrees(np.arctan2(fw[0],-fw[1]))
        for q in'lr':
            sd=1 if q=='l' else -1;t=g['t'+q];b=h+fw*(.435 if q=='l' else .415)+sidev*sd*.04;b[2]=.085;b=t[:3]*(1-u)+b*u
            K=p.pos('calf_'+q)-(p.pos('thigh_'+q)+p.pos('foot_'+q))/2;leg(p,q,b,t[3]*(1-u)-50*u,t[4]*(1-u)+(yaw+4*sd)*u,toe=0,pole=K/(np.linalg.norm(K)+1e-6)*(1-u)+np.array([0,0,1.])*u)
    return P
def make(n):
    w=(0,0,0);loop=False
    if n in CY:P=cyc(n);w=windof(CY[n]);loop=True
    elif n=='Splitter_Plant':P=stand(plant(),121)
    elif n=='Splitter_Pull':P=stand(pull(),211)
    elif n=='Splitter_Rise':P=stand(rise(),13)
    elif n=='Piko_Throw':P=stand(piko_throw(24,9),24)
    elif n in('PitikBulag_FlickL','PitikBulag_FlickR'):P=stand(flick(n[-1]),22)
    elif n=='Ult_BatoPik_CastWave':P=stand(challenge(),22)
    elif n.endswith('_Equip'):P=stand(equip({'P':{'k':'Piko','t':'Pitik'}}['P'][n[2]] if n[0]=='P' else 'Ult'),16)
    elif 'Throw' in n and n[:4]=='Piko' or 'Flick' in n or 'CastWave' in n:
        run='Run' in n;legs=cyc('Run',total=19) if run else clip(n)
        K=piko_throw(20,8) if 'Throw' in n else flick(n[-1],20,8) if 'Flick' in n else challenge(20,8)
        P=onto(K,20,legs);w=windof(CY['Run']) if run else w
    elif '_Shoot' in n or n.endswith('_Reload'):
        b,a=n.rsplit('_',1);rel='Release' in a
        if b in CY:
            U=clip(n);U=kick(U) if rel else U;loop=a=='ShootHold';P=cyc(b,once=U,total=(96 if 'Crouch' in b else 90) if a=='Reload' else CY[b]['n']);w=windof(CY[b])
        else:P=clip(n);P=kick(P) if rel else stretch(P,91) if a=='Reload' else P;loop=a=='ShootHold'
    else:
        P=clip(n);P=kick(P) if n=='ShootRelease' else P;loop=n.endswith('Loop') or n in('Idle','CrouchIdle','ShootHold')
        if n.startswith('Knockout'):P=kneesin(P,(11,19) if n=='Knockout' else None)
        if n.startswith('Slide'):w=(0,1.2,0)
        if n in('Reload','Crouch_Reload'):P=stretch(P,91)
    if n.startswith('Target_'):P=flat(P)
    elif not any(k in n for k in AIR):P=floor(P)
    return twist(P),loop,w
HEM=np.where((np.load('weights.npz')['lab']==4)&(D['co'][:,2]<.175))[0]
def cloth(a):
    import ck
    n,P,loop,w,g=a;P=[Pose(q,l) for q,l in zip(*P)];P=skirt(P,loop,windv=w,**g)
    if loop:P[-1]=P[0].copy()
    st=max(1,len(P)//40);r=[]
    for p in P[::st]:
        V=lbs(p);kn=max(p.pos('calf_l')[2],p.pos('calf_r')[2]);r.append(ck.through(V)[0]+900*max(0,V[HEM][:,2].max()-kn+.0));Q,L=pack(P);return n,Q.astype('f4'),L.astype('f4'),loop,np.mean(r)+.3*max(r),str(g)
def job(n):
    P,l,w=make(n);Q=np.array([p.Q for p in P]);L=np.array([p.L for p in P]);return n,(Q,L),l,w
if __name__=='__main__':
    t=time.time();names=sys.argv[1:] or sorted(set(ALL)|set(CY)|{'Splitter_Plant','Splitter_Pull','Splitter_Rise'})
    try:out=dict(np.load('new.npz'))
    except FileNotFoundError:out={}
    if not sys.argv[1:]:out={}
    with X(9) as x:
        J=list(x.map(job,names));best={}
        def go(gs,sel):
            K=sorted([(*j,g) for j in J if j[0] in sel for g in gs],key=lambda j:-len(j[1][0])*(4 if j[2] else 1))
            for r in x.map(cloth,K):
                if r[0] not in best or r[4]<best[r[0]][4]:best[r[0]]=r
        go([dict(gap=.028)],names);print('first pass',round(time.time()-t),'s',flush=True)
        bad=[n for n in names if best[n][4]>2];go([dict(gap=g) for g in(.014,.02,.036)]+[dict(gap=.02,sub=8,it=12)],bad)
    for n,(_,Q,L,l,sc,g) in best.items():out['Q_'+n]=Q;out['L_'+n]=L;out['loop_'+n]=l
    np.savez('new.npz',**out);print(len([k for k in out if k[0]=='Q']),'clips',round(time.time()-t),'s');print(sorted([(round(b[4]),n,b[5]) for n,b in best.items()],reverse=True)[:25])
