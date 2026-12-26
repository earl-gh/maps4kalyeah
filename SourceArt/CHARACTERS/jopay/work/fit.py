# Jumong: equal left and right joints, then arms, hands, legs, feet and slippers from the audited template, moved bone by bone and pressed to his own old outline
import sys;sys.path.insert(0,'../n43')
import numpy as np,json
from scipy.spatial import cKDTree
import scipy.sparse as sp
nz=lambda v:np.asarray(v,float)/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12);sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
from geo import ray,closest
CZ_=np.load('comp.npz');COMP=CZ_['COMP']      # pieces of the original: 0 skin of face, neck and arms, 1 legs, 3 shirt, 4 shorts, 7 and 8 cuffs
A=json.load(open('../nrd/narda.json'));B=json.load(open('old/site/hero.json'));Z=np.load('old/hero.npz')
Hn=dict(zip(A['names'],np.array(A['H'],float)));Ho=dict(zip(B['names'],np.array(B['H'],float)));names=B['names'];X0=0.
OV,OT=CZ_['OV'],CZ_['OT'];S=B['S']
# ---- joints: mean of both sides, middle line at x = 0
mir=np.array([-1,1,1]);H={}
for n in names:
    if n.endswith('_l'):
        r=n[:-1]+'r';p=((Ho[n]-[X0,0,0])+(Ho[r]-[X0,0,0])*mir)/2;H[n]=p;H[r]=p*mir
    elif not n.endswith('_r'):H[n]=Ho[n]-[X0,0,0]*np.array([1,0,0]);H[n][0]=0 if n!='pouch_swing' else H[n][0]
JN=dict(upperarm=(16.3,3.6,109.2),lowerarm=(30.2,4.7,95.7),hand=(41.3,-1.8,83.0),thigh=(9.8,1.6,66.0),calf=(14.2,4.0,37.6),foot=(18.7,4.0,10.4))      # measured with mid.py: the middle of his limbs
JH=dict(index_01=(46.6,-6.,75.8),pinky_01=(47.1,-1.2,74.1))
for k_,v_ in JN.items():
    for q_,s_ in(('l',1),('r',-1)):H[k_+'_'+q_]=np.array(v_)*[s_,1,1]
fr=lambda d,n:(lambda d,n:np.c_[d,n,np.cross(d,n)])(*(lambda d,n:(nz(d),nz(n-nz(d)*(n@nz(d)))))(np.asarray(d,float),np.asarray(n,float)))
RH={};MP={};FW,FL,FZ=1.153,1.087,1.0;FA=.605;FO=np.array([1.0,-.35,0])      # foot: across, along, up, direction and place, found on his own feet and soles
KH=1.36      # his hands are larger than hers, everything of the hand grows together
def seg(b,na,nb,ja,jb,g):      # one bone: along its length by the ratio, across by g
    F0,F1=fr(nb-na,[0,-1,0]),fr(jb-ja,[0,-1,0]);L=np.linalg.norm(jb-ja)/np.linalg.norm(nb-na);MP[b]=(na,ja,F1@np.diag([L,g,g])@F0.T)
