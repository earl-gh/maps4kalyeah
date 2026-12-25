from fit import *;from like import gate
D=body();from stick import stick
A=list(D['leg']);z=A[0][:,2];A[0]=stick(A[0],A[1],OV,OT[COMP==1],sm((z-6.5)/3)*sm((64-z)/3),rounds=6);D['leg']=tuple(A)
for q in 'lr':
    A=list(D['arm_'+q]);E_,W_=H['lowerarm_'+q],H['hand_'+q];d=nz(W_-E_);t=(A[0]-E_)@d;A[0]=stick(A[0],A[1],OV,OT[COMP==0],sm((np.linalg.norm(W_-E_)*1.06-t)/9),rounds=6);D['arm_'+q]=tuple(A)
tr=lambda F:np.r_[F[:,:3],F[F[:,3]>=0][:,[0,2,3]]]
g=lambda n,p,ot,b=None:gate(n,D[p][0],tr(D[p][1]),OV,ot,b)
g('leg','leg',OT[COMP==1],lambda a:(a[:,2]<62)&(a[:,2]>12));g('foot','leg',OT[COMP==1],lambda a:a[:,2]<10);g('uparm','arm_l',OT[COMP==0],lambda a:(a[:,0]>18)&(a[:,0]<29));g('forearm','arm_l',OT[COMP==0],lambda a:(a[:,0]>29)&(a[:,0]<38));g('sole','sole_l',OT[COMP==12])
for p in('leg','sole_l'):V=D[p][0];m=(V[:,2]<(4 if p=='leg' else 9))&(V[:,0]>0);print(p,V[m].min(0).round(1),V[m].max(0).round(1))
for k,T in(('old foot',OT[COMP==1]),('old sole',OT[COMP==12])):V=OV[np.unique(T)];m=(V[:,2]<4)&(V[:,0]>0);print(k,V[m].min(0).round(1),V[m].max(0).round(1))

from mj import out
VV=[];FF=[];of=0
for p,(V,F,_,_) in D.items():VV.append(V);FF.append(np.where(F>=0,F+of,-1));of+=len(V)
out('f1.json',np.concatenate(VV),np.concatenate(FF),np.tile([.85,.62,.47],(of,1)))
