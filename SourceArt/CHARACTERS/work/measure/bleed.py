# Wrong colors on small texture sizes, and the phone format ASTC (needs astc-encoder-py). Needs grid.py first. Run: HEROES=folder OUT=folder python3 bleed.py C01_Narda
import os
import numpy as np,sys,json
from PIL import Image,ImageDraw
from scipy.ndimage import uniform_filter
import astc_encoder as ae
def lab(x):
    x=np.clip(x,0,1); l=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4); m=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]); X=l@m.T/np.array([.9505,1,1.089]); f=np.where(X>.008856,np.cbrt(X),7.787*X+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
c=sys.argv[1]
H=os.environ['HEROES'].rstrip('/')+'/'
d=np.load(os.path.join(os.environ['OUT'],f'{c}_g.npz')); UV=d['UV'].copy(); UV[...,1]=1-UV[...,1]; img=Image.open(f'{H}characters/{c}/textures/T_{c}_Albedo.png').convert('RGB'); P,T=d['P'],d['T']; ar=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1)
ok=ar>1e-12; UV=UV[ok]; ar=ar[ok]
B=1024; im=np.array(img.resize((B,B),Image.BOX)).astype(float)/255; mk=Image.new('L',(B,B)); dr=ImageDraw.Draw(mk)
for t in UV: dr.polygon([tuple(q*B) for q in t],fill=1)
mk=np.array(mk)>0
res={'c':c}
# colour bleeding on mips: naive box mip vs mip built only from real texels
ct=UV.mean(1); w=ar/ar.sum()
for lv in (2,3,4):
    k=2**lv; g=lambda a: a.reshape(B//k,k,B//k,k,-1).mean((1,3)); lin=im**2.2; naive=g(lin)**(1/2.2); m=g(mk.astype(float)); good=(g(lin*mk[...,None])/np.maximum(m,1e-6))**(1/2.2)
    ij=np.clip((ct*(B//k)).astype(int),0,B//k-1); a=lab(naive[ij[:,1],ij[:,0]]); b=lab(good[ij[:,1],ij[:,0]]); e=np.linalg.norm(a-b,axis=1); v=m[ij[:,1],ij[:,0],0]>0
    e=e[v]; ww=w[v]; o=np.argsort(e); cs=np.cumsum(ww[o])/ww.sum(); res[f'mip{lv}({B//k})']=(round(float((e*ww).sum()/ww.sum()),2),round(float(ww[e>5].sum()/ww.sum()),3))
# neighbour mixing: distance to foreign island within footprint -> compare good mip with true triangle colour
full=lab(im)
for bl in ((5,5),(6,6),(8,8)):
    cf=ae.ASTCConfig(ae.ASTCProfile.LDR_SRGB,*bl,1,60) 
    cx=ae.ASTCContext(cf); rgba=np.dstack([(im*255).round().astype('uint8'),np.full((B,B),255,'uint8')]); I=ae.ASTCImage(ae.ASTCType.U8,B,B,1,rgba.tobytes()); sw=ae.ASTCSwizzle.from_str('RGBA')
    comp=cx.compress(I,sw); out=ae.ASTCImage(ae.ASTCType.U8,B,B,1); cx.decompress(comp,out,sw); q=np.frombuffer(out.data,'uint8').reshape(B,B,4)[...,:3]/255.
    e=np.linalg.norm(lab(q)-full,axis=-1)[mk]; res['astc%dx%d'%bl]=(round(float(e.mean()),2),round(float(np.percentile(e,99)),1),len(comp)//1024)
print(json.dumps(res))
