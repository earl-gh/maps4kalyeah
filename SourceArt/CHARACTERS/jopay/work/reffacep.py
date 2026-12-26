"""the character sheet of Jopay as a ruler and as paint. Big crop: 1440 x 1080, 47.6 dots a cm, iris height is z 142.2, middle of the face is x 0.
Only the left side of the face is read (the fringe hides the other one) and used for both sides. Brow, eye, lips and the smile fold go out and are filled from the skin around them"""
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
K=47.6;X0=717;Y0=355;Z0=142.2
px=lambda x,z:(X0+K*np.abs(x),Y0-(np.asarray(z)-Z0)*K)
A=np.asarray(Image.open('ref_big.png').convert('RGB')).astype(float)
def poly(P,g=0):
    im=Image.new('L',(1440,1080),0);ImageDraw.Draw(im).polygon([tuple(p) for p in P],fill=1);m=np.asarray(im)>0;return nd.binary_dilation(m,iterations=g) if g else m
EYE=[(860,430),(872,390),(905,345),(945,305),(1000,278),(1060,268),(1120,268),(1180,278),(1235,305),(1240,330),(1200,360),(1170,395),(1120,425),(1050,438),(950,440)]
BROW=[(832,205),(860,160),(890,128),(960,108),(1060,92),(1110,92),(1190,115),(1250,160),(1262,190),(1200,175),(1130,160),(1060,175),(960,215),(870,240)]
FRINGE=[(860,130),(905,60),(960,0),(1050,0),(940,75),(880,128)]
MOUTH=[(470,770),(620,750),(760,745),(880,745),(940,690),(1010,700),(1015,770),(950,800),(860,845),(720,865),(560,840),(470,820)]
OUT_Z=np.array([126.4,126.7,127.2,128.1,129.,129.8,130.6,131.6,132.6,133.8,135.,136.2,137.5,140.4,150.]);OUT_X=np.array([.3,1.7,3.4,5.1,6.3,7.6,8.9,9.9,10.7,11.3,11.7,11.95,12.1,12.2,11.6])
outline=lambda z:np.interp(z,OUT_Z,OUT_X)
def clean():
    yy,xx=np.mgrid[0:1080,0:1440];bad=poly(EYE,10)|poly(FRINGE,16)|poly(BROW,10)|poly(MOUTH,8)|(xx<660)|((yy<230)&(xx<760));bad|=((xx-716)/34.)**2+((yy-575)/30.)**2<1
    x=np.abs(xx-X0)/K;z=Z0-(yy-Y0)/K;bad|=x>outline(z)-.7
    B=np.where(bad[...,None],0,A);w=(~bad).astype(float);o=np.zeros_like(A);done=np.zeros(A.shape[:2])
    for s in(4,9,20,45,100):
        q=nd.gaussian_filter(w,s);v=np.stack([nd.gaussian_filter(B[...,c],s) for c in range(3)],-1)/np.maximum(q,1e-6)[...,None];k=sm((q-.04)/.25)*(1-done);o+=v*k[...,None];done+=k
    o=np.where(done[...,None]>1e-3,o/np.maximum(done,1e-3)[...,None],A.mean((0,1)));sw=nd.gaussian_filter((~nd.binary_dilation(bad,iterations=5)).astype(float),3)[...,None];return np.where(bad[...,None],o,A*sw+o*(1-sw))
_c=None
def sample(x,z):
    """color of the sheet at a point of the face"""
    global _c
    if _c is None:_c=nd.gaussian_filter(clean(),(1.2,1.2,0));Image.fromarray(_c.clip(0,255).astype(np.uint8)).save('t/ref_clean.png')
    u,v=px(x,z);return np.stack([nd.map_coordinates(_c[...,c],[v,u],order=1,mode='nearest') for c in range(3)],-1)
if __name__=='__main__':print(sample(np.array([0,3,6,8,11,0]),np.array([144,137,136,132,138,129.5])).round())
