# a closed craft pouch for the waist rope: canvas bag, leather foot, drawn shut with a cord. No sign of what is inside
from geo import *
from PIL import Image
from scipy import ndimage as nd
S=149.68;M=np.load('../nrd/m.npz');B=np.load('base.npz');nm=[str(x) for x in B['parts']];rp=M['rope_v']*S;SH=B['F'][B['FP']==nm.index('shirt')];ST=np.r_[SH[:,:3],SH[SH[:,3]>=0][:,[0,2,3]]];cR=np.array([0,-1.6,0]);aR=np.arctan2(rp[:,0],-(rp[:,1]+1.6));gA=np.linspace(-np.pi,np.pi,73);rr_=np.hypot(rp[:,0],rp[:,1]+1.6);gW=[];gI=[]
for g in gA:
    k=np.abs((aR-g+np.pi)%(2*np.pi)-np.pi)<.10;r0=np.percentile(rr_[k],12);zz=np.median(rp[k&(rr_<r0+1.6),2]);dr=np.array([np.sin(g),-np.cos(g),0]);w_=[80-ray(B['V'],ST,(cR+[0,0,zz+e]+dr*80)[None],-dr[None],'near')[0] for e in(-.7,0,.7)];w_=[x for x in w_ if np.isfinite(x)];gW.append(max(w_) if w_ else 0);gI.append(r0)
gS=np.array(gW)-.22-np.array(gI);gS=np.max([np.roll(gS[:-1],k) for k in(-2,-1,0,1,2)],0);gS=np.convolve(np.r_[gS[-3:],gS,gS[:3]],np.ones(7)/7,'valid');gS=np.r_[gS,gS[0]];print('rope let out by',gS.min().round(2),'to',gS.max().round(2),'cm');mv_=np.interp(aR,gA,gS);rp=rp+np.c_[np.sin(aR),-np.cos(aR),0*aR]*mv_[:,None];np.savez('rope.npz',V=rp);ANG=np.radians(-46)   # from the front, minus is her right side, so this is the front right of the waist
o=np.array([np.sin(ANG),-np.cos(ANG),0]);t=np.array([-o[1],o[0],0]);c0=np.array([.3,-1.5,0]);q=rp-c0;m=(np.abs(q@t)<1.5)&(q@o>0);RP=rp[m].mean(0);ro=(q[m]@o).max();print('rope there',RP.round(1),'out',ro.round(1))
sk=B['V'][np.isin(B['VP'],[nm.index('skirt'),nm.index('shirt')])]-c0
def wall(z):
    k=(np.abs(sk@t)<4.5)&(np.abs(sk[:,2]-z)<2.2)&(sk@o>0);return (sk[k]@o).max() if k.any() else 0
zt=RP[2]-1.0;V=[];F=[];UV=[];n=16
PS=.86
# profile: height under the neck, half width, half depth, pleats
PF=[(-10.4,1.6,.9,0),(-9.9,3.0,1.8,0),(-8.4,4.1,2.6,0),(-5.9,4.35,2.85,.02),(-3.3,3.6,2.35,.05),(-1.3,2.1,1.5,.10),(-.2,1.15,1.0,.12),(.35,1.1,.95,.12),(1.3,1.75,1.35,.22),(2.1,2.15,1.6,.26),(1.75,1.3,.95,.2),(1.0,.45,.35,.0)];PF=[(h*PS,w*PS,d*PS,q) for h,w,d,q in PF]
out=max(ro+.2,max(wall(zt+h)-(-0)+d*.92-0 for h,w,d,_ in PF[1:6])) ;print('walls',[round(wall(zt+h),1) for h,*_ in PF],'middle of the bag at',round(out,2))
def P(a,h,w,d,pl):
    k=1+pl*np.cos(a*8);return c0+[0,0,zt+h]+t*w*k*np.sin(a)+o*(out+0+d*k*np.cos(a)*(1 if np.cos(a)>0 else .8))
ln=0;pv=None
for r,(h,w,d,pl) in enumerate(PF):
    if pv is not None:ln+=np.hypot(h-pv[0],w-pv[1])
    pv=(h,w)
    for i in range(n+1):V.append(P(2*np.pi*i/n+np.pi,h,w,d,pl));UV.append([.02+.62*i/n,ln])
ln=max(u[1] for u in UV)
for u in UV:u[1]=.03+.94*u[1]/ln
for r in range(len(PF)-1):
    for i in range(n):F.append([r*(n+1)+i,(r+1)*(n+1)+i,(r+1)*(n+1)+i+1,r*(n+1)+i+1])
b=len(V)
for h,r in((PF[0][0]-.15,0),(PF[-1][0]-.1,len(PF)-1)):
    V.append(c0+[0,0,zt+h]+o*out);UV.append([.33,.02 if r==0 else .97]);j=len(V)-1
    for i in range(0,n,2):F.append([j,r*(n+1)+i,r*(n+1)+i+1,r*(n+1)+i+2] if r==0 else [j,r*(n+1)+i+2,r*(n+1)+i+1,r*(n+1)+i])
