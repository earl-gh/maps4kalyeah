# all parts of the new hero mesh in one file: old parts that stay, new arms, legs, glasses, necklace, soles, and clean weights
import sys;TEE='tee' in sys.argv
import json,collections
import hpose as HPS
from geo import *
W_='/opt/kalyeah-hero-study/narda/work/';S=149.68;C=np.load(W_+'clips0.npz');X=np.load('../nrd/fix.npz');HZ=np.load('../nrd/hair.npz');M=np.load('../nrd/m.npz');T=C['tri'].astype(int);lab=X['lab'];OC=C['co']*S;co=np.load('leg.npz')['co'];hair=np.zeros(len(co),bool);hair[X['hair']]=1
N=[str(x) for x in C['names']]+[str(x) for x in HZ['names']];ix={b:i for i,b in enumerate(N)};H=np.r_[C['rest'][:,:3,3]*S,HZ['head']*S];nb=len(N);h=lambda b:H[ix[b]]
# finger joints and roots of the palm bones from the new hand
HJ=json.load(open('handj.json'));HJ.update(json.load(open('shj.json')))
for k_ in HJ:
    if k_ in ix:H[ix[k_]]=HJ[k_]
WD=np.zeros((len(co),nb));
for k in range(4):np.add.at(WD,(np.arange(len(co)),HZ['wi'][:,k]),HZ['ww'][:,k])
blink=[(M['sk_eyeBlink'+s]-M['b_v'])*S for s in('Left','Right')]
fl=lab[T[:,0]].copy();fl[hair[T].sum(1)>=2]=18
# the old glasses hang on the hair piece: one loose shell of 104 faces
I=np.where(fl==18)[0];p={}
def f(a):
    p.setdefault(a,a)
    while p[a]!=a:p[a]=p[p[a]];a=p[a]
    return a
ed=collections.defaultdict(list)
for i in I:
    for a,b in((0,1),(1,2),(2,0)):ed[tuple(sorted((T[i][a],T[i][b])))].append(i)
for v in ed.values():
    for q in v[1:]:p[f(q)]=f(v[0])
g=collections.defaultdict(list)
for i in I:g[f(i)].append(i)
old=[v for v in g.values() if len(v)<200];print('old glasses faces taken out',sum(map(len,old)));fl[np.concatenate(old)]=-1
PT=[]     # name, points, faces, weights, first place of the points, along and around values
def part(name,V,F,W,OP=None,par=None,bl=None,cl=None):
    V=np.asarray(V,float);PT.append(dict(name=name,cl=np.zeros(len(F),int) if cl is None else np.asarray(cl),V=V,F=[list(map(int,x)) for x in F],W=W,OP=V.copy() if OP is None else OP,par=np.zeros((len(V),2)) if par is None else np.asarray(par,float),bl=np.zeros((2,len(V),3)) if bl is None else bl))
from qk import edges
TR=lambda F:np.array([t[:3] for t in F]+[[t[0],t[2],t[3]] for t in F if len(t)>3 and t[3]>=0])
B43=np.load('base_v43.npz');P43=[str(x) for x in B43['parts']]
LS=dict(skirt=[4],leg=[2],head=[8,9,10,16,17],band=[11],hair=[18],shirt=[5],strap=[3,14])
def quads(name):
    # her own points, faces are the quads that the export had cut in two
    t=T[np.isin(fl,LS[name])];u=np.unique(t);o=np.where(B43['VP']==P43.index(name))[0][0];Q=np.load(f'q_{name}.npy');F=[[x-o for x in f if x>=0] for f in Q.tolist()];assert max(map(max,F))==len(u)-1;part(name,co[u],F,WD[u].copy(),OC[u])
def place(P,name):
    # nearest place on her old skin: where it lies on the untouched body, and the weights there
    t=T[np.isin(fl,LS[name])];a,b_,c=co[t[:,0]],co[t[:,1]],co[t[:,2]];_,I=cKDTree((a+b_+c)/3).query(P,k=24);O_=np.zeros((len(P),3));W_=np.zeros((len(P),nb))
    for i,p_ in enumerate(P):
        j=I[i];q=ptri(np.repeat(p_[None],len(j),0),a[j],b_[j],c[j]);k=np.linalg.norm(q-p_,axis=1).argmin();q=q[k];f=t[j[k]];M_=np.c_[co[f],np.ones(3)*1.];w=np.linalg.lstsq(np.r_[co[f].T,[[50.]*3]],np.r_[q,50.],rcond=None)[0];w=np.clip(w,0,1);w/=w.sum();O_[i]=w@OC[f];W_[i]=w@WD[f]
    return O_,W_
cp=lambda F:[[int(x) for x in f if x>=0] for f in F]
# skirt: a clean grid. Weights by rule: two neighbouring chains by angle, two bones of a chain by height
z=np.load('skirt.npz');V=z['V'];O_,_=place(V,'skirt');W=np.zeros((len(V),nb));CH=['f','fl','l','bl','b','br','r','fr'];J=np.array([[h(f'skirt_{c}_0{i}') for i in(1,2,3,4)] for c in CH]);cc=np.array([-.2,-2.3])
for i,p_ in enumerate(V):
    zz=p_[2];w=np.array([np.interp(-zz,[-78.6,-69.3,-56.5,-43.8,-31.5],e) for e in np.eye(5)])
    for j in range(5):
        if w[j]<=0:continue
        if j==0:W[i,ix['pelvis']]+=w[0];continue
        c=J[:,j-1,:2]-cc;an=np.unwrap(np.arctan2(c[:,1],c[:,0]));a=np.arctan2(p_[1]-cc[1],p_[0]-cc[0]);d=(a-an[0])%(2*np.pi);ab=np.r_[(an-an[0])%(2*np.pi),2*np.pi];ab[0]=0;k=int(np.clip(np.searchsorted(ab,d,'right')-1,0,7));t=(d-ab[k])/(ab[k+1]-ab[k]);t=.35*t+.65*sm(t);W[i,ix[f'skirt_{CH[k]}_0{j}']]+=w[j]*(1-t);W[i,ix[f'skirt_{CH[(k+1)%8]}_0{j}']]+=w[j]*t
