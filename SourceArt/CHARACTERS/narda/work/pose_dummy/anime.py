# real motion first, anime on top: new timing, bigger body, stretch and trail. The person's own order (hips, chest, arm) stays.
from mocap import *;from poses import cam;from scipy.interpolate import PchipInterpolator as PI
from concurrent.futures import ProcessPoolExecutor as X_
OPEN=(.15,.15,.6);FIST=(1,1,0);HOLD=(.75,.8,0);RELAX=(.35,.3,.1)
def yaw_all(J,a,o):
    Z=rot((0,0,1),a);out=[]
    for j in J:
        k={}
        for n,v in j.items():
            if v.ndim==2:k[n]=Z@v
            else:w=v-np.array([o[0],o[1],0]);k[n]=Z@w
        out.append(k)
    return out
def at(J,t):
    i=int(np.clip(np.floor(t),0,len(J)-2));u=float(np.clip(t-i,0,1));return {k:(slerpR(J[i][k],J[i+1][k],u) if J[i][k].ndim==2 else J[i][k]*(1-u)+J[i+1][k]*u) for k in J[i]}
PAR=[('spine_01','pelvis'),('spine_02','spine_01'),('spine_03','spine_02'),('neck_01','spine_03'),('head','neck_01')]+[(b+q,p+q if p!='spine_03' else p) for q in 'lr' for b,p in(('clavicle_','spine_03'),('upperarm_','clavicle_'),('lowerarm_','upperarm_'),('hand_','lowerarm_'))]
def push(j,ref,g,ga,drop,lead=0,face=.0):
    """bigger: each joint goes further from the calm pose it had, hips go lower, feet stay planted"""
    o=dict(j);yw=lambda R:np.degrees(np.arctan2(R[0,1]*-1,R[1,1]));o['pelvis']=slerpR(rot((0,0,1),yw(j['pelvis'])),j['pelvis'],1+(g-1)*.8)
    for b,p in PAR:
        L=j[p].T@j[b];L0=ref[p].T@ref[b]
        k=g if b[:5]=='spine' else ga if b[:5] in('upper','clavi') else 1
        o[b]=o[p]@slerpR(L0,L,k)
    # eyes on the target
    o['head']=slerpR(o['head'],rot((1,0,0),4),face);o['neck_01']=slerpR(o['neck_01'],o['head'],face*.4)
    o['hips']=j['hips']+np.array([0,-lead,-drop]);return o