def cord(pts,r=.22,R_=5,closed=False):
    b=len(V);k=len(pts);pts=np.array(pts);s=0;up=np.array([.13,.07,1.]) if closed or abs(nz(pts[-1]-pts[0])[2])<.6 else t*1.
    for i in range(k):
        d=nz(pts[(i+1)%k]-pts[i-1]) if closed else nz(pts[min(i+1,k-1)]-pts[max(i-1,0)]);u=nz(np.cross(d,up));v=np.cross(d,u);s+=np.linalg.norm(pts[i]-pts[i-1]) if i else 0
        for j in range(R_+1):a=2*np.pi*j/R_;V.append(pts[i]+(u*np.cos(a)+v*np.sin(a))*r);UV.append([.70+.10*j/R_,.02+(s*.06)%.9 if not closed else .02+.9*i/k])
    for i in range(k if closed else k-1):
        for j in range(R_):F.append([b+i*(R_+1)+j,b+i*(R_+1)+j+1,b+((i+1)%k)*(R_+1)+j+1,b+((i+1)%k)*(R_+1)+j])
nk=lambda a,g=0:P(a,.08,1.32*PS,1.18*PS,.04)+[0,0,g]
cord([nk(a) for a in np.linspace(0,2*np.pi,12,False)],closed=True);cord([nk(a,.3) for a in np.linspace(0,2*np.pi,12,False)],r=.18,closed=True)
# knot in front and two short ends
f=nk(0.);cord([f+t*-.5,f+o*.35+[0,0,.15],f+t*.5],r=.30)
for s_,l in((1,3.4),(-1,2.6)):cord([f+o*.25,f+o*.55+t*s_*.5+[0,0,-l*.35],f+o*.75+t*s_*.8+[0,0,-l*.8],f+o*.8+t*s_*.85+[0,0,-l]],r=.15);e=f+o*.8+t*s_*.85+[0,0,-l];cord([e+[0,0,.12],e+[0,0,-.2],e+[0,0,-.5]],r=.24)
# two loops hold it on the waist rope
rz=RP[2]
for s_ in(1.0,-1.0):
    bk=c0+[0,0,zt+.2]+t*s_+o*(out-.6);ot=c0+[0,0,rz]+t*s_+o*(ro+.42);inn=c0+[0,0,rz]+t*s_+o*(ro-1.35);cord([bk,ot+[0,0,-.5],ot+[0,0,.35],(ot+inn)/2+[0,0,1.15],inn+[0,0,.2]],r=.27)
V=np.array(V);F=np.array(F);UV=np.array(UV);c=V[F].mean(1);print('pouch points',len(V),'triangles',2*len(F),'from',V.min(0).round(1),'to',V.max(0).round(1));PIV=c0+[0,0,rz]+o*ro
nn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]);cc=c0+[0,0,zt-5]+o*out;g=((c-cc)*nn).sum(1)[:16*5];F[:16*(len(PF)-1)+16]=F[:16*(len(PF)-1)+16][:,::-1] if g.mean()<0 else F[:16*(len(PF)-1)+16]
np.savez('pouch.npz',V=V,F=F,UV=UV,piv=PIV,ang=ANG)
# picture 512: canvas, leather foot with stitches, cord
R=512;rng=np.random.default_rng(5);Y,X=np.mgrid[0:R,0:R];u=(X+.5)/R;v=1-(Y+.5)/R;g=nd.gaussian_filter(rng.random((R,R)),14);g=(g-g.mean())/g.std();f=nd.gaussian_filter(rng.random((R,R)),(.6,2));f=(f-f.mean())/f.std()
wv=(np.sin(u*2*np.pi*150)*.5+np.sin(v*2*np.pi*130)*.5);im=np.array([168,132,88.])*(1+.05*g+.035*f+.045*wv)[...,None]
le=v<.40;edge=.40+.0*u;L=np.array([104,66,40.])*(1+.09*g+.03*f)[...,None];k=sm((edge-v)/.004)[...,None];im=im*(1-k)+L*k
st=(np.abs(v-(edge-.022))<.0045)&((u*44)%1<.58);im[st]=[214,188,140];im*=(1-.35*np.exp(-((v-edge-.004)/.008)**2))[...,None]
# dark toward the neck and inside of the mouth
im*=(1-.45*np.exp(-((v-.715)/.035)**2)-.55*sm((v-.90)/.06))[...,None]
cz=u>.68;ph=((u-.70)/.10*1+v*26)%1;s_=np.abs(np.sin(np.pi*ph*2));im[cz]=(np.array([128,88,50.])*(.55+.5*s_)[...,None])[cz]
Image.fromarray(im.clip(0,255).astype(np.uint8)).save('pouch.png')
