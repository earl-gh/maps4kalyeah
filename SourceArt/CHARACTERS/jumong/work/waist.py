# the shorts go on up to the rope, close to the body under the shirt. A lifted shirt then shows a waistband, not an open cup. python3 waist.py in.json out.json
import sys,json,base64,collections,numpy as np
from scipy.spatial import cKDTree
N=json.load(open(sys.argv[1]));D=lambda k,t:np.frombuffer(base64.b64decode(N[k]),t).copy();E=lambda a:base64.b64encode(a.tobytes()).decode();sm=lambda t:(lambda x:x*x*(3-2*x))(np.clip(t,0,1))
V=D('v','f4').reshape(-1,3);NN=D('nn','f4').reshape(-1,3);uv=D('uv','f4').reshape(-1,2);src=D('src','i4');T=D('T','u2').reshape(-1,3);wi=D('wi','u1').reshape(len(V),-1);ww=D('ww','f4').reshape(len(V),-1);part=np.array(N['part']);assert not N.get('wst')
_,wd=np.unique(np.round(V,2),axis=0,return_inverse=True);wd=wd.ravel();Th=T[(part[T]=='shorts').all(1)];ec=collections.Counter();de={}
for t in Th:
    for x,y in((0,1),(1,2),(2,0)):k=tuple(sorted((wd[t[x]],wd[t[y]])));ec[k]+=1;de[k]=(int(t[x]),int(t[y]))
ne=[de[k] for k,c in ec.items() if c==1 and V[de[k][0],2]>76 and V[de[k][1],2]>76];nv=sorted({x for e in ne for x in e});ps={v:i for i,v in enumerate(nv)};P0=V[nv].astype(float);tk=np.where(part=='tank')[0];tr=cKDTree(V[tk])
c0=P0[:,:2].mean(0);d=P0[:,:2]-c0;r0=np.linalg.norm(d,axis=1);d/=r0[:,None];at=np.arctan2(V[tk,0]-c0[0],-(V[tk,1]-c0[1]));an=np.arctan2(d[:,0],-d[:,1]);rows=[nv];aV=[];aN=[];aU=[];aw=[];ab=[];newF=[];J=wi.shape[1];nJ=len(N['names'])
for r,z in enumerate((82,84.2,86.4)):
    lim=[]
    for a in an:
        e=np.abs(np.angle(np.exp(1j*(at-a))));k=(e<.16)&(np.abs(V[tk,2]-z)<2.6);lim.append(np.linalg.norm(V[tk[k],:2]-c0,axis=1).min() if k.any() else np.nan)
    R=np.minimum(r0,np.where(np.isfinite(lim),np.array(lim)-.9,r0));R=np.minimum(R,np.roll(R,0));P=np.c_[c0+d*R[:,None],np.full(len(nv),z)];ni=tk[tr.query(P)[1]];f=(r+1)/3;st=len(V)+len(aV)
    for i,v in enumerate(nv):
        w=np.zeros(nJ);[w.__setitem__(int(c),w[int(c)]+x*(1-f)) for c,x in zip(wi[v],ww[v])];[w.__setitem__(int(c),w[int(c)]+x*f) for c,x in zip(wi[ni[i]],ww[ni[i]])];o=np.argsort(-w)[:J];aV.append(P[i]);aN.append(np.r_[d[i],0]);aU.append(uv[v]);ab.append(o);aw.append(w[o]/w[o].sum())
    rows.append(list(range(st,st+len(nv))))
for x,y in ne:
    for a,b in zip(rows[:-1],rows[1:]):i,j=ps[x],ps[y];newF+=[(a[j],a[i],b[i]),(a[j],b[i],b[j])]
gi=[k for k,g in enumerate(N['grp']) if g[0]<=3*np.where((part[T]=='shorts').all(1))[0][0]<g[0]+g[1]][0];g=N['grp'][gi];e=(g[0]+g[1])//3;q=3*len(newF);T=np.r_[T[:e],np.array(newF,'u2'),T[e:]];N['grp']=[[a+(q if k>gi else 0),b+(q if k==gi else 0),s] for k,(a,b,s) in enumerate(N['grp'])]
x=len(aV);N.update(v=E(np.r_[V,np.array(aV)].astype('f4')),nn=E(np.r_[NN,np.array(aN)].astype('f4')),uv=E(np.r_[uv,np.array(aU)].astype('f4')),src=E(np.r_[src,np.full(x,-1)].astype('i4')),wi=E(np.r_[wi,np.array(ab,'u1')].astype('u1')),ww=E(np.r_[ww,np.array(aw)].astype('f4')),T=E(T.astype('u2')),part=part.tolist()+['shorts']*x,n=len(V)+x,wst=1);json.dump(N,open(sys.argv[2],'w'));print('ring',len(nv),'new points',x,'triangles',len(newF),'group',g)
