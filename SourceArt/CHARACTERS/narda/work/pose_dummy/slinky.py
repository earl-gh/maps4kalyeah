# where the snake look comes from: per frame, how fast do elbow direction, forearm roll and hand turn; how bent is the wrist; how much does the back turn against the hips
from used2 import *
O=dict(np.load('/opt/khs/narda/work/clips0.npz'))
def one(a):
    src,n=a;S=z if src=='polished' else O;Q,L=S['Q_'+n],S['L_'+n];P=[Pose(x,y) for x,y in zip(Q,L)];g=lambda b:np.array([p.pos(b) for p in P]);R=lambda b:np.array([p.R(b)@REST[IX[b]][:3,:3].T for p in P]);r=[]
    an=lambda M:np.degrees(np.arccos(np.clip((np.trace(M,axis1=1,axis2=2)-1)/2,-1,1)))
    C=R('spine_05');tw=an(np.einsum('nji,njk->nik',R('pelvis'),C))
    for q in'lr':
        s,e,h=g('upperarm_'+q),g('lowerarm_'+q),g('hand_'+q);u=h-s;u/=np.linalg.norm(u,axis=1,keepdims=True);b=e-s;b-=(b*u).sum(1)[:,None]*u;bl=np.linalg.norm(b,axis=1);b/=bl[:,None]+1e-9
        loc=np.einsum('nji,nj->ni',C,b);sw=np.degrees(np.arccos(np.clip((loc[1:]*loc[:-1]).sum(1),-1,1)))*(np.minimum(bl[1:],bl[:-1])>.02)
        def roll(b_,c_):
            v=REST[IX[c_]][:3,3]-REST[IX[b_]][:3,3];M=R(b_);D=np.einsum('nij,njk->nik',M[1:],np.transpose(M[:-1],(0,2,1)));o=[]
            for k in range(len(D)):o.append(abs(split(D[k],M[k]@v)[1]))
            return np.array(o)
        H=np.einsum('nji,njk->nik',R('lowerarm_'+q),R('hand_'+q));dh=an(np.einsum('nij,nkj->nik',H[1:],H[:-1]));wb=np.array([split(m,REST[IX['hand_'+q]][:3,3]-REST[IX['lowerarm_'+q]][:3,3])[0] for m in H])
        r.append((sw.max(),(sw>40).sum(),roll('lowerarm_'+q,'hand_'+q).max(),dh.max(),(dh>45).sum(),wb.max(),(wb>50).mean(),(roll('lowerarm_'+q,'hand_'+q)>45).sum()))
    return src,n,len(P),np.array(r),tw.max()
if __name__=='__main__':
    J=[('polished',n) for n in CL]+[('original',k[2:]) for k in O if k.startswith('Q_')]
    with X(4) as x:R_=list(x.map(one,J,chunksize=3))
    for src in('original','polished'):
        A=[r for r in R_ if r[0]==src];f=sum(r[2] for r in A);print(src,len(A),'clips',f,'frames | elbow jumps over 40 deg a frame:',int(sum(r[3][:,1].sum() for r in A)),'in',sum(r[3][:,1].sum()>0 for r in A),'clips | hand flips over 45:',int(sum(r[3][:,4].sum() for r in A)),'in',sum(r[3][:,4].sum()>0 for r in A),'| forearm rolls over 45:',int(sum(r[3][:,7].sum() for r in A)),'| wrist bent over 50: %.0f%%'%(100*np.average([r[3][:,6].mean() for r in A],weights=[r[2] for r in A])),'| back against hips over 45 deg in',sum(r[4]>45 for r in A),'clips')
        for j,nm in((0,'elbow'),(3,'hand')):print('   worst',nm,[(r[1],int(r[3][:,j].max())) for r in sorted(A,key=lambda r:-r[3][:,j].max())[:7]])
