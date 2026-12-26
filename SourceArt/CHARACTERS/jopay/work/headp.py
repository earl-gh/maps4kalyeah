"""Jopay's head. The clean rows (rings round eyes and mouth, ears) come from the shared head, already laid on the traced sheet of hero 3. They move onto the traced lines of Jopay's sheet and take the depth of the ORIGINAL face"""
import sys
from fit import *
from stick import stick
from scipy.interpolate import RBFInterpolator
import tracep as T
sys.path.insert(0,'../ing');import importlib.util as iu
sp_=iu.spec_from_file_location('trace_i','../ing/trace.py');TI=iu.module_from_spec(sp_);sp_.loader.exec_module(TI);TI.SMILE=0.
HI=dict(np.load('../ing/head.npz',allow_pickle=True));tag=np.array([str(t) for t in HI['tag']]);R=TI.rows();F=HI['F'];tri_=lambda F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]];TF=tri_(F)
V0=HI['V']+TI.face(HI);ball=np.char.startswith(tag,'ball');eye=np.char.startswith(tag,'eye');mou=tag=='mouth';G=nbr(F,len(V0));CI=HI['CJ'].astype(float);RI=float(HI['RJ'])
SK=OT[(COMP==0)&(OV[OT].mean(1)[:,2]>113)&(np.abs(OV[OT].mean(1)[:,0])<19)];OY=lambda x,z:np.nanmean([ray(OV,SK,np.array([[a+.01,-45.,z]]),np.array([[0,1.,0]]),'near')[0]-45 for a in(x,-x)])
IY=lambda x,z:ray(V0,TF[~ball[TF].any(1)],np.array([[x+.01,-45.,z]]),np.array([[0,1.,0]]),'near')[0]-45
A=[];B=[]
def pair(pi,pj_,both=True):      # dots of sheet 3, dots of sheet 4: depth from both skins
    y=-13.
    for _ in range(4):a=TI.un(np.array(pi,float),y);n=IY(a[0],a[2]);y=n if np.isfinite(n) else y
    w=-13.
    for _ in range(4):b=T.un(np.array(pj_,float),w);n=OY(b[0],b[2]);w=n if np.isfinite(n) else w
    A.append(np.array([a[0],y,a[2]]));B.append(np.array([b[0],w,b[2]]))
for q in 'lr':
    for k in(0,1):
        for p,j in zip(TI.curve(TI.BROW[q][k],6),T.curve(T.BROW[q][k],6)):pair(p,j)
for p,j in zip(TI.curve([(516,722),(620,735),(737,738),(850,728),(958,718)],7),T.curve(T.LIPU,7)):pair(p,j)
for p,j in(((719,540),T.NOSE['tip']),((607,560),(585,612)),((831,560),(851,612)),((719,620),T.NOSE['low']),((719,420),(716,430)),((719,300),(716,300)),((719,812),(717,885)),((719,900),(717,985)),((400,560),(400,620)),((1040,560),(1040,620)),((400,700),(380,760)),((1040,700),(1050,760)),((450,820),(460,890)),((990,820),(980,890))):pair(p,j)
# outline of cheeks and jaw: the point that lies furthest out, on both heads
def rim(V,m,pj,C):
    p=pj(V);tn=np.gradient(C,axis=0);tn/=np.linalg.norm(tn,axis=1)[:,None];nn=np.c_[-tn[:,1],tn[:,0]];nn*=np.sign(((C-C.mean(0))*nn).sum(1).mean());o=[]
    for a,n,t in zip(C,nn,tn):
        q=p-a;e=np.where(m&(np.abs(q@t)<30),q@n,-1e9);i=e.argmax();o.append((i,e[i]))
    return o
Cj=T.curve(T.JAW,28);Ci=TI.curve(TI.JAW,28);m_=(np.abs(V0[:,0])<11)&(V0[:,1]<3)&(V0[:,2]>121)&~ball;OS=OV[np.unique(SK)];mo=(np.abs(OS[:,0])<13)&(OS[:,1]<4)&(OS[:,2]>124)&((np.abs(OS[:,0])>7.5)|(OS[:,1]<-7))
ro=rim(OS,mo,T.pj,Cj);ri=rim(V0,m_,TI.pj,Ci);yo=np.array([OS[i,1] for i,_ in ro]);yo=(yo+yo[::-1])/2;yo=np.convolve(np.pad(yo,2,'edge'),np.ones(5)/5,'valid')
print('original outline from the sheet, dots:',np.round([e for _,e in ro],0).astype(int).tolist())
for (i,_),j,y in zip(ri,Cj,yo):A.append(V0[i]);B.append(T.un(j,y))
# ears, neck, back
for s in(1,-1):
    for a,b in(((15.1,1.8,136.3),(17.2,4.3,141.6)),((13.5,1.,131.6),(13.5,2.2,136.0)),((13.6,.6,140.1),(14.6,2.6,145.2)),((14.8,2.3,138.6),(16.0,5.9,144.0)),((14.3,2.0,133.6),(14.8,5.0,138.2)),((11.3,-1.5,136),(12.3,-.6,141.2)),((11.3,-2.6,132.6),(11.9,-1.,137.4))):A.append(np.array(a)*[s,1,1]);B.append(np.array(b)*[s,1,1])
