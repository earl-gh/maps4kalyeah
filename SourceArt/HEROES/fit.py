"""python fit.py HERO DIR : finds bones and weights that repeat the recorded movement of HERO's points.
The body follows the hero's own bones. Cloth, hair, bands and bags follow "free" bones: rigid pieces found from the recording
(smooth skinning decomposition). Every free bone hangs on the body bone it moves with the most. Writes DIR/HERO.fit.npz"""
import sys,json,base64,glob,os,numpy as np
h,D=sys.argv[1:3];FREE=int(os.environ.get('FREE',0)) or {'narda':46,'jumong':33,'inggo':28,'jopay':34,'oriang':46}[h]
d=json.load(open(f'{D}/{h}.static.json'));keep=np.array(json.load(open(f'{D}/{h}.lod.json'))['keep'])
A=lambda s:np.frombuffer(base64.b64decode(s[1]),np.float32).reshape(-1,s[0])
X=A(d['a']['position'])[keep].astype(np.float64);n=len(X);names=d['names'];pa=d['pa'];H=np.array(d['H'],float);nb=len(names)
R0=np.array(d['R'],float).reshape(nb,3,3);P0=np.array(d['P'],float)-d['root']
X=X-np.array(d['root'],float)
order=[os.path.basename(f).split('.')[1] for f in sorted(glob.glob(f'{D}/rec/{h}.*.json'))]
pos,bR,bP,clip=[],[],[],[]
for c in order:
    b=np.fromfile(f'{D}/rec/{h}.{c}.bone',np.float32).reshape(-1,nb,12);p=np.fromfile(f'{D}/rec/{h}.{c}.pos',np.float32).reshape(len(b),-1,3)
    assert p.shape[1]==n,(c,p.shape,n);pos.append(p);bR.append(b[:,:,:9].reshape(-1,nb,3,3));bP.append(b[:,:,9:]);clip+=[c]*len(b)
