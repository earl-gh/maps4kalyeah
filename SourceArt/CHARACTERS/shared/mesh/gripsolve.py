# the hand closes on the real handle: skin against wood, start and limits from measured human grips
import json,numpy as np
from scipy.optimize import least_squares
import hpose as H,hsdf as S,haudit as A_,hsolve as HS_
from hsdf import FN,nz,rot
N=json.load(open('../nrd/narda.json'));NM=N['names'];A=N['K']['A']['l'];g_,k_,n_=[np.array(A[x]) for x in('g','k','pn')];h0=np.array(N['H'][NM.index('hand_l')]);M_=np.load('../nrd/m.npz');GF=json.load(open('../nrd/gripfit.json'))
g=nz(g_);k=nz(k_-g*(k_@g));nn=np.cross(g,k);nn*=np.sign(nn@n_);M=np.stack([g,k,nn],1)
TI=np.load('../tirout/slingshot.npz');TA=np.array([[-.0042403,-.0051483,.0003869,.2536143],[.0004738,-.0008866,-.0066049,-.0133037],[.005141,-.0041646,.0009278,.4797439]])      # slingshot frame in cm to model units, from its README
hf=lambda c:((np.c_[c,np.ones(len(c))]@TA.T)*149.68-h0)@M
q=hf(TI['co']);c_=hf(np.array([[-.06,-.09,1.11]]));d=nz(hf(np.array([[-.06,-.09,1.11]])+np.array([[-.071,.008,.997]]))-c_)[0];mid=c_[0];R=1.25;print('handle direction in the hand',d.round(3),'middle',mid.round(2),'size',round(float(np.linalg.det(TA[:,:3])**(1/3)*149.68),4));SG=1 if d[1]>0 else -1;d=d*SG
z=np.load('hand.npz');P,F,G=z['Ll'],z['Fl'],z['Gl'];W=H.weights(P,G,F)
BA={"index":[47,62,36],"middle":[55,63,42],"ring":[56,65,38],"pinky":[52,58,38]};X0=[];LO=[];HI=[]
for f in FN:X0+=BA[f]+[dict(index=2,middle=0,ring=-1,pinky=-3)[f]];LO+=[25,35,15,-9];HI+=[88,100,65,9]
X0+=[44,24,-14,18,30];LO+=[20,-6,-23,-4,0];HI+=[60,50,2,52,68];X0+=[6.1,-.6,-3.05,18];LO+=[5.0,-1.2,-3.9,9];HI+=[7.2,.4,-2.3,26];X0=np.array(X0,float)
def pose(x):
    o={f:list(x[i*4:i*4+4]) for i,f in enumerate(FN)};o['thumb']=list(x[16:21]);o['cup']=[6,13];return o
pads={f:[np.where((G[:,0]==i)&(np.isin(G[:,1],r)))[0] for r in((0,1),(4,5),(8,9))] for i,f in enumerate(FN)};pads['thumb']=[np.where((G[:,0]==4)&np.isin(G[:,1],r))[0] for r in((2,3),(6,7))]
hv=np.where(P[:,0]>1.)[0]
import sys;sys.path.insert(0,'../tir/SourceArt/CHARACTERS/slingshot');from shape import sdf
MI=np.linalg.inv(M);AI=np.linalg.inv(TA[:,:3])
def turn(x):
    b=np.radians(x[24]);ax=np.array([np.sin(b),np.cos(b),0]);v=np.cross(d,ax);c=d@ax;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def sd(V,x):      # distance of the skin to the real wood, cm
    q_=(V-x[21:24])@turn(x)+mid;return sdf(((q_@MI+h0)/149.68-TA[:,3])@AI.T)
def cost(x,full=True):
    V=H.skin(P,W,H.fk(pose(x)),G=G);s=sd(V,x);o=[2.2*np.minimum(s[hv]+.06,0)]
    for f in pads:
        for r in pads[f]:o.append([1.8*max(s[r].min()+.03,0)])
    # palm touches
    pm=np.where((G[:,0]<0)&(P[:,0]>2)&(P[:,2]<-.8))[0];ss=np.sort(s[pm])[:12];o.append(.35*np.maximum(ss,0))
    g_=A_.segs(H.fk(pose(x)));a_,b_,u_=g_['thumb'][2]
    for c_,r_ in HS_.sample(g_,'thumb',2,4)+HS_.sample(g_,'thumb',1,3):
        for f in FN:
            for l in(1,2):o.append(np.array([3*min(HS_.cut(c_,r_,g_,f,l)+.05,0)]))
    o.append(np.array([.05*(x[18]-np.clip(-(.35*(x[16]-23.5)+.22*(40.6-x[17])),-23,6))]));o.append(np.array([.02*(x[i*4+2]-.66*x[i*4+1]) for i in range(4)]))
    # pad of the thumb looks at the wood
    c_=x[21:24];q_=(a_+b_)/2;b__=np.radians(x[24]);ax_=np.array([np.sin(b__),np.cos(b__),0]);w_=c_-q_;w_=nz(w_-ax_*(w_@ax_));o.append(.7*(-u_-w_))
    o.append(.022*(x[:16]-X0[:16]));o.append(.02*(x[16:21]-X0[16:21]));o.append(.05*(x[21:]-X0[21:])*np.array([1,1,1,.4]));return np.concatenate([np.ravel(a) for a in o])
best=None
for t in([44,24,-14,18,30],[55,10,-20,30,45],[36,34,-8,10,20],[52,30,-16,40,30]):
    x0=X0.copy();x0[16:21]=t;r=least_squares(cost,x0,bounds=(LO,HI),max_nfev=30,diff_step=1e-3)
    if best is None or r.cost<best.cost:best=r
r=best;x=r.x;V=H.skin(P,W,H.fk(pose(x)),G=G);s=sd(V,x);print('cost',round(r.cost,3),'deepest in the wood',s[hv].min().round(2),'pad gaps',{f:[float(s[i].min().round(2)) for i in pads[f]] for f in pads});po=pose(x);print({k_:np.round(v,0).tolist() for k_,v in po.items()});print('handle',x[21:].round(2))
D=json.load(open('poses.json'));D['grip']={k_:np.round(v,1).tolist() for k_,v in po.items()};json.dump(D,open('poses.json','w'))
b=np.radians(x[24]);ax=np.array([np.sin(b),np.cos(b),0]);json.dump(dict(c=x[21:24].tolist(),ax=ax.tolist(),mid=mid.tolist(),d=d.tolist(),R=R),open('gripfit45.json','w'))
# the slingshot turns with the handle into the solved place, nothing is squeezed
v=np.cross(d,ax);c=d@ax;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);RM=np.eye(3)+K+K@K/(1+c);SV=(q-mid)@RM.T+x[21:24];print('turned by',round(float(np.degrees(np.arccos(c))),1),'degrees')
Q_=TI['quad'];T_=np.r_[Q_[:,:3],Q_[:,[0,2,3]]];np.savez('sling45.npz',V=(SV@M.T+h0)/149.68)
real=lambda v:sd(v,x)
V=H.skin(P,W,H.fk(pose(x)),G=G);r_=real(V[hv]);print('against the real wood: deepest',r_.min().round(2),'points deeper than .1 cm',int((r_<-.1).sum()),'pads',{f:[round(float(real(V[i]).min()),2) for i in pads[f]] for f in pads});np.savez('_grip.npz',V=V,F=F,S=SV,T=T_)
