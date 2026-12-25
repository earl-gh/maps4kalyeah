# all of it as data for the motion code and the film: body, waist rope, pouch, slingshot, joints, volume shapes
import numpy as np,json,base64,sys,os
from geo import *
S=149.68;O=json.load(open('../nrd/narda.json'));B=np.load('base.npz');L=np.load('lod0.npz');PO=np.load('pouch.npz');M=np.load('../nrd/m.npz');nm=[str(x) for x in B['parts']];N=[str(x) for x in B['names']];ix={b:i for i,b in enumerate(N)};assert N==O['names'][:len(N)];N=O['names']
b=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def pack(V,F,UV,wi,ww,src,grp=None,weld=True):
    F=np.asarray(F);q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];U=np.r_[UV[:,:3],UV[q][:,[0,2,3]]]
    key=np.unique(np.round(V,3),axis=0,return_inverse=True)[1].ravel() if weld else np.arange(len(V));fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n=np.zeros((key.max()+1,3))
    for i in range(3):
        e1,e2=nz(V[T[:,(i+1)%3]]-V[T[:,i]]),nz(V[T[:,(i+2)%3]]-V[T[:,i]]);an=np.arccos(np.clip((e1*e2).sum(1),-1,1));np.add.at(n,key[T[:,i]],nz(fn)*an[:,None])
    n=nz(n)[key];c=T.ravel();k=np.c_[c,np.round(U.reshape(-1,2)*16384)].astype(int);_,f,inv=np.unique(k,axis=0,return_index=True,return_inverse=True);v=c[f];return dict(v=V[v],uv=U.reshape(-1,2)[f],n=n[v],src=src[v],T=inv.reshape(-1,3),wi=wi[v],ww=ww[v])
vi=L['vi'];gl=np.isin(L['FP'],[nm.index('glasses')]);wi,ww=B['wi'][vi],B['ww'][vi]
import bag as BG_
BG=BG_.hang(np.load('rope.npz')['V'],-1.5,-74.);BAG=lambda:dict(v=BG['v'],uv=BG['uv'],n=BG['n'],src=np.full(len(BG['v']),-1),T=BG['T'],**dict(zip(('wi','ww'),one(len(BG['v']),'pouch_swing'))))
P=[pack(L['V'],L['F'][~gl],L['UV'][~gl],wi,ww,vi,weld=False),pack(L['V'],L['F'][gl],L['UV'][gl],wi,ww,vi,weld=False)];g=['body','glass']
def one(n,bn):i=np.zeros((n,4),int);i[:,0]=ix[bn];w=np.zeros((n,4));w[:,0]=1;return i,w
def old(k,bn):
    ps,pt=M[k+'_ps'],M[k+'_pt'];F=[];U=[]
    for s,n in zip(ps,pt):
        for i in range(1,n-1):t=[s,s+i,s+i+1];F.append([M[k+'_lv'][x] for x in t]+[-1]);U.append([M[k+'_uv'][x] for x in t]+[[0,0]])
    V=M[k+'_v']*S;return pack(V,np.array(F),np.array(U),*one(len(V),bn),np.full(len(V),-1))
def TIR():      # the new slingshot, 2,666 triangles, own sheet
    z=np.load('../tirout/slingshot.npz');V=np.load('sling45.npz')['V']*S;return pack(V,z['quad'],z['uv'],*one(len(V),'hand_l'),np.full(len(V),-1))
HP_=np.load('hand.npz');HJ=json.load(open('handj.json'));HJ.update(json.load(open('shj.json')));M=dict(M);M['sling_v']=np.load('sling45.npz')['V'];np.savez('sling.npz',V=M['sling_v'])
for k_,v_ in HJ.items():
    if k_ in ix:O['H'][ix[k_]]=v_
    if k_ in O['K']['names']:O['K']['H'][O['K']['names'].index(k_)]=v_
