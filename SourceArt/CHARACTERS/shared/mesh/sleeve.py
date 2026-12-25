# open sleeves: the lid over the arm goes, the edge gets as thin as cotton, and the back of the cloth is the inner side.
# python3 sleeve.py narda.json out.json [rings of the lid]      Run it once, after the last step that writes narda.json
import json,base64,sys,numpy as np,collections
N=json.load(open(sys.argv[1]));assert 'lin' not in N,'the sleeves are open already';ROWS=int(sys.argv[3]) if len(sys.argv)>3 else 3
D=lambda k,t:np.frombuffer(base64.b64decode(N[k]),t).copy();E=lambda a:base64.b64encode(a.tobytes()).decode()
n=N['n'];V=D('v',np.float32).reshape(-1,3);NN=D('nn',np.float32).reshape(-1,3);uv=D('uv',np.float32).reshape(-1,2);src=D('src',np.int32);T=D('T',np.uint16).reshape(-1,3);wi=D('wi',np.uint8).reshape(n,-1);ww=D('ww',np.float32).reshape(n,-1)
part=np.array(N['part']);H=np.array(N['H']);ix={b:i for i,b in enumerate(N['names'])};_,wd=np.unique(np.round(V,2),axis=0,return_inverse=True);wd=wd.ravel()
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9);sm=lambda t:(lambda c:c*c*(3-2*c))(np.clip(t,0,1));isS=part[T[:,0]]=='shirt';gone=np.zeros(len(T),bool);dep=np.full(n,99.);TH=.32;lipall=np.zeros(n,bool)
# ---- shoulders as high as on the original model: shoulder.npz holds how much is missing over a grid of |x| and y, see shoulder.py
nb_=collections.defaultdict(set)
for t in T[isS]:
    for k in range(3):nb_[wd[t[k]]].add(wd[t[(k+1)%3]]);nb_[wd[t[(k+1)%3]]].add(wd[t[k]])
import os
from scipy.ndimage import map_coordinates
if os.path.exists('shoulder.npz'):
    Q=np.load('shoulder.npz');ws=sorted(nb_);fi={};[fi.setdefault(w,i) for i,w in enumerate(wd)];p=V[[fi[w] for w in ws]].astype(float);m_=NN[[fi[w] for w in ws]];dz=map_coordinates(Q['d'],[(np.abs(p[:,0])-Q['x'][0])/(Q['x'][1]-Q['x'][0]),(p[:,1]-Q['y'][0])/(Q['y'][1]-Q['y'][0])],order=1,mode='nearest')*sm(m_[:,2]/.5)*sm((p[:,2]-101)/5);at={w:i for i,w in enumerate(ws)};G_=[[at[j] for j in nb_[w]] for w in ws]
    for _ in range(5):dz=.5*dz+.5*np.array([dz[g].mean() for g in G_])
    dz*=min(1.7/max(dz.max(),.01),Q['d'].max()/max(dz.max(),.01),2.2)      # smoothing took some of the height away
    up=dict(zip(ws,dz));V=V.copy();V[:,2]+=np.array([up.get(w,0) for w in wd],np.float32)*(part=='shirt');print('shoulders raised by up to',dz.max().round(2),'cm')
    fnr=np.cross(V[T[isS][:,1]]-V[T[isS][:,0]],V[T[isS][:,2]]-V[T[isS][:,0]]);ac=np.zeros((wd.max()+1,3));[np.add.at(ac,wd[T[isS][:,k]],fnr) for k in range(3)];k=(part=='shirt')&(np.array([up.get(w,0) for w in wd])>.05);q_=nz(ac[wd[k]]);q_*=np.sign((q_*NN[k]).sum(1))[:,None];NN[k]=q_
nb=collections.defaultdict(set)
for t in T[isS]:
    for k in range(3):a,b=wd[t[k]],wd[t[(k+1)%3]];nb[a].add(b);nb[b].add(a)
