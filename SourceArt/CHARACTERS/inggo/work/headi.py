# Inggo's head: the clean rows of the template (rings round eyes and mouth, real ears) take the shape of his own face
from fit import *
from PIL import Image
LEV,CUR=.08,1.5      # corner this far under the middle of the lips; how late the line bends
from scipy.interpolate import RBFInterpolator
UP=3.;OV=OV+[0,0,UP]      # the numbers below are written for eyes at 140.5, his own are 3 cm lower
c_=OV[OT].mean(1);HS=OT[(COMP==0)&(c_[:,2]>119)]
V,F,wi,ww,ids=part('head');tag=[str(t) for t in BS['htag']];BL=BS['bl'][:,ids];G=nbr(F,len(V))
yo=lambda x,z:(lambda t:-60+np.nanmean(t))(np.array([ray(OV,HS,np.array([[s*x+a,-60.,z+b]]),np.array([[0,1.,0]]),'near')[0] for s in(1,-1) for a in(-.2,.2) for b in(-.2,.2)]))
TN=np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]];yn=lambda x,z:-60+ray(V,TN,np.array([[x,-60.,z]]),np.array([[0,1.,0]]),'near')[0]
# pairs (x,z) on her face, (x,z) on his. Depth is read from both skins
LM=[((6.15,133.05),(8.6,138.0)),((2.42,132.5),(3.1,136.5)),((4.2,134.3),(5.4,138.95)),((4.2,131.7),(5.4,136.1)),((0,129.4),(0,133.9)),((1.75,128.6),(2.1,132.9)),((0,127.9),(0,131.9)),((3.2,126.2),(4.1,129.5)),((0,127.25),(0,130.5)),((0,124.6),(0,127.6)),((0,121.6),(0,124.7)),((0,132.8),(0,136.8)),((0,137),(0,141)),((5,137),(6,141)),((7.5,128),(9.0,131.4)),((6,124),(7.2,127.3))]
LM=[(a,(b[0],b[1]+UP)) for a,b in LM]
P0=[];P1=[]
for a,b in LM:
    p=np.array([a[0],yn(*a),a[1]]);q=np.array([b[0],yo(*b),b[1]])
    if not np.isfinite(p[1]+q[1]):print('no depth',a,b,p[1],q[1]);continue
    for s in((1,-1) if a[0] else (1,)):P0.append(p*[s,1,1]);P1.append(q*[s,1,1])
# side of the head, ears and neck
zb=lambda x,y:118.+ray(V,TN[V[TN][:,:,1].mean(1)<-5.5],np.array([[x,y,118.]]),np.array([[0,0,1.]]),'near')[0]
ear=[(9.3,-2.2,127.2,9.7,-2.6,131.3),(9.1,-.48,128.05,11.6,-.3,131.4),(10.2,0,128.92,13.3,.6,132.0),(10.66,.44,129.48,13.9,1.0,132.7),(11.45,1.12,130.99,14.7,1.8,134.2),(11.73,1.06,132.07,15.0,2.2,135.3),(11.73,.84,133.02,15.05,2.2,136.4),(11.58,.77,134.04,14.9,2.0,137.5),(10.93,-.99,134.92,13.9,.2,138.6),(9.9,-.48,136.89,11.4,-.8,140.2),
(0,-4.1,119,0,-5.3,121.4),(0,-3.9,117,0,-5.6,118.7),(0,-4.7,121,0,-6.2,123.3),(0,4.8,119,0,6.1,120.6),(0,4.3,121,0,5.0,122.7),(0,4.7,125,0,3.7,127.2),(0,8.2,129,0,5.4,132.2),(0,10.1,133,0,7.4,137.4),(4.1,-1,121,4.9,-1,123),(4.1,-1,119,5.6,-1,121),(4.5,-1,117,6.6,-1,119.3),(4.9,-1,125,5.6,-1.2,127.4),(9,3.5,131,8.6,3.4,135),(8.5,-5,131,9.8,-6.2,134.6),(0,-12.3,125.95,0,-15.8,129.4),
(3,-8,122.32,3.6,-10.,124.5),(4,-6.5,122.86,4.8,-8.3,125.15),(5,-5,123.59,6.0,-6.5,126.05),(6,-5.25,124.43,7.1,-6.7,127.0),(7,-3.5,125.52,8.2,-4.6,128.2),(0,-8.5,zb(.01,-8.5),0,-11.5,123.6),(1.6,-8.5,zb(1.6,-8.5),2.0,-11.3,123.85)];print('chin',zb(.01,-8.5),zb(1.6,-8.5));ear=[(*a[:5],a[5]+UP) for a in ear]
for a in ear:
    for s in((1,-1) if a[0] else (1,)):P0.append(np.array(a[:3])*[s,1,1]);P1.append(np.array(a[3:])*[s,1,1])
