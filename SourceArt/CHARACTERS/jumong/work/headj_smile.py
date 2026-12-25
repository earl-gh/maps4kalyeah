# Jumong's head: the clean rows of the template (rings round eyes and mouth, real ears) take the shape of his own face
from fit import *
from PIL import Image
from scipy.interpolate import RBFInterpolator
im=np.asarray(Image.open('../h12/characters/C02_Jumong/textures/T_C02_Jumong_Albedo.png').convert('RGB')).astype(float);UV=Z['uv0'][Z['T0']].mean(1);px=im[np.clip(((1-UV[:,1])*im.shape[0]).astype(int),0,im.shape[0]-1),np.clip((UV[:,0]*im.shape[1]).astype(int),0,im.shape[1]-1)]
c_=OV[OT].mean(1);skin=(px[:,0]-px[:,2]>45)&(px[:,0]>120);HS=OT[(c_[:,2]>117)&(skin|((np.abs(c_[:,0])<8.5)&(c_[:,1]<-9)&(c_[:,2]<147)&(c_[:,2]>126)))]
V,F,wi,ww,ids=part('head');tag=[str(t) for t in BS['htag']];BL=BS['bl'][:,ids];G=nbr(F,len(V))
yo=lambda x,z:(lambda t:-60+np.nanmean(t))(np.array([ray(OV,HS,np.array([[s*x+a,-60.,z+b]]),np.array([[0,1.,0]]),'near')[0] for s in(1,-1) for a in(-.2,.2) for b in(-.2,.2)]))
TN=np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]];yn=lambda x,z:-60+ray(V,TN,np.array([[x,-60.,z]]),np.array([[0,1.,0]]),'near')[0]
# pairs (x,z) on her face, (x,z) on his. Depth is read from both skins
LM=[((6.15,133.05),(8.3,140.4)),((2.42,132.5),(2.95,139.5)),((4.2,134.3),(5.4,141.7)),((4.2,131.7),(5.4,138.6)),((0,129.4),(0,135.6)),((1.75,128.6),(2.15,134.7)),((0,127.9),(0,133.5)),((3.2,126.2),(4.45,132.6)),((0,127.25),(0,132.9)),((0,124.6),(0,130.6)),((0,121.6),(0,127.6)),((0,132.8),(0,139.6)),((0,137),(0,143.4)),((5,137),(6,143.4)),((7.5,128),(9.0,133.5)),((6,124),(7.3,129.6))]
P0=[];P1=[]
for a,b in LM:
    p=np.array([a[0],yn(*a),a[1]]);q=np.array([b[0],yo(*b),b[1]])
    if not np.isfinite(p[1]+q[1]):print('no depth',a,b,p[1],q[1]);continue
    for s in((1,-1) if a[0] else (1,)):P0.append(p*[s,1,1]);P1.append(q*[s,1,1])
# side of the head, ears and neck
ear=[(9.3,-2.2,127.2,9.6,-2.6,134.6),(9.6,-2.4,134.0,10.2,-3.2,142.3),(11.4,1.4,134.6,14.0,1.6,143.4),(10.3,.5,127.5,11.4,-.2,134.4),(0,-4.1,119,0,-5.4,124.2),(0,-3.9,117,0,-5.0,122),(0,-4.7,121,0,-6.4,126),(0,4.8,119,0,5.0,124),(0,4.3,121,0,4.6,126),(0,4.7,125,0,5.3,130.5),(0,8.2,129,0,8.8,135),(0,10.1,133,0,10.8,140.5),(4.1,-1,121,5.2,-1,126),(4.1,-1,119,5.4,-1,124),(4.5,-1,117,5.9,-1,122),(4.9,-1,125,6.1,-1.4,130.4),(9,3.5,131,10.2,3,137.5),(8.5,-5,131,10.2,-6.6,137.5),(0,-12.3,125.95,0,-15.9,131.95)]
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
free=isear|ball|(eyeR&(row>=1))|(mou&(row>=3))|(W[:,2]<121)|((np.abs(W[:,0])<2.6)&(W[:,2]>133.2)&(W[:,2]<135.3)&(W[:,1]>-18.5));free|=(W[:,2]>145.2)|(W[:,1]>1);nos=((np.abs(W[:,0])<2.9)&(W[:,2]>133.0)&(W[:,2]<138.5)&(W[:,1]<-13));free|=nos|mou|((np.abs(W[:,0])<5.6)&(W[:,2]>130)&(W[:,2]<134.4)&(W[:,1]<-12.5))
# press on the old skin in steps; only as far as neighbours agree
for it in range(5):
    q=closest(OV,HS,W,40);d=q-W;n=norm(W);dn=(d*n).sum(1);ok=~free&(np.abs(dn)<1.6)&(np.linalg.norm(d,axis=1)<2.2);x=np.where(ok,dn,0);w=ok.astype(float)
    for _ in range(12):m=G@w;x=np.where(ok,.6*dn+.4*(G@x)/np.maximum(m,.2),(G@x)/np.maximum(m,.2));w=np.maximum(w,(m>0)*.999)
    x*=np.where(isear|ball|(eyeR&(row>=2))|(W[:,1]>2),0,1);x=.5*x+.5*(G@x)
    dr=np.where((mou|nos)[:,None],[0,-1.,0],n);xx=np.where(mou|nos,0,x);ff=(~(mou|nos)).astype(float);xx=np.where(mou|nos,0,(d*[0,-1,0]).sum(1)*ok);kk=(ok&~(mou|nos)).astype(float);
    for _ in range(25):m=G@kk;xx=np.where(ok&~(mou|nos),xx,(G@(xx*(kk>0)))/np.maximum(m,1e-6)*(m>0));kk=np.maximum(kk,(m>0)*.999)
    W=W+np.where((mou|nos)[:,None],np.array([0,-1.,0])*xx[:,None],n*x[:,None])*.8;W=sym(W,PA)