first={};[first.setdefault(w,i) for i,w in enumerate(wd)];col=np.ones(n,np.float32)
for q in'lr':
    A,B=H[ix['upperarm_'+q]],H[ix['lowerarm_'+q]];u=nz(B-A);s=(V-A)@u;r=np.linalg.norm(V-A-np.outer(s,u),axis=1);ok=(part=='shirt')&(V[:,0]*A[0]>0)&(np.abs(V[:,0])>13)&(s>12);c=np.where(ok)[0][np.argmin(r[ok])]
    seen={wd[c]};R=[{wd[c]}]
    for k in range(4):x={j for i in R[-1] for j in nb[i]}-seen;seen|=x;R.append(x)
    lid=set().union(*R[:ROWS]);gone|=isS&np.isin(wd[T],list(lid)).any(1);lip=R[ROWS];ed=np.array([first[w] for w in R[ROWS+1]])
    for w in lip:
        i=np.where(wd==w)[0];p=V[i[0]];e=V[ed[np.argmin(np.linalg.norm(V[ed]-p,axis=1))]];d=np.linalg.norm(p-e);V[i]=e+(p-e)*min(1,TH/d);lipall[i]=1
    e=V[ed]-A;end=(e@u);an=lambda P:np.arctan2(*(np.stack([(P-A-np.outer((P-A)@u,u))@nz(np.cross(u,[0,1,0])),(P-A-np.outer((P-A)@u,u))@nz(np.cross(u,np.cross(u,[0,1,0])))])))
    ae=an(V[ed]);o=np.argsort(ae);ae,end=ae[o],end[o];lim=lambda P:np.interp(an(P),np.r_[ae[-1]-2*np.pi,ae,ae[0]+2*np.pi],np.r_[end[-1],end,end[0]])
    m=(V[:,0]*A[0]>0)&np.isin(part,['shirt','arm_'+q]);dep[m]=(lim(V[m])-(V[m]-A)@u);a=(part=='arm_'+q);col[a]=1-.55*sm((dep[a]+1.2)/5);print(q,'lid faces',int(gone.sum()),'edge ring',len(lip),'hole radius',r[ed].min().round(1),r[ed].max().round(1))
# the edge of a sleeve is one clean round line: height and width along the arm go round without small waves, the rows behind it go along softly
Ts=T[isS&~gone];ec=collections.Counter(tuple(sorted((wd[t[k]],wd[t[(k+1)%3]]))) for t in Ts for k in range(3));nb2=collections.defaultdict(set)
for a_,b_ in ec:nb2[a_].add(b_);nb2[b_].add(a_)
cop=collections.defaultdict(list)
for i,w in enumerate(wd):cop[w].append(i)
for q in'lr':
    A,B=H[ix['upperarm_'+q]],H[ix['lowerarm_'+q]];u=nz(B-A);e1=nz(np.cross(u,[0,1,0]));e2=np.cross(u,e1);P=lambda w:V[[first[x] for x in w]].astype(float)
    rim=[w for w in {x for k,c_ in ec.items() if c_==1 for x in k} if V[first[w],0]*A[0]>0 and V[first[w],2]>88 and abs(V[first[w],0])>13];rows=[list(rim)];sn=set(rim)
    for k in range(4):x={j for i in rows[-1] for j in nb2[i]}-sn;sn|=x;rows.append(list(x))
    cyl=lambda p:(np.arctan2((p-A)@e2,(p-A)@e1),(p-A)@u,np.hypot((p-A)@e1,(p-A)@e2))
    a0,s0,r0=cyl(P(rim));bas=lambda a:np.stack([np.ones_like(a)]+[f(k*a) for k in(1,2) for f in(np.cos,np.sin)],1);fs=np.linalg.lstsq(bas(a0),s0,rcond=None)[0];fr=np.linalg.lstsq(bas(a0),r0,rcond=None)[0];ds,dr=bas(a0)@fs-s0,bas(a0)@fr-r0;print(q,'edge waves before',np.abs(ds).max().round(2),np.abs(dr).max().round(2),'rim',len(rim))
    for w_,row in zip((1,.8,.55,.3,.1),rows):
        a,s_,r_=cyl(P(row));K=np.exp(-((np.angle(np.exp(1j*(a[:,None]-a0[None]))))/.12)**2);K/=K.sum(1,keepdims=True)
        if row is rows[0]:K=np.eye(len(row))
        for w,x,y,al in zip(row,K@ds,K@dr,a):V[cop[w]]+=(u*x+(e1*np.cos(al)+e2*np.sin(al))*y)*w_
    lipall[[i for w in rim for i in cop[w]]]=1
