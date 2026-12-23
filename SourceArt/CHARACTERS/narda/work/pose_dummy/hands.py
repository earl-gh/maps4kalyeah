from poses import *
P=[];C=[]
for cu in (RELAX,FIST,POINT,PINCH):
    p=dict(STAND);p['arm_r']=((-.1,1,0),(-.6,0,-1),20,0,0,cu);p['arm_l']=((.6,1,0),(.6,0,-1),20,80,0,cu);R,Q,TW=solve(controls(p));P.append(skin(R,Q,TW))
    c=Q['middle_01_r'];C.append([c[0]-55,c[1]-25,c[2]+18,*c,20]);c=Q['middle_01_l'];C.append([c[0]+45,c[1]-40,c[2]+25,*c,20])
    k=lambda q:(R['hand_'+q]@A[q]['pn']).round(2);t=lambda q:(R['hand_'+q]@A[q]['k']).round(2);print('right, thumb up wanted: thumb side',t('r'),'palm',k('r'),'| left, palm down wanted: palm',k('l'))
np.savez('hands.npz',X=np.array(P),pose=np.repeat(range(4),2),cam=np.array(C))
