"""the character sheet as a ruler and as paint. Big crop: 1440 x 1080, 47.6 dots a cm, iris height is z 137.46, middle of the face is x 0.
Only the side with the calm mouth corner is read and used for both sides, so the smirk does not come along"""
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
K=47.6;X0=720;Y0=355;Z0=137.46
px=lambda x,z:(X0-K*np.abs(x),Y0-(np.asarray(z)-Z0)*K)
A=np.asarray(Image.open('ref_big.png').convert('RGB')).astype(float)
def poly(P,g=0):
    im=Image.new('L',(1440,1080),0);ImageDraw.Draw(im).polygon([tuple(p) for p in P],fill=1);m=np.asarray(im)>0;return nd.binary_dilation(m,iterations=g) if g else m
EYE=[(292,345),(320,310),(380,285),(440,276),(500,290),(545,325),(596,412),(540,424),(470,430),(400,420),(340,395)]
BANG=[(0,0),(720,0),(720,120),(690,160),(585,325),(560,300),(640,120),(610,40),(470,140),(260,275),(200,400),(0,420)]
BROW=[(380,130),(480,135),(570,165),(640,195),(630,270),(560,260),(480,225),(380,205)]
MOUTH=[(455,685),(530,684),(640,668),(720,664),(720,792),(640,792),(560,772),(480,752)]
OUT_Z=np.array([123.9,124.7,126,128.1,130.2,131.5,146]);OUT_X=np.array([.6,3.4,6.1,8.2,9.45,9.65,9.65])
outline=lambda z:np.interp(z,OUT_Z,OUT_X)
def clean():
    yy,xx=np.mgrid[0:1080,0:1440];bad=((yy<345)&(xx>545))|poly(EYE,13)|poly(BANG,9)|poly(BROW,9)|poly(MOUTH,7)|(yy<150)|(xx>740);bad|=((xx-480)/62.)**2+((yy-712)/60.)**2<1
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
    u,v=px(x,z);return np.stack([nd.map_coordinates(_c[...,c],[v,u],order=1,mode='nearest') for c in range(3)],-1)
if __name__=='__main__':
    print(sample(np.array([0,3,6,8,0,0]),np.array([139,132,133,131,127,135.8])).round())