# the whole arm inside the sleeve. The old one was thinned to half and cut off, which an open sleeve shows. It gets its own thickness back and goes on to a round shoulder
add=dict(V=[],N=[],uv=[],wi=[],ww=[],part=[],c=[],F=[]);m0=n
for q in'lr':
    A,B=H[ix['upperarm_'+q]],H[ix['lowerarm_'+q]];u=nz(B-A);a=np.where(part=='arm_'+q)[0];s_=(V[a]-A)@u;k=s_<12;b=a[k];ax_=A+np.outer(s_[k],u);V[b]=ax_+(V[b]-ax_)/np.interp(s_[k],[4,7.5,11],[.5,.68,1.])[:,None]
    ta=T[np.isin(T[:,0],a)];ec=collections.Counter();de={}
    for t in ta:
        for x,y in((0,1),(1,2),(2,0)):k=tuple(sorted((wd[t[x]],wd[t[y]])));ec[k]+=1;de[k]=(t[x],t[y])
    ring=[de[k] for k,c_ in ec.items() if c_==1 and all((V[first[w]]-A)@u<11 for w in k)];vs=sorted({x for e in ring for x in e});p=V[vs];s0=(p-A)@u;d=p-A-np.outer(s0,u);r0=np.linalg.norm(d,axis=1);d/=r0[:,None];st=[9.,6.5,4.,1.5,-1.,-3.,-4.6,-5.6,-6.];pr=[4.75,5.05,5.1,4.9,4.4,3.6,2.6,1.4,.05]
    g0=r0.mean();rows=[list(vs)];print(q,'arm ring',len(vs),'at',s0.min().round(1),s0.max().round(1),'radius',r0.min().round(2),r0.max().round(2))
    dn_=np.clip(d@np.array([0,0,-1.])*1.,0,1)
    use_=[(s1,p1) for s1,p1 in zip(st,pr) if s1<s0.min()-.8]
    for j,(s1,p1) in enumerate(use_):
        e=sm((j+1)/3);r=(r0/g0*(1-e)+e)*p1;r=np.minimum(r,np.where(j<2,r0*(1.08+.06*j),99));P_=A+u*s1+d*r[:,None];kk=sm((s1-(-6))/7.5) if s1<1.5 else 1.;nn_=nz(d*max(kk,.05)-u*(1-kk));cw=float(1-sm((s1+1.5)/6)) # the inner end belongs to the collar bone
        w4=np.zeros((len(vs),ww.shape[1]),np.float32);b4=np.zeros((len(vs),wi.shape[1]),wi.dtype);b4[:]=wi[vs];w4[:]=ww[vs]*(1-cw);z_=np.argmin(w4,1);b4[np.arange(len(vs)),z_]=ix['clavicle_'+q];w4[np.arange(len(vs)),z_]+=cw;w4/=w4.sum(1,keepdims=True)
        # never nearer than 6 mm to the shirt, and from the shoulder joint inwards it moves with the shirt
        cS=V[T[isS&~gone]].astype(float);jo=A+u*max(s1,0)*.5;v_=P_-jo;l_=np.linalg.norm(v_,axis=1);v_/=np.maximum(l_,1e-6)[:,None]
        for i in range(len(vs)):
            e1_,e2_=cS[:,1]-cS[:,0],cS[:,2]-cS[:,0];lim_=99
            for dd in(v_[i],nz(v_[i]+np.array([0,.2,0])),nz(v_[i]-np.array([0,.2,0])),nz(v_[i]+np.array([.2,0,0])),nz(v_[i]-np.array([.2,0,0]))):
                pp=np.cross(dd,e2_);qq=(e1_*pp).sum(1);qq=np.where(np.abs(qq)<1e-9,1e-9,qq);tt=jo-cS[:,0];uu=(tt*pp).sum(1)/qq;rr=np.cross(tt,e1_);vv=(rr@dd)/qq;h_=(e2_*rr).sum(1)/qq;k=(uu>=0)&(vv>=0)&(uu+vv<=1)&(h_>.2)
                if k.any():lim_=min(lim_,h_[k].min())
            P_[i]=jo+v_[i]*min(l_[i],max(lim_-float(np.interp(s1,[1.5,6.5],[1.9,.8])),.2))
        sv_=np.unique(T[isS&~gone]);sv_=sv_[V[sv_,0]*A[0]>0]
        from scipy.spatial import cKDTree
        ni=sv_[cKDTree(V[sv_]).query(P_+nn_*.6)[1]];f_=float(1-sm((s1-1.5)/4.5));W_=np.zeros((len(vs),nb0:=len(N['names'])))
        for i in range(len(vs)):
            for c_,x in zip(wi[vs[i]],ww[vs[i]]):W_[i,c_]+=x*(1-f_)
            for c_,x in zip(wi[ni[i]],ww[ni[i]]):W_[i,c_]+=x*f_
        b4=np.argsort(-W_,1)[:,:wi.shape[1]].astype(wi.dtype);w4=np.take_along_axis(W_,b4.astype(int),1).astype(np.float32);w4/=w4.sum(1,keepdims=True)
        i0=m0+sum(len(x) for x in add['V']);rows.append(list(range(i0,i0+len(vs))));add['V'].append(P_);add['N'].append(nn_);add['uv'].append(uv[vs]);add['wi'].append(b4);add['ww'].append(w4);add['part']+=['arm_'+q]*len(vs);add['c']+=[.45]*len(vs)
    pos_={v:i for i,v in enumerate(vs)}
    for x,y in ring:
        for a_,b_ in zip(rows[:-1],rows[1:]):i,j=pos_[x],pos_[y];add['F']+=[(a_[j],a_[i],b_[i]),(a_[j],b_[i],b_[j])]