# the folded hem moves with the row it is sewn to
nc=int(z['cols']);W[:nc]=W[nc:2*nc];part('skirt',V,cp(z['F']),W,O_)
z=np.load('legs.npz');O_,W=place(z['V'],'leg');W[:,[i for i,b in enumerate(N) if b.startswith('skirt')]]=0;W/=W.sum(1)[:,None]
nbr=collections.defaultdict(set)
for a,b in edges(z['F']):nbr[a].add(b);nbr[b].add(a)
hi_=np.where(z['V'][:,2]>50)[0]
for _ in range(14):W[hi_]=.5*W[hi_]+.5*np.array([W[list(nbr[i])].mean(0) for i in hi_])
part('leg',z['V'],cp(z['F']),W,O_)
z=np.load('head0.npz');V,F=z['V'],z['F'];u=np.unique(F[F>=0]);m=np.full(len(V),-1);m[u]=np.arange(len(u));V=V[u];tg=z['tag'][u];O_,W=place(V,'head')
for i,x in enumerate(tg):
    if x.startswith("('ball"):W[i]=0;W[i,ix['head']]=1
part('head',V,[[int(m[x]) for x in f if x>=0] for f in F],W,O_,None,z['bl'][:,u]);HTAG=tg
for n_ in('band','hair','shirt','strap'):quads(n_)
G={p['name']:p for p in PT}
# a loose cotton tee: room between cloth and body. It puffs out over the rope, hangs free at chest and back, wide hem, wide sleeves
sh=G['shirt'];V0_=sh['V'].copy();VS=V0_.copy();sT=TR(sh['F']);RPv=np.load('../nrd/m.npz')['rope_v']*S;ac=np.arctan2(RPv[:,0],-(RPv[:,1]+2));
adS=[set() for _ in VS]
for f_ in sh['F']:
    for a_ in range(len(f_)):adS[f_[a_]].update((f_[(a_+1)%len(f_)],f_[a_-1]))
import tee
B_,F_,(W__,OP_),_=tee.subdiv(sh['V'],sh['F'],[sh['W'],sh['OP']]);k_=np.exp(-((B_[:,2]-82.2)/3.2)**4)[:,None]*(np.abs(B_[:,0])<17)[:,None];W__=W__*(1-k_);W__[:,ix['pelvis']]+=k_[:,0];rr_=np.hypot(RPv[:,0],RPv[:,1]+1.6);ar_=np.arctan2(RPv[:,0],-(RPv[:,1]+1.6))
bn_=np.linspace(-np.pi,np.pi,49);near_=[np.abs((ar_-a+np.pi)%(2*np.pi)-np.pi)<.2 for a in bn_];rzb=np.array([np.median(RPv[m,2]) for m in near_]);rrb=np.array([np.percentile(rr_[m],12) for m in near_])
print('rope ring z',rzb.min().round(1),rzb.max().round(1),'radius',rrb.min().round(1),rrb.max().round(1))
arms_=[(h('upperarm_'+q),h('lowerarm_'+q),3.6,3.1) for q in'lr']
# the real torso under the shirt: ribs, a waist where the skirt sits, a curve in the lower back, shoulder blades and the groove of the spine
SKR=G['skirt']['V'].reshape(-1,76,3);AS_=np.arctan2(SKR[-1][:,0],-(SKR[-1][:,1]+1.6));o_=np.argsort(AS_);per=lambda a,v:np.interp(a,np.r_[AS_[o_]-2*np.pi,AS_[o_],AS_[o_]+2*np.pi],np.tile(v[o_],3));RS_=np.array([np.hypot(r[:,0],r[:,1]+1.6) for r in SKR]);ZS_=np.array([r[:,2].mean() for r in SKR])
def waist(a,z):      # width of the skirt band and the hips under the shirt
    R=np.stack([per(a,r) for r in RS_[-3:]]);z=np.clip(z,ZS_[-3],ZS_[-1]+1.5);out=np.zeros(len(a))
    for i in range(len(a)):out[i]=np.interp(z[i],ZS_[-3:],R[:,i])
    return out
def form(B):
    B=B.copy();c=np.array([0,-1.6]);d=B[:,:2]-c;r=np.linalg.norm(d,axis=1);a=np.arctan2(d[:,0],-d[:,1]);z=B[:,2];wa_=sum(W__[:,ix[n_+q]] for q in'lr' for n_ in('upperarm_','upperarm_twist_01_','upperarm_twist_02_','lowerarm_'));on=(1-tee.sm((wa_-.2)/.4))*(z<103);k=sm((103-z)/17)*on;tg=waist(a,z)+.35;n=np.where(tg<r,r+(tg-r)*k,r);B[:,:2]=c+d*(n/r)[:,None]
    y=np.where(B[:,1]>2,1.,0);g=lambda x0,z0,sx,sz:np.exp(-((B[:,0]-x0)/sx)**2-((z-z0)/sz)**2)*y
    B[:,1]+=.95*(g(6.4,103.5,3.4,5.0)+g(-6.4,103.5,3.4,5.0))-.75*np.exp(-(B[:,0]/1.7)**2)*y*sm((z-84)/5)*sm((110-z)/5);return B
print('waist around cm',np.linalg.norm(np.diff(SKR[-1],axis=0),axis=1).sum().round(1))
X_,BK_=tee.drape(B_,F_,arms_,lambda a:(np.full(np.shape(a),82.5),waist(np.asarray(a),np.full(np.shape(a),82.5))+.75),form=form)
np.savez('tee.npz',B=B_,X=X_,F=np.array(F_),bk=BK_)
sh.update(par=np.zeros((len(X_),2)),bl=np.zeros((2,len(X_),3)),cl=np.zeros(len(F_),int),V=X_,W=W__,OP=OP_,F=[list(map(int,f)) for f in F_])
for k_ in('par','bl','cl'):
    if k_ in sh:print('shirt had',k_,np.shape(sh[k_]))
if TEE:sys.exit()
sh=G['shirt'];hr=G['hair'];sT=TR(sh['F']);vn=np.zeros_like(sh['V']);fn=np.cross(sh['V'][sT[:,1]]-sh['V'][sT[:,0]],sh['V'][sT[:,2]]-sh['V'][sT[:,0]])
for i in range(3):np.add.at(vn,sT[:,i],fn)
V=hr['V'];cl=closest(sh['V'],sT,V,40);fc=sh['V'][sT].mean(1);
def sd(P):
    c=closest(sh['V'],sT,P,30);_,i=cKDTree(fc).query(c,k=6);n=nz(fn[i].sum(1));d=((P-c)*n).sum(1);return d,n,np.linalg.norm(P-c,axis=1)
adj=[set() for _ in V]
for t in hr['F']:
    for a in range(len(t)):adj[t[a]].update((t[(a+1)%len(t)],t[a-1]))