P0,P1=np.array(P0),np.array(P1);f=RBFInterpolator(P0,P1-P0*1.12,kernel='thin_plate_spline',smoothing=.3);W=f(V)+V*1.12
print('landmark error',np.linalg.norm(f(P0)+P0*1.12-P1,axis=1).max().round(2))
isear=(np.abs(V[:,0])>8.9)&(V[:,1]>-3.4)&(V[:,1]<5)&(V[:,2]>125.5)&(V[:,2]<137);tg=np.array([t.split("'")[1] if "'" in t else '' for t in tag]);row=np.array([int(t.split(',')[1]) if ',' in t else -1 for t in tag])
eyeR=np.char.startswith(tg,'eye');ball=np.char.startswith(tg,'ball');mou=(tg=='mouth')
def norm(V):
    T=TN;n=np.zeros_like(V);k=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for i in range(3):np.add.at(n,T[:,i],k)
    return nz(n)
def sym(V,p):
    k=~ball&~isear&(V[:,2]<147)&~(eyeR&(row>=2))&~mou;d=closest(V*mir,TN,V[k],30)-V[k];d[np.linalg.norm(d,axis=1)>1.]=0;o=np.zeros_like(V);o[k]=d/2;return V+smooth(G,o,1,.5)
pa=cKDTree(V*mir).query(V);PA=np.where(pa[0]<.5,pa[1],np.arange(len(V)))
free=isear|ball|(eyeR&(row>=1))|(mou&(row>=3))|(W[:,2]<121)|((np.abs(W[:,0])<2.6)&(W[:,2]>134.9)&(W[:,2]<137.0)&(W[:,1]>-18.5));free|=(W[:,2]>145.2)|(W[:,1]>1);nos=((np.abs(W[:,0])<2.9)&(W[:,2]>134.7)&(W[:,2]<140)&(W[:,1]<-13));free|=nos|mou|((np.abs(W[:,0])<5.6)&(W[:,2]>130.5)&(W[:,2]<135.1)&(W[:,1]<-12.5))
free|=(W[:,2]<129.3)&(np.abs(W[:,0])<6.5)&(W[:,1]<-6)
# press on the old skin in steps; only as far as neighbours agree
for it in range(5):
    q=closest(OV,HS,W,40);d=q-W;n=norm(W);dn=(d*n).sum(1);ok=~free&(np.abs(dn)<1.6)&(np.linalg.norm(d,axis=1)<2.2);x=np.where(ok,dn,0);w=ok.astype(float)
    for _ in range(12):m=G@w;x=np.where(ok,.6*dn+.4*(G@x)/np.maximum(m,.2),(G@x)/np.maximum(m,.2));w=np.maximum(w,(m>0)*.999)
    x*=np.where(isear|ball|(eyeR&(row>=2))|(W[:,1]>2),0,1);x=.5*x+.5*(G@x)
    dr=np.where((mou|nos)[:,None],[0,-1.,0],n);xx=np.where(mou|nos,0,x);ff=(~(mou|nos)).astype(float);xx=np.where(mou|nos,0,(d*[0,-1,0]).sum(1)*ok);kk=(ok&~(mou|nos)).astype(float);
    for _ in range(25):m=G@kk;xx=np.where(ok&~(mou|nos),xx,(G@(xx*(kk>0)))/np.maximum(m,1e-6)*(m>0));kk=np.maximum(kk,(m>0)*.999)
    W=W+np.where((mou|nos)[:,None],np.array([0,-1.,0])*xx[:,None],n*x[:,None])*.8;W=sym(W,PA)
