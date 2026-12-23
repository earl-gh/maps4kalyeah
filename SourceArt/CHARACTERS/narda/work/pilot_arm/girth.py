from weights1 import *
from concurrent.futures import ProcessPoolExecutor as X
QH=pickle.load(open('qh.pkl','rb'));lab=np.load('/opt/kalyeah-hero-study/narda/work/weights.npz')['lab'];AT=D['tri']
def ring(o,ax,A,N,n=32):
    '''girth in cm of the flesh round the bone, first way out in every direction'''
    u=np.cross(ax,[.3,.5,.8]);u/=np.linalg.norm(u);w=np.cross(ax,u);r=[]
    e1=A[:,1]-A[:,0];e2=A[:,2]-A[:,0];t=o-A[:,0];q=np.cross(t,e1);h0=(e2*q).sum(1)
    for a in np.arange(n)*2*np.pi/n:
        d=u*np.cos(a)+w*np.sin(a);p=np.cross(d,e2);det=(e1*p).sum(1);det=np.where(abs(det)<1e-15,1e-15,det);uu=(t*p).sum(1)/det;v=(q@d)/det;h=h0/det;m=(uu>=0)&(v>=0)&(uu+v<=1)&(h>0)&(N@d>0);r.append(h[m].min() if m.any() else np.nan)
    r=np.array(r);P=np.stack([r*np.cos(np.arange(n)*2*np.pi/n),r*np.sin(np.arange(n)*2*np.pi/n)],1);return np.linalg.norm(P-np.roll(P,1,0),axis=1).sum()/cm if np.isfinite(r).all() else np.nan
def along(V,T,W,p,a,b,ts):
    X_=skin(V,W,p);A=X_[T];N=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);P,Q=p.pos(a),p.pos(b);d=Q-P;L=np.linalg.norm(d);d/=L;return np.array([ring(P+d*t*L,d,A,N) for t in ts])
if __name__=='__main__':
    for l in np.unique(lab):
        v=V[:len(lab)][lab==l]*130;print('shell',l,len(v),v.min(0).round(),v.max(0).round())
    print([n for n in BN if not any(k in n for k in('hair','skirt','index','middle','ring','pinky','thumb'))])