V=np.r_[V,np.concatenate(add['V'])];NN=np.r_[NN,np.concatenate(add['N'])];uv=np.r_[uv,np.concatenate(add['uv'])];wi=np.r_[wi,np.concatenate(add['wi'])];ww=np.r_[ww,np.concatenate(add['ww'])];x=len(V)-n;src=np.r_[src,np.full(x,-1)];part=np.r_[part,add['part']];col=np.r_[col,add['c']];dep=np.r_[dep,np.full(x,99.)]
N['nn']=E(NN.astype(np.float32));N['uv']=E(uv.astype(np.float32));N['src']=E(src.astype(np.int32));N['wi']=E(wi);N['ww']=E(ww.astype(np.float32));N['part']=part.tolist();N['n']=len(V)
b1=(N['grp'][0][0]+N['grp'][0][1])//3;T=np.r_[T[:b1],np.array(add['F'])[:, :],T[b1:]];gone=np.r_[gone[:b1],np.zeros(len(add['F']),bool),gone[b1:]];N['grp']=[[N['grp'][0][0],N['grp'][0][1]+3*len(add['F']),N['grp'][0][2]]]+[[a+3*len(add['F']),k,s_] for a,k,s_ in N['grp'][1:]]
# ---- the collar: the shirt ran on to the neck like a lid. It is cut on a clean line, gets a thin edge, and neck and chest go on below it as skin
c0=np.array([0.,.35]);RX_,RY_=6.15,6.35;gf=lambda P:np.hypot((P[:,0]-c0[0])/RX_,(P[:,1]-c0[1])/RY_)-1
n1=len(V);b1=(N['grp'][0][0]+N['grp'][0][1])//3;sh=(part[T[:,0]]=='shirt')&~gone;sh[b1:]=False;hi=(V[T].mean(1)[:,2]>109);G0=gf(V.astype(float));old=T.copy();SH_=T[sh];ex=dict(V=[],N=[],uv=[],wi=[],ww=[]);cutv={}
def mix(a,b):
    k=(a,b) if a<b else (b,a)
    if k in cutv:return cutv[k]
    a,b=k;t=G0[a]/(G0[a]-G0[b]);l=lambda M:M[a]*(1-t)+M[b]*t;w=collections.defaultdict(float)
    for i,q in((a,1-t),(b,t)):
        for c_,v_ in zip(wi[i],ww[i]):w[int(c_)]+=float(v_)*q
    o=sorted(w.items(),key=lambda e:-e[1])[:wi.shape[1]];o+= [(0,0.)]*(wi.shape[1]-len(o));sm_=sum(v for _,v in o);ex['V'].append(l(V));ex['N'].append(nz(l(NN)[None])[0]);ex['uv'].append(l(uv));ex['wi'].append([c_ for c_,_ in o]);ex['ww'].append([v/sm_ for _,v in o]);cutv[k]=n1+len(ex['V'])-1;return cutv[k]
