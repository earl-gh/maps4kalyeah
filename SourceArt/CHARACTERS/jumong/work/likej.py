from like import *;import pickle
from cloth import OV_,O,tri
Q=pickle.load(open('parts.pkl','rb'));P=Q['P'];sk=O['skin'];z=np.load('old_parts.npz')
from fit import OT
allT=OT
f=lambda n:(P[n][0],tri(P[n][1]))
gate('face',*f('head'),OV_,allT,lambda a:(a[:,1]<-3)&(a[:,2]>129)&(a[:,2]<147));gate('head',*f('head'),OV_,allT,lambda a:a[:,2]<147)
gate("arm",*f("arm_l"),OV_,allT,lambda a:(a[:,0]>19)&(a[:,2]>89))
gate('leg',*f('leg'),OV_,allT,lambda a:a[:,2]<46);gate('tank',P['tank'][0],tri(P['tank'][1][(P['tank'][1]<1004).all(1)]),OV_,O['shirt']);gate('shorts',*f('shorts'),OV_,O['shorts'],lambda a:a[:,2]<66);gate('sole',*f('sole_l'),OV_,allT)