nk=[(z,a,b,c) for z,a,b,c in((117.5,-3.3,5.6,5.4),(121,-2.0,9.0,5.0),(124,-1.9,9.2,5.1))]
for (z,f,b,w),(zi,fi,bi,wi_) in zip(nk,((115.6,-5.8,5.6,5.2),(118.6,-5.7,5.5,5.1),(121.4,-5.6,5.2,5.0))):
    A+=[np.array([0,fi,zi]),np.array([0,bi,zi]),np.array([wi_,0,zi]),np.array([-wi_,0,zi])];y=(f+b)/2;B+=[np.array([0,f,z]),np.array([0,b,z]),np.array([w,y,z]),np.array([-w,y,z])]
for z in(130.,138.,144.):
    for x in(0,5.,-5.):A.append(np.array([x,7.5,z]));B.append(np.array([x*1.13,11.5,142.2+(z-137.5)*1.13]))
A=np.array(A);B=np.array(B);k=np.isfinite(A).all(1)&np.isfinite(B).all(1);print('landmarks',k.sum(),'lost',(~k).sum());A,B=A[k],B[k];u=np.unique(np.round(A,1),axis=0,return_index=True)[1];A,B=A[u],B[u]
L0=np.array([0,0,137.5]);L1=np.array([0,1.2,142.2]);aff=lambda V:(V-L0)*[1.14,1.06,1.10]+L1
W=aff(V0)+RBFInterpolator(A,B-aff(A),kernel='thin_plate_spline',smoothing=.15)(V0)
# eyes: ball and lids by their own measure
RJ=RI*1.14;zc=142.32;fy=-12.35;CJ=np.array([6.4*(700+fy+10)/700,0,zc]);CJ[1]=fy+.35+RJ;print('eye front',round(fy,2),'middle',CJ.round(2))
for q,s in(('l',1),('r',-1)):
    m=tag=='ball'+q;W[m]=((V0[m]*[s,1,1]-CI)*RJ/RI+CJ)*[s,1,1]
    m=(tag=='eye'+q);w=np.array([0,.15,.6,1,1,1,1,1,1,1])[np.clip(R,0,9)][m][:,None];p=((V0[m]*[s,1,1]-CI)*[290/251,RJ/RI,1.12]+CJ)*[s,1,1];W[m]=W[m]*(1-w)+p*w
# the skin goes to the ORIGINAL face. Lids, lips, balls and ears stay out
isear=(np.abs(W[:,0])>11.9)&(W[:,1]>-3.5)&(W[:,2]>134.5);nose=(np.abs(W[:,0])<4.8)&(W[:,2]>133.7)&(W[:,2]<140.5)&(W[:,1]<-12)
keep=(~ball)*(1-np.where(eye,np.array([.2,.6,1,1,1])[np.clip(R,0,4)]*(R>=0),0))*np.where(mou,np.array([.5,1,1,1,1,1,1,1])[np.clip(R,0,7)],1)
keep=keep*np.where(mou,1-keep,1);keep[mou&(R>0)]=0;keep=keep*(~isear)*sm((157-W[:,2])/2)*sm((7.5-W[:,1])/3)*sm((W[:,2]-115.5)/1)*np.where(nose,.12,1)
near_mouth=np.exp(-((np.maximum(np.abs(W[:,0])-4.6,0)/1.2)**2+((W[:,2]-133.0)/1.6)**2))*(W[:,1]<-8);keep*=1-.75*near_mouth
for a,b in((6,3),(5,2)):
    W=stick(W,F,OV,SK,keep,rounds=a,even=b)
    for _ in range(3):W=W+.3*((keep>.3)&~nose)[:,None]*(G@W-W)
