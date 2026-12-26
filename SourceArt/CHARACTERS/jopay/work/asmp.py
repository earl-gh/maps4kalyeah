# joins all parts: one list of points, UV islands packed in one sheet, own sheets for hair and creature bag, and all data for the motion code
import pickle,json,base64,collections,os,sys
from clothp import *
from hairlocksp import CH
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as CCs
Q=pickle.load(open('parts.pkl','rb'));P=Q['P'];FIx=Q['FI'];LMAP=Q['LMAP'];HZ=np.load('hairq.npz');BGC=pickle.load(open('bag.pkl','rb'));BUV.update(Q['BUV']);STRC=Q['STRC'];SHN=Q['SHN'];NT=Q['NT'];H=Q['H'];RH=Q['RH'];MP=Q['MP'];LB=np.load('../n43/lod0.npz')
b2=np.array([IX.get(b,-1) for b in bn])
for k in('leg','head','sole_l','sole_r','strap'):
    a=list(P[k]);w=a[3];wi=b2[a[2]];assert (wi[w>1e-4]>=0).all(),k;wi[wi<0]=0;P[k]=(a[0],a[1],wi,w)
# the face moves with the head only. With the neck in it the mouth and the chin slide against the eyes
v_,f_,i_,w_=P['head'];k_=sm((-v_[:,1]-4.5)/3)*sm((v_[:,2]-121.6)/1.8);h_=i_==IX['head'];s_=(w_*h_).sum(1);t_=s_+(1-s_)*k_;w_=np.where(h_,w_*(t_/np.maximum(s_,1e-6))[:,None],w_*((1-t_)/np.maximum(1-s_,1e-6))[:,None]);w_/=w_.sum(1)[:,None];P['head']=(v_,f_,i_,w_)
FIx.update({k:np.where(BS['FP']==pn.index(k))[0] for k in('head',)});
for q in 'lr':k='arm_'+q;i=np.where(BS['FP']==pn.index(k))[0];FIx[k]=np.r_[i,np.full(len(P[k][1])-len(i),-1)]
one=lambda n:(np.tile([IX['head'],0,0,0],(n,1)),np.tile([1.,0,0,0],(n,1)))
# the ribs under the arm belong to the chest: only the last centimetres under the armpit go with the arm, in skin and cloth alike
for k_ in('upper','tee'):
    v_,f_,i_,w_=P[k_];w_=w_.copy();ar_=np.isin(i_,[names.index('upperarm_l'),names.index('upperarm_r')]);fa=np.where(np.abs(v_[:,0])>17.5,1.,.14+.86*sm((v_[:,2]-94)/11))[:,None];w_=np.where(ar_,w_*fa,w_);sb=np.isin(i_,[j for j,n_ in enumerate(names) if n_.startswith('spine')]);has=(w_*sb).sum(1)[:,None];rest_=1-w_.sum(1)[:,None];w_=np.where(sb&(has>0),w_*(1+rest_/np.maximum(has,1e-9)),w_);w_/=w_.sum(1)[:,None];P[k_]=(v_,f_,i_,w_)
import hipsp as hips;P['hips']=hips.hips(P,SHN);P['leg_cap']=hips.caps(P);P['tank']=P.pop('tee');P['chest']=P.pop('upper')      # the body is closed inside the clothes
import tracep as TR;PFA=np.zeros_like(HD['V']);tv_,tf_,tu_=TR.teeth(HD,PFA);P['teeth']=(tv_,tf_,*one(len(tv_)))      # his face laid on the traced sheet
import pocketp as pocket;pv_,pf_,pu_=pocket.pockets(P,SHN);P['pocket']=(pv_,pf_,np.tile([names.index('pelvis'),0,0,0],(len(pv_),1)),np.tile([1.,0,0,0],(len(pv_),1)))
import slip;SL_=slip.build(P)
for k_ in SL_:P[k_]=SL_[k_][:4]
from scalpp import scalp;xs=scalp(np.load('head.npz',allow_pickle=True),P['head'][2],P['head'][3]);P['scalp']=xs[:4];SCU=xs[4]
import huv
A3=lambda V,F:(lambda T:np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1).sum()/2)(np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]])
def guv(par,F,per=None):
    U=par[np.maximum(F,0)].copy()
    if per:
        n=F>=0;mx=np.where(n,U[...,0],-1e9).max(1);U[...,0]+=np.where((mx[:,None]-U[...,0])>per/2,per,0)
    U[F<0]=0;return U
