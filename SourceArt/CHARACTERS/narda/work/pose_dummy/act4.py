# Real people drive hips, legs and chest. On top: more slant, longer steps, faster timing, and skills layered over a body that keeps moving.
import act3
from act3 import *
from mocap import retarget,fk
from anime import yaw_all,at,PAR
from functools import lru_cache
YAW=lambda R:np.degrees(np.arctan2((R@np.array([0,-1.,0]))[0],-(R@np.array([0,-1.,0]))[1]));sm=lambda u:np.clip(u,0,1)**2*(3-2*np.clip(u,0,1))
raw=lru_cache(None)(retarget)
def seg(n,t,face='travel',rev=False,n_=None):
    """t: pairs (frame here, frame in the recording). face: which way becomes forward"""
    J=raw(n);t=np.array(t,float);T=PI(t[:,0],t[:,1])(np.arange(int(t[-1,0])+1)) if len(t)>2 else np.interp(np.arange(int(t[-1,0])+1),t[:,0],t[:,1]);a,b=sorted((int(T[0]),int(T[-1])))
    if face=='travel':d=J[b]['hips']-J[a]['hips'];y=np.degrees(np.arctan2(d[0],-d[1]))
    elif face=='body':m=np.mean([(J[i]['pelvis']+J[i]['spine_03'])@np.array([0,-1.,0]) for i in range(a,b+1)],0);y=np.degrees(np.arctan2(m[0],-m[1]))
    else:y=face
    return yaw_all([at(J,x) for x in T],-y,at(J,T[0])['hips'])
def shift(S,v):
    v=np.array([v[0],v[1],0.]);return [{k:(x+v if x.ndim==1 else x) for k,x in j.items()} for j in S]
def mix(a,b,u):
    o={k:(slerpR(a[k],b[k],u) if a[k].ndim==2 else a[k]*(1-u)+b[k]*u) for k in a}
    for b_,p in PAR:o[b_]=o[p]@slerpR(a[p].T@a[b_],b[p].T@b[b_],u)      # joint by joint, so a wrist can not flip
    return o