z=V[:,2];area=(z<119)&(V[:,1]>-6);GAP=1.1;D=np.zeros_like(V)
for it in range(40):
    d,n,di=sd(V+D);out=np.where((d<0)|(di<GAP),GAP-np.where(np.abs(d)<di*.3,np.sign(d+1e-9)*di,d),0)*area;out=np.clip(out,0,3.2)*sm((119.5-z)/3)
    # push to the side the cloth faces, mostly back
    dr=nz(n*np.array([.6,1,.25])+np.array([0,.35,0]));D+=dr*(out*.6)[:,None]
    if it<34:D=.55*D+.45*np.array([D[list(a)].mean(0) for a in adj])
d,n,di=sd(V+D);print('hair moved most cm',np.linalg.norm(D,axis=1).max().round(2),'hair points under the cloth before',int(((sd(V)[0]<0)&area).sum()),'after',int(((d<0)&area&(z<117)).sum()));hr['V']=V+D
# weights that keep bones straight -------------------------------------------------
def ramp(u,ks,bs,W,rows):
    # u along the bone, ks where each bone has all the weight
    for i,b in enumerate(bs):
        w=np.interp(u,ks,np.eye(len(ks))[i]);W[rows,ix[b]]+=w
def along(P,a,b):d=b-a;return (P-a)@d/(d@d)
lg=G['leg'];P=lg['V'];W0=lg['W'].copy();W=np.zeros_like(W0)
for q,s in(('_l',1),('_r',-1)):
    r=np.where(P[:,0]*s>=0)[0];th,kn,an=h('thigh'+q),h('calf'+q),h('foot'+q);ut=along(P[r],th,kn);uc=along(P[r],kn,an);Lc=np.linalg.norm(an-kn)
    bis=nz(nz(kn-th)+nz(an-kn));k=(P[r]-kn)@bis;w=sm((k+4.6)/9.2)         # 1 under the knee, blend over the knee cap only
    a=np.zeros_like(W);ramp(ut,[.10,.45,.9],['thigh'+q,'thigh_twist_01'+q,'thigh_twist_02'+q],a,r) if False else a.__setitem__((r,ix['thigh'+q]),1)
    b=np.zeros_like(W);ramp(uc,[.35,.62,.86],['calf'+q,'calf_twist_02'+q,'calf_twist_01'+q],b,r)
    M_=a[r]*(1-w)[:,None]+b[r]*w[:,None];lo=sm((uc-.93)/.13)[:,None];foot=W0[r]*np.isin(np.arange(nb),[ix['foot'+q],ix['ball'+q]]);fs=foot.sum(1);foot=np.where((fs>.05)[:,None],foot/np.maximum(fs,1e-6)[:,None],np.eye(nb)[ix['foot'+q]]);foot2=np.eye(nb)[ix['foot'+q]]*(1-sm((uc-1.0)/.12))[:,None]+foot*sm((uc-1.0)/.12)[:,None]
    M_=M_*(1-lo)+foot2*lo;hi=sm((.42-ut)/.3)[:,None];W[r]=M_*(1-hi)+W0[r]*hi
lg['W']=W
# arms -------------------------------------------------------------------------------
HD=dict(np.load('hand.npz'))
# forearm and wrist as thick as those of real children of 1.30 m (18.8 and 13.0 cm round; hers stay a little slimmer)
from scipy.spatial import ConvexHull
def gir(P,o,d,w=.45):
    k=np.abs((P-o)@d)<w;q=P[k]-o;a=nz(np.cross(d,[0,1,.2]));b=np.cross(d,a);return ConvexHull(np.c_[q@a,q@b]).area if k.sum()>7 else np.nan
for q in'lr':
    V=HD['V'+q];A,E,R=h('upperarm_'+q),h('lowerarm_'+q),h('hand_'+q);d=nz(R-E);L_=np.linalg.norm(R-E);uf=(V-E)@d/L_;bef=[gir(V,E+d*L_*t,d,.8) for t in(.15,.35,.6,.8,.95,1.)]
    k=np.interp(uf,[-.02,.1,.2,.35,.6,.8,.95,1.03,1.16,1.35],[1,.955,.935,.945,1.01,1.07,1.12,1.12,1.04,1]);far=np.linalg.norm(V-E-np.outer((V-E)@d,d),axis=1);k=1+(k-1)*sm((1.02-uf)/.16);V=E+np.outer((V-E)@d,d)+(V-E-np.outer((V-E)@d,d))*k[:,None];HD['V'+q]=V;print('forearm to wrist round, before',np.round(bef,1),'after',np.round([gir(V,E+d*L_*t,d,.8) for t in(.15,.35,.6,.8,.95,1.)],1))
for q in'lr':
    V,F=HD['V'+q],HD['F'+q];Q='_'+q;A,E,R=h('upperarm'+Q),h('lowerarm'+Q),h('hand'+Q);W=np.zeros((len(V),nb));al=np.arange(len(V));uu=along(V,A,E);uf=along(V,E,R);bis=nz(nz(E-A)+nz(R-E));k=(V-E)@bis;w=sm((k+2.7)/5.4)
    a=np.zeros_like(W);ramp(uu,[.12,.45,.80],['upperarm_twist_01'+Q,'upperarm_twist_02'+Q,'upperarm'+Q],a,al);b=np.zeros_like(W);ramp(uf,[.18,.50,.86],['lowerarm'+Q,'lowerarm_twist_02'+Q,'lowerarm_twist_01'+Q],b,al);W=a*(1-w)[:,None]+b*w[:,None]
    m0=h('middle_01'+Q);gd=nz(m0-R);d2=(V-R)@nz(nz(R-E)+gd);w=sm((d2+1.3)/2.6)[:,None]
    # hand: weights from the hand study (hpose.py). Palm bones turn at their own roots, the web opens like a fan
    PL=HD['L'+q];hW=HPS.weights(PL,HD['G'+q],HD['F'+q]);hw=np.zeros_like(W);tn=lambda b_:'hand'+Q if b_=='hand' else b_[:-2]+'_metacarpal'+Q if b_.endswith('_m') else b_[:-2]+'_0'+b_[-1]+Q
    for n_,b_ in enumerate(HPS.BN):hw[:,ix[tn(b_)]]+=hW[:,n_]
    w=sm((PL[:,0]+2.0)/3.9)[:,None]      # the wrist turns over four rows
    W=W*(1-w)+hw*w
    s=nz(np.cross(gd,HD['up'+q]));par=np.c_[(V-R)@gd,(V-R)@HD['up'+q]];F=F if q=='r' else F
    c=V[F].mean(1);nn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);ax=A+np.outer(np.clip(along(c,A,E),0,1),E-A);u_=along(c,A,E)<.7
    if (((c-ax)*nn).sum(1)[u_]>0).mean()<.5:F=F[:,::-1]
    # what the sleeve hides is slimmer, so skin never stands through the cloth
    d_=nz(E-A);u_=(V-A)@d_;c_=A+np.outer(u_,d_);V=np.where((u_<12)[:,None],c_+(V-c_)*np.interp(u_,[4,7.5,11],[.5,.68,1.])[:,None],V)
    # faces deep in the sleeve are never seen
    kf_=np.array([u_[f].max()>7.5 for f in np.asarray(F)]);gone_=np.unique(np.asarray(F)[~kf_]);F=np.asarray(F)[kf_]
    KQ=np.asarray(HD['K'+q]);KQ=KQ[kf_] if len(KQ)==len(kf_) else KQ;
    # wrist knob: the end of the small forearm bone, on the back, on the side of the little finger
    hd_=h('hand_'+q);up_=nz(np.asarray(HD['up'+q],float));fa_=nz(hd_-E);pk_=h('pinky_01_'+q)-h('index_01_'+q);pk_=nz(pk_-fa_*(pk_@fa_));c_=hd_-fa_*1.3;dr_=nz(up_*.75+pk_*.8);rv_=V-c_;al_=rv_@fa_;rd_=rv_-np.outer(al_,fa_);cs_=(nz(rd_)@dr_);kn_=.24*np.exp(-(al_/.85)**2)*np.exp(-((1-cs_)/.16)**2);V=V+nz(rd_)*kn_[:,None];print('wrist knob points',int((kn_>.08).sum()))
    part('arm_'+q,V,F,W,None,par,None,KQ)
