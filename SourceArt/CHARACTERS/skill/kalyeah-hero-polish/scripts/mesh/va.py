from pvt import *
import sys
l=np.load('lod0.npz');F=l['F'];q=F[:,3]>=0;T=np.r_[F[:,:3],F[q][:,[0,2,3]]];U=np.r_[l['UV'][:,:3],l['UV'][q][:,[0,2,3]]];P=np.r_[l['FP'],l['FP'][q]];V=l['V'];nm=[str(x) for x in np.load('base.npz')['parts']]
im=np.asarray(Image.open(sys.argv[1]).convert('RGB'));H=dict(zip([str(x) for x in np.load('base.npz')['names']],np.load('base.npz')['H']))
def g(a,c,s,ex=(),**k):
    m=~np.isin(P,[nm.index(e) for e in ex]);return view(V,T[m],U[m],im,a,c,s,**k)
if __name__=='__main__':
    h=H['hand_l'];ex=('skirt',)
    sheet([g(0,[0,0,131],26),g(60,[0,-4,131],28),g(0,[0,-3,111],20),g(90,h+[3,-2,-5],20),g(10,h+[3,-2,-5],20),g(-75,h+[3,-2,-5],20),
     g(0,[0,0,75],160),g(180,[0,0,100],70),g(0,[29,0,88],40),g(150,[29,0,88],40),g(0,[13,0,30],60,ex),g(90,[13,0,30],60,ex)],6,'a.png')
