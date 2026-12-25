# her lower legs take the form of the child leg: calf, shin, Achilles, ankle bones, knee. Same points, same faces, same places in the picture sheet
from geo import *
import json
W_='/opt/kalyeah-hero-study/narda/work/';C=np.load(W_+'clips0.npz');X=np.load('../nrd/fix.npz');co=X['co']*149.68;lab=X['lab'];N=json.load(open('../nrd/narda.json'));H=dict(zip(N['names'],np.array(N['H'],float)))
K=np.load('mh.npz');kn=[str(x) for x in K['names']];kh=dict(zip(kn,K['H']));KV=K['V'];KT=tris(K['Fl']);lw=K['W'];SZ=149.6/126.5;new=co.copy()
KF=K['Fl']
for q,s in(('l',1),('r',-1)):
    T=KT[(KV[KT][:,:,0].mean(1)*s)>0]
    # the whole leg of the child, knee included
    kb=[kn.index(b+q) for b in('thigh_','calf_','foot_','ball_')];
    def ax(h):
        a,b=h['calf_'+q],h['foot_'+q];d=nz(b-a);f=h['ball_'+q]-b;f=nz(f-d*(f@d));sd=np.cross(d,f);return a,d,f,sd,np.linalg.norm(b-a)
    ka,kd,kf,ks,kL=ax(kh);a,d,f,sd,L=ax(H);m=np.where((lab==2)&(co[:,0]*s>0))[0];p=co[m]-a;u=p@d/L;y=p@f;x=p@sd;r=np.hypot(x,y);k=(u>-.10)&(u<1.06);th=np.arctan2(x,y)
    o=ka+np.outer(u*kL,kd);dr=np.outer(np.cos(th),kf)+np.outer(np.sin(th),ks);t=ray(KV,T,o,dr,'far')*SZ
    ok=k&np.isfinite(t)&(t<9);w=sm((u+.10)/.16)*sm((1.03-u)/.12)*ok;t=np.where(ok,t,r)
    for lo in(.1,.3,.5,.7,.85,.95):
        g=ok&(np.abs(u-lo)<.05)
        if g.any():print(q,'at',lo,'old',r[g].mean().round(2),'child',t[g].mean().round(2),'n',g.sum())
    rn=r+(t-r)*w;new[m]=a+np.outer(u*L,d)+np.outer(np.cos(th)*rn,f)+np.outer(np.sin(th)*rn,sd)
np.savez('leg.npz',co=new)
from pvt import *
TT=C['tri'];im=np.asarray(Image.open('../nrd/site/a_old.png').convert('RGB'))
def g(v,ls,a,c,z,**kk):
    mm=np.isin(lab[TT[:,0]],ls);return view(v,TT[mm],C['triuv'][mm],im,a,c,z,**kk)
c=[12,0,20]
sheet([g(co,[2,3,13,14,1],a,c,46) for a in(0,90,160,250)]+[g(new,[2,3,13,14,1],a,c,46) for a in(0,90,160,250)],4,'a.png')