def wsum(*n):return W[:,[ix[x] for x in n]].sum(1)
HANDW={q:np.clip(sum(W[:,ix[b]] for b in BN if b.endswith('_'+q) and any(k in b for k in('hand','index','middle','ring','pinky','thumb'))),0,1) for q in 'lr'};FOREW={q:W[:,ix['lowerarm_'+q]] for q in 'lr'}
def build(c):
    J=retarget(c['src']);sf=c['face'];o=J[int(c['t'][0][1])]['hips'];J=yaw_all(J,sf,o);t=np.array(c['t'],float);n=int(t[-1,0])+1;T=PI(t[:,0],t[:,1])(np.arange(n));cv=lambda k,d:PI(*np.array(c[k],float).T)(np.arange(n)) if k in c else np.full(n,d)
    g,ga,dr,le,st,tr=cv('g',1.),cv('ga',1.),cv('drop',0.),cv('lead',0.),cv('stretch',0.),cv('trail',0.);fc=cv('look',.5);air=c.get('air',0);ref=at(J,c['ref']);X=[];S=[];TR=[];B=[];cl=lambda i,q:tuple(np.array([np.interp(i,[k[0] for k in c['cu_'+q]],[k[1][z] for k in c['cu_'+q]]) for z in range(3)]))
    for i in range(n):
        j=push(at(J,T[i]),ref,g[i],ga[i],dr[i],le[i],fc[i])
        if air:
            up=max(min(j['ank_l'][2],j['ank_r'][2])-h('foot_l')[2]-2.0,0)*air;j['hips'][2]+=up
            for q in 'lr':j['ank_'+q]=j['ank_'+q]+np.array([0,0,up])
            wing=.5*(wing if i else 25)+.5*min(28+1.6*up,68)     # arms fly open in the air and lag a little behind
            for q in 'lr':
                M=rot(j['spine_03']@np.array([0,1.,0]),-A[q]['s']*wing)
                for b in('upperarm_','lowerarm_','hand_'):j[b+q]=M@j[b+q]
        r=fk(j,cl(i,'l'),cl(i,'r'));Y=skin(*r);R,P,_=r
        if st[i]>0:      # one or two frames only: long arm, big hand
            for q in c['hit']:
                d=nz(P['hand_'+q]-P['lowerarm_'+q]);tt=np.clip((Y-P['lowerarm_'+q])@d/np.linalg.norm(P['hand_'+q]-P['lowerarm_'+q]),0,1);Y=Y+((FOREW[q]*tt+HANDW[q])*st[i]*9)[:,None]*d;pv=P['hand_'+q]+st[i]*9*d;Y=Y+(HANDW[q]*st[i]*.45)[:,None]*(Y-pv)
        lo=Y[:,2].min();
        if lo<0:Y=Y+np.array([0,0,-lo])*np.exp(-np.maximum(Y[:,2],0)/60)[:,None]
        X.append(Y.astype('f4'));S.append(r);B.append(P['pelvis'])
    # trail: where the hand was, sampled between frames
    fine=np.linspace(0,n-1,(n-1)*6+1);H_={q:np.array([s[1]['middle_01_'+q] for s in S]) for q in c['hit']};RB=[]
    for i in range(n):
        rb=[]
        for q in c['hit']:
            k=np.linspace(max(i-3.2,0),i,16);p=PI(np.arange(n),H_[q])(k);el=PI(np.arange(n),np.array([s[1]['lowerarm_'+q] for s in S]))(k);ou=p-el;ou/=np.linalg.norm(ou,axis=1,keepdims=True);w=np.linspace(0,1,16)[:,None]*7*tr[i];rb.append(np.stack([p-ou*w*.5,p+ou*w],1))
        RB.append(np.array(rb))
    return c['name'],np.array(X),np.array(B),np.array(RB),S,T
CL=dict(
 toss=dict(name='HOPSCOTCH BLINK  toss',src='124_13',face=0,ref=118,hit='r',t=[(0,128),(3,136),(6,143.5),(9,146.5),(10,148.5),(11,151),(12,153.6),(13,156),(15,158),(22,160.5),(28,166),(36,176)],g=[(0,1),(8,1.35),(11,1.2),(13,.62),(20,.6),(30,.8),(36,1)],ga=[(0,1),(8,1.1),(12,1.12),(20,1.08),(36,1)],drop=[(0,0),(8,6),(11,3),(13,12),(20,11),(28,3),(36,0)],stretch=[(0,0),(10,0),(11,.8),(12,1),(13,.25),(14,0),(36,0)],trail=[(0,0),(9,0),(11,1),(14,1),(18,0),(36,0)],look=[(0,.7),(12,.55),(36,.6)],cu_l=[(0,RELAX),(6,OPEN),(36,RELAX)],cu_r=[(0,HOLD),(11,HOLD),(12.5,OPEN),(24,OPEN),(36,RELAX)]),
 hop=dict(name='HOPSCOTCH BLINK  hop',src='75_13',face=0,ref=88,hit='',air=1.6,t=[(0,8),(4,13),(9,17.5),(12,20.5),(16,24),(21,28.5),(24,31.5),(28,35),(33,39.5),(36,42.5),(41,46),(46,49.5)],g=[(0,1.2),(46,1.2)],ga=[(0,1.35),(46,1.35)],drop=[(0,2),(46,2)],look=[(0,.2),(46,.2)],cu_l=[(0,OPEN),(46,OPEN)],cu_r=[(0,OPEN),(46,OPEN)]),
 duel=dict(name='ROCK PAPER DUEL  call',src='124_01',face=0,ref=60,hit='r',t=[(0,102),(4,103.2),(9,104.4),(11,105.4),(12,106.8),(13,108.6),(14,110.3),(15,111.4),(17,112.2),(29,113.2),(36,113.9)],g=[(0,1),(9,1.45),(12,1.3),(15,.55),(29,.5),(36,.5)],ga=[(0,1),(9,1.12),(36,1)],drop=[(0,2),(9,7),(12,5),(16,14),(29,13),(36,11)],stretch=[(0,0),(12,0),(13,.8),(14,1),(15,.3),(16,0),(36,0)],trail=[(0,0),(10,0),(12,1),(16,1),(21,0),(36,0)],look=[(0,.7),(36,.7)],cu_l=[(0,RELAX),(8,OPEN),(20,OPEN),(36,RELAX)],cu_r=[(0,FIST),(36,FIST)]))
