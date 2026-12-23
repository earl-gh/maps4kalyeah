# real people on the gray kid: read a CMU clip (BVH) and give each joint of the dummy the same turn
from kin import *
C3=np.array([[1.,0,0],[0,0,-1],[0,1,0]])          # their axes (y up, z forward) to ours
RAW='../mc/raw/'
def bvh(name,step=4):
    J=[];st=[];mo=None;L=open(RAW+name+'.bvh').read().split('\n')
    for n,l in enumerate(L):
        p=l.split()
        if not p:continue
        if p[0] in('ROOT','JOINT'):J.append([p[1],st[-1] if st else -1,None,0]);cur=len(J)-1
        elif p[0]=='End':cur=-9
        elif p[0]=='{':st.append(cur)
        elif p[0]=='}':st.pop()
        elif p[0]=='OFFSET' and st[-1]>=0:J[st[-1]][2]=np.array([float(x) for x in p[1:4]])
        elif p[0]=='CHANNELS':J[st[-1]][3]=int(p[1])
        elif p[0]=='Time:' or l.startswith('Frame Time'):mo=n+1;break
    M=np.array([[float(x) for x in l.split()] for l in L[mo:] if l.strip()])[1::step]      # first frame is a T pose
    def ax(i,a):
        c,s=np.cos(np.radians(a)),np.sin(np.radians(a));Q=np.zeros((len(a),3,3));j,k=(i+1)%3,(i+2)%3;Q[:,i,i]=1;Q[:,j,j]=c;Q[:,k,k]=c;Q[:,j,k]=-s;Q[:,k,j]=s;return Q
    W={};P={};O={};c=0
    for i,(nm,pa,of,nc) in enumerate(J):
        t=np.tile(of,(len(M),1))
        if nc==6:t=t+M[:,c:c+3];c+=3
        Rl=ax(2,M[:,c])@ax(1,M[:,c+1])@ax(0,M[:,c+2]);c+=3;pn=J[pa][0] if pa>=0 else None
        W[nm]=Rl if pn is None else W[pn]@Rl;P[nm]=t if pn is None else P[pn]+np.einsum('nij,j->ni',W[pn],of);O[nm]=C3@of
    return {k:C3@v@C3.T for k,v in W.items()},{k:v@C3.T for k,v in P.items()},O
S0=lambda q:'Left' if q=='l' else 'Right'
def retarget(name,step=4):
    """list of (R,P,TW) for every frame at 30 a second"""
    W,Q,O=bvh(name,step);n=len(Q['Hips']);ln=lambda a:np.linalg.norm(O[a]);sc=(np.linalg.norm(h('calf_l')-h('thigh_l'))+np.linalg.norm(h('foot_l')-h('calf_l')))/(ln('LeftLeg')+ln('LeftFoot'))
    AL={};fw=np.array([0,-1.,0])
    for q in 'lr':
        s=S0(q);a=A[q];AL['upperarm_'+q]=fr(O[s+'ForeArm'],fw)@fr(a['u'],a['f']-a['u']*(a['f']@a['u'])).T;AL['lowerarm_'+q]=fr(O[s+'Hand'],fw)@fr(a['f'],a['k']).T;AL['hand_'+q]=fr(O[s+'Hand'],fw)@fr(a['g'],a['k']).T
        AL['thigh_'+q]=fr(O[s+'Leg'],fw)@fr(h('calf_'+q)-h('thigh_'+q),fw).T;AL['calf_'+q]=fr(O[s+'Foot'],fw)@fr(h('foot_'+q)-h('calf_'+q),fw).T
        fo,ft=O[s+'ToeBase'].copy(),h('ball_'+q)-h('foot_'+q);fo[2]=0;ft=ft.copy();ft[2]=0;AL['foot_'+q]=swing(ft,fo)
    MAP=[('pelvis','Hips'),('spine_01','LowerBack'),('spine_02','Spine'),('spine_03','Spine1'),('neck_01','Neck1'),('head','Head')]
    gz=min(np.percentile(Q[s+'Foot'][:,2],3) for s in('Left','Right'));out=[]
    for f in range(n):
        J={b:W[m][f] for b,m in MAP}
        for q in 'lr':
            s=S0(q);J['clavicle_'+q]=W[s+'Shoulder'][f]
            for b,m in(('upperarm_','Arm'),('lowerarm_','ForeArm'),('hand_','Hand'),('thigh_','UpLeg'),('calf_','Leg'),('foot_','Foot')):J[b+q]=W[s+m][f]@AL[b+q]
            J['toe_'+q]=W[s+'ToeBase'][f]@AL['foot_'+q];ank=Q[s+'Foot'][f]*sc;ank[2]=(Q[s+'Foot'][f][2]-gz)*sc+h('foot_'+q)[2];J['ank_'+q]=ank
        hp=Q['Hips'][f]*sc;hm=(Q['LeftUpLeg'][f]+Q['RightUpLeg'][f])/2*sc;hm[2]=(hm[2]/sc-gz)*sc+h('foot_l')[2];J['hips']=hm;out.append(J)
    return out
