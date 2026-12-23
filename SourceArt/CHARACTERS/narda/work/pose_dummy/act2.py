# motion from designed poses. Each joint is a spring that chases its pose: hips start first, chest, arm, forearm and fingers follow later.
# So order, drag, overshoot, settle and curved paths come from the physics, not from sliding between pictures.
from cool import *;from scipy.interpolate import PchipInterpolator as PI
from concurrent.futures import ProcessPoolExecutor as X_
import json
SUB=10
LAG=dict(pel=0,hip=0,back=.9,look=.5,sh=1.0,up=1.7,an=2.4)          # frames behind the hips
STF=dict(pel=.85,hip=1,back=1.05,look=1.0,sh=1,up=1.15,an=1.3);DMP=dict(pel=.80,hip=.72,back=.66,look=.80,sh=.7,up=.58,an=.70)
# (pose, frame at which the hips leave for it, speed in turns a second, frames for a step of the feet)
CL=dict(
 toss=dict(name="HOPSCOTCH BLINK: toss",n=50,seq=[(READY,0,5,4),(T1,2,4.6,5),(T2,10,9.5,3),(T3,18,4.2,6),(READY,37,3.6,7)],hit=[(11,16)],az=-34),
 flick=dict(name="BLINDMAN'S FLICK: right",n=48,seq=[(READY,0,5,4),(F1,2,4.8,5),(F2,10,9.5,3),(F3,18,5,4),(READY,36,3.6,7)],hit=[(11,16)],az=-6),
 duel=dict(name="ROCK PAPER DUEL: call",n=64,seq=[(READY,0,5,4),(D1,2,4.4,5),(D2,12,5.5,5),(D3,20,10,3),(D4,27,5.5,4),(READY,51,3.6,7)],hit=[(21,26)],az=-24),
 throws=dict(name="ROCK, PAPER, SCISSORS",n=76,seq=[(READY,0,5,4),(D1,2,5.5,4),(ROCK,9,9,3),(D1,23,6,4),(PAPR,29,8.5,4),(D1,45,6,4),(SCIZ,51,8.5,4),(READY,68,4,7)],hit=[(10,14),(30,34),(52,56)],az=-20))
def lg(M):
    a=np.arccos(np.clip((np.trace(M)-1)/2,-1,1));v=np.array([M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1]])
    return v*0 if a<1e-6 or np.linalg.norm(v)<1e-9 else v/np.linalg.norm(v)*a
ex=lambda w:np.eye(3) if np.linalg.norm(w)<1e-9 else rot(w,np.degrees(np.linalg.norm(w)))
def play(c):
    Q=[(controls(p),t,s,st) for p,t,s,st in c['seq']];S={};Vl={};fr_=[]
    keys=[k for k in Q[0][0] if k.split('_')[0] in LAG and not k.startswith('arm')]
    for k in keys:S[k]=np.array(Q[0][0][k],float);Vl[k]=np.zeros(3 if S[k].ndim==2 else S[k].shape)
    for f in range(c['n']):
        if f:
            for sb in range(SUB):
                t=f-1+(sb+1)/SUB;dt=1/30/SUB
                for k in keys:
                    g=k.split('_')[0];i=max(j for j,q in enumerate(Q) if t-LAG[g]*(1 if q[2]<8 else 1.35)>=q[1] or j==0);C_,t0,sp,_=Q[i];w=2*np.pi*sp*STF[g]*.62*(np.array([1,.8,.5]+[.9]*6) if g=='an' else 1);z=DMP[g];T=C_[k];held=t-t0
                    if np.ndim(T)==2:
                        e=lg(T@S[k].T);Vl[k]=Vl[k]+(w*w*e-2*z*w*Vl[k])*dt;S[k]=ex(Vl[k]*dt)@S[k]
                    else:
                        T=np.array(T,float)
                        if k=='pel':T=T+np.array([0,0,-1.6*min(max(held-4,0)/14,1)+.35*np.sin(t*.35)])      # weight keeps sinking in a hold
                        if k=='back':T=T+np.array([1.1*np.sin(t*.35+1),0,0])                                  # breath
                        Vl[k]=Vl[k]+(w*w*(T-S[k])-2*z*w*Vl[k])*dt;S[k]=S[k]+Vl[k]*dt
        o={k:v.copy() for k,v in S.items()}
        for q in 'lr':
            a=o['an_'+q]
            for i,l in enumerate(('elbow','pron','wrist')):a[i]=np.clip(a[i],*LIM[l])
            a[3:9]=np.clip(a[3:9],0,[1,1,1,1,1,2]);i=max(j for j,x in enumerate(Q) if f>=x[1]);B=np.array(Q[i][0]['leg_'+q],float);A0=np.array(Q[max(i-1,0)][0]['leg_'+q],float);d=Q[i][3];u=np.clip((f-Q[i][1])/d,0,1);u=u*u*(3-2*u);L=A0+(B-A0)*u;L[2]+=np.sin(np.pi*u)*min(9,np.hypot(*(B-A0)[:2])*.30);o['leg_'+q]=L
        for i,l in enumerate(('lean','tip','turn')):o['back'][i]=np.clip(o['back'][i],LIM[l][0]-4,LIM[l][1]+4)
        fr_.append(solve(o))
    return fr_