import hpose as HPS,hsdf as HS_
O['K'].pop('grip',None);O['K']['flow']=1;
for q_ in'lr':
    # same definition as in nk.py: hinge of the elbow, its forward side, rest bend and the rest turn of the forearm
    a_=O['K']['A'][q_];hk=lambda b:np.array(O['K']['H'][O['K']['names'].index(b+q_)],float);nz_=lambda v:v/np.linalg.norm(v);d_=hk('lowerarm_')-hk('upperarm_');f_=np.array(a_['f']);k_h=hk('index_01_')-hk('pinky_01_')
    def fr_(u):ax=nz_(np.cross(u,(0,-1,0)));fw=nz_(np.cross(ax,u));ins=nz_(fw-f_*(fw@f_));kk=nz_(k_h-f_*(k_h@f_));return ax,fw,np.degrees(np.arctan2(f_@fw,f_@u)),np.degrees(np.arctan2(np.cross(kk,ins)@f_,kk@ins))
    o_=fr_(np.array(a_['u']));w_=fr_(nz_(d_));print('arm',q_,'hinge',o_[0].round(3),a_['ax'],'->',w_[0].round(3),'rest bend',round(o_[2],2),a_['f0'],'->',round(w_[2],2),'turn',o_[3]-w_[3]);a_.update(u=nz_(d_).tolist(),L1=float(np.linalg.norm(d_)),ax=w_[0].tolist(),b=(-w_[1]).tolist(),f0=float(w_[2]),off=a_['off']+float(w_[3]-o_[3]))

import locks as LK__
sm_=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def mixw(y,z):
    c=sm_((126-z)/30)*(.35+.65*sm_((y+3)/7))*.86;w=[max(1-abs(c-k)/.33,0) for k in(0,.33,.66,1.)];s=sum(w);return [round(float(a/s),4) for a in w]
CH_=LK__.chains();O['hair']={c:[dict(p=q,w=mixw(q[1],q[2])) for q in v] for c,v in CH_.items()}
for c in'lbr':      # two more joints a chain, after all the others: the order of the old bones stays
    for k in(3,4):
        nn_=f'hair_{c}_0{k}'
        if nn_ not in N:N.append(nn_);O['names']=N;O['pa'].append(N.index(f'hair_{c}_0{k-1}'));O['H'].append([0,0,0]);O['B0'].append(np.eye(3).tolist())
ix={b_:i for i,b_ in enumerate(N)}
for c in'lbr':
    for k in(1,2,3,4):O['H'][ix[f'hair_{c}_0{k}']]=CH_[c][k-1]['p'] if isinstance(CH_[c][k-1],dict) else list(CH_[c][k-1])
O['K']['hand']=dict(M={q:HP_['M'+q].tolist() for q in'lr'},K={f:list(HS_.K[f]) for f in HS_.FN},MC={f:HS_.MC[f].tolist() for f in HS_.FN},J={f:HS_.J[f].tolist() for f in HS_.J},AX={f:HS_.AX[f].tolist() for f in HS_.AX},UP={f:[u.tolist() for u in HS_.UP[f]] for f in HS_.UP},BEND=HS_.BEND,SPR=HS_.SPR,CONV=HPS.CONV,balls=[[a,b_,np.array(c).tolist(),float(r),float(w)] for a,b_,c,r,w in HPS.balls()],pose={k:v for k,v in HPS.POSE.items() if k in('rest','ready','open','air','brace','stop','run','draw','fist','grip')})
# flesh of the closing hand: which points swell, which way, driven by which joint
FLS=[];rn=lambda b_,q:'hand_'+q if b_=='hand' else b_[:-2]+'_metacarpal_'+q if b_.endswith('_m') else b_[:-2]+'_0'+b_[-1]+'_'+q
from scipy.spatial import cKDTree as KT_
nv_=np.array(O['v'],float).reshape(-1,3) if not isinstance(O['v'],str) else None
for q in'lr':
    PL_=HP_['L'+q]
    for b_,ja,jb,m_,v_ in HPS.flesh(PL_,HP_['G'+q]):FLS.append([rn(b_,q),rn(ja,q),rn(jb,q),HP_['V'+q][m_].round(4).tolist(),(v_@HP_['M'+q].T).round(4).tolist()])
O['K']['hand']['flesh']=dict(l=FLS,a=HPS.FL['from'],w=HPS.FL['over'])
RO=np.load('rope.npz');P+=[pack(RO['V'],RO['F'],RO['UV'][RO['F']],*one(len(RO['V']),'pelvis'),np.full(len(RO['V']),-1)),BAG(),TIR()];g+=['rope','pouch','sling'];LN=np.load('lens.npz');x0,z0_,w_,h_=LN['c'];LU=np.c_[(np.abs(LN['V'][:,0])-x0)/w_*.5+.5,(LN['V'][:,2]-z0_)/h_*.5+.5];P+=[pack(LN['V'],LN['F'],LU[LN['F']],*one(len(LN['V']),'head'),np.full(len(LN['V']),-1),weld=False)];g+=['lens']
# dark ear tips and clear nose pads get their own look
G_=P[1];tv=B['par'][G_['src'],0].astype(int);tf=tv[G_['T']].max(1);assert g[1]=='glass'
def sub_(m):
    t=G_['T'][m];u_,iv=np.unique(t,return_inverse=True);return dict(v=G_['v'][u_],uv=G_['uv'][u_],n=G_['n'][u_],src=G_['src'][u_],T=iv.reshape(-1,3),wi=G_['wi'][u_],ww=G_['ww'][u_])
