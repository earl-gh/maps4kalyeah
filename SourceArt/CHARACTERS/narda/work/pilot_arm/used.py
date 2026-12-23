from weights1 import *
z=np.load('/opt/khs/narda/work/new.npz');z={k:z[k] for k in z.files};CL=sorted(k[2:] for k in z if k.startswith('Q_'))
from concurrent.futures import ProcessPoolExecutor as X
J=[('elbow','upperarm','lowerarm','hand'),('knee','thigh','calf','foot')]
def ang(a,b):return np.degrees(np.arccos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1)))
def rel(p,c,par):
    R=lambda n:p.R(n)@REST[IX[n]][:3,:3].T
    M=R(par).T@R(c);return np.degrees(np.arccos(np.clip((np.trace(M)-1)/2,-1,1)))
def job(n):
    Q,L=z['Q_'+n],z['L_'+n];o=[]
    for i in np.unique(np.linspace(0,len(Q)-1,8).astype(int)):
        p=Pose(Q[i],L[i]);r={}
        for q in'lr':
            for nm,a,b,c in J:r[nm+q]=ang(p.pos(b+'_'+q)-p.pos(a+'_'+q),p.pos(c+'_'+q)-p.pos(b+'_'+q))
            for nm,c,par in(('hip','thigh_','pelvis'),('ankle','foot_','calf_'),('wrist','hand_','lowerarm_'),('shoulder','upperarm_','spine_05'),('collarbone','clavicle_','spine_05'),('toes','ball_','foot_')):r[nm+q]=rel(p,c+q,par+(q if par.endswith('_') else ''))
        r['neck+head ']=rel(p,'head','spine_05');r['whole back ']=rel(p,'spine_05','pelvis');o.append(r)
    return n,o
if __name__=='__main__':
    with X(4) as x:R=list(x.map(job,CL,chunksize=6))
    for k in R[0][1][0]:
        v=[(r[k],n) for n,o in R for r in o];a=np.array([x for x,_ in v]);print(f'{k:12s} middle {np.median(a):4.0f}  high (95 of 100) {np.percentile(a,95):4.0f}  most {a.max():4.0f} in {max(v)[1]}')