# soles: one smooth outline with rounded edges -----------------------------------------------
for q,ls in(('l',[13]),('r',[1])):
    t=T[np.isin(fl,ls)];u=np.unique(t);P=co[u];w=WD[u];c=P[:,:2].mean(0);fw_=nz(h('ball_'+q)[:2]-h('foot_'+q)[:2]);an=np.linspace(0,2*np.pi,22,False);sd_=np.array([-fw_[1],fw_[0]]);x=(P[:,:2]-c)@fw_;y=(P[:,:2]-c)@sd_
    ln=np.linspace(x.min(),x.max(),60);hi=np.array([y[np.abs(x-l)<1.3].max() for l in ln]);lo=np.array([y[np.abs(x-l)<1.3].min() for l in ln]);
    from scipy.ndimage import gaussian_filter1d as gf
    hi=gf(hi,3);lo=gf(lo,3);X0,X1=x.min(),x.max();tt=(1-np.cos(an))/2;xx=X0+(X1-X0)*(1-tt);half=np.sqrt(np.clip(1-((xx-(X0+X1)/2)/((X1-X0)/2))**6,0,1));mid=np.interp(xx,ln,(hi+lo)/2);wd=np.interp(xx,ln,(hi-lo)/2);yy=mid+np.where(np.sin(an)>=0,1,-1)*wd*half;z0,z1=P[:,2].min(),np.percentile(P[:,2],97)
    pts=[];
    for zz,k in((z0,.93),(z0+.35,1.),(z1-.3,1.),(z1,.95)):
        pts+= [np.r_[c+fw_*((a-(X0+X1)/2)*k+(X0+X1)/2)+sd_*((b-m)*k+m),zz] for a,b,m in zip(xx,yy,mid)]
    n=22;F=[[r*n+i,r*n+(i+1)%n,(r+1)*n+(i+1)%n,(r+1)*n+i] for r in range(3) for i in range(n)]
    for r,rev in((0,1),(3,0)):
        # strips of quads across
        for i in range(n//2-1):
            a,b,c_,d_=i,i+1,(n-1-i),(n-i)%n
            if i==0:qf=[r*n+0,r*n+1,r*n+n-1]
            else:qf=[r*n+i,r*n+i+1,r*n+n-1-i,r*n+n-i]
            F.append(qf[::-1] if rev else qf)
        F.append([r*n+n//2-1,r*n+n//2,r*n+n//2+1][::-1] if rev else [r*n+n//2-1,r*n+n//2,r*n+n//2+1])
    V=np.array(pts);cc=V.mean(0);f0=F[5];sg=np.cross(V[f0[1]]-V[f0[0]],V[f0[2]]-V[f0[0]])@(V[f0].mean(0)-cc)
    if sg<0:F=[a[::-1] for a in F]
    _,i=cKDTree(P).query(V);part('sole_'+q,V,F,w[i]);print('sole',q,'z',z0.round(2),z1.round(2),'faces',len(F))
# glasses: narrow silver rectangles ------------------------------------------------------------
hd=G['head'];hT=TR(hd['F']);hV=hd['V']
def face_y(x,z):
    t=ray(hV,hT,np.array([[x,-40.,z]]),np.array([[0,1.,0]]),'near')[0];return -40+t if np.isfinite(t) else 0.
V=[];F=[];TP=[];cx,cz,hw,hh_=4.35,132.55,3.25,1.30
# lens outline from the photo: gently curved top, flatter bottom, round lower corners, outer side a little fuller. x to the ear, z up
OUTL=[(-3.08,.52),(-2.72,.92),(-1.75,1.16),(-.45,1.27),(.95,1.24),(2.15,1.08),(2.95,.78),(3.24,.28),(3.22,-.35),(2.92,-.88),(2.15,-1.18),(.85,-1.29),(-.65,-1.28),(-1.95,-1.12),(-2.78,-.72),(-3.16,-.10)]
O_=np.array(OUTL);OUTL=[]
for i in range(16):
    p0,p1,p2,p3=[O_[(i+k)%16] for k in(-1,0,1,2)];OUTL.append(p1)
    if (i<4 or 6<=i<12 or i>13):OUTL.append((-p0+9*p1+9*p2-p3)/16)
if len(OUTL)%2:OUTL=OUTL[:-1]
NR=len(OUTL)
def loop(s):return [(s*(cx+u),cz+v) for u,v in OUTL]
need=max(-face_y(x,z_)-.0*abs(x)+.028*x*x for s in(1,-1) for x,z_ in loop(s)+[(0,cz+.5),(1.,cz+.3)]);Y0=-(need+.45);fy=lambda x:Y0+.028*x*x;print('glasses front at y',round(Y0,2),'face at the eye',round(face_y(cx,cz),2))
def tube(path,closed,wd,ht,nrm,k=4,tip=0):
    # wd, ht: one number or one for every point. k sides
    b=len(V);n=len(path);path=np.array(path,float);wd=np.broadcast_to(wd,n);ht=np.broadcast_to(ht,n);an=np.pi/4+np.arange(k)*2*np.pi/k if k==4 else np.arange(k)*2*np.pi/k
    for i in range(n):
        d=nz(path[(i+1)%n]-path[i-1]) if closed or 0<i<n-1 else nz(path[min(i+1,n-1)]-path[max(i-1,0)]);nn=nz(np.array(nrm)-d*(np.array(nrm)@d));sd_=np.cross(d,nn);f_=2**.5 if k==4 else 1
        for t in an:V.append(path[i]+sd_*wd[i]/2*np.cos(t)*f_+nn*ht[i]/2*np.sin(t)*f_);TP.append(tip)
    for i in range(n if closed else n-1):
        for q_ in range(k):F.append([b+i*k+q_,b+i*k+(q_+1)%k,b+((i+1)%n)*k+(q_+1)%k,b+((i+1)%n)*k+q_])
    if not closed:
        for a_,r_ in((0,1),(n-1,0)):
            c_=[b+a_*k+q_ for q_ in range(k)];c_=c_[::-1] if r_ else c_
            for q_ in range(1,k-1,2):F.append([c_[0],c_[q_],c_[q_+1],c_[(q_+2)%k]] if k==4 else [c_[0],c_[q_],c_[q_+1],c_[min(q_+2,k-1)]])
for s in(1,-1):tube([[x,fy(x),z_] for x,z_ in loop(s)],True,.115,.15,(0,-1,0))
# bridge: a slim bow a little under the top edge
xb=cx-3.02;tube([[x,fy(x)-.20*(1-(x/xb)**2),cz+.60+.17*(1-(x/xb)**2)] for x in(-xb,-xb*.55,0,xb*.55,xb)],False,.12,.14,(0,-1,0))
for s in(1,-1):
    # nose pad on a bent wire
    px,pz=s*(cx-3.42),cz-.28;fc_=max(face_y(px,pz),-60);py=min(fy(px)+.42,fc_-.10) if fc_<-1 else fy(px)+.35
    tube([[s*(cx-3.12),fy(cx-3.1)+.03,cz+.12],[s*(cx-3.22),(fy(px)+py)/2+.06,cz+.10],[px,py,pz+.06]],False,.055,.055,(0,-1,0),k=4)
    b_=len(V);nx=nz(np.array([-s*.62,.72,0.]));tx_=np.array([0,0,1.]);bx_=np.cross(nx,tx_);co_=np.array([px,py,pz])
    for o_ in(-.035,.035):
        for t in np.arange(6)*np.pi/3:V.append(co_+nx*o_+tx_*.36*np.sin(t)+bx_*.20*np.cos(t));TP.append(2)
    F+=[[b_,b_+1,b_+2,b_+3][::-1],[b_,b_+3,b_+4,b_+5][::-1],[b_+6,b_+7,b_+8,b_+9],[b_+6,b_+9,b_+10,b_+11]]+[[b_+q_,b_+(q_+1)%6,b_+6+(q_+1)%6,b_+6+q_] for q_ in range(6)]
for s in(1,-1):
    xo=cx+3.2;z0=cz+.62
    def side(y,z_):
        t=ray(hV,hT,np.array([[s*40.,y,z_]]),np.array([[-s*1.,0,0]]),'near')[0];return 40-t if np.isfinite(t) else 0
    # end piece: leaves the rim at the outer upper corner, turns back round the corner, hinge, then the straight side bar that gets slimmer
    pa=[[s*(xo-.20),fy(xo)-.02,z0],[s*(xo+.16),fy(xo)-.02,z0+.02],[s*(xo+.44),fy(xo)+.22,z0+.03],[s*(xo+.52),fy(xo)+.75,z0+.05]];wd=[.13,.17,.18,.17];ht=[.18,.25,.27,.27]
    for y,z_,h_ in((-7.,z0+.12,.24),(-4.4,z0+.28,.20),(-2.2,z0+.42,.17)):pa.append([s*max(side(y,z_)+.30,xo+.5),y,z_]);wd.append(.11);ht.append(h_)
    sk=abs(pa[-2][0]);pa[-1][0]=s*(sk+.02)
    tube(pa,False,wd,ht,(0,0,1));e=pa[-1]
    # dark plastic tip: over the ear and down behind it
    tube([[e[0],e[1]-.25,e[2]-.02],[e[0]-s*.05,e[1]+.55,e[2]+.05],[e[0]-s*.22,e[1]+1.45,e[2]-.12],[e[0]-s*.45,e[1]+2.15,e[2]-.75],[e[0]-s*.62,e[1]+2.55,e[2]-1.65]],False,[.17,.19,.20,.20,.15],[.24,.26,.28,.28,.20],(0,0,1),tip=1)
LV=[];LF=[]
for s in(1,-1):
    b=len(LV);LV+=[[x,fy(x),z_] for x,z_ in loop(s)];LF+=[[b+x for x in(i,i+1,NR-2-i,NR-1-i)] for i in range(NR//2-1)]
LV=np.array(LV);LF=np.array(LF);nl=np.cross(LV[LF[:,2]]-LV[LF[:,0]],LV[LF[:,3]]-LV[LF[:,1]]);LF[nl[:,1]>0]=LF[nl[:,1]>0][:,::-1];np.savez('lens.npz',V=LV,F=LF,c=[cx,cz,hw,hh_])
W=np.zeros((len(V),nb));W[:,ix['head']]=1;TP=np.array(TP,float);part('glasses',V,F,W,None,np.c_[TP,TP])
V=np.array(V);F=np.array(F);nn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]])
# necklace: one cord round the neck and one stone ------------------------------------------------
sv=np.r_[sh['V'],hV];sF=np.r_[sT,hT+len(sh['V'])];sW=np.r_[sh['W'],hd['W']];keep=(sv[sF][:,:,2].max(1)<122.5);sF=sF[keep]
ctl=np.array([[0,6.2,119.3],[2.9,5.6,119.4],[5.3,3.0,119.0],[6.0,-.4,117.4],[5.2,-4.6,114.9],[3.1,-8.2,111.9],[.55,-10.8,109.3]]);cu=np.r_[ctl,(ctl*[-1,1,1])[::-1][:-1]]
from scipy.interpolate import splprep,splev
tck,_=splprep(np.r_[ctl[0:],].T,s=0,k=3);hs_=np.array(splev(np.linspace(0,1,15),tck)).T
sfn=np.cross(sv[sF[:,1]]-sv[sF[:,0]],sv[sF[:,2]]-sv[sF[:,0]]);skd=cKDTree(sv[sF].mean(1))
def onto(P,r):
    c=closest(sv,sF,P,40);_,i=skd.query(c,k=5);n=nz(sfn[i].sum(1));return c+n*r
CR=.36;pth=np.r_[hs_,(hs_*[-1,1,1])[::-1][1:-1]]
tz=pth[:,2].copy();mir=(-np.arange(len(pth)))%len(pth)
for _ in range(30):
    pth=onto(pth,CR+.14);pth=.5*pth+.25*np.roll(pth,1,0)+.25*np.roll(pth,-1,0);pth[:,2]+=(tz-pth[:,2])*.55;pth=(pth+pth[mir]*[-1,1,1])/2
lo_=pth[:,2].argmin();pth=np.where(True,onto(pth,CR+.10),pth)
n=len(pth);V=[];par=[];F=[];sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[pth,pth[:1]],axis=0),axis=1))];R_=5
for i in range(n):
    d=nz(pth[(i+1)%n]-pth[i-1]);c=closest(sv,sF,pth[i:i+1],20)[0];u=nz(pth[i]-c);u=nz(u-d*(u@d));v=np.cross(d,u)
    for k in range(R_):a=2*np.pi*k/R_;V.append(pth[i]+(u*np.cos(a)+v*np.sin(a))*CR);par.append([sl[i],a])
