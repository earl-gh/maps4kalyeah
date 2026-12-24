# all of it as data for the motion code and the film: body, waist rope, pouch, slingshot, joints, volume shapes
import numpy as np,json,base64,sys,os
from geo import *
S=149.68;O=json.load(open('../nrd/narda.json'));B=np.load('base.npz');L=np.load('lod0.npz');PO=np.load('pouch.npz');M=np.load('../nrd/m.npz');nm=[str(x) for x in B['parts']];N=[str(x) for x in B['names']];ix={b:i for i,b in enumerate(N)};assert N==O['names']
b=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def pack(V,F,UV,wi,ww,src,grp=None,weld=True):
    F=np.asarray(F);q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];U=np.r_[UV[:,:3],UV[q][:,[0,2,3]]]
    key=np.unique(np.round(V,3),axis=0,return_inverse=True)[1].ravel() if weld else np.arange(len(V));fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n=np.zeros((key.max()+1,3))
    for i in range(3):
        e1,e2=nz(V[T[:,(i+1)%3]]-V[T[:,i]]),nz(V[T[:,(i+2)%3]]-V[T[:,i]]);an=np.arccos(np.clip((e1*e2).sum(1),-1,1));np.add.at(n,key[T[:,i]],nz(fn)*an[:,None])
    n=nz(n)[key];c=T.ravel();k=np.c_[c,np.round(U.reshape(-1,2)*16384)].astype(int);_,f,inv=np.unique(k,axis=0,return_index=True,return_inverse=True);v=c[f];return dict(v=V[v],uv=U.reshape(-1,2)[f],n=n[v],src=src[v],T=inv.reshape(-1,3),wi=wi[v],ww=ww[v])
vi=L['vi'];gl=np.isin(L['FP'],[nm.index('glasses')]);wi,ww=B['wi'][vi],B['ww'][vi]
P=[pack(L['V'],L['F'][~gl],L['UV'][~gl],wi,ww,vi,weld=False),pack(L['V'],L['F'][gl],L['UV'][gl],wi,ww,vi,weld=False)];g=['body','glass']
def one(n,bn):i=np.zeros((n,4),int);i[:,0]=ix[bn];w=np.zeros((n,4));w[:,0]=1;return i,w
def old(k,bn):
    ps,pt=M[k+'_ps'],M[k+'_pt'];F=[];U=[]
    for s,n in zip(ps,pt):
        for i in range(1,n-1):t=[s,s+i,s+i+1];F.append([M[k+'_lv'][x] for x in t]+[-1]);U.append([M[k+'_uv'][x] for x in t]+[[0,0]])
    V=M[k+'_v']*S;return pack(V,np.array(F),np.array(U),*one(len(V),bn),np.full(len(V),-1))
GF=json.load(open('../nrd/gripfit.json'));A=O['K']['A']['l'];g_,k_,n_=[np.array(A[x]) for x in('g','k','pn')];h0=np.array(O['H'][ix['hand_l']])
def sling(V):
    # handle thinner for a small hand, turned and moved into the palm
    p=V-h0;q=np.c_[p@g_,p@k_,p@n_];a0,a1=map(np.array,(GF['a0'],GF['a1']));d=nz(a1-a0);t=(q-a0)@d;c=a0+np.outer(t,d);r=np.linalg.norm(q-c,axis=1);w=(1-sm((q[:,1]-2.2)/3.2))*(r<3.0)*(q[:,2]>-6.3);q=c+(q-c)*(1-(1-GF['th'])*w)[:,None]
    m=np.array(GF['mid']);b_=np.radians(GF['be']);q=q-m;q=np.c_[q[:,0]*np.cos(b_)+q[:,1]*np.sin(b_),-q[:,0]*np.sin(b_)+q[:,1]*np.cos(b_),q[:,2]]+m;Mi=np.linalg.inv(np.array([g_,k_,n_]));return h0+(q@Mi.T)+np.array(GF['off'])
_v=M['sling_v'].copy();M=dict(M);M['sling_v']=sling(_v*S)/S;np.savez('sling.npz',V=M['sling_v']);O['K']['grip']=GF['an']
P+=[old('rope','pelvis'),pack(PO['V'],PO['F'],PO['UV'][PO['F']],*one(len(PO['V']),'pouch_swing'),np.full(len(PO['V']),-1)),old('sling','hand_l')];g+=['rope','pouch','sling']
of=np.cumsum([0]+[len(p['v']) for p in P]);cat=lambda k:np.concatenate([p[k] for p in P]);T=np.concatenate([p['T']+o for p,o in zip(P,of)]);grp=[];s=0
for p,k in zip(P,g):grp.append([s,len(p['T'])*3,k]);s+=len(p['T'])*3
O['H'][ix['pouch_swing']]=PO['piv'].tolist()
O.update(n=int(of[-1]),nb=int(of[1]),v=b(cat('v').astype('f4')),nn=b(cat('n').astype('f4')),uv=b(cat('uv').astype('f4')),src=b(cat('src').astype('i4')),T=b(T.astype('u2')),wi=b(cat('wi').astype('u1')),ww=b(cat('ww').astype('f4')),grp=grp);Z=np.load('bend.npz');O['shape']={}
for k in('knee_l','knee_r','elbow_l','elbow_r'):
    d=Z[k];i=np.where(np.abs(d).max(1)>.01)[0];O['shape'][k]=dict(i=i.tolist(),d=np.round(d[i],3).ravel().tolist())
d=B['bl'].sum(0);i=np.where(np.abs(d).max(1)>.01)[0];O['blink']=dict(i=i.tolist(),d=np.round(d[i],3).ravel().tolist())
# which part every point belongs to, for the checks
O['part']=[nm[a] if a>=0 else 'prop' for a in np.where(cat('src')>=0,B['VP'][np.maximum(cat('src'),0)],-1)]
json.dump(O,open('narda.json','w'),default=float);print('points',O['n'],'triangles',len(T),[(k,n//3) for _,n,k in grp],os.path.getsize('narda.json')//1024,'KB')
