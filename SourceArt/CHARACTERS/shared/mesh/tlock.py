import numpy as np,locks
from PIL import Image,ImageDraw
from scipy.spatial import cKDTree
b=np.load('base.npz');nm=[str(x) for x in b['parts']];d=np.load('tee.npz');X=d['X'];F=d['F'];n=np.cross(X[F[:,2]]-X[F[:,0]],X[F[:,3]]-X[F[:,1]]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;c=X[F].mean(1);n*=np.sign((n[:,:2]*(c[:,:2]-[0,-1.6])).sum(1).mean());tr=cKDTree(c)
def sdf(p):e,i=tr.query(p,k=5);return ((p[:,None]-c[i])*n[i]).sum(2).mean(1),n[i].mean(1)
V,Fl,P,L,g=locks.build(sdf);print(len(V),len(Fl),L.max()+1,V.min(0).round(1),V.max(0).round(1),'in shirt',(sdf(V)[0][V[:,2]<118]<0).sum())
P_=[];of=0;VV=[];FF=[];CC=[]
def add(v,f,col):
    global of
    VV.append(v);[FF.append([a+of for a in q if a>=0]) or CC.append(col if not callable(col) else 0) for q in f];of+=len(v)
o=b['V']
for k,col in(('head',(225,180,150)),('band',(235,235,235)),('leg',(9,9,9))):
    if k=='leg':continue
    i=b['FP']==nm.index(k);f=b['F'][i];VV.append(o);FF+=[[a+of for a in q if a>=0] for q in f];CC+=[col]*len(f);of+=len(o)
i=(b['FP']==nm.index('hair'))
cf=np.array([o[[a for a in q if a>=0]].mean(0) for q in b['F']]);kf=i&(cf[:,1]<locks.bandy(cf[:,2])-2.)&(cf[:,2]>116)&(np.abs(cf[:,0])<12.5)
VV.append(o);FF+=[[a+of for a in q if a>=0] for q in b['F'][kf]];CC+=[(150,90,60)]*kf.sum();of+=len(o)
VV.append(X);FF+=[[a+of for a in q] for q in F];CC+=[(210,210,215)]*len(F);of+=len(X)
rg=np.random.default_rng(0);VV.append(V);FF+=[[a+of for a in q] for q in Fl];CC+=[tuple((np.array([120,82,60])*(.75+.5*((l*7)%5)/5)).astype(int)) for l in L]
A=np.concatenate(VV);ims=[]
for a in(0,50,90,140,180,-90):
    t=np.radians(a);r=np.array([np.cos(t),np.sin(t),0]);f=np.array([np.sin(t),-np.cos(t),0]);im=Image.new('RGB',(700,700),(120,125,130));dr=ImageDraw.Draw(im);X2=np.c_[350+A@r*12,(152-A[:,2])*12];D=A@f
    fd=np.array([D[q].mean() for q in FF])
    for j in np.argsort(fd):
        q=FF[j]
        if A[q,2].min()<92:continue
        m=np.cross(A[q[1]]-A[q[0]],A[q[2]]-A[q[0]]);m=m/(np.linalg.norm(m)+1e-9);s=.45+.55*abs(m@(r*.4+f*.45+np.array([0,0,.65])));dr.polygon([tuple(X2[k]) for k in q],fill=tuple(int(x*s) for x in CC[j]))
    ims.append(im)
I=Image.new('RGB',(2100,1400));[I.paste(m,(700*(k%3),700*(k//3))) for k,m in enumerate(ims)];I.save('tl.png')