HANDW={q:np.clip(sum(W[:,ix[b]] for b in BN if b.endswith('_'+q) and any(k in b for k in('hand','index','middle','ring','pinky','thumb'))),0,1) for q in 'lr'};FOREW={q:W[:,ix['lowerarm_'+q]] for q in 'lr'}
aa=lambda A_,B_:np.degrees(np.arccos(np.clip((np.trace(A_.T@B_)-1)/2,-1,1)))
def job(k):
    c=CL[k];HIT.clear();S=play(c);n=len(S);X=[];q='r';hv=np.array([s[1]['hand_r'] for s in S]);sp=np.r_[0,np.linalg.norm(np.diff(hv,axis=0),axis=1)]
    for i,(R,P,TW) in enumerate(S):
        Y=skin(R,P,TW);hot=any(a<=i<=b for a,b in c['hit']);st=np.clip((sp[i]-24)/30,0,1)*hot
        if st>0:        # one or two frames: long arm, big hand
            v=hv[i]-hv[i-1];d=nz(P['hand_r']-P['lowerarm_r']);tt=np.clip((Y-P['lowerarm_r'])@d/np.linalg.norm(P['hand_r']-P['lowerarm_r']),0,1);Y=Y+((FOREW[q]*tt+HANDW[q])*st*8)[:,None]*d;Y=Y+(HANDW[q]*st*.4)[:,None]*(Y-P['hand_r']-st*8*d)
        X.append(Y.astype('f4'))
    tip=np.array([s[1]['middle_01_r'] for s in S]);el=np.array([s[1]['lowerarm_r'] for s in S]);TR=[];x=np.arange(n)
    for i in range(n):
        g=max([np.clip(min((i-a+1)/1.5,(b+1.5-i)/2.5),0,1) for a,b in c['hit']]);kk=np.linspace(max(i-3.2,0),i,16);p=PI(x,tip)(kk);o=p-PI(x,el)(kk);o/=np.linalg.norm(o,axis=1,keepdims=True);w=np.linspace(0,1,16)[:,None]*7*g;TR.append(np.stack([p-o*w*.5,p+o*w],1)[None])
    V_=lambda b,a,z:a+1+int(np.argmax(np.linalg.norm(np.diff([s[1][b] for s in S[a:z]],axis=0),axis=1)));T_=lambda b,a,z:a+1+int(np.argmax([aa(s[0][b],u[0][b]) for s,u in zip(S[a:z],S[a+1:z])]))
    a=c['hit'][0][0]-2;z=a+9;low=min(y[:,2].min() for y in X);hand=max(aa(s[0]['lowerarm_'+e].T@s[0]['hand_'+e],u[0]['lowerarm_'+e].T@u[0]['hand_'+e]) for s,u in zip(S,S[1:]) for e in 'lr')
    slide=0
    for e in 'lr':
        b=np.array([s[1]['ball_'+e] for s in S])
        for i in range(1,n):
            if not any(t<=i<=t+d+1 for _,t,_,d in c['seq']):slide=max(slide,np.linalg.norm(b[i]-b[i-1]))
    rep=f"{k}: top speed frame hips {T_('pelvis',a,z)} chest {T_('spine_03',a,z)} elbow {V_('lowerarm_r',a,z)} hand {V_('hand_r',a,z)} | hand {sp.max():.0f} cm a frame | worst hand turn on the wrist {hand:.0f} a frame | planted feet slide {slide:.1f} cm | lowest {low:.1f} | limits passed {sorted(set((h_[0],h_[1]) for h_ in HIT),key=str)[:7]}"
    return k,np.array(X),np.array([s[1]['pelvis'] for s in S]),np.array(TR),rep
if __name__=='__main__':
    with X_(4) as x:R=list(x.map(job,CL))
    pose=[];C=[];n0=0;meta=[]
    for k,X,B,TR,rep in R:
        print(rep);c=CL[k];n=len(X);meta.append((k,n));hx=c['hit'][0][0]+1;sm=lambda i:B[max(i-3,0):i+4].mean(0)
        for i in range(n):
            b=sm(i);near=max(np.clip(1-abs(i-(a+3))/5,0,1) for a,_ in c['hit']);sh=np.zeros(3)
            if any(a+1<=i<=a+3 for a,_ in c['hit']):sh=np.array([(-1)**i*2.,0,(-1)**(i//2)*2.])
            pose.append(n0+i);C.append(cam(c['az'],-4,238-22*near,(b[0]*.6+sh[0],b[1]*.6-6,60+sh[2]),46));pose.append(n0+i);C.append(cam(-160,10,430,(b[0]*.6,b[1]*.6-8,66),26))
        n0+=n
    np.savez('c2.npz',X=np.concatenate([r[1] for r in R]),pose=np.array(pose),cam=np.array(C),trail=np.concatenate([r[3] for r in R]));json.dump(meta,open('c2.json','w'))
    o=0;S=[]
    for k,n in meta:
        for v in(0,1):S+=[2*(o+f)+v for f in np.linspace(2,n-6,14).astype(int)]
        o+=n
    P=np.load('c2.npz');np.savez('c2p.npz',X=P['X'],pose=P['pose'][S],cam=P['cam'][S],trail=P['trail'])