UV={};IS={}
def isl(F,U):      # islands: faces that share a point with the same UV
    n=len(F);k=np.round(U*4096).astype(np.int64);d={};r=[];c=[]
    for i in range(n):
        for j in range(4):
            if F[i,j]<0:continue
            q=(F[i,j],k[i,j,0],k[i,j,1])
            if q in d:r.append(i);c.append(d[q])
            else:d[q]=i
    return CCs(sp.coo_matrix((np.ones(len(r)),(r,c)),(n,n)),directed=False)[1]
for k in('leg','arm_l','arm_r','head'):
    V,F=P[k][:2];fi=FIx[k];U=np.zeros((len(F),4,2));o=fi>=0;U[o]=LB['UV'][fi[o]];q=(F>=0)&o[:,None]
    c2=lambda a,b_:np.abs(a[:,0]*b_[:,1]-a[:,1]*b_[:,0]);u=U[o];a_=(c2(u[:,1]-u[:,0],u[:,2]-u[:,0])+np.where(F[o][:,3]>=0,c2(u[:,2]-u[:,0],u[:,3]-u[:,0]),0)).sum()/2;e=np.sqrt(A3(V,F[o])/max(a_,1e-9));U*=e
    if (~o).any():      # new rows of the shoulder: ring times row
        n0=np.where(BS['VP']==pn.index(k))[0].size;Fn=F[~o];ring=(len(V)-n0)//4;par=np.zeros((len(V),2));j=np.arange(len(V)-n0);sp_=1.6;par[n0:]=np.c_[(j%ring)*sp_,(j//ring+1)*2.6]
        for f in Fn:
            a=[x for x in f if x<n0];b=[x for x in f if x>=n0]
            if len(a)==2:
                for x in a:
                    y=[b[t] for t in range(2) if ((list(f).index(x)-list(f).index(b[t]))%4) in(1,3)][0];par[x]=[par[y,0],0]
        U[~o]=guv(par,Fn,ring*sp_)+[500,0]
    UV[k]=U