def face_of(c):
    J=retarget(c['src']);k=c['t']
    if c['hit']:
        S=[fk(J[i]) for i in range(int(k[0][1]),int(k[-1][1]))];p=np.array([s[1]['hand_r'] for s in S]);v=np.diff(p,axis=0);i=np.argmax(np.linalg.norm(v[:,:2],axis=1));d=v[max(i-1,0):i+2].sum(0)
    else:d=J[int(k[-3][1])]['hips']-J[int(k[0][1])]['hips']
    return -np.degrees(np.arctan2(d[0],-d[1]))
def run(k):
    c=dict(CL[k]);c['face']=face_of(c);return (k,)+build(c)
ang_=lambda A_,B_:np.degrees(np.arccos(np.clip((np.trace(A_.T@B_)-1)/2,-1,1)))
def report(k,S,T,hit):
    V_=lambda b:np.linalg.norm(np.diff([s[1][b] for s in S],axis=0),axis=1);t=lambda b:np.array([ang_(s[0][b],u[0][b]) for s,u in zip(S,S[1:])]);q='r'
    hw=[np.degrees(np.arccos(np.clip((s[0]['lowerarm_'+z]@A[z]['f'])@(s[0]['hand_'+z]@A[z]['g']),-1,1))) for s in S for z in 'lr'];hr=[max(ang_(s[0]['lowerarm_'+z].T@s[0]['hand_'+z],u[0]['lowerarm_'+z].T@u[0]['hand_'+z]) for z in 'lr') for s,u in zip(S,S[1:])]
    print(k,'| top speed frame: hips',int(np.argmax(t('pelvis'))),'chest',int(np.argmax(t('spine_03'))),'elbow',int(np.argmax(V_('lowerarm_r'))),'hand',int(np.argmax(V_('hand_r'))),'| hand cm a frame %.0f'%V_('hand_r').max(),'| wrist worst %.0f'%max(hw),'| hand turn worst %.0f'%max(hr),'| hip drop %.0f'%(np.ptp([s[1]['pelvis'][2] for s in S])))
if __name__=='__main__':
    with X_(3) as x:R=list(x.map(run,CL))
    P=[];C=[];pose=[];TR=[];ti=[];meta=[];n0=0
    for k,nm,X,B,RB,S,T in R:
        report(k,S,T,CL[k]['hit']);meta.append((k,len(X)))
        for i in range(len(X)):
            b=B[i] if not CL[k]['hit'] else B[:i+1][-6:].mean(0);sh=np.zeros(3)
            for a in((-160,10,400),(-48,4,400)):
                pose.append(n0+i);C.append(cam(*a,at=(b[0]*.8,b[1]*.8-8,64),fov=26));ti.append(n0+i)
        TR+=[r if len(r) else np.zeros((1,16,2,3)) for r in RB];P.append(X);n0+=len(X)
    np.savez('an.npz',X=np.concatenate(P),pose=np.array(pose),cam=np.array(C),trail=np.array(TR));import json;json.dump(meta,open('an.json','w'))
