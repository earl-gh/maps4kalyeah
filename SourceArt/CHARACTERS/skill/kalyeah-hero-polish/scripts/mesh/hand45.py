# the new hand as clean quads: one plan (hsdf.py), both hands the same, joined to the fitted child forearm
import json
from geo import *
import hsdf as S,os
RI_=int(os.environ.get('RI','3'))
WA_,WB_=json.loads(os.environ.get('WAB','[0.45,0.25]'))
from hsdf import FN,trace,onto,skin,palm
N=json.load(open('../nrd/narda.json'));H=dict(zip(N['names'],np.array(N['H'],float)));z=np.load('armh.npz',allow_pickle=True);out={}
fing_={f:S.finger(f) for f in FN+['thumb']}
def build(q):
    a_=N['K']['A'][q];h0=H['hand_'+q];g=nz(np.array(a_['g']));k=nz(np.array(a_['k'])-g*(np.array(a_['k'])@g));n_=np.cross(g,k);n_=n_*np.sign(n_@np.array(a_['pn']));M=np.stack([g,k,n_],1);L=lambda p:(np.asarray(p)-h0)@M;Wd=lambda p:np.asarray(p)@M.T+h0
    V,W,B=z['V'+q],z['W'+q],[str(x) for x in z['B'+q]];T=tris(z['F'+q]);h=lambda b:H[b+'_'+q];ww=lambda nn:W[:,[i for i,b in enumerate(B) if b.startswith(nn)]].sum(1);up=n_;VL=L(V)
    P=[];F=[];KL=[];TG={}
    def add(p):P.append(np.asarray(p,float));return len(P)-1
    # arm rows from the child scan
    def frame(d,u0):
        u=nz(u0-d*(u0@d));s=nz(np.cross(d,u));return u,s*np.sign(s@(-k) or 1)
    aT=T[(ww('hand')[T]<.9).all(1)&((W[:,2:].sum(1)-ww('hand'))[T]<.3).all(1)]
    def oval(c,d,Ts):
        u,sd=frame(d,up);c=c.copy()
        for _ in range(5):
            dr=np.array([np.cos(a)*sd+np.sin(a)*u for a in np.linspace(0,2*np.pi,24,False)]);t=ray(V,Ts,np.repeat(c[None],24,0),dr);o=np.isfinite(t);x=dr[o]*t[o][:,None];c=c+(x.max(0)+x.min(0))/2*.8
        a=np.radians(np.r_[np.linspace(162,18,9),0,np.linspace(-18,-162,9),180]);dr=np.array([np.cos(b)*sd+np.sin(b)*u for b in a]);t=ray(V,Ts,np.repeat(c[None],20,0),dr);return c+dr*np.where(np.isfinite(t),t,np.nanmedian(t))[:,None]
    A0,E0,wr=h('upperarm'),h('lowerarm'),h0;ua=nz(E0-A0);fa=nz(wr-E0);LU,LF=np.linalg.norm(E0-A0),np.linalg.norm(wr-E0);el=nz(ua+fa);rows=[]
    for kind,t in(('u',.20),('u',.42),('u',.62),('u',.80),('u',.90),('e',0),('f',.10),('f',.20),('f',.36),('f',.55),('f',.74),('f',.89)):
        c,d=(A0+ua*LU*t,ua) if kind=='u' else (E0,el) if kind=='e' else (E0+fa*LF*t,fa);rows.append([L(p) for p in oval(c,d,aT)])
    # wrist and one row behind it from the plan of the hand
    ang=np.radians(np.r_[np.linspace(162,18,9),0,np.linspace(-18,-162,9),180])
    def cut(x,tilt=0):
        c=np.array([x,0,-.55]);d=np.stack([0*ang,-np.cos(ang),np.sin(ang)],1);return c+d*trace(np.repeat(c[None],20,0),d,palm)[:,None]
    wrow=cut(.35);r89=np.array(rows[-1]);w1_=cut(1.15)
    # the wrist bends over four rows, not over one: a row in the middle of the last arm row and the wrist, and one past the wrist
    rows.append(list((r89+wrow)/2+(np.array([0,0,0.]))));rows.append(list(wrow));rows.append(list(w1_));nA=len(rows)
    KC=np.array([S.K[f] for f in FN],float)
    K1=[KC[i] for i in range(4)];D1=[nz(S.J[f][1]-S.J[f][0]) for f in FN];Li=[S.LEN[f][0] for f in FN]
    kn=[K1[0]+[.0,.75,-.30]]+[x for i in range(4) for x in(K1[i]+[.12,0,-.35],((K1[i]+K1[i+1])/2+(D1[i]+D1[i+1])*.13+[0,0,-.30]) if i<3 else K1[3]+[.0,-.62,-.25])]
    def ud(p):
        o=[]
        for sg in(1,-1):
            t=trace(p,np.repeat([[0,0,1.*sg]],len(p),0));q=p+np.outer(np.where(np.isfinite(t),t,.5),[0,0,1.*sg]);m=~np.isfinite(t);q[m]=onto(q[m]) if m.any() else q[m];o.append(q)
        return o
    def out_(m,sg):
        t=trace(m,[0,sg,0])[0];return m+np.array([0,sg,0])*t if np.isfinite(t) else onto((m+np.array([0,.4*sg,0]))[None])[0]
    TOP=[];BOT=[];S0=[];S1=[]
    for r,t in enumerate((.20,.46,.72,.95,1.)):
        base=np.array([(w1_[j]+w1_[18-j])/2*(1-t)+kn[j]*t for j in range(9)]);x,y=ud(base)
        if t==1.:
            # under the fingers the crease lies further out than the knuckles
            b2=base+np.array([[.92,0,-.12]]*9)+np.outer(-abs(np.arange(9)%2-1)*0,[1,0,0]);y=ud(b2)[1]
        TOP.append(x);BOT.append(y);m0,m1=(x[0]+y[0])/2,(x[8]+y[8])/2;S0.append(out_(m0,1.));S1.append(out_(m1,-1.))
    for r in range(5):rows.append(list(TOP[r])+[S1[r]]+list(BOT[r][::-1])+[S0[r]])
    print('  missing',[(r,j) for r in range(len(rows)) for j in range(20) if not np.isfinite(rows[r][j]).all()]);ids=[[add(p) for p in r] for r in rows];n=20;r0=nA+1
    for r in range(len(ids)-1):
        for j in range(n):
            if r in(r0-1,r0) and j in(17,18):continue
            F.append([ids[r][j],ids[r][(j+1)%n],ids[r+1][(j+1)%n],ids[r+1][j]]);KL.append(0 if j in(19,0,1,2,3,4,5,6,7,8) else 1)
    a,b,c=ids[r0-1],ids[r0],ids[r0+1];th=[a[19],b[19],c[19],c[18],c[17],b[17],a[17],a[18]];kb=[0]
    def loft(r1,r2):
        for i in range(8):F.append([r1[i],r1[(i+1)%8],r2[(i+1)%8],r2[i]]);KL.append(kb[0]+(0 if i in(7,0,1,2) else 1))
    def run(base,f,al=lambda x:x):
        R,tp,_,_=fing_[f];prev=base
        # one more ring right past the knuckle: the back of a fist is round there, not a corner
        b_=np.array([P[i] for i in base]);r0_=np.array(al(R[0]));md_=(b_+r0_)/2;jk,d0,u0=S.J[f][0],nz(S.J[f][1]-S.J[f][0]),S.UP[f][0]
        for i_ in(0,1,2):
            m_=md_[i_]-jk;m_=m_-d0*(m_@d0)+d0*.46;up_=m_@u0;md_[i_]=jk+m_+u0*((.80 if i_==1 else .60)*S.SC[f]-up_)
        for sd1,tp1 in((7,0),(3,2)):md_[sd1]=b_[sd1]*WA_+md_[tp1]*WB_+r0_[sd1]*(1-WA_-WB_)
        c=[add(p) for p in md_];loft(prev,c);prev=c
        for x in c:TG[x]=(FN.index(f),0)
        for ri,r in enumerate(R):
            c=[add(p) for p in al(r)];loft(prev,c);prev=c
            for x in c:TG[x]=(FN.index(f),ri)
        m=add(tp);TG[m]=(FN.index(f),99)
        for i in range(0,8,2):F.append([prev[(i+7)%8],prev[i],prev[i+1],m]);KL.append(kb[0]+(0 if i in(0,2) else 1))
    last=ids[-1];tp_,bt=last[:9],last[10:19][::-1]
    webp=np.array([(K1[i]+K1[i+1])/2+(D1[i]*Li[i]+D1[i+1]*Li[i+1])/2*.40+[0,0,-.12] for i in range(3)]);web=[add(p) for p in webp];sd=[last[19]]+web+[last[9]]
    for i,f in enumerate(FN):run([tp_[2*i],tp_[2*i+1],tp_[2*i+2],sd[i+1],bt[2*i+2],bt[2*i+1],bt[2*i],sd[i]],f)
    kb[0]=2;b0=np.array([P[i] for i in th]);R=fing_['thumb'][0];r=R[0];best=min((np.linalg.norm((b0-b0.mean(0))-(np.roll(r[::o],-j,0)-r.mean(0)),axis=1).sum(),j,o) for j in range(8) for o in(1,-1));_,j_,o_=best;al=lambda x:np.roll(np.array(x)[::o_],-j_,0);print(q,'thumb turn',best)
    # rows between the palm and the free thumb: rays from inside the flesh to the real surface, so the root keeps its volume and the web its edge
    r1=al(R[0]);md=[];HS=lambda p:S.smin(skin(p),S.cap(p,S.J['thumb'][0],S.J['thumb'][0]+(S.J['thumb'][1]-S.J['thumb'][0])*1.12,1.12,.93),.6)
    c0=b0.mean(0)+np.array([-.25,-.75,-.05]);c1=r1.mean(0);jm=S.J['thumb'][0]+(S.J['thumb'][1]-S.J['thumb'][0])*.55
    for t in(.30,.55,.78):
        w_=t*t*(3-2*t);c=c0*(1-t)**2+2*t*(1-t)*jm+c1*t*t;pt=b0*(1-w_)+r1*w_;d=nz(pt-c);tt=trace(np.repeat(c[None],8,0),d,HS);pt=np.where(np.isfinite(tt)[:,None],c+d*np.nan_to_num(tt)[:,None],pt);md.append([add(p) for p in pt])
    loft(th,md[0]);loft(md[0],md[1]);loft(md[1],md[2]);prev=md[2]
    for ri,r in enumerate(R):
        c=[add(p) for p in al(r)];loft(prev,c);prev=c
        for x in c:TG[x]=(4,ri)
    m=add(fing_['thumb'][1]);TG[m]=(4,99)
    kt=[i for i in range(0,8,2)]
    for i in kt:F.append([prev[(i+7)%8],prev[i],prev[i+1],m]);KL.append(2)
    P=np.array(P);F=np.array(F)
    # which side of the thumb is the nail side: by the direction of its faces, not by the turn of the ring
    fc=P[F].mean(1);
    tg=np.full((len(P),2),-1);
    for x,y in TG.items():tg[x]=y
    us=np.unique(F);tg=tg[us];mp=np.full(len(P),-1);mp[us]=np.arange(len(us));P=P[us];F=mp[F];ids=[[mp[i] for i in r if mp[i]>=0] for r in ids];mdi=[mp[i] for r in md for i in r];web=[mp[i] for i in web];thb=[mp[i] for i in th if mp[i]>=0]
    adj=[set() for _ in P]
    for f in F:
        for i in range(4):adj[f[i]].add(f[(i+1)%4]);adj[f[(i+1)%4]].add(f[i])
    # one continuous skin: palm, web, thumb root and first thumb bone. The quads slide on it until they are even; nothing shrinks, nothing folds
    tj=S.J['thumb'];full=lambda p:S.smin(S.smin(skin(p),S.cap(p,tj[0],tj[1],1.0,.80),.45),S.cap(p,tj[1],tj[1]+(tj[2]-tj[1])*.8,.80,.77),.3)
    free=np.zeros(len(P));free[[i for r in ids[nA:] for i in r]]=1;free[mdi]=1;t0_=np.where((tg[:,0]==4)&(tg[:,1]==0))[0];t1_=np.where((tg[:,0]==4)&(tg[:,1]==1))[0];free[t0_]=1;free[t1_]=1;t2_=np.where((tg[:,0]==4)&(tg[:,1]==2))[0];free[t2_]=.5;free[ids[-1]]=.35;free[web]=.5;fx=free>0;e_=.03
    def nrm(p):G_=np.stack([full(p+np.eye(3)[i]*e_)-full(p-np.eye(3)[i]*e_) for i in range(3)],1);return nz(G_)
    P[fx]+=(onto(P[fx],full,6)-P[fx])*free[fx][:,None]
    for it in range(60):
        Q=np.array([P[list(a_)].mean(0) for a_ in adj]);D=(Q-P)[fx];N_=nrm(P[fx]);D-=N_*(D*N_).sum(1)[:,None];P[fx]+=D*.5*free[fx][:,None]
        if it%3==2:P[fx]+=(onto(P[fx],full,2)-P[fx])*np.minimum(free[fx]*1.5,1)[:,None]
    P[fx]+=(onto(P[fx],full,4)-P[fx])*np.minimum(free[fx]*1.5,1)[:,None]
    # finger roots: the sides between two fingers and the skin under them settle between their neighbours, the back stays where the knuckle is
    lo_=[i for i in range(len(P)) if tg[i,0] in(0,1,2,3) and tg[i,1]==0 and nz(P[i]-S.J[FN[tg[i,0]]][0])@S.UP[FN[tg[i,0]]][0]<.42]
    fs_=lambda p:S.smin(skin(p),np.minimum.reduce([S.cap(p,S.J[f][0],S.J[f][1],.80*S.SC[f],.72*S.SC[f]) for f in FN]),.12)
    for _ in range(RI_):
        Q=np.array([P[list(adj[i])].mean(0) for i in lo_]);D=(Q-P[lo_])*.5;G_=nz(np.stack([fs_(P[lo_]+np.eye(3)[k]*.03)-fs_(P[lo_]-np.eye(3)[k]*.03) for k in range(3)],1));P[lo_]+=D-G_*(D*G_).sum(1)[:,None]*.8;P[lo_]+=(onto(P[lo_],fs_,3)-P[lo_])*.7
    f3=P[F];n1=nz(np.cross(f3[:,1]-f3[:,0],f3[:,2]-f3[:,0]));n2=nz(np.cross(f3[:,2]-f3[:,0],f3[:,3]-f3[:,0]));bq=np.where((n1*n2).sum(1)<.6)[0];print('  folded quads',[(P[F[i]].mean(0).round(1).tolist()) for i in bq])
    EG={}
    for i,f in enumerate(F):
        for a_ in range(4):EG.setdefault(tuple(sorted((f[a_],f[(a_+1)%4]))),[]).append(i)
    nq=nz(n1+n2);sh=[(round(float(np.degrees(np.arccos(np.clip(nq[l[0]]@nq[l[1]],-1,1))))),P[list(k)].mean(0).round(1).tolist()) for k,l in EG.items() if len(l)==2 and P[list(k)].mean(0)[0]>0 and nq[l[0]]@nq[l[1]]<.75 and (tg[list(k),0]<0).any()];print('  sharp edges of the palm',sorted(sh,reverse=True)[:14])
    for i_ in(nA-3,nA-2):P[ids[i_]]=P[ids[i_]]*.6+.4*(P[ids[i_-1]]+P[ids[i_+1]])/2
    # outward
    vol=lambda F:sum(np.einsum('ij,ij->i',P[F[:,0]],np.cross(P[F[:,i]],P[F[:,i+1]])).sum() for i in(1,2));F=F if vol(F)>0 else F[:,::-1]
    e=np.sort(np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]),1);_,ct=np.unique(e,axis=0,return_counts=True);print('  points',len(P),'quads',len(F),'open edges',(ct==1).sum(),'odd',(ct>2).sum())
    if np.linalg.det(M)<0:F=F[:,::-1]
    KL=np.array(KL);J_={f:Wd(S.J[f]) for f in S.J};return Wd(P),F,up,KL,J_,M,P,h0,tg
JN={}
for q in'lr':
    P,F,up,KL,J_,M,PL,h0,tg=build(q);out['G'+q]=tg;out['V'+q]=P;out['F'+q]=F;out['K'+q]=KL;out['up'+q]=up;out['M'+q]=M;out['L'+q]=PL
    for f in J_:
        for i in range(3):JN[f'{f}_0{i+1}_{q}']=J_[f][i].tolist()
        # hinge directions in the world of the bind pose
        JN['ax_'+f+'_'+q]=(M@S.AX[f]).tolist();JN['tip_'+f+'_'+q]=J_[f][3].tolist()
from hsdf import MC
for q in'lr':
    M=out['M'+q];h0=H['hand_'+q]
    for f in FN:JN[f'{f}_metacarpal_{q}']=(M@MC[f]+h0).tolist()
np.savez('hand.npz',**out);json.dump(JN,open('handj.json','w'))