def fk(J,cu_l=(.35,.3,.1),cu_r=(.35,.3,.1),big=None):
    """joint turns to a solved body; feet are placed where the person really stood"""
    R={'Root':np.eye(3)};P={'Root':h('Root')};R['pelvis']=J['pelvis'];mid=(h('thigh_l')+h('thigh_r'))/2;P['pelvis']=J['hips']-J['pelvis']@(mid-h('pelvis'));TW={}
    def kid(b,M):p=BN[PA[ix[b]]];R[b]=M;P[b]=P[p]+R[p]@(h(b)-h(p))
    for b in SP+['neck_01','head']:kid(b,J[b])
    for q in 'lr':
        a=A[q];s=a['s'];kid('clavicle_'+q,J['clavicle_'+q]);G=J['upperarm_'+q];kid('upperarm_'+q,G);Fm=J['lowerarm_'+q];kid('lowerarm_'+q,Fm);E=swing(G@a['f'],Fm@a['f'])@G;T_=E.T@Fm;tw=np.degrees(np.arctan2(np.array([T_[2,1]-T_[1,2],T_[0,2]-T_[2,0],T_[1,0]-T_[0,1]])@a['f']/2,(np.trace(T_)-1)/2));TW[q]=(G,E,tw);kid('hand_'+q,J['hand_'+q])
        cu,th,sp=cu_l if q=='l' else cu_r
        for j,fn in enumerate(FN):
            for i,m in enumerate((86,104,70)):
                b=f'{fn}_0{i+1}_{q}';p=BN[PA[ix[b]]];kid(b,R[p]@(rot(a['pn'],s*sp*(1.5-j)*7*(1-cu)) if i==0 else np.eye(3))@rot(a['k'],-s*m*cu))
        pi=h('pinky_01_'+q)-h('index_01_'+q)
        for i,m in enumerate((22,38,55)):
            b=f'thumb_0{i+1}_{q}';p=BN[PA[ix[b]]];tx=nz(np.cross(nz(h('thumb_03_'+q)-h('thumb_01_'+q)),nz(a['pn']*.6+pi/np.linalg.norm(pi))));kid(b,R[p]@rot(tx,m*th))
        kid('thigh_'+q,J['thigh_'+q]);hp=P['thigh_'+q];an=J['ank_'+q];r1,r2=h('calf_'+q)-h('thigh_'+q),h('foot_'+q)-h('calf_'+q);l1,l2=np.linalg.norm(r1),np.linalg.norm(r2);v=an-hp;D=np.linalg.norm(v);mx=(l1+l2)*.9985
        if D>mx:an=hp+v/D*mx;v=an-hp;D=mx
        x=(l1*l1-l2*l2+D*D)/(2*D);y=np.sqrt(max(l1*l1-x*x,0));u=v/D;k_=J['thigh_'+q]@np.array([0,-1.,0]);k_=nz(k_-u*(k_@u));kp=hp+u*x+k_*y;fw=np.array([0,-1.,0]);kid('thigh_'+q,fr(kp-hp,k_)@fr(r1,fw).T);kid('calf_'+q,fr(an-kp,k_)@fr(r2,fw).T);kid('foot_'+q,J['foot_'+q]);kid('ball_'+q,J['toe_'+q])
    return R,P,TW
