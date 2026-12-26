"""closes the body inside the clothes: one tube of quads from the ribs to the ring of the thighs, and the soles of the feet.
Together with upper, arms, legs and head this is one closed body. The hip part is painted as plain undershorts"""
from clothp import *
from lp import loops
def near_i(R,p):return int(np.argmin(np.linalg.norm(R-np.asarray(p),axis=1)))
def hips(P,SHN):
    U,L=P['upper'],P['leg'];tu=[l for l in loops(U[1]) if len(l)==30][0];tl=[l for l in loops(L[1]) if len(l)==24][0]
    def order(l,V):
        l=np.array(l);k=np.where(V[l][:,1]<0)[0];k=k[np.argmin(np.abs(V[l][k,0]))];l=np.roll(l,-k);return l if V[l[len(l)//4],0]>0 else np.roll(l[::-1],1)
    tu,tl=order(tu,U[0]),order(tl,L[0]);A,B=U[0][tu],L[0][tl];TR=(6,12,17);st_=[0]
    for j in range(23):st_.append(st_[-1]+(3 if j in TR else 1))
    top=np.array(st_)      # the ribs have 30 columns, the thighs 24: at three places one face meets three
    K=11;M=24;V=[*B];row=[np.arange(M)]
    for r in range(1,K):
        t=r/K;q=B*(1-t)+A[top]*t;row.append(np.arange(len(V),len(V)+M));V+=list(q)
    ia=np.arange(len(V),len(V)+30);V+=list(A);V=np.array(V,float);F=[]
    for r in range(K-1):F+=[[row[r][j],row[r][(j+1)%M],row[r+1][(j+1)%M],row[r+1][j]] for j in range(M)]
    for j in range(M):
        a,b=row[-1][j],row[-1][(j+1)%M]
        if j not in TR:F.append([a,b,ia[top[(j+1)%M]],ia[top[j]]]);continue
        c=[ia[k] for k in range(top[j],top[j]+4)];m1=len(V);p,q=V[a],V[b];V=np.r_[V,[.55*V[c[1]]+.45*(p*.67+q*.33),.55*V[c[2]]+.45*(p*.33+q*.67)]];F+=[[a,b,m1+1,m1],[a,m1,c[1],c[0]],[m1,m1+1,c[2],c[1]],[m1+1,b,c[3],c[2]]]
    F=np.array(F);fx=np.zeros(len(V),bool);fx[row[0]]=True;fx[ia]=True;G=nbr(F,len(V));z=V[:,2]
    n0=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);c0=V[F].mean(1)
    if (n0*(c0-[0,0,0])*[1,1,0]).sum()<0:F=F[:,::-1]
    T=P["tee"];cl=(T[0],tri(T[1]));Y=P['shorts'];ys=(Y[0],tri(Y[1][:SHN['waist']]));free=~fx
    for it in range(8):
        V=np.where(fx[:,None],V,V+.5*(G@V-V));V=tuck(V,F,cl,1.5,free&(V[:,2]>73),4,-1,9.);V=tuck(V,F,ys,1.1,free&(V[:,2]<86),4,-1,9.)
    V=np.where(fx[:,None],V,V+.35*(G@V-V))
    D=dense(*torsoW(V,0.,1.));w=dense(L[2],L[3])[tl];wu=dense(U[2],U[3])[tu];D[row[0]]=w;D[ia]=wu
    for _ in range(14):D=np.where(fx[:,None],D,.5*D+.5*(G@D))
    return V,F,*top4(D)
def caps(P):
    V,F,wi,ww=P['leg'][:4];VV=[];FF=[];WI=[];WW=[];o=0
    for l in loops(F):
        if len(l)<40:continue
        l=np.array(l);n=len(l);p=V[l];d=np.linalg.norm(p[:,None]-p[None],axis=2);i,j=np.unravel_index(d.argmax(),d.shape);l=np.roll(l,-i);p=V[l];a=1;b=n-1;f=[[0,1,n-1,-1]];ax=nz(p[(j-i)%n]-p[0])
        while b-a>1:      # both sides walk to the heel together
            if b-a==2:f.append([a,a+1,b,-1]);break
            f.append([a,a+1,b-1,b]);a+=1;b-=1
        f=np.array(f);k=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])[:,2].sum()
        if k>0:f=np.array([[x for x in g[::-1] if x>=0]+[-1]*int((g<0).sum()) for g in f])
        VV.append(p);FF.append(np.where(f>=0,f+o,-1));WI.append(wi[l]);WW.append(ww[l]);o+=n
    return np.concatenate(VV),np.concatenate(FF),np.concatenate(WI),np.concatenate(WW)
if __name__=='__main__':
    import pickle;Q=pickle.load(open('parts.pkl','rb'));P=Q['P'];V,F,wi,ww=hips(P,Q['SHN']);print('hips',len(V),len(F),V.min(0).round(1),V.max(0).round(1));C=caps(P);print('caps',C[0].shape,C[1].shape)
    q=V[F];e=np.linalg.norm(q-np.roll(q,1,1),axis=2);print('edges',e.min().round(2),e.max().round(2))
