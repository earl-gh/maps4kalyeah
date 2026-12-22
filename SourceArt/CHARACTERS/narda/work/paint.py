# Cleans the painted maps by place on her body, and builds new glasses. Originals stay in src.
from cu import *
from PIL import ImageDraw
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
import os
OUT=S+'tex/';os.makedirs(OUT,exist_ok=True)
lab=np.load('weights.npz')['lab'];T=D['tri'];UV=D['triuv'];co=D['co'];L=lab[T[:,0]];c3=co[T].mean(1)
A=load(S+'src/T_C01_Narda_Albedo.png').copy();H=A.shape[0]
lum=lambda c:c@np.array([.3,.59,.11])
cen=UV.mean(1);tl=lum(A[((1-cen[:,1]%1)*(H-1)).astype(int),((cen[:,0]%1)*(H-1)).astype(int)])
# which triangle owns each texel
im=Image.new('I',(H,H),0);dr=ImageDraw.Draw(im)
for i,u in enumerate(UV):dr.polygon([(x*H-.5,(1-y)*H-.5) for x,y in u],fill=i+1,outline=i+1)
own=np.asarray(im)-1;d,(yy,xx)=distance_transform_edt(own<0,return_indices=True);own=np.where(d<=3,own[yy,xx],-1)
Y,X=np.where(own>=0);t=own[Y,X];u=UV[t];p=np.stack([(X+.5)/H,1-(Y+.5)/H],1)
v0=u[:,1]-u[:,0];v1=u[:,2]-u[:,0];q=p-u[:,0];den=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1];den=np.where(abs(den)<1e-12,1e-12,den);b1=(q[:,0]*v1[:,1]-v1[:,0]*q[:,1])/den;b2=(v0[:,0]*q[:,1]-q[:,0]*v0[:,1])/den
B=np.clip(np.stack([1-b1-b2,b1,b2],1),0,1);B/=B.sum(1,keepdims=True);P=(co[T[t]]*B[...,None]).sum(1);C=A[Y,X];l=lum(C);Lt=L[t]
# ---- old glasses triangles
gl=(L==5)&(abs(c3[:,0])<.1)&(c3[:,2]>.856)&(c3[:,2]<.905)&(c3[:,1]<.0)&(tl>.25)
ed=np.linalg.norm(co[T]-np.roll(co[T],1,1),axis=2).max(1);print('old glasses triangles',gl.sum(),'box',co[T[gl]].reshape(-1,3).min(0).round(3),co[T[gl]].reshape(-1,3).max(0).round(3))
# ---- face: ghost lines and stray strands
hx=[0,.02,.028,.037,.052,.059,.075];hz=[.952,.938,.930,.923,.911,.896,.880]
line=np.interp(abs(P[:,0]),hx,hz)
ell=lambda cx,cz,a,b:((abs(P[:,0])-cx)/a)**2+((P[:,2]-cz)/b)**2<1
zone=(Lt==8)&(P[:,1]<.004)&(P[:,2]>.8635)&(P[:,2]<line-.0015)&~ell(.031,.8895,.0195,.0118)&~ell(.033,.909,.0235,.0085)&(abs(P[:,0])<.072)
skin=(Lt==8)&(P[:,1]<.004)&(P[:,2]>.82)&(P[:,2]<line-.004)&(C[:,0]>.72)&(C[:,1]>.48)&(C[:,1]<.72)&(C[:,2]<.56)&(C[:,0]-C[:,2]>.25)&~ell(.031,.8895,.0205,.0125)&~ell(.033,.909,.0245,.0095)&~((P[:,2]<.857)&(abs(P[:,0])<.028))
s=np.where(skin)[0][::7];z=np.where(zone)[0];kd=cKDTree(P[s]);dd,ii=kd.query(P[z],k=48);ref=np.median(C[s][ii],1)
bad=np.abs(C[z]-ref).max(1)>.05;bk=cKDTree(P[z[bad]]);near=bk.query(P[z],k=1)[0]<.0011
w=np.clip(1.6-bk.query(P[z],k=1)[0]/.0011,0,1);A[Y[z],X[z]]=C[z]*(1-w[:,None])+ref*w[:,None];print('face texels cleaned',near.sum(),'of',len(z));fx=z[near]
# ---- hair: soft strands and one shine band, so it is not one black shape
C=A[Y,X];l=lum(C);h=((Lt==5)|((Lt==8)&(P[:,2]>line-.002))|(Lt==12))&(l<.3)&(P[:,2]>.60);ph=np.arctan2(P[:,0],P[:,1]-.01);
r=np.random.default_rng(4);st=sum(a*np.sin(ph*f+P[:,2]*g+o) for a,f,g,o in((.5,23,14,0),(.3,47,-22,1.7),(.2,83,9,.4)));st=np.clip(.5+.6*st,0,1)
band=np.exp(-((P[:,2]-.955+.03*abs(np.sin(ph)))/.022)**2)+.55*np.exp(-((P[:,2]-.80)/.05)**2);k=(1.12+.55*st*(.35+band))[:,None]
A[Y[h],X[h]]=np.clip(C[h]*k[h]*np.array([1.06,.99,.92])+np.array([.030,.013,.001])*(st[h]*(.3+band[h]))[:,None],0,1)
# ---- under-shorts reach just below the knee, in the skirt's own green, so a raised knee never shows as a skin patch
sk=(Lt==4)&(P[:,2]<.45)&(P[:,2]>.2);gcol=np.median(C[sk],0);lg=(Lt==2);w=np.clip((P[:,2]-.196)/.003,0,1)*lg;hem=np.exp(-((P[:,2]-.201)/.0022)**2)*lg
tone=(.94+.08*np.sin(P[:,2]*420))[:,None];A[Y,X]=A[Y,X]*(1-w[:,None])+(gcol*tone)*w[:,None];A[Y,X]*=(1-.28*hem)[:,None]
# ---- nails
from rig import REST as RS_
nn=0
def fdist(P,sd,f):
    M=RS_[IX[f'{f}_03_{sd}']];v=(P-M[:3,3])@M[:3,:3];return np.sqrt(v[:,0]**2+v[:,2]**2+np.clip(-v[:,1],0,None)**2)