W=stick(W,F,OV,SK,keep,rounds=4,even=2)
mir_=np.array([-1,1,1]);VS=HI['V'];d,p=cKDTree(VS*mir_).query(VS);g=(d<.45)&~eye&~mou&~ball&~isear;bad_=~g&~eye&~mou&~ball&~isear&(np.abs(W[:,0])<6)&(W[:,2]>133.4)&(W[:,2]<141);print('no partner round the nose',bad_.sum());W[g]=(W[g]+W[p[g]]*mir_)/2
for _ in range(3):W=W+.3*((keep>.05)&~nose)[:,None]*(G@W-W)
# the neck: straight out from its own axis onto the original
import collections;E_=collections.Counter(tuple(sorted((int(a),int(b)))) for f in F for a,b in zip(f[f>=0],np.roll(f[f>=0],-1)));low_=np.zeros(len(V0),bool);low_[[i for e,c in E_.items() if c==1 for i in e]]=True;low_&=V0[:,2]<125
nk_=(V0[:,2]<121.2)&(V0[:,1]>-8.2)&~ball;NS=OT[(COMP==0)&(OV[OT].mean(1)[:,2]<134)&(OV[OT].mean(1)[:,2]>112)&(np.abs(OV[OT].mean(1)[:,0])<12)]
# one smooth tube, both sides averaged: how far the original neck stands from its axis, by height and angle
from scipy.ndimage import gaussian_filter
AX=lambda z:np.interp(z,[116,121,124,127],[4.0,3.6,3.4,3.0]);ZN=np.arange(115.5,128.1,.5);TH=np.radians(np.arange(0,360,10));zz_,tt_=np.meshgrid(ZN,TH,indexing='ij')
o_=np.stack([0*zz_,AX(zz_),zz_],-1).reshape(-1,3);d_=np.stack([np.sin(tt_),-np.cos(tt_),0*zz_],-1).reshape(-1,3);h=ray(OV,NS,o_,d_,'near').reshape(zz_.shape);h=np.where(np.isfinite(h)&(h<10)&(h>3)&(zz_>=120.5),h,np.nan);h=np.nanmean([h,h[:,(-np.arange(36))%36]],0)
for c in range(36):
    k_=np.isfinite(h[:,c]);h[:,c]=np.interp(ZN,ZN[k_],h[k_,c]) if k_.any() else np.nan
for r_ in h:k_=np.isfinite(r_);r_[~k_]=np.interp(np.where(~k_)[0],np.r_[np.where(k_)[0]-36,np.where(k_)[0],np.where(k_)[0]+36],np.tile(r_[k_],3))
h=gaussian_filter(h,[1.5,1.2],mode=['nearest','wrap']);print('neck radius front side back at 117, 121, 124:',[[round(float(h[int((z-115.5)*2),c]),1) for c in(0,9,18)] for z in(117,121,124)])
from scipy.interpolate import RegularGridInterpolator
RG=RegularGridInterpolator((ZN,np.radians(np.arange(0,361,10))),np.c_[h,h[:,0]],bounds_error=False,fill_value=None)
def tube(q):
    z=np.clip(q[:,2],115.5,128);a=np.arctan2(q[:,0],-(q[:,1]-AX(z)))%(2*np.pi);r_=RG(np.c_[z,a]);return np.c_[np.sin(a)*r_,AX(z)-np.cos(a)*r_,q[:,2]]
kn=nk_.astype(float)
for _ in range(2):kn=np.maximum(kn,.6*(G@kn))
kn*=(~ball)*(~mou)*(V0[:,1]>-9.5)
rg=np.where(low_)[0];an_=np.abs(np.degrees(np.arctan2(W[rg,0],-(W[rg,1]-AX(W[rg,2])))));W[rg,2]=np.interp(an_,[0,45,90,135,180],[118.6,120.3,122.9,122.3,121.2])
kn=np.where(nk_&~low_,1,kn)
for _ in range(14):
    W=W+(.5*kn*~low_)[:,None]*(G@W-W);W[nk_]=tube(W[nk_])
tp=sm((V0[:,2]-142.5)/2)*sm((np.abs(V0[:,0])-7.5)/2)*(~eye)*(~ball)*(~isear)
for _ in range(12):W=W+.5*tp[:,None]*(G@W-W)
W[g]=(W[g]+W[p[g]]*mir_)/2
# round the nose the clean left half gives both sides
for _ in range(25):W=np.where(bad_[:,None],W+.5*(G@W-W),W)
HD=dict(V=W,F=F,wi=HI['wi'],ww=HI['ww'],bl=HI['bl']*[1.15,1.14,1.12],tag=HI['tag'],ids=HI['ids'],CJ=CJ,RJ=RJ);np.savez('head0.npz',**HD)
if __name__=='__main__':
    P_=T.face(HD,verbose=0);V2=W+P_;HF=dict(HD);b=T.blink(HD,P_)
    HF['V']=V2;HF['bl']=np.stack([b*(W[:,:1]>0),b*(W[:,:1]<=0)]) if HD['bl'].shape[0]==2 else b[None];np.savez('head.npz',**HF);print('traced step',np.abs(P_).max(0).round(2),'blink',np.abs(b).max(0).round(2));W=V2
    from like import gate
    m=(~ball&~eye);T1=TF[m[TF].all(1)];gate('face',W,T1,OV,SK,lambda p:(p[:,1]<4)&(p[:,2]>127)&(np.abs(p[:,0])<11.5));gate('neck',W,T1,OV,SK,lambda p:(p[:,2]<125)&(p[:,2]>116))
