# how robotic is a clip? parts moving in lockstep, dead holds, straight paths
from film import *
def m(k):
    C=[controls(p) for p in (STAND,)+SK[k]];S=[solve(mixc(C,f)) for f in range(N)]
    P=lambda b:np.array([s[1][b] for s in S]);v=lambda x:np.linalg.norm(np.diff(x,axis=0),axis=1)
    w=lambda b,p:np.array([ang_(s[0][b].T@s[0][p],t[0][b].T@t[0][p]) for s,t in zip(S,S[1:])])
    ang_=lambda A_,B_:np.degrees(np.arccos(np.clip((np.trace(A_.T@B_)-1)/2,-1,1)))
    pel=np.array([ang_(s[0]['pelvis'],t[0]['pelvis']) for s,t in zip(S,S[1:])]);ch=np.array([ang_(s[0]['spine_03'],t[0]['spine_03']) for s,t in zip(S,S[1:])])
    hr,hl=P('hand_r'),P('hand_l');a=slice(5,12);pk=[int(np.argmax(x[a]))+5 for x in(v(P('pelvis')),pel,ch,v(P('lowerarm_r')),v(hr))]
    h=slice(14,19);tot=np.mean([v(P(b))[h].mean() for b in('head','hand_r','hand_l','pelvis','foot_l')])
    seg=hr[7:12];arc=np.linalg.norm(np.diff(seg,axis=0),axis=1).sum()/np.linalg.norm(seg[-1]-seg[0])
    com=P('pelvis');jerk=np.linalg.norm(np.diff(com,3,axis=0),axis=1).max()
    print(k,'| peak frame hips move, hips turn, chest, elbow, hand:',pk,'| hold drift cm/frame %.2f'%tot,'| hand path vs straight line %.2f'%arc,'| hip jerk %.1f'%jerk,'| hip drop %.0f'%(com[:,2].max()-com[:,2].min()))
for k in SK:m(k)