for q in'lr':
    s=1 if q=='l' else -1;u,e,h=(Hn[x+'_'+q] for x in('upperarm','lowerarm','hand'));U,E,W=(H[x+'_'+q] for x in('upperarm','lowerarm','hand'));H['hand_'+q]=W      # joints in the middle of the limb
    seg('upperarm_'+q,u,e,U,E,1.0);seg('lowerarm_'+q,e,h,E,W,1.0);ia,pa_=(np.array(JH[k])*[s,1,1] for k in('index_01','pinky_01'));R=fr((ia+pa_)/2-W,ia-pa_)@fr((Hn['index_01_'+q]+Hn['pinky_01_'+q])/2-h,Hn['index_01_'+q]-Hn['pinky_01_'+q]).T;RH[q]=R;MP['hand_'+q]=(h,W,R*KH)
    for n in names:
        if n.endswith('_'+q) and n.split('_')[0] in('thumb','index','middle','ring','pinky'):H[n]=KH*R@(Hn[n]-h)+W;MP[n]=MP['hand_'+q]
    for n,(a,b,t) in dict(upperarm_twist_01=('upperarm','lowerarm',1/3),upperarm_twist_02=('upperarm','lowerarm',2/3),lowerarm_twist_02=('lowerarm','hand',1/3),lowerarm_twist_01=('lowerarm','hand',2/3)).items():H[n+'_'+q]=H[a+'_'+q]*(1-t)+H[b+'_'+q]*t;MP[n+'_'+q]=MP[a+'_'+q]
    MP['clavicle_'+q]=MP['upperarm_'+q]
    s=1 if q=='l' else -1;th,ca,fo,ba=(Hn[x+'_'+q] for x in('thigh','calf','foot','ball'));T,C,F,Q=(H[x+'_'+q] for x in('thigh','calf','foot','ball'))
    seg('thigh_'+q,th,ca,T,C,1.06);seg('calf_'+q,ca,fo,C,F,1.06)
    # foot: turned like his own, his own length, standing on the floor
    a0=np.arctan2(*(ba-fo)[[0,1]]*[1,-1]);a1=FA*s;d=a1-a0;c_,s_=np.cos(d),np.sin(d);rz=lambda a:np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]]);M=rz(a1)@np.diag([FW,FL,F[2]/fo[2]*FZ])@rz(-a0)
    F=np.array([F[0],F[1],fo[2]*M[2,2]]);H['foot_'+q]=F;MP['foot_'+q]=(fo,F+FO*[s,1,1],M);H['ball_'+q]=F+FO*[s,1,1]+M@(ba-fo);MP['ball_'+q]=MP['foot_'+q];seg('calf_'+q,ca,fo,C,F,1.06)
    for n,(a,b,t) in dict(thigh_twist_01=('thigh','calf',1/3),thigh_twist_02=('thigh','calf',2/3),calf_twist_02=('calf','foot',1/3),calf_twist_01=('calf','foot',2/3)).items():H[n+'_'+q]=H[a+'_'+q]*(1-t)+H[b+'_'+q]*t;MP[n+'_'+q]=MP[a+'_'+q]
MP['pelvis']=(Hn['pelvis']*[0,1,1],H['pelvis'],np.diag([1.1,1.1,1.]))
BS=np.load('../n43/base.npz');pn=[str(x) for x in BS['parts']];bn=[str(x) for x in BS['names']]
def part(*ps):
    f=np.isin(BS['FP'],[pn.index(p) for p in ps]);F=BS['F'][f];v=np.unique(F[F>=0]);m=np.full(len(BS['V'])+1,-1);m[v]=np.arange(len(v));return BS['V'][v],np.where(F>=0,m[F],-1),BS['wi'][v],BS['ww'][v],v
def move(V,wi,ww):
    o=np.zeros_like(V);t=np.zeros(len(V))
    for i,b in enumerate(bn):
        w=(ww*(wi==i)).sum(1)
        if w.max()<=0:continue
        b_=b if b in MP else 'pelvis';a,j,M=MP[b_];o+=w[:,None]*((V-a)@M.T+j);t+=w
    return o/t[:,None]
def nbr(F,n):
    e=np.concatenate([np.c_[F[:,i],np.where(F[:,(i+1)%4]>=0,F[:,(i+1)%4],F[:,0])] for i in range(4)]);e=e[(e>=0).all(1)&(e[:,0]!=e[:,1])];G=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)).tocsr();G=((G+G.T)>0).astype(float);return sp.diags(1/np.maximum(G.sum(1).A1 if hasattr(G.sum(1),'A1') else np.asarray(G.sum(1)).ravel(),1))@G
def smooth(G,d,it,w=.6):
    for _ in range(it):d=d+w*(G@d-d)
    return d
# the surface of the old hero that is skin of a limb, without towel, bands and shirt
def piece(pred):return OT[pred(OV[OT].mean(1)).astype(bool)]
def press(V,F,ja,jb,Ts,t0,t1,it=10,fade=.12,twoside=True):
    """points of a limb between t0 and t1 of the bone move away from its axis until they lie on the old skin; what is not seen there follows its neighbours"""
    ax=jb-ja;L=np.linalg.norm(ax);u=ax/L;t=(V-ja)@u/L;c=ja+np.outer(t*L,u);d=V-c;r=np.linalg.norm(d,axis=1);k=(t>t0-.02)&(t<t1+.02)&(r<14);G=nbr(F,len(V));o=np.full(len(V),np.nan);o[k]=ray(OV,Ts,c[k],d[k],'far');bad=~np.isfinite(o)|(np.abs(o-r)>3.2);o[bad]=np.nan
    dl=np.where(np.isfinite(o),o-r,0);w=np.isfinite(o).astype(float)
    for _ in range(it):n=G@(dl*w);m=G@w;w2=np.maximum(w*.999,m);dl=np.where(w>0,.4*dl+.6*np.where(m>0,n/np.maximum(m,1e-9),dl),np.where(m>0,n/np.maximum(m,1e-9),0));w=(w2>1e-6).astype(float)
    g=sm((t-t0)/fade)*sm((t1-t)/fade);return V+nz(d)*(dl*g)[:,None]