for i in range(n):
    for k in range(R_):F.append([i*R_+k,((i+1)%n)*R_+k,((i+1)%n)*R_+(k+1)%R_,i*R_+(k+1)%R_])
V=np.array(V);_,j=cKDTree(sv[np.unique(sF)]).query(pth,k=4);us=np.unique(sF);pw=np.array([sW[us[a]].mean(0) for a in j]);
for _ in range(3):pw=(pw+np.roll(pw,1,0)+np.roll(pw,-1,0))/3
part('cord',V,F,np.repeat(pw,R_,0),None,par);low=pth[pth[:,2].argmin()];print('cord',n,'rings, lowest point',low.round(1),'length',sl[-1].round(1))
# the stone: flat river pebble, 10 by 5, hangs from the lowest point and lies on the cloth
sc=low+[-low[0],0,-2.15];sy=face=ray(sv,sF,np.array([[0,-40.,sc[2]]]),np.array([[0,1.,0]]),'near')[0]-40;sc[1]=min(sy-.72,low[1]+.2);V=[];F=[];par=[];na,nr=12,5;rx,ry,rz=1.42,.62,1.78
for i in range(1,nr+1):
    b=np.pi*i/(nr+1)
    for k in range(na):
        a=2*np.pi*k/na;wob=1+.05*np.sin(2*a+.8)+.04*np.sin(3*a+2);V.append(sc+[rx*wob*np.cos(a)*np.sin(b)**.8,-ry*np.cos(b),rz*wob*np.sin(a)*np.sin(b)**.8]);par.append([np.cos(a)*np.sin(b),np.sin(a)*np.sin(b)])
