# Narda as data for the browser: her joints in the words of the motion code, her mesh, weights and maps
import numpy as np,json,base64,sys,os
Wd='__CHARS__/narda/work/';C=np.load(Wd+'clips0.npz');M=np.load('m_ready.npz' if 'ready' in sys.argv else 'm.npz')
W=np.load(sys.argv[1] if len(sys.argv)>1 else Wd+'weights.npz');out=sys.argv[2] if len(sys.argv)>2 else 'narda.json'
N=[str(x) for x in C['names']];PA=C['parent'];S=136*73.3/66.6;H=C['rest'][:,:3,3]*S;ix={n:i for i,n in enumerate(N)};nz=lambda v:np.asarray(v,float)/np.linalg.norm(v)
H[:,0]-=H[ix['pelvis'],0]*0+0
h=lambda n:H[ix[n]].copy()
def Rz(a):a=np.radians(a);return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
# her feet stand turned out. The motion code wants them straight ahead
V={n:h(n) for n in N};FC={}
for q in'lr':
    d=h('ball_'+q)-h('foot_'+q);a=20.5 if q=='l' else -20.5;FC[q]=a;V['ball_'+q]=h('foot_'+q)+Rz(-a)@d
AL={'Root':'root','spine_01':'spine_01','spine_1b':'spine_02','spine_02':'spine_03','spine_2b':'spine_04','spine_03':'spine_05','neck_01':'neck_01','neck_1b':'neck_02'}
K=json.load(open('../play/kid.json'));names=[];pa={}
kn=K['names'];kp={n:(kn[p] if p>=0 else None) for n,p in zip(kn,K['pa'])};kp.update({'spine_1b':'spine_01','spine_02':'spine_1b','spine_2b':'spine_02','spine_03':'spine_2b','neck_1b':'neck_01','head':'neck_1b'})
names=kn+['spine_1b','spine_2b','neck_1b'];al={n:AL.get(n,n) for n in names};HH=np.array([[0,0,0.] if n=='Root' else V[al[n]] for n in names]);hh=lambda n:HH[names.index(n)]
def rot(a,deg):
    a=nz(a);t=np.radians(deg);X=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);return np.eye(3)+np.sin(t)*X+(1-np.cos(t))*X@X
ang=lambda a,b:np.degrees(np.arccos(np.clip(nz(a)@nz(b),-1,1)));A={}
for q in'lr':
    s=1 if q=='l' else -1;u,f=nz(hh('lowerarm_'+q)-hh('upperarm_'+q)),nz(hh('hand_'+q)-hh('lowerarm_'+q));ax=nz(np.cross(u,(0,-1,0)));fwd=nz(np.cross(ax,u));f0=np.degrees(np.arctan2(f@fwd,f@u));k=nz(hh('index_01_'+q)-hh('pinky_01_'+q));g=nz(hh('middle_01_'+q)-hh('hand_'+q));ins=nz(fwd-f*(fwd@f));kk=nz(k-f*(k@f));off=np.degrees(np.arctan2(np.cross(kk,ins)@f,kk@ins));k=nz(k-g*(k@g));pn=nz(np.cross(k,g))*s
    A[q]=dict(s=s,u=u,f=f,ax=ax,f0=f0,b=-fwd,k=k,g=g,pn=pn,off=off,L1=np.linalg.norm(hh('lowerarm_'+q)-hh('upperarm_'+q)),L2=np.linalg.norm(hh('hand_'+q)-hh('lowerarm_'+q)));print(q,{a:np.round(b,2).tolist() for a,b in A[q].items()},'kid',{a:np.round(b,2).tolist() for a,b in K['A'][q].items()})