FI={};LMAP={}      # which template face and point every face and point comes from
def round_arm(V,F,U,E,W,s):
    """under the sleeve the old file has only scraps: there the arm keeps the radius it shows at the sleeve. Below, the skin lies on the original"""
    from stick import stick
    d=nz(E-U);t=(V-U)@d;r=V-U-np.outer(t,d);R=np.linalg.norm(r,axis=1);up=t<12.5;b=np.round(t).astype(int);mr=np.array([np.median(R[np.abs(t-c)<1.3]) if (np.abs(t-c)<1.3).any() else np.nan for c in t]);tg=np.interp(t,[4,8,12.5],[4.3,4.15,4.0]);f=np.where(up,1+(tg/mr-1)*(1-sm((t-11)/1.5)),1);V=U+np.outer(t,d)+r*f[:,None]
    T=OT[(COMP==0)&(OV[OT].mean(1)[:,0]*s>22)];h=nz(W-E);keep=sm((t-11.5)/3)*(1-sm(((V-W)@h-3.5)/3));V=stick(V,F,OV,T,keep,rounds=6);return V
def body():
    out={}
    V,F,wi,ww,id_=part('leg');z_=V[:,2];up_=(z_>42)&(z_<43.2);pr=[];nb_=nbr(F,len(V)).tocoo()
    for a,b in zip(nb_.row,nb_.col):
        if up_[a] and up_[b] and a<b:
            d_=V[a]-V[b];o_=(V[a]+V[b])/2-[np.sign(V[a][0])*10.8,-.3,42.6];o_=nz(o_*[1,1,0]);
            if abs(d_@np.cross(o_,[0,0,1]))<.45*np.linalg.norm(d_):pr.append((a,b))
    rt=np.arange(len(V))
    for a,b in pr:
        for x in(a,b):V[x]=(V[a]+V[b])/2
        rt[rt==rt[b]]=rt[a]
    k_,i_=np.unique(rt,return_inverse=True);print('welded',len(V)-len(k_));V,wi,ww=V[k_],wi[k_],ww[k_];F=np.where(F>=0,i_[F],-1);LMAP['leg']=(id_,i_);kf_=np.array([len(set(f[f>=0]))>=3 and not(len(set(f))<4 and (f>=0).all()) for f in F]);FI['leg']=np.where(BS['FP']==pn.index('leg'))[0][kf_];F=F[kf_];G=nbr(F,len(V));
    # weights of the shape change run softly over the knee
    Wm={b:(ww*(wi==i)).sum(1) for i,b in enumerate(bn) if (ww*(wi==i)).any()};bs=list(Wm);M_=smooth(G,np.stack([Wm[b] for b in bs],1),14,.7);foot=np.array([b.startswith(('foot','ball')) for b in bs]);o=np.zeros_like(V)
    hold=(np.stack([Wm[b] for b in bs],1)[:,foot].sum(1)>.5);M_[hold]=np.stack([Wm[b] for b in bs],1)[hold]
    for j,b in enumerate(bs):a,q,M=MP[b if b in MP else 'pelvis'];o+=M_[:,j:j+1]*((V-a)@M.T+q)
    V=o/M_.sum(1)[:,None]
    leg=lambda s:piece(lambda c:(COMP==1)&(c[:,0]*s>1)&(c[:,2]<66)&(c[:,2]>9))
    for q,s in(('l',1),('r',-1)):
        m=V[:,0]*s>0;T=leg(s);A0,B0=H['calf_'+q],H['foot_'+q];V=np.where(m[:,None],press(V,F,A0,B0,T,-.12,.98),V)
    # thickness along the leg: the template is thicker over the knee than his old leg. A smooth line of mean radius takes its place
    for q,s in(('l',1),('r',-1)):
        zz=np.arange(12,70,2.);ax=lambda z:np.where(np.asarray(z)[:,None]>H['calf_'+q][2],H['thigh_'+q]+(H['calf_'+q]-H['thigh_'+q])*((H['thigh_'+q][2]-np.asarray(z))/(H['thigh_'+q][2]-H['calf_'+q][2]))[:,None],H['calf_'+q]+(H['foot_'+q]-H['calf_'+q])*((H['calf_'+q][2]-np.asarray(z))/(H['calf_'+q][2]-H['foot_'+q][2]))[:,None])
        an=np.linspace(0,2*np.pi,24,False);Tn=np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]];Tn=Tn[(V[Tn][:,:,0]*s>-.5).all(1)]
        def mr(VV,TT,z,m):c=ax(np.full(24,z));d=np.c_[np.cos(an),np.sin(an),0*an];t=ray(VV,TT,c,d,m);t=t[np.isfinite(t)&(t<13)];return np.sqrt((t**2).mean()) if len(t)>14 else np.nan
        old=np.array([mr(OV,leg(s),z,'far') if z<62 else np.nan for z in zz]);new=np.array([mr(V,Tn,z,'far') for z in zz]);g=np.interp(zz,zz[np.isfinite(old)],old[np.isfinite(old)]);
        if q=='l':print('leg radius old',old.round(1).tolist(),'new',new.round(1).tolist())
        from scipy.interpolate import PchipInterpolator as PC
        tg=np.where(np.isfinite(old),old,new);k_=tg/new;k_=np.convolve(np.pad(k_,1,'edge'),[.25,.5,.25],'valid');k_=np.where(zz>66,1,k_);m=(V[:,0]*s>0)&(V[:,2]>15)&(V[:,2]<67);f=np.interp(V[m,2],zz,k_);c=ax(V[m,2]);V[m]=c+(V[m]-c)*np.c_[f,f,np.ones(len(f))]
    zk=np.exp(-((V[:,2]-H['calf_l'][2]-2)/5)**2)[:,None]
    for _ in range(8):V=V+.45*zk*(G@V-V)
    # both legs exactly the same: the mean of a point and its partner
    k=cKDTree(V*mir).query(V);p=k[1];ok=k[0]<1.2;V=np.where(ok[:,None],(V+V[p]*mir)/2,V);out['leg']=(V,F,wi,ww)
    for q,s in(('l',1),('r',-1)):
        V,F,wi,ww,_=part('arm_'+q);V=move(V,wi,ww);T=piece(lambda c:(COMP==0)&(c[:,0]*s>15)&(c[:,2]>88));U,E,W=(H[x+'_'+q] for x in('upperarm','lowerarm','hand'));V=press(V,F,U,E,T,.3,1.1,14,.3);T=piece(lambda c:(COMP==0)&(c[:,0]*s>22)&(c[:,2]>79));V=press(V,F,E,W,T,-.1,.9,14,.4);V=round_arm(V,F,U,E,W,s);out['arm_'+q]=(V,F,wi,ww)
        V,F,wi,ww,_=part('sole_'+q);out['sole_'+q]=(move(V,wi,ww),F,wi,ww)
    V,F,wi,ww,_=part('strap');out['strap']=(move(V,wi,ww),F,wi,ww);return out
if __name__=='__main__':
    from mj import out
    D=body();VV=[];FF=[];C=[];of=0;col=dict(leg=(.85,.62,.47),arm_l=(.85,.62,.47),arm_r=(.85,.62,.47))
    for p,(V,F,_,_) in D.items():VV.append(V);FF.append(np.where(F>=0,F+of,-1));C.append(np.tile(col.get(p,(.45,.36,.31)),(len(V),1)));of+=len(V)
    out('f1.json',np.concatenate(VV),np.concatenate(FF),np.concatenate(C))
    for q in'lr':
        V=D['arm_'+q][0]
    gi=lambda V,j,u,h=.8:(lambda P:(lambda a:np.linalg.norm(np.diff(np.r_[a,a[:1]],axis=0),axis=1).sum())(P[np.argsort(np.arctan2(P[:,1]-P[:,1].mean(),P[:,0]-P[:,0].mean()))]))((lambda k:np.c_[(V[k]-j)@nz(np.cross(u,[0,1,0])),(V[k]-j)@nz(np.cross(np.cross(u,[0,1,0]),u))])(np.abs((V-j)@u)<h))
    print({k:H[k].round(1).tolist() for k in('hand_l','foot_l','ball_l','calf_l')})
