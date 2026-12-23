from armposes import *
from pic import *
lab=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz')['lab'];T=D['tri'];co=D['co'];l=lab[T[:,0]];A=np.asarray(Image.open('/opt/kalyeah-hero-study/narda/tex/T_C01_Narda_Albedo.png').convert('RGB').resize((1024,1024)))/255.
u=np.concatenate([D['triuv'].mean(1)[:,None],D['triuv']*.6+D['triuv'].mean(1)[:,None]*.4],1)%1;C=A[((1-u[...,1])*1023).astype(int),(u[...,0]*1023).astype(int)].mean(1)
np.save('facecol.npy',C)
c=co[T].mean(1);m=(l==0)|(l==5);F=T[m]
def one(az):
    t=np.array([-.1,.01,.71]);return paint(co,F,C[m],t,az[0],az[1],.2,px=700)
from concurrent.futures import ProcessPoolExecutor as X
if __name__=='__main__':
    print('shirt-ish tris',((l==5)&(C.mean(1)>.45)).sum(),'dark',((l==5)&(C.mean(1)<=.45)).sum())
    with X(4) as x:I=list(x.map(one,[(-90,10),(-20,10),(-150,20),(-60,55),(-90,-50),(180,10)]))
    sheet([I[:3],I[3:]],'look2.png',[['side','front','back 3/4'],['top','below','back']])
    p=REST[IX['lowerarm_r']][:3,3];d=(p-REST[IX['upperarm_r']][:3,3]);d/=np.linalg.norm(d)
    a=np.where(lab==0)[0];h=(co[a]-p)@d;k=abs(h)<.012;q=co[a][k]-p;q=q-(q@d)[:,None]*d;print('elbow pivot offset from the middle of the arm cm',(q.mean(0)*130).round(2),'radius',(np.linalg.norm(q-q.mean(0),axis=1).mean()*130).round(2))