b=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def tri(ps,pt):return np.array([[s,s+i,s+i+1] for s,n in zip(ps,pt) for i in range(1,n-1)])
def pack(k,wi,ww,drop=None):
    v,uv,cn,lv=M[k+'_v']*S,M[k+'_uv'],M[k+'_cn'],M[k+'_lv'];t=tri(M[k+'_ps'],M[k+'_pt'])
    if k=='b' and 'hair' in W.files and 'b_sr' not in M.files:v=v.copy();v[:len(W['co'])]+=(W['co']-C['co'])[:len(v)]*S
    if drop is not None:t=np.delete(t,drop,0)
    key=np.c_[lv,np.round(uv*8192),np.round(cn*200)].astype(int);_,f,inv=np.unique(key[t.ravel()],axis=0,return_index=True,return_inverse=True);c=t.ravel()[f];return dict(v=v[lv[c]],uv=uv[c],n=cn[c],src=lv[c],T=inv.reshape(-1,3),wi=wi[lv[c]],ww=ww[lv[c]])
G=np.load(Wd+'mesh.npz');RD='b_sr' in M.files;P=[pack('b',M['b_wi'],M['b_ww']) if RD else pack('b',W['wi'],W['ww'],G['drop'])];hd=ix['head']
if RD:P[0]['src']=M['b_sr'][P[0]['src']]
gv=G['v0']*S;gt=G['f0'];fn=np.cross(gv[gt[:,1]]-gv[gt[:,0]],gv[gt[:,2]]-gv[gt[:,0]]);gn=np.zeros_like(gv)
for i in range(3):np.add.at(gn,gt[:,i],fn)
gn/=np.linalg.norm(gn,axis=1,keepdims=True)+1e-9;z=np.zeros((len(gv),4));z[:,0]=1;gi=np.zeros((len(gv),4),int);gi[:,0]=hd
if not RD:P.append(dict(v=gv,uv=np.tile(G['uv'],(len(gv),1)),n=gn,src=np.full(len(gv),-1),T=gt,wi=gi,ww=z))
o0=sum(len(p['T']) for p in P)*3;grp=[[0,o0,'body']]
for k,bn in(('rope','pelvis'),('pouch','pouch_swing'),('sling','hand_l')):
    n=len(M[k+'_v']);wi=np.zeros((n,4),int);wi[:,0]=ix[bn];ww=np.zeros((n,4));ww[:,0]=1;p=pack(k,wi,ww);p['src'][:]=-1;P.append(p);grp.append([o0,len(p['T'])*3,k]);o0+=len(p['T'])*3
of=np.cumsum([0]+[len(p['v']) for p in P]);cat=lambda k:np.concatenate([p[k] for p in P]);T=np.concatenate([p['T']+o for p,o in zip(P,of)])
rad=(C['rad']*S).tolist();R=dict(K=dict(names=names,pa=[names.index(kp[n]) if kp[n] else -1 for n in names],H=HH.tolist(),spine=['spine_01','spine_1b','spine_02','spine_2b','spine_03'],neck=['neck_01','neck_1b','head'],A={q:{a:(c.tolist() if hasattr(c,'tolist') else c) for a,c in A[q].items()} for q in'lr'}),
 S=S,names=N,pa=PA.tolist(),H=H.tolist(),B0=C['rest'][:,:3,:3].tolist(),al={v:k for k,v in al.items()},FC=FC,rad=rad,skrest=(C['skrest']*S).tolist(),n=len(cat('v')),nb=int(of[1]),v=b(cat('v').astype('f4')),nn=b(cat('n').astype('f4')),uv=b(cat('uv').astype('f4')),src=b(cat('src').astype('i4')),T=b(T.astype('u2')),wi=b(cat('wi').astype('u1')),ww=b(cat('ww').astype('f4')),grp=grp)
if os.path.exists('bend.npz'):
    Bz=np.load('bend.npz');R['shape']={}
    for k in('knee_l','knee_r','elbow_l','elbow_r'):
        d=Bz[k];i=np.where(np.abs(d).max(1)>.01)[0];R['shape'][k]=dict(i=i.tolist(),d=np.round(d[i],3).ravel().tolist())
json.dump(R,open(out,'w'),default=float);print(out,R['n'],len(T),os.path.getsize(out)//1024,'KB scale',round(S,2),'feet turned out',FC,'height',cat('v')[:,2].max())
print({n:hh(n).round(1).tolist() for n in('pelvis','thigh_l','calf_l','foot_l','ball_l','spine_03','upperarm_l','head')},'rad',np.round(rad,1).tolist())