newF=[];rimE=[]
for i in np.where(sh&hi&(G0[T]<0).any(1))[0]:
    t=[int(q) for q in T[i]];inn=[G0[q]<0 for q in t];gone[i]=True
    if all(inn):continue
    while inn[0]==inn[1] or inn[0]==inn[2] and False or not(inn[1]==inn[2]):t=t[1:]+t[:1];inn=inn[1:]+inn[:1]
    p,q=mix(t[0],t[1]),mix(t[0],t[2])
    if inn[0]:newF+=[(p,t[1],t[2]),(p,t[2],q)];rimE.append((q,p))
    else:newF.append((t[0],p,q));rimE.append((p,q))
vs=sorted({x for e in rimE for x in e});k0=n1+len(ex['V']);inner={}
for v in vs:
    i=v-n1;P=ex['V'][i];h=np.r_[P[:2]-c0,0];h=h/np.linalg.norm(h);inner[v]=k0+len(inner);ex['V'].append(P-h*.12+np.array([0,0,-.42]));ex['N'].append(nz((-h+np.array([0,0,.3]))[None])[0]);ex['uv'].append(ex['uv'][i]);ex['wi'].append(ex['wi'][i]);ex['ww'].append(ex['ww'][i])
for a_,b_ in rimE:newF+=[(b_,a_,inner[a_]),(b_,inner[a_],inner[b_])]
lens=len(ex['V']);print('collar edge points',len(vs),'faces cut',int(gone[sh].sum()))
# skin: from the lowest ring of the neck out under the shirt
Th=T[part[T[:,0]]=='head'];ec=collections.Counter();de={}
for t in Th:
    for x,y in((0,1),(1,2),(2,0)):k=tuple(sorted((wd[t[x]],wd[t[y]])));ec[k]+=1;de[k]=(int(t[x]),int(t[y]))
ne=[de[k] for k,c_ in ec.items() if c_==1 and V[de[k][0],2]<122 and V[de[k][1],2]<122];nv=sorted({x for e in ne for x in e});P0=V[nv].astype(float);dr=P0[:,:2]-c0;r0=np.linalg.norm(dr,axis=1);dr/=r0[:,None];ST=V[SH_].astype(float)
def topz(x,y):
    A,B,C=ST[:,0],ST[:,1],ST[:,2];d=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(B[:,1]-A[:,1])*(C[:,0]-A[:,0]);d=np.where(np.abs(d)<1e-9,1e-9,d);u=((x-A[:,0])*(C[:,1]-A[:,1])-(y-A[:,1])*(C[:,0]-A[:,0]))/d;v=((B[:,0]-A[:,0])*(y-A[:,1])-(B[:,1]-A[:,1])*(x-A[:,0]))/d;k=(u>=0)&(v>=0)&(u+v<=1);z=A[:,2]*(1-u-v)+B[:,2]*u+C[:,2]*v;return z[k].max() if k.any() else np.nan
from scipy.spatial import cKDTree
sv=np.unique(SH_);tr=cKDTree(V[sv]);rows=[list(nv)];off=[.35,.95,1.8,2.9,4.3];zs=[]
for o in off:
    R=np.maximum(r0+o,0);xy=c0+dr*R[:,None];zs.append(np.array([topz(*q) for q in xy]))
