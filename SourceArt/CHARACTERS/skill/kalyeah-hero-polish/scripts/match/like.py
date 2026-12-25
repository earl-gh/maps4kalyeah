"""likeness gate: how far is the new model from the ORIGINAL surface, part by part, in cm, and do both outlines agree"""
import sys,json,numpy as np
from scipy.spatial import cKDTree
def samp(V,T,n=60000,seed=1):
    r=np.random.default_rng(seed);a=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1);i=r.choice(len(T),n,p=a/a.sum());u=r.random((n,2));u=np.where(u.sum(1,keepdims=True)>1,1-u,u);A,B,C=V[T[i,0]],V[T[i,1]],V[T[i,2]];return A+(B-A)*u[:,:1]+(C-A)*u[:,1:]
def gate(name,NV,NT,OV,OT,box=None,lim=(.45,1.2)):
    a=samp(NV,NT);b=samp(OV,OT,300000)
    if box is not None:a=a[box(a)]
    if len(a)<50:return
    d=cKDTree(b).query(a)[0];m,p=d.mean(),np.percentile(d,95);w=a[d>max(p,.4)];print(f"{name:10} mean {m:.2f}  95% {p:.2f}  worst {d.max():.2f} at {np.round(a[d.argmax()],0)}  {'ok' if m<lim[0] and p<lim[1] else 'TOO FAR'}");return m
def outline(NV,NT,OV,OT,axis,res=.5):
    from PIL import Image,ImageDraw
    k=[i for i in(0,1,2) if i!=axis];o=[]
    for V,T in((NV,NT),(OV,OT)):
        im=Image.new('1',(400,400));d=ImageDraw.Draw(im)
        for t in V[T][:,:,k]:d.polygon([(200+q[0]/res,380-q[1]/res) for q in t],fill=1)
        o.append(np.asarray(im))
    return (o[0]&o[1]).sum()/(o[0]|o[1]).sum()