V+= [sc+[0,-ry,0],sc+[0,ry,0]];par+=[[0,0],[0,0]]
for i in range(nr-1):
    for k in range(na):F.append([i*na+k,(i+1)*na+k,(i+1)*na+(k+1)%na,i*na+(k+1)%na])
for k in range(0,na,2):F.append([len(V)-2,k,k+1,(k+2)%na]);b=(nr-1)*na;F.append([len(V)-1,b+(k+2)%na,b+k+1,b+k])
V=np.array(V);w0=sW[us[cKDTree(sv[us]).query(sc,k=6)[1]]].mean(0);n0=np.cross(V[F[0][1]]-V[F[0][0]],V[F[0][2]]-V[F[0][0]])@(V[F[0]].mean(0)-sc);F=[a[::-1] for a in F] if n0<0 else F;part('stone',V,F,np.repeat(w0[None],len(V),0),None,par)
# cord wrapped over the stone: a loop over the top and one band across
V=[];F=[];par=[]
def cordy(pt,closed,r=.2,R_=5,up=(0,-1,0)):
    b=len(V);n=len(pt);pt=np.array(pt);s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pt,axis=0),axis=1))]
    for i in range(n):
        d=nz(pt[(i+1)%n]-pt[i-1]) if closed else nz(pt[min(i+1,n-1)]-pt[max(i-1,0)]);u=nz(pt[i]-sc);u=nz(u-d*(u@d));v=np.cross(d,u)
        for k in range(R_):a=2*np.pi*k/R_;V.append(pt[i]+(u*np.cos(a)+v*np.sin(a))*r);par.append([s_[i],a])
    for i in range(n if closed else n-1):
        for k in range(R_):F.append([b+i*R_+k,b+((i+1)%n)*R_+k,b+((i+1)%n)*R_+(k+1)%R_,b+i*R_+(k+1)%R_])
e=lambda a,x0=0.:[x0,-(ry+.06)*np.cos(a)*np.sqrt(max(1-(x0/rx)**2,0)),(rz+.08)*np.sin(a)*np.sqrt(max(1-(x0/rx)**2,0))]
def dia(t,zz,n=9):
    # a turn of cord round the pebble in a slanted plane
    o=[]
    for a in np.linspace(0,2*np.pi,n,False):
        dx,dz=np.cos(t)*np.cos(a),np.sin(t)*np.cos(a);R=1/np.sqrt((dx/(rx+.06))**2+(np.sin(a)/(ry+.08))**2+(dz/(rz+.06))**2);o.append(sc+[dx*R,-np.sin(a)*R,dz*R+zz])
    return o