for sd in'lr':
    for f in('thumb','index','middle','ring','pinky'):
        M=RS_[IX[f'{f}_03_{sd}']];arm=np.where(Lt==(15 if sd=='l' else 0))[0];q=(P[arm]-M[:3,3])@M[:3,:3];near=(np.linalg.norm(q[:,[0,2]],axis=1)<.013)&(q[:,1]>0)&(np.argmin([fdist(P[arm],sd,g_) for g_ in('thumb','index','middle','ring','pinky')],0)==('thumb','index','middle','ring','pinky').index(f));ln=np.percentile(q[near,1],99.5) if near.sum()>20 else .02
        m2=RS_[IX[f'{f}_02_{sd}']][:3,:3];hb=RS_[IX['hand_'+sd]][:3,:3]
        # back of the hand points away from the palm; thumb nail faces away from the index finger
        from act import HR
        back=-HR[sd][:,1]
        if f=='thumb':back=M[:3,3]-RS_[IX['index_02_'+sd]][:3,3];back=back+.8*-HR[sd][:,1]*np.linalg.norm(back)
        ax_=M[:3,1];back=back-ax_*(back@ax_);back/=np.linalg.norm(back);sidev=np.cross(ax_,back);r_=P[arm]-M[:3,3];a_=r_@ax_;s_=r_@sidev;b_=r_@back
        rad=max(np.percentile(abs(s_[near]),92),.004);e=((a_-ln*.66)/(ln*.25))**4+(s_/(rad*.58))**4;on=near&(e<1.35)&(b_>0)
        w=.75*np.clip((1.35-e)/.35,0,1)*on;tip=np.clip((a_-ln*.88)/(ln*.05),0,1);col=np.array([.93,.68,.60])*(1-tip[:,None]*.6)+np.array([.97,.86,.80])*tip[:,None]*.6;I=arm;A[Y[I],X[I]]=A[Y[I],X[I]]*(1-w[:,None])+col*w[:,None]
        ring=near&(e>=1.35)&(e<2.3)&(b_>0);A[Y[I[ring]],X[I[ring]]]*=np.array([.86,.78,.76]);nn+=on.sum()
