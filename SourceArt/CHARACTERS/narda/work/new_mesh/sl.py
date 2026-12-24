from geo import *
from scipy.spatial import ConvexHull
b=np.load('base.npz');nm=[str(x) for x in b['parts']];H=dict(zip([str(x) for x in b['names']],b['H']));V=b['V']
def girth(F,o,d):
    T=tris(np.where(F<0,F[:,:1],F));s=(V[T]-o)@d;P=[]
    for i,j in((0,1),(1,2),(2,0)):
        k=(s[:,i]*s[:,j])<0;t=(s[k,i]/(s[k,i]-s[k,j]))[:,None];P.append(V[T[k,i]]*(1-t)+V[T[k,j]]*t)
    P=np.concatenate(P);a=nz(np.cross(d,[0,1,.2]));e=np.cross(d,a);return ConvexHull(np.c_[P@a,P@e]).area
if __name__=='__main__':
    for q in'lr':
        F=b['F'][b['FP']==nm.index('arm_'+q)];A,E,R=[H[x+q] for x in('upperarm_','lowerarm_','hand_')]
        print(q,'upper arm',[round(girth(F,A+(E-A)*t,nz(E-A)),1) for t in(.45,.6,.75,.9)],'forearm',[round(girth(F,E+(R-E)*t,nz(R-E)),1) for t in(.1,.2,.3,.5,.7,.85,.95,1.)])
        F=b['F'][b['FP']==nm.index('leg')];c=V[F].mean(1);F=F[(c[:,0]>0)==(q=='l')];A,E,R=[H[x+q] for x in('thigh_','calf_','foot_')]
        print(q,'thigh',[round(girth(F,A+(E-A)*t,nz(E-A)),1) for t in(.4,.55,.7,.85,.95)],'calf',[round(girth(F,E+(R-E)*t,nz(R-E)),1) for t in(.05,.15,.3,.5,.7,.85)])