az=lambda V,cy=0.:np.arctan2(V[:,0],-(V[:,1]-cy))
import time;kc=pickle.dumps((P['chest'][0].round(4),P['chest'][1],[(P[k][0].round(4),P[k][1]) for k in ['tank','shorts','band_w','band_r','strap_b','hips','leg_cap']]))
if os.path.exists('uvc.pkl') and pickle.load(open('uvc.pkl','rb'))[0]==kc:UV.update(pickle.load(open('uvc.pkl','rb'))[1])
else:
    ne_={}
    for k in('chest','tank','shorts','band_w','band_r','strap_b','hips','leg_cap'):
        U,nc,d_,_=huv.unwrap(P[k][0],P[k][1]);ne_[k]=U*1024/d_ if d_ else U;V_,F_=P[k][:2];q4=F_[:,3]>=0;ar_=lambda a,b_,c:np.abs((b_[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b_[:,1]-a[:,1])).sum()/2;u=U;ta=ar_(u[:,0],u[:,1],u[:,2])+ar_(u[q4,0],u[q4,2],u[q4,3]);ne_[k]=U*np.sqrt(A3(V_,F_)/ta);print(k,'charts',nc)
    UV.update(ne_);pickle.dump((kc,ne_),open('uvc.pkl','wb'))
UV['scalp']=SCU;UV['pocket']=pu_;UV['teeth']=tu_;UV.update({k_:SL_[k_][4] for k_ in SL_});BODY=['head','scalp','arm_l','arm_r','leg','chest','hips','leg_cap','tank','shorts','pocket','teeth','band_w','band_r','strap_b','sole_l','sole_r','strap']
DENS=dict(teeth=2.0,head=2.0,scalp=.8,arm_l=1.15,arm_r=1.15,leg=1.0,tank=1.3,shorts=.95,pocket=1.15,chest=.85,strap=1.3,band_w=1.2,band_r=1.2,strap_b=.9,hips=.45,leg_cap=.4)
# ---- packing: boxes on shelves, tallest first
boxes=[]
for k in BODY:
    U=UV[k];F=P[k][1];li=isl(F,U)
    for i in range(li.max()+1):
        m=np.where(li==i)[0];q=F[m]>=0;u=U[m][q];
        if np.ptp(u[:,0])<np.ptp(u[:,1]):U[m]=np.stack([U[m][...,1],-U[m][...,0]],-1);u=U[m][q]      # lying boxes
        dn=DENS.get(k,1.);U[m]=(U[m]-u.min(0))*dn;boxes.append([k,m,np.ptp(u[:,0])*dn,np.ptp(u[:,1])*dn])
R=2048
def pack_(s,pad=5/R):      # skyline: every box goes to the lowest free place
    N_=512;sky=np.zeros(N_);o=[]
    for b in sorted(range(len(boxes)),key=lambda i:-boxes[i][3]*boxes[i][2]):
        best=None
        for rot in(0,1):
            w,g=(boxes[b][2]*s+pad,boxes[b][3]*s+pad)[::1-2*rot];c=int(np.ceil(w*N_))
            if c>N_:continue
            m=np.lib.stride_tricks.sliding_window_view(sky,c).max(1);x=int(np.argmin(m+np.arange(len(m))*1e-7));y=m[x]
            if y+g<=1-pad and (best is None or y+g<best[0]):best=(y+g,x,y,c,rot)
        if best is None:return None
        t,x,y,c,rot=best;sky[x:x+c]=t;o.append((b,x/N_+pad/2,y+pad/2,rot))
    return o
lo,hi=1e-4,.05
for _ in range(22):
    md=(lo+hi)/2
    if pack_(md):lo=md
    else:hi=md
for b,x,y,rot in pack_(lo):
    k,m,_,h_=boxes[b];u=UV[k][m]*lo
    if rot:u=np.stack([h_*lo-u[...,1],u[...,0]],-1)
    UV[k][m]=u+[x,y]
for b in sorted(boxes,key=lambda b:-b[2]*b[3])[:16]:print(b[0],len(b[1]),round(b[2],1),round(b[3],1))
print('islands',len(boxes),'dots a cm on the shirt',round(lo*R*.92,1),'face',round(lo*R*2,1))
# ---- one body
of={};o=0;VA=[];FA=[];UA=[];FPa=[];WI=[];WW=[]
for i,k in enumerate(BODY):v,f,wi,ww=P[k][:4];of[k]=o;VA.append(v);FA.append(np.where(f>=0,f+o,-1));UA.append(UV[k]);FPa.append(np.full(len(f),i));WI.append(wi);WW.append(ww);o+=len(v)
NB=o
VB,FB,UB,PB,WIb,WWb=map(np.concatenate,(VA,FA,UA,FPa,WI,WW));VPb=np.concatenate([np.full(len(P[k][0]),i) for i,k in enumerate(BODY)])
# both sides of the pants are cut into triangles the same way, as in a mirror. Else a line that is straight on the left bends on the right
from scipy.spatial import cKDTree as KT_
fs_=np.where((PB==BODY.index('shorts'))&(FB[:,3]>=0))[0];ce_=VB[FB[fs_]].mean(1);tk_=KT_(ce_);nr_=0
for k_,f_ in enumerate(fs_):
    if ce_[k_,0]>=-.02:continue
    d_,j_=tk_.query(ce_[k_]*[-1,1,1])
    if d_>.3:continue
    g_=VB[FB[fs_[j_]]]*[-1,1,1];h_=VB[FB[f_]];same=min(np.abs(h_[0]-g_[0]).sum()+np.abs(h_[2]-g_[2]).sum(),np.abs(h_[0]-g_[2]).sum()+np.abs(h_[2]-g_[0]).sum());other=min(np.abs(h_[1]-g_[0]).sum()+np.abs(h_[3]-g_[2]).sum(),np.abs(h_[1]-g_[2]).sum()+np.abs(h_[3]-g_[0]).sum())
    if other<same:FB[f_]=np.roll(FB[f_],1);UB[f_]=np.roll(UB[f_],1,0);nr_+=1
print('pants: quads turned',nr_)
np.savez('body.npz',PF=np.r_[np.zeros((of['head'],3)),PFA,np.zeros((NB-of['head']-len(PFA),3))],V=VB,F=FB,UV=UB,FP=PB,VP=VPb,parts=np.array(BODY),of=np.array([of[k] for k in BODY]))
# ---- data
N=json.load(open('../nrd/narda.json'));K=json.load(open('old/site/hero.json'));K['S']=S if 'S' in globals() and np.ndim(S)==0 else K['S'];D={k:K[k] for k in('names','pa','al','S')}
b64=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode();ar=lambda A,k,t:np.frombuffer(base64.b64decode(A[k]),t)
def pk(V,F,U,wi,ww,src,weld=True,nn=None):
    q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];u=np.r_[U[:,:3],U[q][:,[0,2,3]]];key=np.unique(np.round(V,3),axis=0,return_inverse=True)[1].ravel() if weld else np.arange(len(V));fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n=np.zeros((key.max()+1,3))
    for i in range(3):
        e1,e2=nz(V[T[:,(i+1)%3]]-V[T[:,i]]),nz(V[T[:,(i+2)%3]]-V[T[:,i]]);np.add.at(n,key[T[:,i]],nz(fn)*np.arccos(np.clip((e1*e2).sum(1),-1,1))[:,None])
    n=nz(n)[key]
    if nn is not None:n=nn
    c=T.ravel();kk=np.c_[c,np.round(u.reshape(-1,2)*16384)].astype(int);_,f,inv=np.unique(kk,axis=0,return_index=True,return_inverse=True);v=c[f];return dict(v=V[v],uv=u.reshape(-1,2)[f],n=n[v],src=src[v],T=inv.reshape(-1,3),wi=wi[v],ww=ww[v],id=v)