print('nail texels',nn)
# ---- glasses color patch lives where the old glasses were painted
g=np.where(gl)[0];ar=[abs(np.cross(np.r_[u[1]-u[0],0],np.r_[u[2]-u[0],0])[2]) for u in UV[g]];gb=g[int(np.argmax(ar))];gc=cen[gb]%1;gx,gy=int(gc[0]*H),int((1-gc[1])*H);A[gy-4:gy+5,gx-4:gx+5]=(.56,.38,.19);print('gold patch',gx,gy)
sv=lambda a,n:Image.fromarray((a.clip(0,1)*255+.5).astype('uint8')).save(OUT+n)
sv(A,'T_C01_Narda_Albedo.png')
for n,v in(('Normal',(.5,.5,1.)),('AO',None),('MetallicSmoothness',None)):
    i=Image.open(S+f'src/T_C01_Narda_{n}.png');a=np.asarray(i).copy();sc=a.shape[0]/H;y_,x_=(Y[fx]*sc).astype(int),(X[fx]*sc).astype(int)
    if v is not None:a[y_,x_,:3]=(np.array(v)*255).astype('uint8')
    gx_,gy_=int(gx*sc),int(gy*sc);sl=(slice(gy_-3,gy_+4),slice(gx_-3,gx_+4))
    if n=='Normal':a[sl][...,:3]=(128,128,255)
    if n=='AO':
        a[y_,x_]=np.maximum(a[y_,x_],235);a[sl]=255
    if n=='MetallicSmoothness':a[sl][...,:3]=0;a[sl][...,-1:]=140
    Image.fromarray(a).save(OUT+f'T_C01_Narda_{n}.png');print(n,a.shape,i.mode)
# ---- new glasses: two soft rounded frames, a bridge and two arms to the ears
def tube(pts,r,n,closed,flat=1.):
    pts=np.array(pts,float);m=len(pts);V=[];F=[];tg=(np.roll(pts,-1,0)-np.roll(pts,1,0)) if closed else np.gradient(pts,axis=0);tg/=np.linalg.norm(tg,axis=1,keepdims=True)
    for i in range(m):
        a=np.cross(tg[i],[0,1.,0]) if closed or abs(tg[i][1])<.8 else np.cross(tg[i],[0,0,1.]);a/=np.linalg.norm(a);b=np.cross(tg[i],a);V+=[pts[i]+r*(a*np.cos(x)+b*np.sin(x)*flat) for x in np.arange(n)*2*np.pi/n+np.pi/4]
    for i in range(m if closed else m-1):
        for j in range(n):
            a,b,c,d_=i*n+j,i*n+(j+1)%n,((i+1)%m)*n+(j+1)%n,((i+1)%m)*n+j;F+=[(a,b,c),(a,c,d_)]
    return V,F
def glasses(seg,n):
    V=[];F=[]
    def add(v,f):o=len(V);V.extend(v);F.extend([tuple(x+o for x in y) for y in f])
    fz=co[(lab==8)&(abs(co[:,0])<.012)&(abs(co[:,2]-.878)<.006)][:,1].min();y0=fz-.0045
    for s in(-1,1):
        a=np.arange(seg)*2*np.pi/seg+np.pi/seg;ex=.62;x=np.sign(np.cos(a))*abs(np.cos(a))**ex*.0245;zz=np.sign(np.sin(a))*abs(np.sin(a))**ex*.0182
        X=s*.0332+x;Y_=y0+.0165*np.clip((abs(X)-.012)/.05,0,1.2)**1.7;add(*tube(np.c_[X,Y_,.8845+zz],.0016,n,True))
        hx_=s*.0577;hy=y0+.0165*(.0457/.05)**1.7;ear=co[(lab==8)&(co[:,0]*s>.066)&(co[:,2]>.87)&(co[:,2]<.905)];ey=np.percentile(ear[:,1],45)
        side=lambda y,z:max((co[(lab==8)&(abs(co[:,1]-y)<.012)&(abs(co[:,2]-z)<.008)&(abs(co[:,0])<.0725)][:,0]*s).max(),0)+.0022
        ys=np.linspace(hy,ey,5);add(*tube([[hx_,hy,.893]]+[[s*max(abs(hx_)+.001,side(y,.894)),y,.8945] for y in ys[1:]],.0013,n,False))
    add(*tube([[x,y0-.0012+4*x*x,.8895+.0022*(1-(x/.0092)**2)] for x in(-.0092,-.0034,.0034,.0092)],.0015,n,False));return np.array(V),np.array(F)
R={}
for i,(sg,n) in enumerate(((20,5),(12,4),(8,3))):R[f'v{i}'],R[f'f{i}']=glasses(sg,n);print('glasses LOD',i,'tris',len(R[f'f{i}']))
np.savez('mesh.npz',drop=np.where(gl)[0],uv=[(gx+.5)/H,1-(gy+.5)/H],**R)
