# every recording: how fast, which way against the facing, lean along the travel, time in the air. 30 frames a second, cm of our kid
import os,sys;import mocap;from kin import *;from concurrent.futures import ProcessPoolExecutor as X_
def one(n):
    try:J=mocap.retarget(n)
    except Exception as e:return n+' ERR '+str(e)
    H_=np.array([j['hips'] for j in J]);n_=len(J);v=np.zeros((n_,2));k=3
    for i in range(n_):a,b=max(i-k,0),min(i+k,n_-1);v[i]=(H_[b]-H_[a])[:2]/(b-a)
    sp=np.linalg.norm(v,axis=1);f=np.array([(j['pelvis']@np.array([0,-1.,0]))[:2] for j in J]);f/=np.linalg.norm(f,axis=1,keepdims=True);an=np.degrees(np.arctan2(f[:,0]*v[:,1]-f[:,1]*v[:,0],(f*v).sum(1)))   # 0 forward, +90 own left, 180 back
    up=np.array([j['spine_03']@np.array([0,0,1.]) for j in J]);ln=np.degrees(np.arcsin(np.clip((up[:,:2]*f).sum(1),-1,1)));ft=np.array([min(j['ank_l'][2],j['ank_r'][2]) for j in J])-h('foot_l')[2]
    s=[]
    for i in range(0,n_,6):
        d='F' if abs(an[i])<35 else 'B' if abs(an[i])>145 else 'L' if an[i]>0 else 'R';s.append(f"{sp[i]:.0f}{d if sp[i]>1.5 else '-'}{'^' if ft[max(i-3,0):i+3].max()>9 else ''}")
    return f"{n:7s} n{n_:4d} top {sp.max():.0f} at {sp.argmax()} lean {ln[sp>sp.max()*.7].mean():.0f} hip z {H_[:,2].min():.0f}-{H_[:,2].max():.0f} | "+' '.join(s[:42])
if __name__=='__main__':
    L=sys.argv[1:] or sorted(x[:-4] for x in os.listdir('../mc/raw2'))
    with X_(4) as x:print('\n'.join(x.map(one,L,chunksize=4)))
