from rig import *
KEY=['hand_r','hand_l','head','pelvis','ball_l','ball_r','skirt_f_04','skirt_b_04']
g=lambda P,i:np.array([P[i].pos(k) for k in KEY]);d=lambda a,b:np.linalg.norm(a-b,axis=1)*130
z=np.load('new.npz');L=[k[5:] for k in z if k[:5]=='loop_' and z[k]]
def first(n,old):return clip(n) if old else nclip(n)
J=[('Idle',0,'Piko_Equip',0),('Piko_Equip',-1,'Piko_HoldLoop',0),('Piko_HoldLoop',0,'Piko_Throw',0),('Piko_Throw',-1,'Idle',0),('Idle',0,'PitikBulag_Equip',0),('PitikBulag_Equip',-1,'PitikBulag_HoldLoop',0),('PitikBulag_HoldLoop',0,'PitikBulag_FlickL',0),('PitikBulag_HoldLoop',0,'PitikBulag_FlickR',0),('PitikBulag_FlickL',-1,'Idle',0),('Idle',0,'Ult_BatoPik_Equip',0),('Ult_BatoPik_Equip',-1,'Ult_BatoPik_HoldLoop',0),('Ult_BatoPik_HoldLoop',0,'Ult_BatoPik_CastWave',0),('Ult_BatoPik_CastWave',-1,'Idle',0),('ShootHold',0,'ShootRelease',0),('ShootCharge',-1,'ShootHold',0),('Idle',0,'Splitter_Plant',0),('Splitter_Plant',-1,'Splitter_Rise',0),('Splitter_Rise',-1,'Idle',0),('Knockout',-1,'KnockoutLoop',0),('SlideStart',-1,'SlideLoop',0),('SlideLoop',0,'SlideEnd',0),('CrouchStart',-1,'CrouchIdle',0)]
print('join: biggest jump of hands, feet, hips / skirt hem, cm   before | after')
for a,i,b,j in J:
    r=[]
    for o in(1,0):
        try:x=d(g(first(a,o),i),g(first(b,o),j));r.append('%5.1f /%5.1f'%(x[:6].max(),x[6:].max()))
        except KeyError:r.append('   none    ')
    print(f'{a} > {b}'.ljust(46),' | '.join(r))
w=[]
for n in L:P=nclip(n);w.append((d(g(P,0),g(P,-1)).max(),n))
print('loop ends, worst',max(w))
def jit(n):P=nclip(n);h=np.array([p.pos('skirt_b_04') for p in P]);a=np.diff(h,2,axis=0);return np.linalg.norm(a,axis=1).max()*130 if len(a) else 0
print('roughest skirt frames (cm change in speed per frame)',sorted([(round(jit(k[2:]),1),k[2:]) for k in z if k[:2]=='Q_'],reverse=True)[:8])
