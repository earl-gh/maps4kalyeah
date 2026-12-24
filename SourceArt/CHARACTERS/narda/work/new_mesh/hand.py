# clean quad arm and hand (20 points round the arm and palm, 8 round each finger), laid over the fitted child arm
import json,sys
from geo import *
N=json.load(open('../ready/narda.json'));H=dict(zip(N['names'],np.array(N['H'],float)));z=np.load('armh.npz',allow_pickle=True);FN=['index','middle','ring','pinky'];out={}
def build(q):
    s=1 if q=='l' else -1;V,W,B=z['V'+q],z['W'+q],[str(x) for x in z['B'+q]];T=tris(z['F'+q]);h=lambda b:H[b+'_'+q];ww=lambda n:W[:,[i for i,b in enumerate(B) if b.startswith(n)]].sum(1)
    g=nz(h('middle_01')-h('hand'));k=h('pinky_01')-h('index_01');k=nz(k-g*(k@g));up=np.cross(g,k)*1.;up=nz(up)
    # up must point to the back of the hand: away from the curl of the fingers
    curl=nz(h('middle_03')-h('middle_01'))-g
    if curl@up>0:up=-up
    P=[];F=[];KL=[]
    def add(p):P.append(np.asarray(p,float));return len(P)-1
    fT={f:T[(ww(f)[T]>.45).all(1)] for f in FN+['thumb']};pT=T[(ww('thumb')[T]<.9).all(1)]
    pal=T[((ww('hand')+ww('thumb')+ww('index')+ww('middle')+ww('ring')+ww('pinky')+ww('lowerarm'))[T]>.6).all(1)]
    def frame(d,u0):
        u=nz(u0-d*(u0@d));return u,nz(np.cross(d,u))*np.sign(np.cross(d,u)@k or 1)
    # fingers
    def tip(f):
        a,b=h(f+'_02'),h(f+'_03');m=ww(f)>.6;m3=W[:,B.index(f+'_03_'+q)]>.85;d=nz(V[m3].mean(0)-b);d=nz(d+nz(b-a)*.35);e=((V[m3]-b)@d).max();c_=V[m3][((V[m3]-b)@d)>e*.8].mean(0);return b+d*((c_-b)@d)+(c_-b-d*((c_-b)@d))+d*(e-(c_-b)@d)*.97,d,e
    rings={}
    AN=np.radians([135,90,45,0,-45,-90,-135,180])     # TL,T,TR,R,BR,B,BL,L with R towards the little finger
    def ring(Ts,c,d,u0,flat=None):
        u,sd=frame(d,u0);c=c.copy()
        for _ in range(4):
            dr=np.array([np.cos(a)*sd+np.sin(a)*u for a in np.linspace(0,2*np.pi,16,False)]);t=ray(V,Ts,np.repeat(c[None],16,0),dr);o=np.isfinite(t)
            if o.sum()<9:break
            c=c+((dr[o]*t[o][:,None]).max(0)+(dr[o]*t[o][:,None]).min(0))/2*.8
        dr=np.array([np.cos(a)*sd+np.sin(a)*u for a in AN]);t=ray(V,Ts,np.repeat(c[None],8,0),dr);m=np.nanmedian(t);t=np.where(np.isfinite(t),t,m);return c+dr*t[:,None],c
    for f in FN+['thumb']:
        J=[h(f'{f}_0{i}') for i in(1,2,3)];tp,dt,e=tip(f);D=[nz(J[1]-J[0]),nz(J[2]-J[1]),dt];L=[np.linalg.norm(J[1]-J[0]),np.linalg.norm(J[2]-J[1]),e];u0=up if f!='thumb' else nz(np.cross(np.cross(D[1],up),D[1]))
        if f=='thumb':
            # the nail of the thumb looks to the side
            u0=nz(up*.55-k*.85)
        st=[(0,.60 if f!='thumb' else .74),(0,.84),(1,.0),(1,.17),(1,.80),(2,.0),(2,.2),(2,.66),(2,.94)];R=[]
        for i,t in st:
            p=J[i]+D[i]*L[i]*t;d=D[i] if t>.05 else nz(D[i]+D[i-1]);r,c=ring(fT[f],p,d,u0);R.append(r)
        rings[f]=(R,tp,D[2],u0)
    # palm columns: 9 across, from the index side to the little finger side; knuckle row and web points
    K1=[h(f+'_01') for f in FN];L1=[h(f+'_02')-h(f+'_01') for f in FN]
    def updown(p,Ts=pal):
        # surface over and under a point
        a=ray(V,Ts,p,up,'near')[0];b=ray(V,Ts,p,-up,'near')[0]
        a=.9 if not np.isfinite(a) or a>3 else a;b=.9 if not np.isfinite(b) or b>3 else b;return p+up*a,p-up*b
    mid=[(K1[i]+L1[i]*.40+K1[i+1]+L1[i+1]*.40)/2 for i in range(3)]
    ed0=rings['index'][0][0][7];ed1=rings['pinky'][0][0][3]     # outer sides of the first ring
    o0=K1[0]+(K1[0]-K1[1])*.42+L1[0]*.12;o1=K1[3]+(K1[3]-K1[2])*.46+L1[3]*.12
    kn=[o0]+[x for i in range(4) for x in((K1[i]+L1[i]*.10),((K1[i]+K1[i+1])/2+(L1[i]+L1[i+1])/2*.22 if i<3 else o1))]
    # wrist ring as an oval taken from the arm
    fa=nz(h('hand')-h('lowerarm'));wr=h('hand')
    def oval(c,d,Ts,u0,n=20):
        # 20 points: 9 over the back, little finger side, 9 under, thumb side
        u,sd=frame(d,u0);c=c.copy()
        for _ in range(5):
            dr=np.array([np.cos(a)*sd+np.sin(a)*u for a in np.linspace(0,2*np.pi,24,False)]);t=ray(V,Ts,np.repeat(c[None],24,0),dr);o=np.isfinite(t);x=dr[o]*t[o][:,None];c=c+(x.max(0)+x.min(0))/2*.8
        a=np.radians(np.r_[np.linspace(162,18,9),0,np.linspace(-18,-162,9),180]);dr=np.array([np.cos(b)*sd+np.sin(b)*u for b in a]);t=ray(V,Ts,np.repeat(c[None],20,0),dr);t=np.where(np.isfinite(t),t,np.nanmedian(t));return c+dr*t[:,None],c
    A0,E0=h('upperarm'),h('lowerarm');ua=nz(E0-A0);LU,LF=np.linalg.norm(E0-A0),np.linalg.norm(wr-E0);el=nz(ua+fa)
    aT=T[(ww('hand')[T]<.9).all(1)&((W[:,2:].sum(1)-ww('hand'))[T]<.3).all(1)]
    # direction of the back of the hand carried up the arm, so that the rows run straight
    rows=[]
    for kind,t in(('u',.20),('u',.42),('u',.62),('u',.80),('u',.90),('e',0),('f',.10),('f',.20),('f',.36),('f',.55),('f',.74),('f',.89),('w',0)):
        c,d=(A0+ua*LU*t,ua) if kind=='u' else (E0,el) if kind=='e' else (E0+fa*LF*t,fa) if kind=='f' else (wr,nz(fa+g));rows.append(oval(c,d,aT if kind!='w' else pT,up)[0])
    G=np.array(rows)
    wrow=G[-1];palm=[]
    side=lambda p,dr:p+dr*np.nan_to_num(np.minimum(ray(V,pal,p,dr,'near')[0],3.2),nan=1.)
    # rows between wrist and knuckles
    TOP=[];BOT=[];S0=[];S1=[]
    for r,t in enumerate((.24,.48,.72)):
        top=[];bot=[]
        for j in range(9):
            a=(wrow[j]+wrow[18-j])/2;b=kn[j]*1.;p=a*(1-t)+b*t;x,y=updown(p);top.append(x);bot.append(y)
        c=(top[4]+bot[4])/2;m0=(top[0]+bot[0])/2;m1=(top[8]+bot[8])/2;TOP.append(top);BOT.append(bot);S1.append(side(m1,k));S0.append(side(m0,-k))
    ktop=[];kbot=[]
    for j in range(9):
        p=kn[j];x,y=updown(p);ktop.append(x)
        # the crease under the fingers lies further out than the knuckles
        i=min(j//2,3);y2=updown(p+(L1[i]*.30))[1];kbot.append(y2)
    TOP.append(ktop);BOT.append(kbot);m0=(ktop[0]+kbot[0])/2;m1=(ktop[8]+kbot[8])/2;S0.append(side(m0+L1[0]*.05,-k));S1.append(side(m1+L1[3]*.05,k))
    ids=[]
    for row in G:ids.append([add(p) for p in row])
    for r in range(4):ids.append([add(p) for p in TOP[r]]+[add(S1[r])]+[add(p) for p in BOT[r][::-1]]+[add(S0[r])])
    nA=len(G);n=20
    # the thumb leaves the tube at two rows on the index side: columns 18 (under), 19 (side), 0 (over)
    r0=nA+1;hole=set()
    for r in range(len(ids)-1):
        for j in range(n):
            if r in(r0-1+0,r0) and j in(17,18):hole.add((r,j));continue
            F.append([ids[r][j],ids[r][(j+1)%n],ids[r+1][(j+1)%n],ids[r+1][j]]);KL.append(0 if j in(19,0,1,2,3,4,5,6,7,8) else 1)
    a,b,c=ids[r0-1],ids[r0],ids[r0+1]
    th=[a[19],b[19],c[19],c[18],c[17],b[17],a[17],a[18]]      # around the hole
    def loft(r1,ids2):
        for i in range(8):F.append([r1[i],r1[(i+1)%8],ids2[(i+1)%8],ids2[i]]);KL.append(kb[0]+(0 if i in(7,0,1,2) else 1))
    def cap(rr,tp):
        # a small quad cap: two quads over a ring of eight needs four, middle point on the tip
        m=add(tp)
        for i in range(0,8,2):F.append([rr[(i+7)%8],rr[i],rr[i+1],m]);KL.append(kb[0]+(0 if i in(0,2) else 1))
    def fing(base,f):
        R,tp,dt,u0=rings[f];prev=base
        for r in R:
            c=[add(p) for p in r]
            loft(prev,c);prev=c
        cap(prev,tp)
    kb=[0]
    # base rings of the four fingers share the web points
    last=ids[-1];tp_,bt=last[:9],last[10:19][::-1]
    web=[add((mid[i]+ (np.array(P[tp_[2*i+2]])+np.array(P[bt[2*i+2]]))/2*0)) for i in range(3)];sd=[last[19]]+web+[last[9]]
    for i,f in enumerate(FN):fing([tp_[2*i],tp_[2*i+1],tp_[2*i+2],sd[i+1],bt[2*i+2],bt[2*i+1],bt[2*i],sd[i]],f)
    kb[0]=2
    # thumb: turn its first ring so that it lies closest to the hole
    R,tp,dt,u0=rings['thumb'];b0=np.array([P[i] for i in th]);bb=b0-b0.mean(0);r=np.array(R[0]);rc=r-r.mean(0);best=min((((r1_-b0_).sum() if 0 else 0,0,1) for r1_,b0_ in [(0,0)] if 0),default=None) or min(((np.linalg.norm(b0-np.roll(r[::o],-j,0),axis=1).sum(),j,o) for j in range(8) for o in(1,-1)));j,o=best[1:];rings['thumb']=([np.roll(np.array(x)[::o],-j,0) for x in R],tp,dt,u0);print(q,'thumb turn',best);r1=rings['thumb'][0][0];md=[add(p) for p in closest(V,T,b0*.5+r1*.5+(0)*rc)];tq=ray(V,T,(b0*.5+r1*.5).mean(0)[None].repeat(8,0),(b0*.5+r1*.5)-(b0*.5+r1*.5).mean(0),'near');
    for i,m_ in enumerate(md):
        c0=(b0*.5+r1*.5).mean(0);d0=nz(b0[i]*.5+r1[i]*.5-c0);P[m_]=c0+d0*tq[i] if np.isfinite(tq[i]) and tq[i]<2.6 else P[m_]
    loft(th,md);nt=len(P);fing(md,'thumb');mdi=list(range(nt,nt+8))+md+th
    P=np.array(P);F=np.array(F)
    us=np.unique(F);mp=np.full(len(P),-1);mp[us]=np.arange(len(us));P=P[us];F=mp[F];ids=[[mp[i] for i in r if mp[i]>=0] for r in ids];web=[mp[i] for i in web];mdi=[mp[i] for i in mdi if mp[i]>=0]
    # even out, stay on the skin
    n_=len(P);adj=[set() for _ in range(n_)]
    for f in F:
        for i in range(4):adj[f[i]].add(f[(i+1)%4]);adj[f[(i+1)%4]].add(f[i])
    lock=set(ids[0]);hb=ids[nA]  # palm rows relax the most
    rel=np.zeros(n_);rel[[i for r in ids[nA-1:] for i in r]]=.5;rel[mdi]=.6;rel[web]=.0;rel[ids[-1]]=.25
    for f_ in range(6):
        Q=np.array([P[list(a)].mean(0) for a in adj]);P=P+(Q-P)*rel[:,None];m=rel>0;P[m]=closest(V,T,P[m])
    # outward faces
    c=P[F].mean(1);nr=np.cross(P[F[:,2]]-P[F[:,0]],P[F[:,3]]-P[F[:,1]]);vn=np.zeros_like(V)
    hn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);_,I=cKDTree(V[T].mean(1)).query(c);sg=(nr*hn[I]).sum(1);print(q,'points',n_,'quads',len(F),'same side',(sg>0).mean().round(2))
    e=np.sort(np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]),1);_,ct=np.unique(e,axis=0,return_counts=True);print('  open edges',(ct==1).sum(),'edges with more than 2 faces',(ct>2).sum())
    if (sg>0).mean()<.5:F=F[:,::-1]
    nr=np.cross(P[F[:,2]]-P[F[:,0]],P[F[:,3]]-P[F[:,1]]);c=P[F].mean(1);_,I=cKDTree(V[T].mean(1)).query(c);print('  faces turned the wrong way',((nr*hn[I]).sum(1)<0).sum(),'most away from the child skin cm',np.linalg.norm(closest(V,T,c)-c,axis=1).max().round(2))
    return P,F,up,np.array(KL)
for q in'lr':
    P,F,up,KL=build(q);out['K'+q]=KL;out['V'+q]=P;out['F'+q]=F;out['up'+q]=up
np.savez('hand.npz',**out)