# eyes: balls and lids in their own measure
RN=2.15;RJ=3.35;CN=np.array([4.05,-8.78,133.12]);fy=yo(5.4,140.1);CJ=np.array([5.42,fy+RJ+.05,140.05]);print('eye front',round(float(fy),2))
bl=lambda x,z,c,R:c[1]-np.sqrt(np.maximum(R*R-(x-c[0])**2-(z-c[2])**2,(.42*R)**2))
SX,SZ=5.35/3.73,1.13;ex=lambda p:(lambda x,z:np.c_[x,bl(x,z,CJ,RJ)+1.15*(p[:,1]-bl(p[:,0],p[:,2],CN,RN)),z])(5.62+(p[:,0]-4.285)*SX,140.0+(p[:,2]-132.8)*SZ+(p[:,0]-4.285)*.10)
BJ=np.zeros_like(BL)
for h,q in enumerate('lr'):
    s=[1,1,1] if q=='l' else [-1,1,1];m=tg=='eye'+q;k=np.where(m&(row<=4))[0];p=V[k]*s;e=ex(p)*s;wt=np.array([.12,.55,1,1,1])[row[k]][:,None];
    t=ex(p+BL[h][k]*s)*s;BJ[h][k]=(t-e)*wt;W[k]=W[k]*(1-wt)+e*wt;m=np.where(tg=='ball'+q)[0];W[m]=(V[m]*s-CN)*RJ/RN*s+CJ*s
# the skin round the eyes and the mouth gets even
soft=(~free|(eyeR&(row==1)))&(W[:,1]<-2)&(W[:,2]>127)&~(mou&(row>=1))&~((np.abs(W[:,0])<3)&(W[:,2]>133)&(W[:,2]<137.5))
for _ in range(6):W=W+.35*soft[:,None]*(G@W-W)
W=sym(W,PA)
# his half smile: the left corner a little higher
g=np.exp(-(((np.abs(W[:,0])-4.7)/2.2)**2+((W[:,2]-132.7)/2.0)**2+((W[:,1]+13)/5)**2))*np.sign(W[:,0]);W[:,2]+=g*.30
cm=np.exp(-(((np.abs(W[:,0])-5.2)/1.6)**2+((W[:,2]-132.7)/1.6)**2))*(W[:,1]<-8)*~(mou&(row>=2))*~nos
for _ in range(14):W=W+.5*cm[:,None]*(G@W-W)

np.savez('head.npz',V=W,F=F,wi=wi,ww=ww,bl=BJ,tag=np.array(tag),ids=ids,CJ=CJ,RJ=RJ)
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc_
_,w_=np.unique(np.round(OV,2),axis=0,return_inverse=True);w_=w_.ravel();T_=w_[OT];e_=np.r_[T_[:,:2],T_[:,1:]];COMP=cc_(sp.coo_matrix((np.ones(len(e_)),(e_[:,0],e_[:,1])),(w_.max()+1,)*2))[1][T_[:,0]];sk_=(px[:,0]-px[:,2]>45)&(px[:,0]>110)
shirt=(COMP==0)&(c_[:,2]>63.5)&(c_[:,2]<122.5)&(np.abs(c_[:,0])<19)&(~sk_|((np.abs(c_[:,0])<12.5)&(c_[:,1]<-5)&(c_[:,2]<112)));np.savez('old_parts.npz',V=OV,shirt=OT[shirt],towel=OT[COMP==9],shorts=OT[COMP==8],hair=OT[COMP==10],skin=HS,band=OT[(COMP==0)&(c_[:,2]>139)&~sk_])
if __name__=='__main__':
    from mj import out
    C=np.tile([.85,.62,.47],(len(W),1));C[ball]=[1,1,1];out('hd.json',W,F,C);out('hdb.json',W+BJ.sum(0),F,C);out('hdo.json',OV-[0,0,0],np.c_[OT,-np.ones(len(OT),int)])
