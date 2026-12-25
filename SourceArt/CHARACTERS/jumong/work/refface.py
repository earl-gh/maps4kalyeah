"""the character sheet as a ruler and as paint. Big crop: 1440 x 1080, 47.6 dots a cm, iris height is z 140.5, middle of the face is x 0.
Only the side with the calm mouth corner is read and used for both sides, so the smirk does not come along"""
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
K=47.6;X0=720;Y0=355;Z0=140.5
px=lambda x,z:(X0-K*np.abs(x),Y0-(np.asarray(z)-Z0)*K)
A=np.asarray(Image.open('ref_big.png').convert('RGB')).astype(float)
def poly(P,g=0):
    im=Image.new('L',(1440,1080),0);ImageDraw.Draw(im).polygon([tuple(p) for p in P],fill=1);m=np.asarray(im)>0;return nd.binary_dilation(m,iterations=g) if g else m
EYE=[(303,380),(335,345),(380,318),(430,304),(480,302),(525,318),(552,350),(582,411),(540,408),(470,410),(400,404),(345,392)]
BROW=[(286,300),(300,268),(350,232),(420,205),(500,182),(560,148),(605,126),(630,126),(628,170),(600,215),(540,246),(460,262),(380,268),(320,288)]
OUT_Z=np.array([126.3,127.8,129.05,131.15,133.25,135.35,137.5,140,143,146]);OUT_X=np.array([0.,4.3,6.25,8.4,9.85,10.1,10.2,10.2,10.1,9.9])
outline=lambda z:np.interp(z,OUT_Z,OUT_X)
def clean():
    lum=A.mean(2);bad=poly(EYE,15);brow=poly(BROW,3);yy,xx=np.mgrid[0:1080,0:1440]
    dark=(lum<88)&(yy<330)&~brow&(yy<300);dark=nd.binary_dilation(nd.binary_opening(dark,iterations=2),iterations=17)&~brow;bad|=dark
    bad|=((xx-508)/48.)**2+((yy-722)/44.)**2<1          # the dimple of the smirk
    bad|=(xx<250)|(yy<104)&~brow|poly([(200,60),(430,60),(408,168),(335,205),(292,255),(262,310),(200,330)],2)&~brow
    x=np.abs(xx-X0)/K;z=Z0-(yy-Y0)/K;bad|=x>outline(z)-.8
    # fill from around: far to near
    B=np.where(bad[...,None],0,A);w=(~bad).astype(float);o=np.zeros_like(A);done=np.zeros(A.shape[:2])
    for s in(4,9,20,45,100):
        q=nd.gaussian_filter(w,s);v=np.stack([nd.gaussian_filter(B[...,c],s) for c in range(3)],-1)/np.maximum(q,1e-6)[...,None];k=sm((q-.04)/.25)*(1-done);o+=v*k[...,None];done+=k
    o=np.where(done[...,None]>1e-3,o/np.maximum(done,1e-3)[...,None],A.mean((0,1)));sw=nd.gaussian_filter((~nd.binary_dilation(bad,iterations=5)).astype(float),3)[...,None];return np.where(bad[...,None],o,A*sw+o*(1-sw))
_c=None
def sample(x,z):
    """color of the sheet at a point of the face. In the mouth the line is laid level"""
    global _c
    if _c is None:_c=nd.gaussian_filter(clean(),(.8,.8,0));Image.fromarray(_c.clip(0,255).astype(np.uint8)).save('ref_clean.png')
    m=np.exp(-((np.asarray(z)-132.3)/1.5)**4)*sm((6.5-np.abs(x))/2);z=np.asarray(z)+.0*m*np.clip(np.abs(x)/4.1,0,1.2)**1.5;u,v=px(x,z);return np.stack([nd.map_coordinates(_c[...,c],[v,u],order=1,mode='nearest') for c in range(3)],-1)
if __name__=='__main__':
    sample(np.zeros(1),np.zeros(1)+140);a=np.asarray(Image.open('/root/.claude/uploads/6d95c5b6-ca02-599c-8aab-69b32fedb950/6deac84a-image.jpg').convert('RGB')).astype(int)
    for n,(x,y) in dict(arm=(620,760),arm2=(840,440),arm3=(1190,440),leg=(945,850),leg2=(1090,830),shin=(930,930),hand=(780,590),neck=(400,590),chest=(390,610)).items():x,y=int(x*1.288),int(y*1.288);print(n,np.median(a[y-5:y+5,x-5:x+5].reshape(-1,3),0))
