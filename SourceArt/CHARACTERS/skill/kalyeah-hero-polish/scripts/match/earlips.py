"""Narda: ears to the outline of the sheet, mouth to the lips of the sheet. Smooth moves of the finished head, paint and joints stay"""
import json,base64,sys,numpy as np
import os
if os.path.exists('map/nar_mm.json'):os.remove('map/nar_mm.json')      # always start from the lips of the finished head, never from the moved ones
from scipy.interpolate import RBFInterpolator
sys.argv=['x','nar'];src=open('map.py').read();exec(src[:src.index("def parts(f,S):")])
J=json.load(open('map/narda_before.json'));dec=lambda s,t:np.frombuffer(base64.b64decode(s),t);v=dec(J['v'],np.float32).reshape(-1,3).astype(float);nn=dec(J['nn'],np.float32).reshape(-1,3).astype(float);Tr=dec(J['T'],np.uint16).reshape(-1,3).astype(int)
hd=np.array(J['part'],object)=='head';C=Cam(L);p=C.pj(v);o=v.copy();sm=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1))
# ears: the real outline row by row, model against sheet, in a few rounds; the root stays
def edge_(P,t_,s):
    pp=C.pj(P);im=Image.new('L',(1440,1080),0);dr=ImageDraw.Draw(im)
    for t in t_:dr.polygon([tuple(q) for q in pp[t]],fill=1)
    M=(np.asarray(im)>0);M=M if s>0 else M[:,::-1];return np.where(M.any(1),1439-M[:,::-1].argmax(1),0)-720.
for q,s in(('l',1),('r',-1)):
    root=8.9;rd=root*L['K'];ea=hd&(v[:,0]*s>root-1.5)&(v[:,2]>L['ez']-8)&(v[:,2]<L['ez']+2.2);t_=Tr[ea[Tr].all(1)];i=np.where(ea&(v[:,0]*s>root))[0];E=c_(L['EAR'][q],400);k=np.argsort(E[:,1]);R_=np.arange(275,546);so=nd.gaussian_filter1d(np.interp(R_,E[k,1],(E[k,0]-720)*s),6)+(3 if q=='l' else 4);g=np.ones(1080)
    for r_ in range(6):
        P=v.copy();y=C.pj(v)[i,1];w=sm((v[i,0]*s-root)/1.2);P[i,0]=s*(root+(v[i,0]*s-root)*(1-(1-np.interp(y,np.arange(1080),g))*w));mo=edge_(P,t_,s)[R_];h=np.interp(np.arange(1080),R_,((so-rd)/np.maximum(mo-rd,20)).clip(.7,1.3));g=nd.gaussian_filter1d((g*h),14).clip(.62,1.05)
        if r_==5:o[i,0]=P[i,0];print(q,'gap',np.abs(mo-so).mean().round(1),np.abs(mo-so).max().round(1),'factor',g[280:560:40].round(2))
# mouth: the three outlines of the model go to the three of the sheet
A=[];B_=[]
for k,X_ in(('T',T),('U',U),('B',B)):
    a=MM[k][15:-15:18];b=X_[15:-15:18];A.append(a);B_.append(b)
A=np.concatenate(A);d=np.concatenate(B_)-A;d[:,0]=d[:,0].clip(-6,6);d[:,1]=d[:,1].clip(-11,4);ff=RBFInterpolator(A,d,smoothing=60,kernel='thin_plate_spline',degree=1)
m=hd&(v[:,1]<0)&(p[:,0]>470)&(p[:,0]<980)&(p[:,1]>630)&(p[:,1]<880);i=np.where(m)[0]
dd=np.maximum(np.abs(p[i,0]-722)-172,0)/65;dv=np.maximum(np.maximum(688-p[i,1],p[i,1]-806),0)/42;w=1-sm(np.hypot(dd,dv));D=ff(p[i])*w[:,None];D=np.clip(D,-12,12);print('mouth points',len(i),'move of the middle',ff(np.array([[722.,743]])).round(1),'largest',np.abs(D).max(0).round(1))
for (x0,y0,*_),(x1,y1,*_) in zip(HO[1],HO[0]):      # the nostrils with their paint, half a millimetre
    j=np.where(hd&(v[:,1]<-6)&(np.hypot(p[:,0]-x0,p[:,1]-y0)<70))[0];e_=np.exp(-(np.hypot(p[j,0]-x0,p[j,1]-y0)/26)**4);q_=L['K']*700/(700+v[j,1]+10);o[j,0]+=(x1-x0)*e_/q_;o[j,2]-=(y1-y0)*e_/q_
kk=L['K']*700/(700+v[i,1]+10);o[i,0]+=D[:,0]/kk;o[i,2]-=D[:,1]/kk
ch=np.linalg.norm(o-v,axis=1)>1e-6;_,wl=np.unique(v[hd].round(4),axis=0,return_inverse=True);wl=wl.ravel();ix=np.full(len(v),-1);ix[hd]=wl;TH=Tr[hd[Tr].all(1)]
def nrm(P):
    n_=np.cross(P[TH[:,1]]-P[TH[:,0]],P[TH[:,2]]-P[TH[:,0]]);a=np.zeros((wl.max()+1,3));[np.add.at(a,ix[TH[:,k]],n_) for k in range(3)];return a/np.maximum(np.linalg.norm(a,axis=1),1e-9)[:,None]
dn=(nrm(o)-nrm(v))[ix[hd]];n2=nn.copy();n2[hd]+=dn;n2/=np.maximum(np.linalg.norm(n2,axis=1),1e-9)[:,None]
fl=lambda P:np.cross(P[TH[:,1]]-P[TH[:,0]],P[TH[:,2]]-P[TH[:,0]]);print('turned faces',int(((fl(o)*fl(v)).sum(1)<0).sum()),'moved',int(ch.sum()))
enc=lambda a:base64.b64encode(a.astype(np.float32).tobytes()).decode();J['v']=enc(o);J['nn']=enc(n2);json.dump(J,open('../new_nrd/site/narda.json','w'),separators=(',',':'))
M2={k:(q+ff(q)*(1 if k else 1)).tolist() for k,q in MM.items()};json.dump(M2,open('map/nar_mm.json','w'))
