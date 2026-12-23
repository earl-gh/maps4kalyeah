from sleeve import *
from rig import clip
QN=pickle.load(open('qh.pkl','rb'));ZN=np.load('/opt/khs/narda/work/new.npz');CL=sorted({k[2:] for k in ZN.files if k.startswith('Q_')});ZN={k:ZN[k] for k in ZN.files};clip=lambda n:[Pose(q,l) for q,l in zip(ZN['Q_'+n],ZN['L_'+n])]
P=E_;du_=du
A=tris(FO);B=tris(FN);BO=cap(FO);BNw=cap(FN);unit=np.pi*(3.1*cm)**2*6.2*cm
def prep(F,near):T=tris(F);T=T[near(V[T].mean(1))];e=np.unique(np.sort(np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]],1),axis=0);l=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1);return T,e,l
sh_=lambda c:(np.linalg.norm(c-Sj,axis=1)<14*cm)&(c[:,0]<-.03);el_=lambda c:np.linalg.norm(c-E_,axis=1)<10*cm
K={'old':(W,prep(SO,sh_),prep(FO,el_)),'new':(QN,prep(SO,sh_),prep(FN,el_))}
def job(n):
    P=clip(n);P=[P[i] for i in np.unique(np.linspace(0,len(P)-1,6).astype(int))];r=[]
    for p in P:
        a=p.pos('lowerarm_r')-p.pos('upperarm_r');b=p.pos('hand_r')-p.pos('lowerarm_r');bend=np.degrees(np.arccos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1)));row=[bend]
        for k in('old','new'):
            w,s,e=K[k];X=skin(V,w,p)
            for T,ed,l0 in(s,e):
                l=np.linalg.norm(X[ed[:,0]]-X[ed[:,1]],axis=1);row+=[np.maximum(l-1.25*l0,0).sum()/cm+np.maximum(.6*l0-l,0).sum()/cm,cross_pairs(X,T)]
        r.append(row)
    return n,np.array(r)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as X
    with X(4) as x:R=list(x.map(job,CL,chunksize=4))
    M=np.concatenate([r for _,r in R]);print('clips',len(R),'frames',len(M),'elbow bend max %.0f, over 90: %d frames, over 110: %d'%(M[:,0].max(),(M[:,0]>90).sum(),(M[:,0]>110).sum()))
    for i,nm in((1,'sleeve wrong stretch cm'),(2,'sleeve cuts itself'),(3,'elbow wrong stretch cm'),(4,'arm cuts itself')):
        o,n=M[:,i],M[:,i+4];print(f'{nm:26s} old mean {o.mean():6.1f} worst {o.max():6.1f} | new mean {n.mean():6.1f} worst {n.max():6.1f} | new better in {(n<o-1e-6).mean()*100:.0f}% worse in {(n>o+1e-6).mean()*100:.0f}% of frames')
    pickle.dump(R,open('clips87.pkl','wb'));print('biggest bends',[(n,int(r[:,0].max())) for n,r in sorted(R,key=lambda a:-a[1][:,0].max())[:8]])