for t in(.62,-.62):cordy(dia(t,.18),True,.17,4)
# the knot that joins cord and stone
top=sc+[0,-.05,rz+.05];cordy([top+[0,0,-.1],(top+low)/2+[0,-.25,0],low+[0,-.12,.25]],False,.34,6);part('wrap',V,F,np.repeat(w0[None],len(V),0),None,par)
# what nobody can ever see goes: skull under hair and band, inner sides of the hair
if __name__=='__main__':
    from multiprocessing import Pool
    from vis import free,ball
    ps=[G[k] for k in('head','band','hair')]+[p for p in PT if p['name']=='shirt'];of_=0;VV=[];TT=[];TS=[]
    # hair pieces: all faces of a piece turn the same way, and that way is outward
    import hairsub;G['hair'].update(hairsub.refine(G['hair'],lambda c:(c[:,1]<-3)&(c[:,2]>120)&(c[:,2]<143)))
    p=G['hair'];F=[list(f) for f in p['F']];E=collections.defaultdict(list)
    for i,f in enumerate(F):
        for a in range(len(f)):E[tuple(sorted((f[a],f[a-1])))].append(i)
    has=lambda f,a,b:any(f[k-1]==a and f[k]==b for k in range(len(f)));grp=np.full(len(F),-1);ng=0
    for s0 in range(len(F)):
        if grp[s0]>=0:continue
        st=[s0];grp[s0]=ng
        while st:
            i=st.pop();f=F[i]
            for k in range(len(f)):
                a,b=f[k-1],f[k];l=E[tuple(sorted((a,b)))]
                if len(l)>2:continue
                for j in l:
                    if j!=i and grp[j]<0:
                        if has(F[j],a,b):F[j]=F[j][::-1]
                        grp[j]=ng;st.append(j)
        ng+=1
    V_=p['V'];cen=lambda F:np.array([V_[f[:3]].mean(0) for f in F]);nor=lambda F:np.array([nz(np.cross(V_[f[1]]-V_[f[0]],V_[f[2]]-V_[f[0]])) for f in F]);A_=TR(F);A_=[A_];o_=[A_[0]];base_=[V_];n_=len(V_)
    for q_ in(G['head'],G['shirt']):base_.append(q_['V']);o_.append(TR(q_['F'])+n_);n_+=len(q_['V'])
    BV=np.concatenate(base_);BT=np.concatenate(o_);D1=ball(120);C1,N1=cen(F),nor(F)
    with Pool(4) as po:
        r1=po.starmap(free,[(BV,BT,C1[i::4],N1[i::4],D1) for i in range(4)]+[(BV,BT,C1[i::4],-N1[i::4],D1) for i in range(4)])
    fo,ba=np.empty(len(F)),np.empty(len(F))
    for i in range(4):fo[i::4]=r1[i];ba[i::4]=r1[4+i]
    # every face: the side that sees more of the open air is the front, faces without a view follow their neighbours
    d_=fo-ba;nf_=[[j for k in range(len(f)) for j in E[tuple(sorted((f[k-1],f[k])))] if j!=i] for i,f in enumerate(F)]
    same=lambda i,j:-1. if any(has(F[j],F[i][k-1],F[i][k]) for k in range(len(F[i]))) else 1.
    lk=[[(j,same(i,j)) for j in l] for i,l in enumerate(nf_)];sg=np.sign(np.where(np.abs(d_)>.03,d_,0))
    for _ in range(60):sg=np.array([np.clip(6*d_[i]+.5*sum(s*sg[j] for j,s in l)/max(len(l),1)+.2*sg[i],-1,1) for i,l in enumerate(lk)])
    tn=0
    for i in range(len(F)):
        if sg[i]<0:F[i]=F[i][::-1];tn+=1;fo[i],ba[i]=ba[i],fo[i]
    bad=sum(1 for l in E.values() if len(l)==2 for x in[0] if any(has(F[l[0]],F[l[1]][k-1],F[l[1]][k]) for k in range(len(F[l[1]]))));print('edges where the sides change',bad,'of',len(E))
    print('hair pieces',ng,'turned',tn,'of',len(F),'faces seen from the back',(ba>.05).sum(),'never from any side',((fo+ba)<=0).sum());p['F']=F;HB=fo+ba
    for p in ps:VV.append(p['V']);t_=TR(p['F']);TT.append(t_+of_);TS.append(t_[p['W'][t_][:,:,ix['head']].min(1)>.9]+of_ if p['name']=='hair' else t_+of_);of_+=len(p['V'])
    VV=np.concatenate(VV);TT=np.concatenate(TT);TS=np.concatenate(TS[:3]);DD=ball(150)
    lg=G['leg'];sf=[p for p in PT if p['name'] in('leg','strap','sole_l','sole_r')];o0=0;v1=[];t1=[]
    for p in sf:v1.append(p['V']);t1.append(TR(p['F'])+o0);o0+=len(p['V'])
    v1=np.concatenate(v1);t1=np.concatenate(t1);t1=t1[v1[t1][:,:,2].max(1)<13];c=np.array([lg['V'][f[:3]].mean(0) for f in lg['F']]);nn=np.array([nz(np.cross(lg['V'][f[1]]-lg['V'][f[0]],lg['V'][f[2]]-lg['V'][f[0]])) for f in lg['F']]);I_=np.where((c[:,2]<9)&~((c[:,2]>3.2)&(nn[:,2]>-.3)))[0]
    with Pool(4) as po:r1=po.starmap(free,[(v1,t1,c[I_[i::4]],nn[I_[i::4]],DD) for i in range(4)])
    v_=np.ones(len(c))
    for i in range(4):v_[I_[i::4]]=r1[i]
    pts={x for i in np.where(v_>.02)[0] for x in lg['F'][i]};keep=np.array([v_[i]>.02 or sum(x in pts for x in f)>=len(f)-1 for i,f in enumerate(lg['F'])]);print('foot faces on the slipper',(v_<=.02).sum(),'taken out',(~keep).sum())
    F=[f for f,k in zip(lg['F'],keep) if k];u=np.unique(np.concatenate([np.array(f) for f in F]));m=np.full(len(lg['V']),-1);m[u]=np.arange(len(u));lg['F']=[[int(m[x]) for x in f] for f in F];lg['cl']=np.zeros(len(F),int)
    for k in('V','W','OP','par'):lg[k]=lg[k][u]
    lg['bl']=lg['bl'][:,u]
    for p in ps[:3]:
        c=np.array([p['V'][f[:3]].mean(0) for f in p['F']]);nn=np.array([nz(np.cross(p['V'][f[1]]-p['V'][f[0]],p['V'][f[2]]-p['V'][f[0]])) for f in p['F']])
        with Pool(4) as po:fr_=np.concatenate(po.starmap(free,[(VV,TS if p['name']=='head' else TT,c[i::4],nn[i::4],DD) for i in range(4)]));k_=np.concatenate([np.arange(len(c))[i::4] for i in range(4)]);v_=np.empty(len(c));v_[k_]=fr_
        see=v_>(.0101 if p['name']!='hair' else .0);pts={x for i in np.where(see)[0] for x in p['F'][i]};keep=np.array([see[i] or sum(x in pts for x in f)>=(1 if p['name']=='head' else 2) for i,f in enumerate(p['F'])]);
        if p['name']=='hair':
            see=(HB>.0);pts={x for i in np.where(see)[0] for x in p['F'][i]};keep=np.array([see[i] or sum(x in pts for x in f)>=2 for i,f in enumerate(p['F'])])
            hb_=p['W'][:,ix['head']];keep=see|np.array([min(hb_[f])<.9 for f in p['F']])&keep
        if p['name']=='head':pts={x for i in np.where(v_>.0)[0] for x in p['F'][i]};tg_=np.array([HTAG[f[0]]!='' for f in p['F']]);keep=(v_>.007)|(c[:,2]<131)&(c[:,1]<2)|(c[:,2]<122)|tg_|(c[:,1]<3)&np.array([any(x in pts for x in f) for f in p['F']])
        print(p['name'],'faces',len(keep),'never seen',(~see).sum(),'taken out',(~keep).sum())
        F=[f for f,k in zip(p['F'],keep) if k];u=np.unique(np.concatenate([np.array(f) for f in F]));m=np.full(len(p['V']),-1);m[u]=np.arange(len(u));p['F']=[[int(m[x]) for x in f] for f in F];p['cl']=np.zeros(len(F),int)
        for k in('V','W','OP','par'):p[k]=p[k][u]
        p['bl']=p['bl'][:,u]
        if p['name']=='head':HTAG=HTAG[u]
    # behind the band the hair is new: locks.py. The old piece stays only in front of the band
    import locks
    p=G['hair'];c=np.array([p['V'][f].mean(0) for f in p['F']]);kf=(c[:,1]<locks.bandy(c[:,2])-.7)&((c[:,2]>130.4)|(c[:,1]<-1))&(np.abs(c[:,0])<12.5);F=[f for f,k in zip(p['F'],kf) if k];u=np.unique(np.concatenate([np.array(f) for f in F]));m=np.full(len(p['V']),-1);m[u]=np.arange(len(u));p['F']=[[int(m[x]) for x in f] for f in F]
    for k in('V','W','OP','par'):p[k]=p[k][u]
    p['bl']=p['bl'][:,u];p['cl']=np.zeros(len(F),int);p['W']=np.zeros_like(p['W']);p['W'][:,ix['head']]=1
    SQ=np.array(G['shirt']['F']);SV=G['shirt']['V'];sn=nz(np.cross(SV[SQ[:,2]]-SV[SQ[:,0]],SV[SQ[:,3]]-SV[SQ[:,1]]));sc_=SV[SQ].mean(1);sn*=np.sign((sn[:,:2]*(sc_[:,:2]-[0,-1.6])).sum(1).mean());str_=cKDTree(sc_)
    def sdf_(q):e,i=str_.query(q,k=5);return ((q[:,None]-sc_[i])*sn[i]).sum(2).mean(1),sn[i].mean(1)
    LV,LF,LP,LL_,LG=locks.build(sdf_,band=(G['band']['V'],G['band']['F']));LV,LW=locks.tie(LV,np.array(LF),LL_,locks.weights(LG));LV,LF,LP,LL_,LW=locks.nape(G['head']['V'],G['head']['F'],LV,LF,LP,LL_,LW);np.savez('locks.npz',V=LV,F=np.array(LF),par=LP,lock=LL_,W=LW);print('new locks',LL_.max(),'points',len(LV),'faces',len(LF),'in the shirt',int((sdf_(LV)[0][LV[:,2]<118]<0).sum()))
    # skull skin that lies close under hair or band moves inwards, so no skin shows through the locks
    HD_=G['head'];cn=np.array([0,1.,136.]);on=np.where(HD_['V'][:,2]>136)[0];dr=nz(HD_['V'][on]-cn);hp=[G['hair'],G['band'],dict(V=LV,F=LF)];o1=0;v1=[];t1=[]
    for p in hp:v1.append(p['V']);t1.append(TR(p['F'])+o1);o1+=len(p['V'])
    v1=np.concatenate(v1);t1=np.concatenate(t1);d1=ray(v1,t1,HD_['V'][on]-dr*.6,dr,'near')-.6;cov=np.zeros(len(HD_['V']),bool);cov[on]=np.isfinite(d1)&(d1<3.2);nb_=[set() for _ in cov]
    for f in HD_['F']:
        for x in f:nb_[x]|=set(f)
    mv_=np.array([cov[i] and all(cov[x] for x in nb_[i]) for i in range(len(cov))]);HD_['V'][mv_]-=nz(HD_['V'][mv_]-cn)*.55;print('skull points under the hair moved in',mv_.sum(),'of',cov.sum())
