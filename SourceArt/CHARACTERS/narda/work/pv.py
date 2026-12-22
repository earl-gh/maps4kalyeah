# Quick picture of a pose without Blender: many colored dots with depth. For motion checks only, final pictures use Blender.
from rig import *
from PIL import Image,ImageDraw
_a=np.asarray(Image.open('/opt/kalyeah-hero-study/narda/tex/T_C01_Narda_Albedo.png').convert('RGB').resize((1024,1024)))/255.
def _samp(co,tri,dens,rng):
    A=co[tri];ar=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)/2;n=np.maximum(1,(ar*dens).astype(int));I=np.repeat(np.arange(len(tri)),n);r=rng.random((len(I),2));r[r.sum(1)>1]=1-r[r.sum(1)>1]
    return I,np.c_[1-r.sum(1),r]
_r=np.random.default_rng(1);_I,_B=_samp(D['co'],D['tri'],230000,_r)
if 'triuv' not in D:
    # colors by body part until the texture coordinates are exported
    _dom=np.array(BN)[D['wi'][D['tri'][_I][:,0],0]];_c=np.array([(.25,.42,.18) if x.startswith('skirt') else (.85,.85,.85) if x[:5] in('spine','clavi') else (.2,.15,.12) if x in('head','neck_02') else (.8,.5,.35) for x in _dom])
else:
    _u=(D['triuv'][_I]*_B[...,None]).sum(1)%1;_c=_a[((1-_u[:,1])*1023).astype(int),(_u[:,0]*1023).astype(int)]
_P={}
for k,c in () if 'p_sling_co' not in D else (('sling',(.65,.22,.12)),('stone',(.75,.7,.6)),('pouch',(.45,.3,.2)),('rope',(.85,.85,.85))):
    co,t=D[f'p_{k}_co'],D[f'p_{k}_tri'];I,B=_samp(co,t,160000,_r);_P[k]=(co,t,I,B,int(D[f'p_{k}_b']),np.array(c))
for _k in ("I","B","co","t","k","c"):globals().pop(_k,None)
def draw(p,az=60,w=240,h=280,dist=2.6,z=.5,fov=30,props=('sling','pouch','rope'),cx=None,elev=.12,extra=None,skirt=None):
    V=lbs(p);T=D['tri'];X=[];N=[];C=[]
    def add(V,T,I,B,c):
        A=V[T];n=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;X.append((A[I]*B[...,None]).sum(1));N.append(n[I]);C.append(np.broadcast_to(c,(len(I),3)))
    add(V,T,_I,_B,_c)
    for k in [k for k in props if k in _P]:
        co,t,I,B,b,c=_P[k];M=p.W[b]@RINV[b];add(co@M[:3,:3].T+M[:3,3],t,I,B,c)
    if extra is not None:X.append(extra[0]);N.append(np.tile([0,0,1.],(len(extra[0]),1)));C.append(extra[1])
    X=np.concatenate(X);N=np.concatenate(N);C=np.concatenate(C)
    a=np.radians(az);t=np.array([p.pos('pelvis')[0] if cx is None else cx[0],p.pos('pelvis')[1] if cx is None else cx[1],z]);d=np.array([np.sin(a),-np.cos(a),elev]);cam=t+d*dist
    f=-d/np.linalg.norm(d);r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f);k=h/2/np.tan(np.radians(fov)/2)
    im=np.zeros((h,w,3));yy,xx=np.mgrid[0:h,0:w];ry=f+((xx-w/2)/k)[...,None]*r+((h/2-yy)/k)[...,None]*u;g=ry[...,2]<0;im[:]=(.62,.68,.76);tt=np.where(g,-cam[2]/np.where(g,ry[...,2],-1),0);G=cam+tt[...,None]*ry
    chk=((np.floor(G[...,0]*5)+np.floor(G[...,1]*5))%2)*.05;im[g]=(.5+chk[g])[:,None]
    def proj(X):
        q=X-cam;dz=q@f;return ((q@r)/dz*k+w/2).astype(int),(h/2-(q@u)/dz*k).astype(int),dz
    S=X.copy();S[:,:2]+=S[:,2:]*np.array([.35,.25]);S[:,2]=0;x,y,_=proj(S);o=(x>=0)&(x<w)&(y>=0)&(y<h);sh=np.zeros((h,w),bool);sh[y[o],x[o]]=1;im[sh&g]*=.72
    x,y,dz=proj(X);o=(x>=0)&(x<w)&(y>=0)&(y<h);x,y,dz=x[o],y[o],dz[o];L=np.array([.4,-.5,.75]);L/=np.linalg.norm(L);n=N[o];n=n*np.where((n@f)>0,-1,1)[:,None];s=.45+.6*np.clip(n@L,0,1);i=np.argsort(-dz);im[y[i],x[i]]=(C[o]*s[:,None]).clip(0,1)[i]
    return im
def sheet(rows,out,labels=None):
    H=[np.concatenate(r,1) for r in rows];W=max(h.shape[1] for h in H);H=[np.pad(h,((0,0),(0,W-h.shape[1]),(0,0))) for h in H];im=Image.fromarray((np.concatenate(H)*255).astype('uint8'));d=ImageDraw.Draw(im);y=0
    for i,h in enumerate(H):
        if labels:d.text((4,y+3),labels[i],fill=(255,255,0))
        y+=h.shape[0]
    im.save('/opt/kalyeah-hero-study/narda/out/'+out,quality=88)
def strip(P,az=60,k=8,**kw):return [draw(P[int(i)],az,**kw) for i in np.linspace(0,len(P)-1,k).round()]
