# the hand closes on the real handle: skin against wood, start and limits from measured human grips
import json,numpy as np
from scipy.optimize import least_squares
import hpose as H,hsdf as S,haudit as A_,hsolve as HS_
from hsdf import FN,nz,rot
N=json.load(open('../nrd/narda.json'));NM=N['names'];A=N['K']['A']['l'];g_,k_,n_=[np.array(A[x]) for x in('g','k','pn')];h0=np.array(N['H'][NM.index('hand_l')]);M_=np.load('../nrd/m.npz');GF=json.load(open('../nrd/gripfit.json'))
g=nz(g_);k=nz(k_-g*(k_@g));nn=np.cross(g,k);nn*=np.sign(nn@n_);M=np.stack([g,k,nn],1)
p=M_['sling_v']*149.68-h0;q=p@M                       # slingshot in the hand's own frame
a0,a1=np.array([6.6,-6,-3.]),np.array([7.45,1.5,-3.5]);d=nz(a1-a0);t=(q-a0)@d;ts=np.arange(-.0,8.6,.7);ctr=[];rad=[]
for x in ts:
    m=(np.abs(t-x)<.6)&(q[:,2]>-7);c=(q[m].min(0)+q[m].max(0))/2 if m.sum()>5 else [np.nan]*3;c=np.array(c);ctr.append(c);r=np.linalg.norm((q[m]-c)-np.outer((q[m]-c)@d,d),axis=1) if m.sum()>5 else [np.nan];rad.append(np.median(r))
print('handle radius by height',np.round(rad,2));print(np.round(ctr,1).tolist())
R0=float(np.nanmedian(rad[:9]));mid=np.nanmean(np.array(ctr)[2:9],0);print('middle',mid.round(2),'radius',round(R0,2))
TH=1.42/R0;R=1.42
z=np.load('hand.npz');P,F,G=z['Ll'],z['Fl'],z['Gl'];W=H.weights(P,G,F)
BA={"index":[47,62,36],"middle":[55,63,42],"ring":[56,65,38],"pinky":[52,58,38]};X0=[];LO=[];HI=[]
for f in FN:X0+=BA[f]+[dict(index=2,middle=0,ring=-1,pinky=-3)[f]];LO+=[25,35,15,-9];HI+=[88,100,65,9]
X0+=[44,24,-14,18,30];LO+=[20,-6,-23,-4,0];HI+=[60,50,2,52,68];X0+=[6.1,-.6,-3.3,18];LO+=[5.0,-1.2,-4.0,9];HI+=[7.2,.4,-2.7,26];X0=np.array(X0,float)
def pose(x):
    o={f:list(x[i*4:i*4+4]) for i,f in enumerate(FN)};o['thumb']=list(x[16:21]);o['cup']=[6,13];return o
pads={f:[np.where((G[:,0]==i)&(np.isin(G[:,1],r)))[0] for r in((0,1),(4,5),(8,9))] for i,f in enumerate(FN)};pads['thumb']=[np.where((G[:,0]==4)&np.isin(G[:,1],r))[0] for r in((2,3),(6,7))]
hv=np.where(P[:,0]>1.)[0]
def sd(V,x):
    c=x[21:24];b=np.radians(x[24]);ax=np.array([np.sin(b),np.cos(b),0]);q=V-c;h=q@ax;return np.linalg.norm(q-np.outer(h,ax),axis=1)-R
def cost(x,full=True):
    V=H.skin(P,W,H.fk(pose(x)),G=G);s=sd(V,x);o=[2.2*np.minimum(s[hv]+.06,0)]
    for f in pads:
        for r in pads[f]:o.append([1.1*max(s[r].min()-.0,0)])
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
    x0=X0.copy();x0[16:21]=t;r=least_squares(cost,x0,bounds=(LO,HI),max_nfev=22,diff_step=1e-3)
    if best is None or r.cost<best.cost:best=r
r=best;x=r.x;V=H.skin(P,W,H.fk(pose(x)),G=G);s=sd(V,x);print('cost',round(r.cost,3),'deepest in the wood',s[hv].min().round(2),'pad gaps',{f:[float(s[i].min().round(2)) for i in pads[f]] for f in pads});po=pose(x);print({k_:np.round(v,0).tolist() for k_,v in po.items()});print('handle',x[21:].round(2))
D=json.load(open('poses.json'));D['grip']={k_:np.round(v,1).tolist() for k_,v in po.items()};json.dump(D,open('poses.json','w'))
b=np.radians(x[24]);ax=np.array([np.sin(b),np.cos(b),0]);json.dump(dict(c=x[21:24].tolist(),ax=ax.tolist(),mid=mid.tolist(),d=d.tolist(),th=TH,R=R,a0=a0.tolist(),a1=a1.tolist()),open('gripfit45.json','w'))
# picture
qq=q-mid;h=qq@d;w=(1-H.sm((q[:,1]-2.2)/3.2))*(np.linalg.norm(qq-np.outer(h,d),axis=1)<3.)*(q[:,2]>-6.9);qq=np.outer(h,d)+(qq-np.outer(h,d))*(1-(1-TH)*w)[:,None];v=np.cross(d,ax);c=d@ax;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);RM=np.eye(3)+K+K@K/(1+c);SV=qq@RM.T+x[21:24]
lv=M_['sling_lv'];FT=[]
for s_,n in zip(M_['sling_ps'],M_['sling_pt']):
    for i in range(1,n-1):FT.append([lv[s_],lv[s_+i],lv[s_+i+1]])
kk=(P[F][:,:,0]>-3).all(1);np.savez('_g.npz',V=V,F=F[kk],Xs=SV,Ts=np.array(FT),ce=[5.,1.,-2.5],sz=19.);np.savez('sling45.npz',V=(SV@M.T+h0)/149.68)
