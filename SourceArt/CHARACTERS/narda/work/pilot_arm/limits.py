# every frame of every clip against real joint limits. CDC girls 9 to 19 (elbow, knee, hip, ankle, forearm), adults 23 to 30 (wrist).
from used2 import *
LIM={'elbow':150,'knee':142,'ankle up':17,'ankle down':57,'wrist':76}
def jl(n):
    Q,Lc=z['Q_'+n],z['L_'+n];o=[];rp=lambda b:REST[IX[b]][:3,3];R=lambda p,b:p.R(b)@REST[IX[b]][:3,:3].T
    for i in range(len(Q)):
        p=Pose(Q[i],Lc[i]);r=[]
        for q in'lr':
            sh=p.pos('foot_'+q)-p.pos('calf_'+q);ft=p.pos('ball_'+q)-p.pos('foot_'+q);r0=ang(rp('foot_'+q)-rp('calf_'+q),rp('ball_'+q)-rp('foot_'+q));x=r0-ang(sh,ft)
            wb,wt=split(R(p,'lowerarm_'+q).T@R(p,'hand_'+q),rp('hand_'+q)-rp('lowerarm_'+q))
            r+=[ang(p.pos('lowerarm_'+q)-p.pos('upperarm_'+q),p.pos('hand_'+q)-p.pos('lowerarm_'+q)),ang(p.pos('calf_'+q)-p.pos('thigh_'+q),sh),-x,x,wb,abs(wt)]
        o.append(r)
    return n,np.array(o)
if __name__=='__main__':
    with X(4) as x:R_=list(x.map(jl,CL,chunksize=2))
    pickle.dump(R_,open('limits.pkl','wb'));tot=sum(len(a) for _,a in R_);print('frames',tot)
    for j,(nm,lim) in enumerate([('elbow',150),('knee',142),('ankle up',17),('ankle down',57),('wrist',76),('forearm turn from rest',120)]):
        for s,q in enumerate('lr'):
            v=np.concatenate([a[:,j+6*s] for _,a in R_]);w=sorted(((a[:,j+6*s].max(),(a[:,j+6*s]>lim+10).sum(),n) for n,a in R_),reverse=True)
            print(f'{nm} {q} limit {lim}: over {100*(v>lim).mean():.1f}% of frames, over by 10 or more {100*(v>lim+10).mean():.1f}%, clips {sum(c>0 for _,c,_ in w)}, worst',[(n,int(m),int(c)) for m,c,n in w[:4]])