def join(S,k=5):
    """crossfade: the old motion keeps going while the new one takes over"""
    out=S[0]
    for B in S[1:]:
        B=shift(B,(out[-k//2]['hips']-B[k//2]['hips'])[:2]);out=out[:-k]+[mix(out[-k+i],B[i],sm((i+1)/(k+1))) for i in range(k)]+B[k:]
    return out
LEG=('pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r')
def fit(A_,B,lo,hi,k=5,tail=True):
    """where to cut a run so that its step matches the next (tail) or the previous motion"""
    d=lambda x,y:sum(aa(x[b],y[b]) for b in LEG);return min(range(lo,hi),key=lambda c:sum(d(A_[c-k+i],B[i]) if tail else d(B[len(B)-k+i],A_[c+i]) for i in range(k)))
def loop(S,times,lo,hi,k=4):
    """find where the step repeats and repeat it"""
    sg=lambda i,j:sum(aa(S[i][b],S[j][b]) for b in('pelvis','spine_03','upperarm_l','upperarm_r','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r'));c=[(sg(i,i+n)+sg(i+1,i+1+n),i,n) for n in range(lo,hi) for i in range(len(S)-n-k)]
    e,i,n=min(c);C_=S[i:i+n+k];return join([C_]*times,k),n
def style(S,slant=0,far=1.,g=1.,ga=1.,drop=0,eyes=.75,dirv=(0,-1),aim=0):
    """slant: whole body tips along dirv, from the feet. far: longer path and steps. g, ga: bigger twist and arm swing"""
    n=len(S);v=lambda x:np.broadcast_to(np.asarray(x,float),(n,)) if not callable(x) else np.array([x(i) for i in range(n)]);slant,g,ga,drop,eyes=map(v,(slant,g,ga,drop,eyes));o0=S[0]['hips'].copy();o0[2]=0;ref={}
    for b,p in PAR:
        L=[j[p].T@j[b] for j in S];M=np.mean(L,0);u,_,w=np.linalg.svd(M);ref[b]=u@np.diag([1,1,np.linalg.det(u@w)])@w
    AIR={q:np.convolve(np.pad([sm((j['ank_'+q][2]-h('foot_l')[2]-4)/14) for j in S],3,'edge'),[.06,.13,.2,.22,.2,.13,.06],'valid') for q in 'lr'}
    out=[];d=np.array([dirv[0],dirv[1],0.]);ax=np.cross((0,0,1),d)
    for i,j in enumerate(S):
        o=dict(j);Z=rot(ax,slant[i]) if abs(slant[i])>.01 else np.eye(3)
        for b,p in PAR:
            k=g[i] if b[:5]=='spine' else ga[i] if b[:5] in('upper','lower') else 1;o[b]=o[p]@slerpR(ref[b],j[p].T@j[b],k)
        for b in ['pelvis']+[b for b,_ in PAR]:o[b]=Z@o[b]
        o['hips']=(j['hips']-o0)*np.array([far,far,1.])+o0
        for q in 'lr':      # a foot on the ground scales with the path, a foot in the air keeps its natural reach
            b='ank_'+q;air=AIR[q][i];x=(j[b]-o0)*np.array([far,far,1.])+o0;y_=o['hips']+(j[b]-j['hips'])*np.array([1.04,1.04,1.]);o[b]=x*(1-air)+np.array([*y_[:2],j[b][2]])*air
        o['hips']=o['hips']+d*np.sin(np.radians(slant[i]))*38-np.array([0,0,drop[i]+abs(np.sin(np.radians(slant[i])))*9]);o['head']=slerpR(o['head'],rot((0,0,1),aim)@rot((1,0,0),4),eyes[i]);o['neck_01']=slerpR(o['neck_01'],o['head'],.45);out.append(o)
    return out
def arm(ch,q,p):
    d,bow,fl,pr,wr=p[:5];a=A[q];s=a['s'];U=fr(wv(d),wv(bow))@fr(a['u'],-nz(a['f']-a['u']*(a['f']@a['u']))).T;return U,rot(a['ax'],fl-a['f0'])@rot(a['f'],a['off']-s*pr),rot(a['k'],-s*wr)
def layer(S,q,keys,lag=(0,.8,1.6),soft=.25):
    """authored arm on a moving chest: shoulder first, forearm later, hand last. keys: (frame, pose or None for the body's own arm)"""
    O=[dict(j) for j in S];n=len(S);ch0=[j['spine_03'] for j in S]
    def val(f,z,i):
        ks=keys;f=np.clip(f,ks[0][0],ks[-1][0]);m=max(k for k,x in enumerate(ks) if x[0]<=f);m2=min(m+1,len(ks)-1);u=0 if m==m2 else (f-ks[m][0])/(ks[m2][0]-ks[m][0]);e=ks[m2][2] if len(ks[m2])>2 else 0;u=u**2 if e=='hit' else sm(u)
        def g(k):
            if ks[k][1] is None:P_=(ch0[i],S[i]['upperarm_'+q],S[i]['lowerarm_'+q],S[i]['hand_'+q]);return P_[z].T@P_[z+1]
            return arm(None,q,ks[k][1])[z]
        return slerpR(g(m),g(m2),float(u))
    for i in range(n):
        c=ch0[i]
        for z,b in enumerate(('upperarm_','lowerarm_','hand_')):c=c@val(i-lag[z],z,i);O[i][b+q]=c
    return O
def twist(S,keys,w=(('pelvis',.25),('spine_01',.45),('spine_02',.75),('spine_03',1.))):
    """chest turn, lean and tip in degrees over the running body; the legs stay with the person"""
    t=np.array([k[0] for k in keys],float);V_=np.array([k[1] for k in keys],float);O=[]
    for i,j in enumerate(S):
        e=PI(t,V_)(np.clip(i,t[0],t[-1]));o=dict(j);w_=dict(w)
        for b in('pelvis','spine_01','spine_02','spine_03','clavicle_l','clavicle_r','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r','hand_l','hand_r'):o[b]=eul(*(e*w_.get(b,1.)))@j[b]
        O.append(o)
    return O
def overlay(S,T,f0,win,off=.7):
    """a real throw from the waist up over other legs. win: frames to fade in and out"""
    O=[dict(j) for j in S];W_={'pelvis':.30,'spine_01':.5,'spine_02':.8,'spine_03':1,'clavicle_r':1,'upperarm_r':1,'lowerarm_r':1,'hand_r':1,'clavicle_l':1,'upperarm_l':off,'lowerarm_l':off,'hand_l':off}
    for i in range(len(T)):
        if 0<=f0+i<len(S):
            u=sm((i+1)/win)*sm((len(T)-i)/win)
            for b,w in W_.items():O[f0+i][b]=slerpR(S[f0+i][b],T[i][b],u*w)
    return O
RL=((.30,.60,-.95),(.9,-.7,-.1),78,5,0);RR=((-.40,.05,-1),(-.6,-1,0),66,15,8)
def stance(n,a=776):
    S=seg('13_17',[(0,a),(n-1,a+(n-1)*1.3)],'body');S=style(S,8,.75,1,1,5)
    for q,p in(('l',RL),('r',RR)):
        T=layer(S,q,[(0,p),(n,p)]);S=[{**j,**{b+q:slerpR(t[b+q],j[b+q],.22) for b in('upperarm_','lowerarm_','hand_')}} for j,t in zip(S,T)]
    return S
def run(n=3):S,c=loop(seg('143_01',[(0,0),(22,24)]),n,11,18);return S,c
def walk(n=3):S,c=loop(seg('16_22',[(0,0),(64,76)]),n,20,34);return S,c
RUN=dict(slant=13,far=1.06,g=1.25,ga=1.22,drop=2);WALK=dict(slant=12,far=1.12,g=1.5,ga=1.35,drop=3)
def phase(S,rel0,lo,hi):      # release when the left foot is far in front
    return max(range(lo,hi),key=lambda f:(S[f]['hips']-S[f]['ank_l'])[1]*1.-(S[f]['hips']-S[f]['ank_r'])[1]*.5)
THR=lambda:seg('124_13',[(0,141),(8,149),(11,152.5),(13,155.5),(15,158),(22,164)],0)      # release at 12
JAB=((-.90,-.30,-.20),(-.4,-.6,-.6),118,40,0),((-.30,1,.10),(-.7,0,-.7),6,75,0)
FLA=((-.95,.35,.10),(-.3,-.4,-1),122,35,-26);FLB=((-.55,1,.30),(-.5,-.1,-1),24,50,28)
def cl_flick(S,r):return twist(layer(S,'r',[(r-13,None),(r-5,FLA),(r-2,FLA),(r+1,FLB,'hit'),(r+4,FLB),(r+13,None)],lag=(0,.5,1.0)),[(r-13,(0,0,0)),(r-3,(-2,-3,-26)),(r+1,(10,-3,18)),(r+4,(7,-2,14)),(r+13,(0,0,0))])
def cl_duel(S,r):return twist(layer(S,'r',[(r-10,None),(r-4,JAB[0]),(r+1,JAB[1],'hit'),(r+7,JAB[1]),(r+15,None)],lag=(0,.4,.6)),[(r-10,(0,0,0)),(r-4,(-2,-4,-34)),(r+1,(10,0,28)),(r+7,(8,0,25)),(r+15,(0,0,0))],w=(('pelvis',.5),('spine_01',.65),('spine_02',.85),('spine_03',1.)))
_,D_,_r=sling_poses();SL,SR=D_['arm_l'][:5],D_['arm_r'][:5]
def cl_sling(S,r):
    SN=((-.15,1,-.02),(-1,-.1,-.7),88,60,0);b=twist(S,[(r-15,(0,0,0)),(r-8,(0,0,-44)),(r,(-1,0,-52)),(r+4,(-1,0,-56)),(r+15,(0,0,0))]);SR2=list(SR);SR2[0]=tuple(np.array(SR[0])/np.linalg.norm(SR[0])+np.array([-.3,-.35,0]));SR2[2]=SR[2]-14
    b=[{**j,'spine_03':slerpR(j['spine_03'],eul(8,0,-58),.5*sm((i-r+15)/7)*sm((r+15-i)/9))} for i,j in enumerate(b)]
    return layer(layer(b,'l',[(r-15,None),(r-8,SL),(r+4,SL),(r+15,None)],lag=(0,.3,.5)),'r',[(r-15,None),(r-8,SN),(r-3,SR),(r,SR),(r+2,tuple(SR2),'hit'),(r+5,tuple(SR2)),(r+15,None)],lag=(0,0,0))
def dash(d):
    """quick step from and back to the fighting stance"""
    w=lambda k,a,z:(lambda i:k*sm(i/a)*sm((z-i)/6))
    if d=='F':
        B=seg('102_30',[(0,12),(4,18),(8,25),(12,31),(15,35)])
        for j in B:j['hand_r']=j['lowerarm_r']@rot(A['r']['k'],8)      # the person held a ball, so the wrist is not usable
        B=style(B,w(5,4,17),1.55,1.2,1.2,w(4,3,17))
    if d=='R':B=style(seg('102_28',[(0,82),(4,88),(8,97),(12,104),(15,109)],'body'),w(20,3,16),1.7,1.1,1.3,w(4,3,17),dirv=(-1,0))
    if d=='L':B=style(seg('102_28',[(0,130),(4,137),(8,146),(12,153),(15,158)],'body'),w(20,3,16),1.7,1.1,1.3,w(4,3,17),dirv=(1,0))
    if d=='B':
        B=seg('143_05',[(0,65),(4,60),(8,55.5),(12,51),(15,48)],0);J=raw('143_05');v=J[62]['hips']-J[52]['hips'];y=-np.degrees(np.arctan2(v[0],-v[1]));B=yaw_all(B,y,B[0]['hips']);z0=min(j['hips'][2] for j in B)
        for j in B:
            z=min(j['ank_l'][2],j['ank_r'][2])-h('foot_l')[2];c=max(z,0)*.62
            for b in('hips','ank_l','ank_r'):j[b]=j[b]-np.array([0,0,c])
        B=style(B,w(-7,3,16),1.5,1.1,1.25,2)
    return B
def make(k):
    fr_=[(0,REST_),(99,REST_)];rel=99;kind='';A0=[(0,OPEN),(99,OPEN)]
    if k=='walk':S=style(walk(3)[0][:58],**WALK)
    if k=='run':S=style(run(5)[0][:50],**RUN)
    if k in('runjump','dashjump'):
        LP=[(0,8),(4,13),(9,18.5),(14,23),(18,27),(24,32),(30,36.5)];L_=seg('49_05',LP);up=lambda b:[{**j,**{x:j[x]+np.array([0,0,b*max(min(j['ank_l'][2],j['ank_r'][2])-h('foot_l')[2]-3,0)]) for x in('hips','ank_l','ank_r')}} for j in L_]
        if k=='runjump':R_=style(run(5)[0],**RUN);M_=style(up(.25),15,1.7,1.15,1.2,2);a=fit(R_,M_,18,36);b=fit(R_,M_,0,17,tail=False);S=join([R_[a-20:a] if a>=20 else R_[:a],M_,R_[b:b+22]],5)
        else:R_=style(run(5)[0],**RUN);M_=style(up(.75),lambda i:16*sm(1-i/20)+5,2.0,1.2,1.3,0);D=dash('F');a=fit(D,M_,10,16);b=fit(R_,M_,0,17,tail=False);S=join([stance(12),D[:a],M_,R_[b:b+18]],5)
        fr_=A0
    if k[:5]=='dash_':S=join([stance(9),dash(k[5]),stance(18,790)],5);fr_=[(0,REST_),(8,OPEN),(20,OPEN),(26,REST_)]
    if k in('walkflick','walktoss'):S=style(walk(3)[0][:54],**WALK)
    if k=='walkflick':rel=phase(S,0,18,40);S=cl_flick(S,rel);kind='spark'
    if k in('runtoss','runsling','runduel'):S=style(run(5)[0][:46],**RUN)
    if k=='runtoss':rel=phase(S,0,18,32);S=overlay(S,style(THR(),12,1,1.15,1.05),rel-12,5);kind='stone'
    if k=='runsling':rel=26;S=cl_sling(S,rel);kind='sling'
    if k=='toss':rel=17;S=join([stance(10),style(THR(),8,1.1,1.25,1.05,1),stance(16,790)],5);kind='stone'
    if k=='flick':rel=15;S=cl_flick(stance(38,776),rel);kind='spark'
    if k=='duel':rel=99;S=cl_duel(stance(40,106),15)
    if k in('flick','duel'):       # the weight goes with the arm: step in, then come back
        for i,j in enumerate(S):
            u=sm((i-9)/6)*sm((34-i)/12);b=sm(i/8)*sm((14-i)/6);j['hips']=j['hips']+np.array([0,-11*u+6*b,-5*u-2*b]);j['ank_l']=j['ank_l']+np.array([0,-16*u,7*np.sin(np.pi*np.clip((i-8)/7,0,1))+5*np.sin(np.pi*np.clip((i-22)/12,0,1))])
    r=rel
    if kind=='spark':fr_=[(0,REST_),(r-8,REST_),(r-4,FLK),(r,FLK),(r+1,FLK2),(r+5,FLK2),(r+11,REST_)]
    if kind=='stone':fr_=[(0,PINCH),(r,PINCH),(r+1.5,OPEN),(r+6,OPEN),(r+12,REST_)]
    if kind=='sling':fr_=[(0,REST_),(r-13,REST_),(r-9,PINCH),(r,PINCH),(r+1,OPEN),(r+5,OPEN),(r+11,REST_)]
    if k=='duel':fr_=[(0,REST_),(6,REST_),(10,FIST),(24,FIST),(30,REST_)]
    o=S[0]['hips'].copy();S=shift(S,-o[:2]);return S,fr_,rel,kind
NAMES=dict(walk='WALK',run='RUN',runjump='RUNNING JUMP',dash_F='DASH: forward',dash_R='DASH: right',dash_L='DASH: left',dash_B='DASH: backward',dashjump='DASH JUMP',walkflick="WALK + BLINDMAN'S FLICK",runtoss='RUN + HOPSCOTCH BLINK toss',runsling='RUN + SLINGSHOT',toss='HOPSCOTCH BLINK toss',flick="BLINDMAN'S FLICK",duel='ROCK PAPER DUEL call')
def job4(k):
    J,fr_,rel,kind=make(k);n=len(J);S=[fk(j,GRIP,fk6(fr_,i)) for i,j in enumerate(J)];X=np.array([skin(*s) for s in S],dtype='f4');up=np.maximum(-X[:,:,2].min(1),0);X[:,:,2]+=up[:,None]
    c=dict(rel=rel,kind=kind,wy=-280 if k=='walkflick' else 0);pr=np.array([p+np.array([0,0,u],'f4') for p,u in zip(props(c,S),up)]) if kind else np.array(props(dict(rel=99,kind=''),S))
    T=lambda x:np.array([aa(s[0][x],u[0][x]) for s,u in zip(S,S[1:])]);rl=lambda x,y:np.array([aa(s[0][x].T@s[0][y],u[0][x].T@u[0][y]) for s,u in zip(S,S[1:])])
    pt=[T('pelvis'),rl('pelvis','spine_03'),rl('spine_03','head'),rl('spine_03','upperarm_l'),rl('spine_03','upperarm_r'),rl('upperarm_l','lowerarm_l'),rl('upperarm_r','lowerarm_r'),rl('pelvis','thigh_l'),rl('pelvis','thigh_r')];still=np.mean([(p<1).mean() for p in pt]);gl=np.mean([all(np.linalg.norm(s[1]['ball_'+q]-u[1]['ball_'+q])<.3 for q in 'lr') for s,u in zip(S,S[1:])]);H_=np.array([s[1]['pelvis'] for s in S]);sp=np.linalg.norm(np.diff(H_,axis=0)[:,:2],axis=1);ln=np.array([np.degrees(np.arctan2(np.linalg.norm((s[1]['neck_01']-s[1]['pelvis'])[:2]),(s[1]['neck_01']-s[1]['pelvis'])[2])) for s in S])
    knee=max(aa(s[0]['calf_'+q],u[0]['calf_'+q]) for s,u in zip(S,S[1:]) for q in 'lr');hw=max(aa(s[0]['lowerarm_'+q].T@s[0]['hand_'+q],u[0]['lowerarm_'+q].T@u[0]['hand_'+q]) for s,u in zip(S,S[1:]) for q in 'lr');hd=np.linalg.norm(np.diff([s[1]['hand_r']-s[1]['pelvis'] for s in S],axis=0),axis=1)
    pop=max((aa(s[0]['lowerarm_'+q].T@s[0]['hand_'+q],u[0]['lowerarm_'+q].T@u[0]['hand_'+q]),q,i+1) for i,(s,u) in enumerate(zip(S,S[1:])) for q in 'lr');sh=max((aa(s[0]['calf_'+q],u[0]['calf_'+q]),q,i+1) for i,(s,u) in enumerate(zip(S,S[1:])) for q in 'lr')
    return k,X,H_,np.array([s[1]['middle_01_r'] for s in S]),pr,f"{k:9s} {n:2d} frames | asleep {still:3.0%} glued {gl:3.0%} | top speed {sp.max()*30/100:.1f} m/s, path {np.linalg.norm(H_[-1]-H_[0]):.0f} cm | slant mean {ln.mean():.0f} max {ln.max():.0f} | release {rel} hand fastest {hd.argmax()+1} | shin turn {knee:.0f} hand on wrist {hw:.0f} | sunk {up.max():.1f} | {pop[1]}{pop[2]} {sh[1]}{sh[2]}"
if __name__=='__main__':
    import sys;pick=sys.argv[1:] or list(NAMES)
    with X_(4) as x:R=list(x.map(job4,pick))
    Xs,pose,C,PV,meta,n0=[],[],[],[],[],0
    for k,X,B,H_,pr,msg in R:
        print(msg);n=len(X);meta.append((k,n,NAMES[k]));cb=B[0].copy()
        for i in range(n):
            cb=cb+(B[i]-cb)*(.34 if i else 1);sd=k in('dash_L','dash_R');m=B[max(i-2,0):i+3].mean(0);z=60+max(m[2]-76,0)*.9
            pose+=[n0+i]*2;C+=[dead(cb),cam(-20 if sd else -62 if 'flick' in k or 'duel' in k else -78,4,430,(m[0],m[1]-4,z),26)]
        n0+=n;Xs.append(X);PV.append(pr)
    m=max(map(len,PF));np.savez('a4.npz',X=np.concatenate(Xs),pose=np.array(pose),cam=np.array(C),PV=np.concatenate(PV),PF=np.array([f+[-1]*(m-len(f)) for f in PF]),PC=np.array(PC));json.dump(meta,open('a4.json','w'));print(n0)