# eyes: balls and lids in their own measure
RN=2.15;RJ=3.75;CN=np.array([4.05,-8.78,133.12]);fy=yo(5.3,140.5);CJ=np.array([5.4,fy+RJ+.05,140.62]);print('eye front',round(float(fy),2))
bl=lambda x,z,c,R:c[1]-np.sqrt(np.maximum(R*R-(x-c[0])**2-(z-c[2])**2,(.42*R)**2))
NU=np.array([(2.48,132.54),(2.58,132.84),(2.7,133.1),(2.89,133.35),(3.15,133.57),(3.45,133.74),(3.78,133.85),(4.12,133.92),(4.47,133.94),(4.81,133.93),(5.13,133.88),(5.42,133.79),(5.66,133.67),(5.85,133.52),(5.97,133.32),(6.08,133.05)])
NL=np.array([(2.48,132.54),(2.52,132.4),(2.63,132.26),(2.8,132.14),(3.02,132.05),(3.28,131.99),(3.58,131.95),(3.9,131.95),(4.24,131.98),(4.6,132.04),(4.94,132.14),(5.24,132.25),(5.51,132.38),(5.74,132.53),(5.92,132.7),(6.04,132.87),(6.08,133.05)])
# the line of the lids, read from the sheet
SU=np.array([(2.86,136.34),(3.15,137.21),(3.66,138.0),(4.24,138.44),(4.82,138.69),(5.54,138.86),(6.12,138.91),(6.70,138.82),(7.36,138.58),(7.93,138.26),(8.37,137.93),(8.57,137.6)])+[0,UP]
SL=np.array([(2.86,136.34),(3.22,136.25),(3.8,136.2),(4.82,136.13),(5.54,136.08),(6.12,136.12),(6.85,136.23),(7.57,136.47),(8.15,136.88),(8.44,137.3),(8.57,137.6)])+[0,UP]
def zmap(x,z):
    X=2.86+(x-2.48)*(8.57-2.86)/(6.08-2.48);u,l=np.interp(x,*NU.T),np.interp(x,*NL.T);U,L=np.interp(X,*SU.T),np.interp(X,*SL.T);g=np.maximum(u-l,.25);return X,np.where(z>u,U+(z-u)*1.05,np.where(z<l,L+(z-l)*1.05,L+(z-l)/g*(U-L)))
ex=lambda p:(lambda q:np.c_[q[0],bl(q[0],q[1],CJ,RJ)+1.15*(p[:,1]-bl(p[:,0],p[:,2],CN,RN)),q[1]])(zmap(p[:,0],p[:,2]))
BJ=np.zeros_like(BL)
for h,q in enumerate('lr'):
    s=[1,1,1] if q=='l' else [-1,1,1];m=tg=='eye'+q;k=np.where(m&(row<=4))[0];p=V[k]*s;e=ex(p)*s;wt=np.array([.12,.55,1,1,1])[row[k]][:,None];
    t=ex(p+BL[h][k]*s)*s;BJ[h][k]=(t-e)*wt;W[k]=W[k]*(1-wt)+e*wt;m=np.where(tg=='ball'+q)[0];W[m]=(V[m]*s-CN)*RJ/RN*s+CJ*s
# the skin round the eyes and the mouth gets even
soft=(~free|(eyeR&(row==1)))&(W[:,1]<-2)&(W[:,2]>127)&~(mou&(row>=1))&~((np.abs(W[:,0])<3)&(W[:,2]>134.7)&(W[:,2]<139))
for _ in range(6):W=W+.35*soft[:,None]*(G@W-W)
W=sym(W,PA)
# calm closed mouth: the line between the lips runs level, both sides equal, no smile. The old smirk is gone
mr_=[(W[mou&(row==r)&(np.abs(np.abs(W[:,0])-W[mou&(row==r),0].max())<.35),2]).mean() for r in sorted(set(row[mou]))]
def lipline():
    m=mou&(row==row[mou].max()-0);return m