zs=np.array(zs);under=np.array([.10,.35,.6,.75,.85])
for j,o in enumerate(off):
    xy=c0+dr*(r0+o)[:,None];z=zs[j]-under[j];z=np.where(np.isfinite(z),z,P0[:,2]-o);e=sm(o/1.6);z=np.minimum(P0[:,2]-.25*o,z) if j<1 else z;z=np.minimum(z,(P0[:,2]*(1-e)+z*e)+.0);P=np.c_[xy,z];near=sv[tr.query(P)[1]];i0=k0-0+0;k_=n1+len(ex['V']);rows.append(list(range(k_,k_+len(nv))));f_=sm(o/2.6)
    for i,v in enumerate(nv):
        w=collections.defaultdict(float)
        for s_,q in((v,1-f_),(near[i],f_)):
            for c_,x in zip(wi[s_],ww[s_]):w[int(c_)]+=float(x)*q
        oo=sorted(w.items(),key=lambda e:-e[1])[:wi.shape[1]];oo+=[(0,0.)]*(wi.shape[1]-len(oo));t_=sum(x for _,x in oo);ex['V'].append(P[i]);ex['N'].append(nz((NN[v]*(1-f_)+NN[near[i]]*f_)[None])[0]);ex['uv'].append(uv[v]);ex['wi'].append([c_ for c_,_ in oo]);ex['ww'].append([x/t_ for _,x in oo])
ps={v:i for i,v in enumerate(nv)}
for x,y in ne:
    for a_,b_ in zip(rows[:-1],rows[1:]):i,j=ps[x],ps[y];newF+=[(a_[j],a_[i],b_[i]),(a_[j],b_[i],b_[j])]
V=np.r_[V,np.array(ex['V'])];NN=np.r_[NN,np.array(ex['N'])];uv=np.r_[uv,np.array(ex['uv'])];wi=np.r_[wi,np.array(ex['wi'],wi.dtype)];ww=np.r_[ww,np.array(ex['ww'],np.float32)];x=len(V)-n1;src=np.r_[src,np.full(x,-1)];part=np.r_[part,['shirt' if i<lens else 'chest' for i in range(x)]];col=np.r_[col,np.ones(x)];dep=np.r_[dep,np.full(x,99.)]
for i in range(lens,x):col[n1+i]=1-.4*sm((i-lens)//len(nv)/3)
N['nn']=E(NN.astype(np.float32));N['uv']=E(uv.astype(np.float32));N['src']=E(src.astype(np.int32));N['wi']=E(wi);N['ww']=E(ww.astype(np.float32));N['part']=part.tolist();N['n']=len(V)
T=np.r_[T[:b1],np.array(newF),T[b1:]];gone=np.r_[gone[:b1],np.zeros(len(newF),bool),gone[b1:]];N['grp']=[[N['grp'][0][0],N['grp'][0][1]+3*len(newF),N['grp'][0][2]]]+[[a+3*len(newF),k,s_] for a,k,s_ in N['grp'][1:]]
# one layer of cloth. Its back is what one sees inside the sleeve, darker with the depth. A second layer inside crosses the first one where the armpit squeezes
g=N['grp'];dn=-int(gone.sum())*3;b1=(g[0][0]+g[0][1])//3;assert not gone[b1:].any();T2=T[~gone];N['grp']=[[g[0][0],g[0][1]+dn,g[0][2]]]+[[a+dn,k,s_] for a,k,s_ in g[1:]]
N['v']=E(V.astype(np.float32));N['T']=E(T2.astype(np.uint16));N['lin']=1;N['shade']=[[int(i),round(float(col[i]),3)] for i in np.where(col<.995)[0]]
inn=np.where(dep<90,.74-.52*sm((dep-.2)/4.5),.25);N['inside']=[[int(i),round(float(inn[i]),3)] for i in np.where(part=='shirt')[0]]
json.dump(N,open(sys.argv[2],'w'));print('triangles',len(T),'->',len(T2),'lid faces gone',int(gone.sum()))
