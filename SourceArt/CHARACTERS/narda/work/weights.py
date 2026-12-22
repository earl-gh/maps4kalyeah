# Better weights: twist bones share the roll, waist holds shirt and skirt together, soles follow the foot, glasses and teeth follow the head only.
from rig import *
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
co=D['co'];T=D['tri'];n=len(co);O=dict(np.load('clips0.npz'));W=np.zeros((n,NB))
for a in range(4):np.add.at(W,(np.arange(n),O['wi'][:,a]),O['ww'][:,a])
e=np.r_[T[:,[0,1]],T[:,[1,2]]];_,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)))
W[:,IX['root']]=0
h=lambda b:REST[IX[b]][:3,3]
for i in(16,17,9,10,11):W[lab==i]=0;W[lab==i,IX['head']]=1        # headband, eyes, teeth
f=lambda x,a,b:ease((x-a)/(b-a))
for q in'lr':                                                       # soles and straps: heel to foot, front to ball
    for i in((13,14) if q=='l' else(1,3)):
        I=np.where(lab==i)[0];k=f(-co[I,1],-h('ball_'+q)[1]-.012,-h('ball_'+q)[1]+.012);W[I]=0;W[I,IX['ball_'+q]]=k;W[I,IX['foot_'+q]]=1-k
    for i in(2,):                                                   # foot skin under the ankle never follows the shin
        I=np.where((lab==i)&(np.sign(co[:,0])==(1 if q=='l' else -1))&(co[:,2]<.05))[0];s=W[I,IX['calf_'+q]]*(1-f(co[I,2],.03,.055));W[I,IX['calf_'+q]]-=s;W[I,IX['foot_'+q]]+=s
    def split(bone,end,parts):
        A,B=h(bone),h(end);u=(B-A)/((B-A)@(B-A));t=(co-A)@u;w=W[:,IX[bone]].copy();W[:,IX[bone]]=0;c=[p[0] for p in parts]
        for j,(x,b) in enumerate(parts):W[:,IX[b]]+=w*np.interp(t,c,np.eye(len(c))[j])
    split('upperarm_'+q,'lowerarm_'+q,[(.12,'upperarm_twist_01_'+q),(.5,'upperarm_twist_02_'+q),(.85,'upperarm_'+q)])
    split('lowerarm_'+q,'hand_'+q,[(.15,'lowerarm_'+q),(.45,'lowerarm_twist_02_'+q),(.8,'lowerarm_twist_01_'+q)])
# waist: everything at the seam moves with the hips, and lets go slowly above it
I=np.where((lab==5)&(co[:,2]<.62)&(abs(co[:,0])<.14))[0];k=1-f(co[I,2],.545,.62);W[I]*=(1-k)[:,None];W[I,IX['pelvis']]+=k
I=np.where((lab==4)&(co[:,2]>.49))[0];k=f(co[I,2],.49,.515);W[I]*=(1-k)[:,None];W[I,IX['pelvis']]+=k
I=np.where((lab==2)&(co[:,2]>.50))[0];k=f(co[I,2],.50,.53);W[I]*=(1-k)[:,None];W[I,IX['pelvis']]+=k
o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);w[w<.01]=0;w/=w.sum(1,keepdims=True)
np.savez('weights.npz',wi=o,ww=w,lab=lab);print('ok',(w>0).sum(1).mean(),'moved',(abs(W.sum(1)-1)>.02).sum())