zc=np.median(W[mou&(np.abs(W[:,0])<.6),2]);cx=np.abs(W[mou,0]).max();ed_=mou&(np.abs(W[:,0])>cx-.5);zk=W[ed_,2].mean();print('mouth middle',zc.round(2),'corner',zk.round(2),'half width',cx.round(2))
fall=np.exp(-((np.maximum(W[:,2]-134.9,0)/1.1)**2+(np.maximum(131.9-W[:,2],0)/1.6)**2+(np.maximum(np.abs(W[:,0])-cx,0)/1.5)**2))*(W[:,1]<-7)
lift=(zk-(zc-LEV))*np.clip(np.abs(W[:,0])/cx,0,1.0)**CUR;W[:,2]-=fall*lift
W[:,0]*=1-.10*fall*sm((np.abs(W[:,0])-.5)/3)
cm=np.exp(-(((np.abs(W[:,0])-5.2)/1.6)**2+((W[:,2]-133.4)/1.6)**2))*(W[:,1]<-8)*~(mou&(row>=2))*~nos
for _ in range(14):W=W+.5*cm[:,None]*(G@W-W)

# the clean right corner gives the shape of both sides
reg=(W[:,0]>.15)&(((np.abs(W[:,0])<7.2)&(W[:,2]>128.8)&(W[:,2]<135.6)&(W[:,1]<-8))|mou);M_=V*mir;d0,p0=cKDTree(M_).query(V);
for r_ in set(row[mou]):      # both halves of a lip ring are paired by their order in the ring
    k_=set(np.where(mou&(row==r_))[0].tolist());nx={}
    for f in F:
        f=[int(x) for x in f if x>=0]
        for a_,b_ in zip(f,f[1:]+f[:1]):
            if a_ in k_ and b_ in k_:nx.setdefault(a_,set()).add(b_);nx.setdefault(b_,set()).add(a_)
    a_=max(k_,key=lambda q:V[q,2]-9*abs(V[q,0]));L_=[a_];pr=None
    while True:
        c_n=[x for x in nx[L_[-1]] if x!=pr and x not in L_[1:]]
        if not c_n or c_n[0]==a_ and len(L_)>2:break
        pr=L_[-1];L_.append(c_n[0])
        if len(L_)>len(k_):break
    n_=len(k_);L_=L_[:n_];assert len(set(L_))==n_,(r_,n_,len(set(L_)));L_=np.array(L_);b_=min(range(n_),key=lambda c:np.linalg.norm(V[L_]*mir-V[L_[(c-np.arange(n_))%n_]],axis=1).sum());p0[L_]=L_[(b_-np.arange(n_))%n_];d0[L_]=0
    if r_==0:RG={}
    RG[r_]=L_
good=d0<.30
fade_=np.where(mou,1,sm((7.2-W[:,0])/1.6)*sm((W[:,2]-128.8)/1.2)*sm((135.6-W[:,2])/.7))
print('mouth points',mou.sum(),'with an exact partner',(good&mou).sum());T2=W.copy();g_=reg&good;T2[g_]=W[p0[g_]]*mir
w=np.where(reg&~good)[0]
# points without a partner move like their neighbours that have one
D_=np.where((reg&good)[:,None],T2-W,0);k_=(reg&good|~reg).astype(float)
for _ in range(30):D_=np.where((reg&~good)[:,None],(G@D_),D_)
W=W+D_*fade_[:,None]
for _ in range(3):W=np.where((reg&~mou)[:,None],W+.35*(G@W-W),W)

nz_=(np.abs(W[:,0])<3.4)&(W[:,2]>135.1)&(W[:,2]<137.9)&(W[:,1]<-12)&~mou
for _ in range(4):W=np.where(nz_[:,None],W+.4*(G@W-W),W)

