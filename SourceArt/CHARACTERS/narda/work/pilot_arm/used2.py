from used import *
def split(M,ax):
    '''turn M into bend away from the bone axis and twist round it, degrees'''
    ax=ax/np.linalg.norm(ax);v=M@ax;b=ang(v,ax);R=swing(ax,v).T@M;q=m2q(R);t=2*np.degrees(np.arctan2(q[1:]@ax,q[0]));return b,(t+180)%360-180
def job2(n):
    Q,L=z['Q_'+n],z['L_'+n];o=[]
    R=lambda p,b:p.R(b)@REST[IX[b]][:3,:3].T
    rp=lambda b:REST[IX[b]][:3,3]
    for i in np.unique(np.linspace(0,len(Q)-1,10).astype(int)):
        p=Pose(Q[i],L[i]);r={}
        for q in'lr':
            r['wrist bend '+q],r['forearm twist '+q]=(lambda x:(x[0],abs(x[1])))(split(R(p,'lowerarm_'+q).T@R(p,'hand_'+q),rp('hand_'+q)-rp('lowerarm_'+q)))
            sh=p.pos('foot_'+q)-p.pos('calf_'+q);ft=p.pos('ball_'+q)-p.pos('foot_'+q);r0=ang(rp('foot_'+q)-rp('calf_'+q),rp('ball_'+q)-rp('foot_'+q));x=r0-ang(sh,ft);r['ankle toes down '+q]=max(x,0);r['ankle toes up '+q]=max(-x,0)
            u=R(p,'spine_05').T;el=lambda a,b:ang(u@(p.pos(b)-p.pos(a)),np.array([0,0,-1.]));e=el('upperarm_'+q,'lowerarm_'+q);r['arm raised '+q]=e
            c0=rp('upperarm_'+q)-rp('clavicle_'+q);c1=u@(p.pos('upperarm_'+q)-p.pos('clavicle_'+q));r['collar lift '+q]=np.degrees(np.arcsin(c1[2]/np.linalg.norm(c1))-np.arcsin(c0[2]/np.linalg.norm(c0)))
        o.append(r)
    return n,o
if __name__=='__main__':
    with X(4) as x:R_=list(x.map(job2,CL,chunksize=6))
    for k in R_[0][1][0]:
        v=[(r[k],n) for n,o in R_ for r in o];a=np.array([x for x,_ in v]);print(f'{k:18s} middle {np.median(a):4.0f}  95 of 100 {np.percentile(a,95):4.0f}  most {a.max():4.0f} in {max(v)[1]}')
    for q in'lr':
        a=np.array([(r['arm raised '+q],r['collar lift '+q]) for n,o in R_ for r in o])
        for lo,hi in((0,60),(60,90),(90,120),(120,181)):
            k=(a[:,0]>=lo)&(a[:,0]<hi);print('arm',q,lo,hi,'frames',k.sum(),'collar lift average',a[k,1].mean().round(1) if k.any() else '-')
