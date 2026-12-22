from rig import *
np.set_printoptions(precision=2,suppress=True,linewidth=230)
for c in ['Piko_Equip','Piko_Throw','Piko_RunThrow','Piko_AirThrow','Piko_CrouchThrow','PitikBulag_Equip','PitikBulag_FlickL','PitikBulag_FlickR','Ult_BatoPik_Equip','Ult_BatoPik_CastWave','Ult_BatoPik_RunCastWave','ShootRelease','Piko_BlinkDepart','Piko_BlinkArrive','Reload']:
    P=clip(c);h=np.array([p.pos('hand_r') for p in P]);t=np.array([p.pos('index_03_r') for p in P]);v=np.linalg.norm(np.diff(t,axis=0),axis=1)*39
    print(c,'speed',v[:26])
    if c in('Piko_Throw','PitikBulag_FlickL','PitikBulag_FlickR','Ult_BatoPik_CastWave'):print('   y',h[:,1],'\n   z',h[:,2],'\n   x',h[:,0])
for c in ['Idle','Piko_HoldLoop','PitikBulag_HoldLoop','Ult_BatoPik_HoldLoop','ShootHold','Run','Jump','CrouchIdle']:
    p=clip(c)[0];print(c,*[(n,p.pos(n)) for n in('pelvis','hand_r','hand_l','ball_l','ball_r')])