# together --------------------------------------------------------------------------------------
of=0;V=[];F=[];FP=[];VP=[];WA=[];OP=[];PA=[];BL=[]
for i,p in enumerate(PT):
    V.append(p['V']);F+=[[a+of for a in f_]+([-1] if len(f_)==3 else []) for f_ in p['F']];FP+=[i]*len(p['F']);VP+=[i]*len(p['V']);WA.append(p['W']);OP.append(p['OP']);PA.append(p['par']);BL.append(p['bl']);of+=len(p['V']);print(p['name'].ljust(9),'points',len(p['V']),'triangles',sum(len(f_)-2 for f_ in p['F']))
W=np.concatenate(WA);o=np.argsort(-W,1)[:,:4];ww=np.take_along_axis(W,o,1);ww[ww<.012]=0;ww/=ww.sum(1)[:,None];F=np.array(F);print('all points',of,'triangles',(F[:,3]>=0).sum()+len(F),'bones cut off, most weight lost',(1-np.sort(W,1)[:,-4:].sum(1)/W.sum(1)).max().round(3))
EF=np.zeros((of,5));o0=sum(len(p['V']) for p in PT[:[p['name'] for p in PT].index('head')])
for i,x in enumerate(HTAG):
    if x=='':continue
    t=eval(x,{'np':np}) if 'np.' in x else eval(x);up=np.sin(t[2])>1e-6
    if t[0][:3]=='eye':EF[o0+i]=[(t[1]>=3)*(1 if up else 0),(t[1]>=3)*(0 if up else 1),t[1]==1 and up,t[1]>=1,0]
    if t[0]=='mouth' and t[1]==4:EF[o0+i,4]=1
bk_=np.zeros(of);bk_[np.array(VP)==[p['name'] for p in PT].index('shirt')]=BK_
np.savez('base.npz',bk=bk_,ef=EF,htag=HTAG,V=np.concatenate(V),F=F,CL=np.concatenate([p['cl'] for p in PT]),FP=np.array(FP),VP=np.array(VP),wi=o,ww=ww,OP=np.concatenate(OP),par=np.concatenate(PA),bl=np.concatenate(BL,1),parts=np.array([p['name'] for p in PT]),names=np.array(N),H=H)
_l=1-np.sort(W,1)[:,-4:].sum(1)/W.sum(1);print('points that lose more than .03 of their bones:',(_l>.03).sum(),[(PT[VP[i]]['name'],np.round(V[i],1).tolist()) for i in np.argsort(-_l)[:4]] if isinstance(V,np.ndarray) else '')
