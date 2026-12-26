# top line of the shoulder, front view: sheet, original model, our rest shape. cm from the middle, height in cm
import numpy as np;from PIL import Image
from fit import OV,OT,COMP
B=np.load('body.npz',allow_pickle=True);V,F,FP=B['V'],B['F'],B['FP'];pn=[str(p) for p in B['parts']];tr=lambda F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]]
X=np.arange(8,28,1.)
def top(V,T,lo=90,s=1):
    o=[];P=V[T]*[s,1,1]
    for x in X:
        z=[]
        for a,b in((0,1),(1,2),(2,0)):
            p,q=P[:,a],P[:,b];m=(p[:,0]-x)*(q[:,0]-x)<0;t=(x-p[m,0])/(q[m,0]-p[m,0]);z.append(p[m,2]+(q[m,2]-p[m,2])*t)
        z=np.concatenate(z);z=z[(z<126)&(z>lo)];o.append(z.max() if len(z) else np.nan)
    return np.array(o)
def sheet(cx,x0,x1,flip=1):
    im=np.asarray(Image.open('../../ref/sheet.jpg').convert('RGB')).astype(float);k=2752/2576;sat=im.max(2)-im.min(2);y0,y1=68*k,1350*k;s=166.1/(y1-y0);o=[]
    for sg in(1,-1):
        l=[]
        for x in X:
            c=int(round((cx*k)+sg*x/s));col=sat[:,c-1:c+2].mean(1)>42;r=np.arange(len(col));g=col&(r>400*k)&(r<900*k)     # below the ribbons
            i=np.where(g&np.roll(col,-3)&np.roll(col,-6))[0];l.append((y1-i[0])*s if len(i) else np.nan)
        o.append(l)
    return np.nanmean(o,0),o
f=lambda n,a:print(n.ljust(14),' '.join(f'{v:6.1f}' for v in a))
if __name__=='__main__':
    f('x',X);a,o=sheet(1338,0,0);f('sheet front',a);f('  left',o[0]);f('  right',o[1]);b,o=sheet(2162,0,0);f('sheet back',b)
    f('original',(top(OV,OT)+top(OV,OT,s=-1))/2);f('orig skin',(top(OV,OT[COMP==0])+top(OV,OT[COMP==0],s=-1))/2)
    T=tr(F[np.isin(FP,[pn.index(k) for k in('chest','arm_l','arm_r')])]);f('ours skin',top(V,T));T=tr(F[FP==pn.index('tank')]);f('ours shirt',top(V,T))