P[1]=sub_(tf==0);tips_=[sub_(tf==1),sub_(tf==2)]
for q_ in tips_:q_['src']=np.full(len(q_['v']),-1)
P+=tips_;g+=['tips','pads']
# collar: a rolled round edge, so the neck line has no corners
import mats as MT_
SF=[[int(a) for a in f if a>=0] for f in B['F'][B['FP']==nm.index('shirt')]];E_=MT_.borders(B['V'],SF);E_=E_[B['V'][E_][:,:,2].min(1)>107];nx_={}
for a_,b__ in E_:nx_.setdefault(a_,[]).append(b__);nx_.setdefault(b__,[]).append(a_)
lo_=[E_[0][0]];pv_=None
while True:
    c_=[x for x in nx_[lo_[-1]] if x!=pv_][0];pv_=lo_[-1]
    if c_==lo_[0]:break
    lo_.append(c_)
from scipy.interpolate import CubicSpline
LP_=np.array(lo_);q_=B['V'][LP_];CP=CubicSpline(np.arange(len(q_)+1),np.r_[q_,q_[:1]],bc_type='periodic')(np.linspace(0,len(q_),88,False));tn_=nz(np.roll(CP,-1,0)-np.roll(CP,1,0));ce_=CP.mean(0);u__=nz(CP-ce_);u__=nz(u__-tn_*(u__*tn_).sum(1)[:,None]);v__=np.cross(tn_,u__);CV_=np.concatenate([CP[i]+.24*(u__[i]*np.cos(a)+v__[i]*np.sin(a)) for a in [2*np.pi*j/8 for j in range(8)] for i in range(88)]).reshape(-1,3);CF_=np.array([[j*88+i,j*88+(i+1)%88,((j+1)%8)*88+(i+1)%88,((j+1)%8)*88+i] for j in range(8) for i in range(88)])
f0_=CF_[5];n0_=np.cross(CV_[f0_[2]]-CV_[f0_[0]],CV_[f0_[3]]-CV_[f0_[1]]);CF_=CF_[:,::-1] if n0_@(CV_[f0_].mean(0)-CP[5:7].mean(0))<0 else CF_
sr_=np.where(B['VP']==nm.index('shirt'))[0];nr_=LP_[np.linalg.norm(CV_[:,None]-q_[None],axis=2).argmin(1)];fw_=np.where(L['FP']==nm.index('shirt'))[0];cn_=np.array([B['V'][vi[[a for a in L['F'][i] if a>=0]]].mean(0) for i in fw_]);uvw=L['UV'][fw_[np.linalg.norm(cn_-[0,-11,100],axis=1).argmin()]][:3].mean(0);P+=[pack(CV_,CF_,np.tile(uvw,(len(CF_),4,1)),B['wi'][nr_],B['ww'][nr_],np.full(len(CV_),-1))];g+=['collar']
# the locks: own sheet of four strips, a strip across, the length down
LK=np.load('locks.npz');W7=LK['W'];ids=np.array([N.index(x) for x in LK__.HB]);o_=np.argsort(-W7,1)[:,:4];lw=np.take_along_axis(W7,o_,1);lw/=lw.sum(1)[:,None];lf=LK['F'];pr=LK['par'];st_=np.where(LK['lock']==0,3,(LK['lock']*2+LK['lock']//3)%3)[:,None]
uu_=np.where(LK['lock'][:,None]==0,pr[lf][...,0]/6,pr[lf][...,0]);LU_=np.stack([(st_+.5+.46*uu_)/4,1-pr[lf][...,1]*.97-.01],-1);P+=[pack(LK['V'],lf,LU_,ids[o_],lw,np.full(len(LK['V']),-1),weld=False)];g+=['hair']
of=np.cumsum([0]+[len(p['v']) for p in P]);cat=lambda k:np.concatenate([p[k] for p in P]);T=np.concatenate([p['T']+o for p,o in zip(P,of)]);grp=[];s=0
for p,k in zip(P,g):grp.append([s,len(p['T'])*3,k]);s+=len(p['T'])*3
O['H'][ix['pouch_swing']]=BG['H'].tolist();O['pou']=BG['pou'].tolist();O['bag']=dict(o=BG['o'].tolist())
O.update(n=int(of[-1]),nb=int(of[1]),v=b(cat('v').astype('f4')),nn=b(cat('n').astype('f4')),uv=b(cat('uv').astype('f4')),src=b(cat('src').astype('i4')),T=b(T.astype('u2')),wi=b(cat('wi').astype('u1')),ww=b(cat('ww').astype('f4')),grp=grp);Z=np.load('bend.npz');O['shape']={}
for k in('knee_l','knee_r','elbow_l','elbow_r'):
    d=Z[k];i=np.where(np.abs(d).max(1)>.01)[0];O['shape'][k]=dict(i=i.tolist(),d=np.round(d[i],3).ravel().tolist())
d=B['bl'].sum(0);i=np.where(np.abs(d).max(1)>.01)[0];O['blink']=dict(i=i.tolist(),d=np.round(d[i],3).ravel().tolist())
# which part every point belongs to, for the checks
O['part']=[nm[a] if a>=0 else 'prop' for a in np.where(cat('src')>=0,B['VP'][np.maximum(cat('src'),0)],-1)]
O['part'][-len(P[-1]['v']):]=['hair']*len(P[-1]['v']);sh_=np.where(B['VP']==nm.index('shirt'))[0];O['cloth']=dict(i=sh_.tolist(),bk=np.round(B['bk'][sh_],2).tolist())
# the live slingshot: rest and stretched shape in its own space, how it sits in the hand, the eyes that turn, the mouth of the waist pouch
import slp as SLP_
z_=np.load('../tirout/slingshot.npz');V_=np.load('sling45.npz')['V']*S;M_=np.linalg.lstsq(np.c_[z_['co'],np.ones(len(V_))],V_,rcond=None)[0];Al=M_[:3].T;tl=M_[3];i0=int(of[g.index('sling')]);sr_=P[g.index('sling')]
pk=lambda v:pack(v,z_['quad'],z_['uv'],*one(len(v),'hand_l'),np.arange(len(v)));p0_,p1_=pk(z_['co']),pk(SLP_.pulled());assert len(p0_['v'])==len(sr_['v']) and np.abs(p0_['v']@M_[:3]+tl-sr_['v']).max()<.01 and (p0_['src']==p1_['src']).all()
w_1=z_['pouch'];t_=z_['co'][(z_['co'][:,2]>16.5)&(w_1<.01)];tip_=(t_[t_[:,0]>0].mean(0)+t_[t_[:,0]<0].mean(0))/2;g_=np.array(O['K']['A']['l']['g']);ang=float(np.arctan2(-(-g_)@Al[:,0],(-g_)@Al[:,1]));sq=lambda a:np.round(a,4).ravel().tolist()
O['sl']=dict(o=i0,co=sq(p0_['v']),pu=sq(p1_['v']),w=sq(w_1[p0_['src']]),n0=sq(p0_['n']),n1=sq(p1_['n']))
O['K']['sl']=dict(A=Al.ravel().tolist(),t=tl.tolist(),roll=ang,tip=tip_.tolist(),rest=z_['co'][w_1>.99].mean(0).tolist(),pul=[0,40.6,15.],pin=[8.9,2.3,-4.1],eye=[-4.2,-11.2,133.0],pou=BG['mouth'].tolist(),num=dict(dp=[-.35,1.6,1.5]));print('fork turns in the hand by',round(np.degrees(ang)),'degrees')
BA={};hv_=np.where(B['VP']==nm.index('head'))[0]
for q_ in'lr':
    m_=np.array([str(x).startswith("('ball"+q_) for x in B['htag']]);X_=B['V'][hv_[m_]];s_=np.linalg.lstsq(np.c_[2*X_,np.ones(len(X_))],(X_**2).sum(1),rcond=None)[0];BA[q_]=dict(i=hv_[m_].tolist(),c=s_[:3].tolist());print('eye ball',q_,len(X_),s_[:3].round(2))
O['frown']=json.load(open('frown.json'));O['eyes']=BA;O['pg']=[int(of[g.index('pouch')]),int(of[g.index('pouch')+1])]
OL=json.load(open('../nrd/narda.json'));O['K']['shr']=OL['K'].get('shr',0);O['shape'].update({k:OL['shape'][k] for k in('hip_l','hip_r') if k in OL['shape']})
json.dump(O,open('narda.json','w'),default=float);print('points',O['n'],'triangles',len(T),[(k,n//3) for _,n,k in grp],os.path.getsize('narda.json')//1024,'KB')
