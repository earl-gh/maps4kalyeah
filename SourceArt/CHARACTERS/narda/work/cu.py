# Sharp close-ups without Blender: dense points from the full 2K maps, smooth normals, soft light.
from rig import *
from PIL import Image
S='/opt/kalyeah-hero-study/narda/'
def load(p):return np.asarray(Image.open(p).convert('RGB'))/255.
def close(co,tri,uv,tex,tgt,az,size,px=560,elev=.05,shade=True,mask=None,dens=1.6):
    a=np.radians(az);d=np.array([np.sin(a),-np.cos(a),elev]);d/=np.linalg.norm(d);f=-d;r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f);k=px/size;tgt=np.asarray(tgt,float)
    N=np.zeros_like(co);fn=np.cross(co[tri[:,1]]-co[tri[:,0]],co[tri[:,2]]-co[tri[:,0]])
    for i in range(3):np.add.at(N,tri[:,i],fn)
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    q=(co-tgt);X,Y=q@r,q@u;c=(np.abs(X[tri]).min(1)<size/2)&(np.abs(Y[tri]).min(1)<size/2)
    if mask is not None:c&=mask
    t=tri[c];U=uv[c];A=co[t];n=np.maximum(3,(np.linalg.norm(fn[c],axis=1)/2*k*k*dens*2).astype(int));I=np.repeat(np.arange(len(t)),n);rg=np.random.default_rng(0);b=rg.random((len(I),2));b[b.sum(1)>1]=1-b[b.sum(1)>1];b=np.c_[1-b.sum(1),b]
    P=(A[I]*b[...,None]).sum(1)-tgt;x=(P@r*k+px/2).astype(int);y=(px/2-P@u*k).astype(int);o=(x>=0)&(x<px)&(y>=0)&(y<px);I,b,P,x,y=I[o],b[o],P[o],x[o],y[o]
    uvp=(U[I]*b[...,None]).sum(1)%1;h=tex.shape[0]-1;C=tex[((1-uvp[:,1])*h).astype(int),(uvp[:,0]*h).astype(int)];nn=(N[t][I]*b[...,None]).sum(1);nn*=np.where(nn@f>0,-1,1)[:,None]
    L=np.array([.35,-.6,.7]);L/=np.linalg.norm(L);s=(.55+.5*np.clip(nn@L,0,1)) if shade else 1;C=(C*np.reshape(s,(-1,1)) if shade else C).clip(0,1)
    im=np.full((px,px,3),.55);i=np.argsort(-(P@f));im[y[i],x[i]]=C[i];return im
def save(rows,out):Image.fromarray((np.concatenate([np.concatenate(r,1) for r in rows])*255).astype('uint8')).save(S+'out/'+out,quality=90)
VIEW=[((0,-.07,.88),0,.23),((0,-.07,.88),45,.23),((0,-.02,.87),90,.28),((0,0,.85),180,.38),((-.215,-.05,.47),-60,.15),((.215,-.05,.47),60,.15)]
if __name__=='__main__':
    import sys;t=load(sys.argv[2] if len(sys.argv)>2 else S+'src/T_C01_Narda_Albedo.png');v=[close(D['co'],D['tri'],D['triuv'],t,*x) for x in VIEW];save([v[:3],v[3:]],sys.argv[1])