# his own face: every point of brow, nose, cheeks, jaw and neck goes to the ORIGINAL skin. Only the corners of the smirk, the balls and the lid edges stay out
from stick import stick
ax_=np.abs(W[:,0]);mz_=np.exp(-((np.maximum(ax_-5.8,0)/1.6)**2+(np.maximum(np.abs(W[:,2]-132.4)-2.0,0)/1.0)**2))*(W[:,1]<-7)
K_=(~ball)*(1-np.where(eyeR,np.array([1,1,1,1,.75,.35,0,0,0,0])[np.clip(row,0,9)]*(row>=0),0))*(1-mz_)*sm((147.6-W[:,2])/1.2)*sm((3.5-W[:,1])/3)*(W[:,2]>123)*~isear*np.where(ax_>9.6,sm((-3.6-W[:,1])/1.6),1);chin_=sm((129.6-W[:,2])/2)*(W[:,1]<-6)*sm((6.5-ax_)/2);K_=K_*(1-chin_)      # the point of the old chin is not on the sheet, his chin is round
W=stick(W,F,OV,HS,K_,rounds=9,even=2)
for _ in range(2):W=W+.25*(K_>.3)[:,None]*(G@W-W)
W=stick(W,F,OV,HS,K_,rounds=3,even=1)
# even cheeks and a round chin: soft over the neighbours, the volume stays
lo_=sm((135.5-W[:,2])/1.5)*sm((-W[:,1]-4)/3)*sm((W[:,2]-125)/.8)*(~nos)*(~(mou&(row>=1)));ch=lo_*sm((130.6-W[:,2])/1.5)
for _ in range(14):W=W+.5*lo_[:,None]*(G@W-W);W=W-.52*(lo_*(1-ch))[:,None]*(G@W-W)
JX=np.array([0,1,2,3,3.6,4.8,6.,7.1,8.2]);JZ=np.array([123.6,123.68,123.88,124.25,124.5,125.15,126.05,127.0,128.2])+UP
for _ in range(4):      # lowest line of the jaw as on the sheet
    q=(np.arange(0,8.3,.4));fc=TN[W[TN][:,:,1].max(1)<-5.8];lz=[]
    for x in q:
        ys=np.arange(-15,-7.5 if x<3 else -6,.3);h=np.concatenate([ray(W,fc,np.c_[0*ys+s_*x+.01,ys,0*ys+122.5],np.tile([0,0,1.],(len(ys),1)),'near') for s_ in(1,-1)]);lz.append(122.5+np.nanmin(h))
    d=np.interp(q,JX,JZ)-np.array(lz);d=np.convolve(np.pad(d,2,'edge'),[.1,.2,.4,.2,.1],'valid');print('jaw',d.round(2)[::4]);W[:,2]+=.8*np.interp(np.abs(W[:,0]),q,d)*sm((131.2-W[:,2])/4)*sm((-W[:,1]-4)/4)
    W=W+.3*ch[:,None]*(G@W-W)
W[:,1]+=mou*(W[:,1]<-9)*sm((132.95-W[:,2])/.3)*.40*sm((5.2-np.abs(W[:,0]))/1.5)
# calm eyes: the upper lid covers the top of the iris
RL=.02;W=W+RL*BJ.sum(0);BJ=BJ*(1-RL)
W=W-[0,0,UP];OV=OV-[0,0,UP];CJ=CJ-[0,0,UP]
np.savez('head.npz',V=W,F=F,wi=wi,ww=ww,bl=BJ,tag=tg,ids=ids,CJ=CJ,RJ=RJ)
P_=lambda *k:OT[np.isin(COMP,k)]
np.savez('old_parts.npz',V=OV,shirt=P_(3),shorts=P_(4),cuff=P_(7,8),hair=P_(2,11,15,17,18,23),goggles=P_(5,6,14,16,19,20,21,22),strap=P_(14,20,21),ribbons=P_(9,10),skin=P_(0,1),face=OT[(COMP==0)&(OV[OT].mean(1)[:,2]>119)])
if __name__=='__main__':
    from mj import out
    C=np.tile([.85,.62,.47],(len(W),1));C[ball]=[1,1,1];out('hd.json',W,F,C);out('hdb.json',W+BJ.sum(0),F,C)