ids=HD['ids'];iv=-np.ones(len(BS['V']),int);iv[ids]=np.arange(len(ids));fr_=json.load(open('../n43/frown.json'));fi=np.array(fr_['i']);fd=np.array(fr_['d']).reshape(-1,3)*[1.35,1.2,1.25];ok=iv[fi]>=0;PF=PFA;VX=VB.copy();VX[of['head']:of['head']+len(PF)]+=PF
G=[('body',pk(VX,FB,UB,WIb,WWb,np.arange(NB)))]
# a short cord loop sewn to the shorts under the shirt holds the pouch: it hangs just below the hem, the shirt stays loose
ca_=np.linspace(0,2*np.pi,8,False);a_=np.radians(-74.);o_=np.array([np.sin(a_),-np.cos(a_),0]);t_=np.array([-o_[1],o_[0],0]);x_=np.linspace(-1,1,11);m_c=o_*(14.6+2.3*np.sqrt(np.maximum(1-x_**4,0)))[:,None]+t_*(x_*2.3)[:,None]+[0,0,73.3];nn_=o_*np.cos(ca_)[:,None]*.30+np.array([0,0,.42])*np.sin(ca_)[:,None];CORD=(m_c[:,None]+nn_[None]).reshape(-1,3);cf_=np.array([[i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j] for i in range(10) for j in range(8)]);cu_=np.array([[[(j+a)/8*.5,(i+b)*.4] for a,b in((0,0),(1,0),(1,1),(0,1))] for i in range(10) for j in range(8)]);q_=CORD[cf_]
if (np.cross(q_[:,2]-q_[:,0],q_[:,3]-q_[:,1])*(q_.mean(1)-np.repeat((m_c[1:]+m_c[:-1])/2,8,0))).sum()<0:cf_=cf_[:,::-1];cu_=cu_[:,::-1]
G.append(('rope',pk(CORD,cf_,cu_,*W({'pelvis':np.ones(len(CORD))},len(CORD)),np.full(len(CORD),-1))))
# pouch and slingshot are the same models as for every hero, sized for his hand
nv,nn_,nu,nT=ar(N,'v','f4').reshape(-1,3).astype(float),ar(N,'nn','f4').reshape(-1,3).astype(float),ar(N,'uv','f4').reshape(-1,2).astype(float),ar(N,'T','u2').reshape(-1,3).astype(int);gr={g:(a,b_) for a,b_,g in N['grp']}
def sub(g):a,b_=gr[g];t=nT[a//3:(a+b_)//3];u,i=np.unique(t,return_inverse=True);assert (np.diff(u)==1).all();return nv[u],nn_[u],nu[u],i.reshape(-1,3),u[0]
sys.path.append('../n43');import bag as BG_
BG=BG_.hang(CORD,0.,-74.);n_=len(BG['v']);G.append(('pouch',dict(v=BG['v'],uv=BG['uv'],n=BG['n'],src=np.full(n_,-1),T=BG['T'],wi=np.tile([IX['pouch_swing'],0,0,0],(n_,1)),ww=np.tile([1.,0,0,0],(n_,1)))));H['pouch_swing']=BG['H']
sv,sn,su,sT,s0=sub('sling');hl=Hn['hand_l'];R_=RH['l'];sv=(sv-hl)@R_.T*KH+H['hand_l'];G.append(('sling',dict(v=sv,uv=su,n=sn@R_.T,src=np.full(len(sv),-1),T=sT,wi=np.tile([IX['hand_l'],0,0,0],(len(sv),1)),ww=np.tile([1.,0,0,0],(len(sv),1)))))
# hair: every lock unrolled along its length, the cap in clean charts
hv=HZ['V'];hq=HZ['Q'];HM=int(HZ['M']);qq=hq[:,3]>=0;import xatlas
HUV=np.zeros((len(hq),4,2));AC=np.zeros((len(hq),4,3));nc_=int(HZ['ncap']);U,nch,_,_=huv.unwrap(hv[:int(HZ['cv'])],hq[:nc_]);HUV[:nc_]=U*1024/18;lo_=int(HZ['cv']);fo_=nc_;hw_=[]
for li,(nv,nf) in enumerate(zip(HZ['nv'],HZ['nf'])):
    X=hv[lo_:lo_+nv];n_=nv//HM;R3=X.reshape(n_,HM,3);cir=np.linalg.norm(R3-np.roll(R3,1,1),axis=2).sum(1);wd=np.percentile(cir,70);st=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R3.mean(1),axis=0),axis=1))];f=hq[fo_:fo_+nf]-lo_;c=f%HM;row=f//HM;lad=(row==0).all(1);c=np.where((c==0)&(c.max(1)==HM-1)[:,None]&~lad[:,None],HM,c);HUV[fo_:fo_+nf]=np.stack([c/HM*wd,st[row]-np.where(lad[:,None],.25*np.minimum(c,HM-1-c)/HM,0)],-1)+[1000+li*100,0];AC[fo_:fo_+nf]=np.stack([c/HM,st[row]/max(st[-1],1e-6),np.full(c.shape,li+1.)],-1);lo_+=nv;fo_+=nf
ht=np.r_[hq[:,:3],hq[qq][:,[0,2,3]]];hacc=np.concatenate([AC[:,:3],AC[qq][:,[0,2,3]]])
fn_=nz(np.cross(hv[ht[:,1]]-hv[ht[:,0]],hv[ht[:,2]]-hv[ht[:,0]]));vn_=np.zeros_like(hv);[np.add.at(vn_,ht[:,i],fn_) for i in range(3)]
tU=np.r_[HUV[:,:3],HUV[qq][:,[0,2,3]]].reshape(-1,2);uu,ui=np.unique(np.round(tU*1e4),axis=0,return_inverse=True);at=xatlas.Atlas();at.add_uv_mesh((uu/1e4).astype(np.float32),ui.reshape(-1,3).astype(np.uint32));po=xatlas.PackOptions();po.resolution=1024;po.padding=3;po.rotate_charts=True;po.bruteForce=False;at.generate(pack_options=po);vm,ix,hU=at[0];print('hair charts',at.chart_count,'filled',round(at.utilization,2),at.width,at.height,'sheets',at.atlas_count);ixo=ui.reshape(-1,3);assert (vm[ix]==ixo).all()
sn_=np.linalg.norm(vn_,axis=1);ra=nz(hv-CH);k=sm((sn_-.35)/.8)[:,None];HNN=nz(nz(vn_)*k+ra*(1-k))
hu=np.concatenate([hU[ix],hU[ix][:,:1]],1);hf=np.c_[ht,-np.ones(len(ht),int)];np.savez('hairuv.npz',V=hv,T=ht,U=hU[ix],A=hacc,cv=int(HZ['cv']))
hw=W({'head':np.ones(len(hv))},len(hv))
HP=pk(hv,hf,hu,*hw,np.full(len(hv),-1),weld=False,nn=HNN);G.append(('hair',HP))
# the creature bag: own sheet, one bone. jopay.js lets it swing under the strap
n_=len(BGC['V']);G.append(('bag',pk(BGC['V'],BGC['F'],BGC['UV'],np.tile([IX['bag_01'],0,0,0],(n_,1)),np.tile([1.,0,0,0],(n_,1)),np.full(n_,-1),weld=False,nn=BGC['N'])))
np.savez('bagmesh.npz',V=BGC['V'],F=BGC['F'],UV=BGC['UV'],part=BGC['part'],tid=BGC['tid'])
off=np.cumsum([0]+[len(p['v']) for _,p in G]);gi={g:i for i,(g,_) in enumerate(G)};cat=lambda k:np.concatenate([p[k] for _,p in G]);T=np.concatenate([p['T']+o for (_,p),o in zip(G,off)]);grp=[];s=0
for g,p in G:grp.append([s,len(p['T'])*3,g]);s+=len(p['T'])*3
names_=D['names'];from stiff import stiff;[g_[1].update(stiff(g_[1],names_,H)) for g_ in G if g_[0]=='body'];D['H']=[list(map(float,H[n])) for n in names_]
# joints in the words of the motion code
def Rz(a):a=np.radians(a);return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
VJ={n:np.array(H[n],float) for n in names_};FC={}
for q in 'lr':d=VJ['ball_'+q]-VJ['foot_'+q];FC[q]=float(np.degrees(np.arctan2(d[0],-d[1])));VJ['ball_'+q]=VJ['foot_'+q]+Rz(-FC[q])@d
kk=K['K'];al={b:a for a,b in K['al'].items()};KH_=np.array([VJ[al[n]] for n in kk['names']]);KH_[kk['names'].index('Root')]=0;hh=lambda n:KH_[kk['names'].index(n)];A={}
for q in 'lr':
    s=1 if q=='l' else -1;d1,d2=hh('lowerarm_'+q)-hh('upperarm_'+q),hh('hand_'+q)-hh('lowerarm_'+q);u,f=nz(d1),nz(d2);ax=nz(np.cross(u,(0,-1,0)));fwd=nz(np.cross(ax,u));f0=np.degrees(np.arctan2(f@fwd,f@u));k=nz(hh('index_01_'+q)-hh('pinky_01_'+q));g=nz(hh('middle_01_'+q)-hh('hand_'+q));ins=nz(fwd-f*(fwd@f));kq=nz(k-f*(k@f));o_=np.degrees(np.arctan2(np.cross(kq,ins)@f,kq@ins));k=nz(k-g*(k@g));A[q]=dict(s=s,u=u.tolist(),f=f.tolist(),ax=ax.tolist(),f0=float(f0),b=(-fwd).tolist(),k=k.tolist(),g=g.tolist(),pn=(nz(np.cross(k,g))*s).tolist(),off=float(o_),L1=float(np.linalg.norm(d1)),L2=float(np.linalg.norm(d2)))
print('arms',{q:(round(A[q]['L1'],1),round(A[q]['L2'],1),'rest bend',round(A[q]['f0'],1),'turn',round(A[q]['off'],1)) for q in A},'feet out',{q:round(FC[q],1) for q in FC})
hd=json.loads(json.dumps(N['K']['hand']));sc=lambda x:(np.array(x)*KH).tolist()
for q in 'lr':hd['M'][q]=(RH[q]@np.array(hd['M'][q])).tolist()
for a in('K','MC','J'):hd[a]={f:sc(x) for f,x in hd[a].items()}
hd['balls']=[[a,b_,sc(c),r*KH,w*KH] for a,b_,c,r,w in hd['balls']]
for x in hd['flesh']['l']:q=x[0][-1];x[3]=((np.array(x[3])-Hn['hand_'+q])@RH[q].T*KH+H['hand_'+q]).round(4).tolist();x[4]=(np.array(x[4])@RH[q].T*KH).round(4).tolist()
sl=N['K']['sl'];ns=dict(A=(R_@np.array(sl['A']).reshape(3,3)).ravel().tolist(),t=((np.array(sl['t'])-hl)@R_.T*KH+H['hand_l']).tolist(),roll=sl['roll'],tip=sc(sl['tip']),rest=sc(sl['rest']),pul=sc(sl['pul']),pin=sc(sl['pin']),eye=[-float(HD['CJ'][0])*.965,float(HD['CJ'][1]-4.2),float(HD['CJ'][2])-.2],pou=BG['mouth'].tolist())
if os.path.exists('num.json'):ns['num']=json.load(open('num.json'))
D['K']=dict(names=kk['names'],pa=kk['pa'],H=KH_.tolist(),spine=kk['spine'],neck=kk['neck'],A=A,flow=1,knee=70,heel=30,low=4,shr=6.5,hand=dict(hd,stiff=1),sl=ns);D['K'].update(speed=1.075,tempo=1.07,size=round(D['S']/149.6817,4))   # the same rhythm as Narda, and run, jump and slide cover the same ground at 1.30 m
D['FC']=FC;D['al'].update(bag_root='spine_02',bag_01='spine_02',bag_02='spine_02');D['pou']=BG['pou'].tolist();D['bag']=dict(o=BG['o'].tolist())
sl0=N['sl'];D['sl']=dict(o=int(off[gi['sling']]),co=sc(sl0['co']),pu=sc(sl0['pu']),w=sl0['w'],n0=sl0['n0'],n1=sl0['n1']);D['pg']=[int(off[gi['pouch']]),int(off[gi['pouch']+1])]
D['rad']=N['rad'];D['skrest']=N['skrest']
# shapes: blink, brows, knees and elbows
ids=HD['ids'];iv=-np.ones(len(BS['V']),int);iv[ids]=np.arange(len(ids))+of['head'];d=HD['bl'].sum(0);i=np.where(np.abs(d).max(1)>.01)[0];D['blink']=dict(i=(i+of['head']).tolist(),d=np.round(d[i],3).ravel().tolist())
fr_=json.load(open('../n43/frown.json'));fi=np.array(fr_['i']);fd=np.array(fr_['d']).reshape(-1,3)*[1.35,1.2,1.25];ok=iv[fi]>=0;fh_=iv[fi][ok]-of['head'];fd[ok]*=.62;D['frown']=dict(i=iv[fi][ok].tolist(),d=np.round(fd[ok],3).ravel().tolist())
tg=np.array([str(t) for t in HD['tag']]);D['eyes']={q:dict(i=(np.where(tg=='ball'+q)[0]+of['head']).tolist(),c=(HD['CJ']*[1 if q=='l' else -1,1,1]).tolist()) for q in 'lr'};D['shape']={}
im_={'leg':(LMAP['leg'][0],LMAP['leg'][1])}
for q in 'lr':x=np.where(BS['VP']==pn.index('arm_'+q))[0];im_['arm_'+q]=(x,np.arange(len(x)))
for nm_ in('knee','elbow'):
    for q in 'lr':
        z=np.load('../n43/bend.npz')[f'{nm_}_{q}'];p='leg' if nm_=='knee' else 'arm_'+q;bi,nw=im_[p];M=MP[('calf_' if nm_=='knee' else 'lowerarm_')+q][2];dd=np.zeros((len(P[p][0]),3));ok=nw>=0;dd[nw[ok]]=z[bi[ok]]@M.T;i=np.where(np.abs(dd).max(1)>.01)[0];D['shape'][f'{nm_}_{q}']=dict(i=(i+of[p]).tolist(),d=np.round(dd[i],3).ravel().tolist())
part=np.empty(off[-1],object);part[:]='prop';part[:off[1]]=np.array(BODY)[VPb[G[0][1]['id']]];a=gi['hair'];part[off[a]:off[a+1]]='hair';part[off[gi['rope']]:off[gi['rope']+1]]='rope';part[off[gi['bag']]:off[gi['bag']+1]]='bag';D['part']=part.tolist()
D['nt']=int(NT);nl_=len(SHN['rings'][0]);D['roll']=dict(p='shorts',i=[]);SRG=np.full(len(P['shorts'][0]),-1);m_=SHN['cols'];fo=SHN['first'];nr_=(len(P['shorts'][0])-fo)//(2*m_);SRG[fo:fo+2*nr_*m_]=np.tile(np.repeat(np.arange(nr_),m_),2);D['roll']['i']=(np.where(SRG>=SHN['NL']+2)[0]+of['shorts']).tolist();np.savez('srg.npz',r=SRG,NL=SHN['NL'],cols=m_);print('rings of a leg of the shorts',nr_)
# hair for the motion: which lock and which row every point has. The strap: its middle line and frame at rest
D['lk']=dict(M=int(HZ['M']),cv=int(HZ['cv']),nv=HZ['nv'].tolist(),grp=[int(x) if not isinstance(x,str) else x for x in HZ['grp'].tolist()],id=b64(HP['id'].astype('i4')),o=int(off[gi['hair']]))
C_,u_,w_=STRC;D['stp']=dict(C=np.round(C_,3).tolist(),u=np.round(u_,4).tolist(),w=np.round(w_,4).tolist(),o=int(of['strap_b']),n=len(P['strap_b'][0]),M=10);_g=dict(G)['bag'];D['fur']=b64(BGC['COL'][_g['id']].astype('f4'));D['cb']=dict(C=BGC['C0'].tolist(),fw=BGC['fw'].tolist(),rt=BGC['rt'].tolist(),o=int(off[gi['bag']]))
# rope ends lie on the shirt
# solid balls of the shorts for the hem, of the arms and the neck for the towel
col=[]
for q,s in(('l',1),('r',-1)):
    t0,c0=H['thigh_'+q],H['calf_'+q];lv=P['leg'][0]
    for t in np.linspace(.12,1.0,8):
        c=t0+(c0-t0)*t;sv_=P['shorts'][0];w=lv[(np.abs(lv[:,2]-c[2])<1.8)&(lv[:,0]*s>0)];r=np.linalg.norm((w-c)[:,:2],axis=1).mean() if len(w)>5 else 7.6;col.append(['thigh_'+q,*c.round(2).tolist(),round(float(min(r,8.)),2)])
    u,e=H['upperarm_'+q],H['lowerarm_'+q]
    for t in(0,.2,.4,.6,.85):c=u+(e-u)*t;w=P['arm_'+q][0][:len(np.where(BS['VP']==pn.index('arm_'+q))[0])];w=w[np.abs((w-c)@nz(e-u))<1.2];col.append(['upperarm_'+q,*c.round(2).tolist(),round(float(np.linalg.norm(w-c,axis=1).mean()) if len(w)>4 else 5.,2)])
D['col']=col
hz=[100,90,79,68,56];hull=[]
for k in range(8):
    for z in hz:hull.append(on(np.array([k*np.pi/4]),np.array([float(z)]),.8)[0])
hull=np.array(hull);a_,b_=torsoW(hull,.0,1.);D['hull']=dict(p=hull.round(3).tolist(),wi=a_.tolist(),ww=b_.round(4).tolist())
D.update(n=int(off[-1]),nb=int(off[1]),v=b64(cat('v').astype('f4')),nn=b64(cat('n').astype('f4')),uv=b64(cat('uv').astype('f4')),src=b64(cat('src').astype('i4')),T=b64(T.astype('u2')),wi=b64(cat('wi').astype('u1')),ww=b64(cat('ww').astype('f4')),grp=grp);assert off[-1]<65536,off[-1]
json.dump(D,open('site/jopay.json','w'),default=float);print('points',D['n'],'triangles',len(T),[(g,n//3) for _,n,g in grp],os.path.getsize('site/jopay.json')//1024,'KB','height',cat('v')[:,2].max().round(1))