pos=np.concatenate(pos).astype(np.float64);bR=np.concatenate(bR).astype(np.float64);bP=np.concatenate(bP).astype(np.float64);F=len(pos);clip=np.array(clip)
assert np.isfinite(pos).all()
# check: bones are rigid turns and the places follow from the chain
fk=np.stack([bP[:,b]-bP[:,pa[b]]-np.einsum('fij,j->fi',bR[:,pa[b]],H[b]-H[pa[b]]) if pa[b]>=0 else bP[:,b]*0 for b in range(nb)],1)
bad=[names[b] for b in range(nb) if np.abs(fk[:,b]).max()>.05]
if bad:print('bones off their chain',bad,np.abs(fk).max())
loose=lambda s:s.startswith(('skirt','hair','bag','pouch','sash','root','cloth','belt','cape','tail'))
body=[b for b in range(nb) if not loose(names[b])]
# move of every body bone from the rest picture: p' = Q p + t
Q=np.einsum('fbij,bkj->fbik',bR,R0);T=bP-np.einsum('fbij,bj->fbi',Q,P0)
fr=np.unique(np.concatenate([np.where(clip==c)[0][::max(1,int((clip==c).sum()//9))] for c in order]));print(h,n,'points',F,'pictures, fitting on',len(fr),'bones',len(body),'+',FREE)
def weights(Qs,Ts,cand,Y,Xp,k=4,ridge=1e-4):
    """cand: points x c candidate bones. Least squares, sum 1, none negative, k at most"""
    m,c=cand.shape;W=np.zeros((m,c));E=np.zeros(m)
    for s in range(0,m,1500):
        cc=cand[s:s+1500];x=Xp[s:s+1500]
        V=np.einsum('fmcij,mj->mcfi',Qs[:,cc],x)+np.transpose(Ts[:,cc],(1,2,0,3));y=np.transpose(Y[:,s:s+1500],(1,0,2))
        V=V-y[:,None];V=V.reshape(len(cc),c,-1);G=np.einsum('mcf,mdf->mcd',V,V)/V.shape[2];tr=np.trace(G,axis1=1,axis2=2)[:,None,None]
        G=G+np.eye(c)*(ridge*tr/c+1e-7);on=np.ones((len(cc),c),bool);w=None
        for it in range(c+6):
            g=G.copy();off=~on;g[off]=0;g=np.transpose(g,(0,2,1)).copy();g[off]=0;ii=np.arange(c);g[:,ii,ii]=np.where(on,G[:,ii,ii],1)
            w=np.linalg.solve(g,on.astype(float)[...,None])[...,0]*on;w/=w.sum(1,keepdims=True)
            neg=(w<0)&on
            if neg.any():
                j=np.where(neg.any(1))[0];on[j,np.argmin(w[j],1)]=False;continue
            cnt=(on&(w>1e-6)).sum(1);j=np.where(cnt>k)[0]
            if not len(j):break
            ww=np.where(on[j]&(w[j]>1e-6),w[j],9);on[j]&=w[j]>1e-6;on[j,np.argmin(ww,1)]=False
        w=np.clip(w,0,None);ix=np.argsort(-w,1)[:,k:];np.put_along_axis(w,ix,0,1);w/=w.sum(1,keepdims=True);W[s:s+1500]=w
        E[s:s+1500]=np.sqrt(np.einsum('mc,mcd,md->m',w,np.einsum('mcf,mdf->mcd',V,V)/V.shape[2],w).clip(0)*3)
    return W,E
Y=pos[fr];Qb=Q[fr][:,body];Tb=T[fr][:,body];Hb=P0[body]
# body only, nearest bones in the rest picture
near=np.argsort(((X[:,None]-Hb[None])**2).sum(2),1)[:,:14];W,E=weights(Qb,Tb,near,Y,X)
# also points that stay with the body most of the time and leave it for a moment: eyelids, a band that snaps
V0=sum(W[None,:,k,None]*(np.einsum('fmij,mj->fmi',Qb[:,near[:,k]],X)+Tb[:,near[:,k]]) for k in range(near.shape[1]));peak=np.quantile(np.sqrt(((V0-Y)**2).sum(2)),.96,axis=0);del V0
mv=(E>.45)|(peak>.75);print('follow the body alone',int((~mv).sum()),'need free bones',int(mv.sum()),'their error',E[mv].mean().round(2))
ix=np.where(mv)[0]
# free pieces: k-means on the rest place and on what the body leaves over, then places, turns and weights in turns
def skin(Qs,Ts,c,w,x):return sum(w[None,:,k,None]*(np.einsum('fmij,mj->fmi',Qs[:,c[:,k]],x)+Ts[:,c[:,k]]) for k in range(c.shape[1]))
L=np.argmax(W,1)[ix];res=(Y[:,ix]-skin(Qb,Tb,near[ix],W[ix],X[ix]));feat=np.concatenate([X[ix]*.8,np.transpose(res,(1,0,2)).reshape(len(ix),-1)/np.sqrt(len(fr))*2.2],1)
rng=np.random.default_rng(2);C=[feat[rng.integers(len(feat))]];dist=((feat-C[0])**2).sum(1)
for _ in range(FREE-1):
    C.append(feat[np.argmax(dist)]);dist=np.minimum(dist,((feat-C[-1])**2).sum(1))
C=np.array(C)
for _ in range(25):
    a=np.argmin((feat**2).sum(1)[:,None]-2*feat@C.T+(C**2).sum(1),1);C=np.array([feat[a==k].mean(0) if (a==k).any() else feat[rng.integers(len(feat))] for k in range(FREE)])
def kabsch(x,y,w):
    """x m3, y f m 3, w m : best turn and move for every picture"""
    s=w.sum();cx=(w[:,None]*x).sum(0)/s;cy=np.einsum('m,fmi->fi',w,y)/s;S=np.einsum('m,fmi,mj->fij',w,y-cy[:,None],x-cx)
    U,_,V=np.linalg.svd(S);dt=np.sign(np.linalg.det(U@V));Z=np.tile(np.eye(3),(len(y),1,1));Z[:,2,2]=dt;R=U@Z@V;return R,cy-np.einsum('fij,j->fi',R,cx)
nB=len(body);Qf=np.zeros((len(fr),FREE,3,3));Tf=np.zeros((len(fr),FREE,3))
for k in range(FREE):
    m=ix[a==k]
    if len(m)<4:m=ix[np.argsort(((feat-C[k])**2).sum(1))[:6]]
    Qf[:,k],Tf[:,k]=kabsch(X[m],Y[:,m],np.ones(len(m)))
def improve(Qa,Ta,c,w,x,Yy,rounds=1):
    for _ in range(rounds):
        cur=skin(Qa,Ta,c,w,x)
        for k in range(nB,nB+FREE):
            hit=c==k;m=np.where((w*hit).sum(1)>.02)[0]
            if len(m)<4:continue
            wk=(w*hit).sum(1)[m];own=np.einsum('fij,mj->fmi',Qa[:,k],x[m])+Ta[:,k,None];y=(Yy[:,m]-cur[:,m])/wk[None,:,None]+own
            # a little pull to the old place keeps thin pieces from spinning
            r,t=kabsch(np.concatenate([x[m],x[m].mean(0)+np.eye(3)*4,x[m].mean(0)-np.eye(3)*4]),np.concatenate([y,np.einsum('fij,mj->fmi',Qa[:,k],np.concatenate([x[m].mean(0)+np.eye(3)*4,x[m].mean(0)-np.eye(3)*4]))+Ta[:,k,None]],1),np.concatenate([wk**2,np.full(6,(wk**2).sum()*.004)]))
            new=np.einsum('fij,mj->fmi',r,x[m])+t[:,None];cur[:,m]+=wk[None,:,None]*(new-own);Qa[:,k],Ta[:,k]=r,t
Qa=np.concatenate([Qb,Qf],1);Ta=np.concatenate([Tb,Tf],1);ITER=9
for it in range(ITER):
    c0=np.stack([X[ix[a==k]].mean(0) if (a==k).any() else C[k][:3]/.8 for k in range(FREE)]) if it==0 else np.stack([(w*(c==nB+k)).sum(1)@X[ix]/max(1e-6,(w*(c==nB+k)).sum()) for k in range(FREE)])
    # free bones that carry the point well on their own, and the body bones it had
    err=np.stack([((np.einsum('fij,mj->fmi',Qa[:,nB+k],X[ix])+Ta[:,nB+k,None]-Y[:,ix])**2).sum(2).mean(0) for k in range(FREE)],1)+((X[ix][:,None]-c0[None])**2).sum(2)*.02
    c=np.concatenate([np.argsort(err,1)[:,:9]+nB,near[ix][np.arange(len(ix))[:,None],np.argsort(-W[ix],1)[:,:5]]],1)
    w,e=weights(Qa,Ta,c,Y[:,ix],X[ix]);print(f'  round {it}: {e.mean():.2f} cm, 95% {np.quantile(e,.95):.2f}, worst {e.max():.2f}',flush=True)
    if it<ITER-1:improve(Qa,Ta,c,w,X[ix],Y[:,ix])
# four bones for every point, over all
bone=np.zeros((n,4),int);wt=np.zeros((n,4));o=np.argsort(-W,1)[:,:4];bone[:]=np.take_along_axis(near,o,1);wt[:]=np.take_along_axis(W,o,1)
o=np.argsort(-w,1)[:,:4];bone[ix]=np.take_along_axis(c,o,1);wt[ix]=np.take_along_axis(w,o,1)
# now every picture: start from the nearest fitted picture, then improve with fixed weights
seed=np.argmin(np.abs(np.arange(F)[:,None]-fr[None])+1e4*(clip[:,None]!=clip[fr][None]),1)
Qa2=np.concatenate([Q[:,body],Qa[seed][:,nB:]],1);Ta2=np.concatenate([T[:,body],Ta[seed][:,nB:]],1)
improve(Qa2,Ta2,bone[ix],wt[ix],X[ix],pos[:,ix],8)
err=np.zeros((F,n))
for s in range(0,F,100):err[s:s+100]=np.sqrt(((skin(Qa2[s:s+100],Ta2[s:s+100],bone,wt,X)-pos[s:s+100])**2).sum(2))
print('ALL pictures: mean %.2f cm, 95%% %.2f, 99.9%% %.2f, worst %.1f'%(err.mean(),np.quantile(err[::3],.95),np.quantile(err[::3],.999),err.max()))
part=d['part'];pn=np.array([part[k] if k<len(part) else '-' for k in keep])
AL='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
print('by clip',{c_:float(err[clip==c_].mean().round(2)) for c_ in order})
np.savez(f'{D}/{h}.fit.npz',bone=bone,w=wt,Q=Qa2,T=Ta2,bR=bR[:,body],bP=bP[:,body],body=np.array(body),clip=clip,order=np.array(order),X=X,nB=nB,errp=err.mean(0),errm=err.max(0),P0=P0,R0=R0)
