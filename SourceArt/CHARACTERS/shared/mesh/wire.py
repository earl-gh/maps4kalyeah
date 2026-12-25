# wire pictures of quads: painter's order, closed rings tinted, single triangles red, irregular points marked. wire.view(...)
import numpy as np,sys
from PIL import Image,ImageDraw
sys.path.insert(0,'/home/user/maps4kalyeah/SourceArt/CHARACTERS/work/measure')
from loops import closed_faces
def view(V,F,ang,c,h,W=640,H=640,el=0,tint=True,marks=False,back=False,color=None):
    a=np.radians(ang);e=np.radians(el);r=np.array([np.cos(a),np.sin(a),0]);f=np.array([-np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),-np.sin(e)]);u=np.cross(r,f)
    q=2;P=np.c_[(V-c)@r,(V-c)@u];s=H*q/h;P=np.c_[W*q/2+P[:,0]*s,H*q/2-P[:,1]*s];D=(V-c)@f;im=Image.new('RGB',(W*q,H*q),(255,255,255));dr=ImageDraw.Draw(im);g=closed_faces(F) if tint else np.ones(len(F),bool)
    L=[[i for i in t if i>=0] for t in F];dp=np.array([D[t].mean() for t in L]);N=np.array([np.cross(V[t[1]]-V[t[0]],V[t[2]]-V[t[0]])+(np.cross(V[t[2]]-V[t[0]],V[t[3]]-V[t[0]]) if len(t)>3 else 0) for t in L]);N/=np.linalg.norm(N,axis=1)[:,None]+1e-12;l=-(N@f)
    for i in np.argsort(-dp):
        t=L[i]
        if l[i]<0 and not back:continue
        x=P[t]
        if x[:,0].max()<0 or x[:,0].min()>W*q or x[:,1].max()<0 or x[:,1].min()>H*q:continue
        k=.55+.45*abs(l[i]);b=np.array((205,222,255) if g[i] else (232,232,226)) if color is None else np.array(color[i])
        if len(t)==3:b=np.array((255,120,110))
        dr.polygon([tuple(y) for y in x],fill=tuple((b*k).astype(int)));dr.line([tuple(y) for y in x]+[tuple(x[0])],fill=(20,30,60),width=q)
    return im.resize((W,H),Image.LANCZOS)
def sheet(ims,n,out):
    w,h=ims[0].size;o=Image.new('RGB',(w*n,h*-(-len(ims)//n)),(255,255,255))
    for i,m in enumerate(ims):o.paste(m,(i%n*w,i//n*h))
    o.save(out);print(out,o.size)
