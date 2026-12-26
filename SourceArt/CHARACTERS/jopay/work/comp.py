"""parts of the ORIGINAL Jopay. The file is melted together, so a part is found by its piece, its bones and its color.
0 skin of face, neck, arms  1 legs  2 hair  3 shirt  4 shorts  5 strap  6 bag (the one that stays)  7 white band  8 red band  9 slippers  10 eyes, lids, brows, mouth  11 second bag and scraps, taken out"""
import json,numpy as np,scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc
from PIL import Image
B=json.load(open('old/site/hero.json'));Z=np.load('old/hero.npz');S=B['S'];X0=0.
OV=(Z['v0']-[0,0,Z['v0'][:,2].min()])*S;OT=Z['lv0'][Z['T0']];UV=Z['uv0'][Z['T0']];c=OV[OT].mean(1)
w=np.unique(np.round(OV,2),axis=0,return_inverse=True)[1].ravel();T=w[OT];e=np.r_[T[:,:2],T[:,1:]];L=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(w.max()+1,)*2))[1][T[:,0]]
n=np.bincount(L);o=np.argsort(-n,kind='stable');r=np.empty(len(n),int);r[o]=np.arange(len(n));P=r[L]
im=np.asarray(Image.open('../../src/T_C04_Jopay_Albedo.png').convert('RGB')).astype(float)
bw=np.array([(1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6)]);u=np.einsum('kj,ijc->ikc',bw,UV);px=np.median(im[np.clip(((1-u[...,1])*2048).astype(int),0,2047),np.clip((u[...,0]*2048).astype(int),0,2047)],1)
R,G,b=px.T;mx,mn=px.max(1),px.min(1)
dark=(mx<85)&(mx-mn<32);purple=(b>G+22)&(R>G+12)&(R<205)&(G<140)&(mx-mn>30);yellow=(R>140)&(G>110)&(b<95)&(R-b>85);skin=(R>G+22)&(G>b+8)&~yellow;denim=(b>R+14)&(b>=G)&(R<120);white=(mn>150)&(mx-mn<45)
COMP=np.full(len(OT),-1);k=P==0
SP=np.load('old/split.npz');bag2=SP['rear']|SP['small']
C0=np.select([dark&(c[:,2]>112),purple,yellow&(c[:,2]<115),skin,denim,white],[2,3,3,0,4,5],-1)
COMP[k]=C0[k]
for i,q in {1:6,2:4,3:0,4:0,5:1,6:1,7:2,8:5,9:10,10:10,11:8,12:7,13:9,14:9,15:9,16:9,17:10,18:4,19:4,20:10,21:10,22:10,23:10,24:10,25:10,26:1,27:1}.items():COMP[P==i]=q
COMP[(P>=28)&dark&(c[:,2]>140)]=2;COMP[(P>=28)&(COMP<0)]=11;COMP[bag2]=11;COMP[(P>=28)&(COMP==11)&(c[:,0]>4)&(c[:,1]<3.2)]=6      # feet and teeth of the bag that stays
# what has no clear color, or stands alone among its neighbours, takes the part of its neighbours
E={}
for i,t in enumerate(T):
    for x in range(3):E.setdefault(tuple(sorted((t[x],t[(x+1)%3]))),[]).append(i)
nb=[[] for _ in T]
for l in E.values():
    for x in l:nb[x]+=[y for y in l if y!=x]
fix=(P==0)&~bag2
for _ in range(8):
    N=COMP.copy()
    for i in np.where(fix)[0]:
        q=[COMP[y] for y in nb[i] if COMP[y]>=0 and COMP[y]!=11]
        if not q:continue
        v,m=np.unique(q,return_counts=True)
        if COMP[i]<0 or m.max()>=2 and COMP[i] not in v:N[i]=v[m.argmax()]
    COMP=N
COMP[COMP<0]=11
# ---- both sides the same: the bare left arm and the left leg with its foot stand for the right side too. The right arm hides under two bands and has another pose
OV0,OT0,COMP0,px0=OV,OT,COMP,px;arm_=(COMP==0)&(np.abs(c[:,0])>20)&(c[:,2]<108);leg_=np.isin(COMP,[1,9]);side_=arm_|leg_;kp=~(side_&(c[:,0]<0));cp=side_&(c[:,0]>0)
OV=OV0.copy();lv=np.unique(OT0[leg_&(c[:,0]>0)]);OV[lv,1]-=.7;OV[lv,0]+=.4      # the middle of both stances
OT=np.r_[OT0[kp],(OT0[cp]+len(OV))[:,::-1]];OV=np.r_[OV,OV*[-1,1,1]];COMP=np.r_[COMP0[kp],COMP0[cp]];px=np.r_[px0[kp],px0[cp]];c=OV[OT].mean(1)
if __name__=='__main__':
    np.savez('comp.npz',COMP=COMP,px=px,OV=OV,OT=OT)
    for q in range(12):
        m=COMP==q;v=OV[OT[m]].reshape(-1,3);print(q,m.sum(),v.min(0).round(1),v.max(0).round(1))
    from PIL import ImageDraw
    CO=[(214,150,105),(240,190,140),(40,40,40),(150,70,170),(60,100,150),(255,255,255),(170,170,255),(250,240,200),(230,40,40),(120,60,160),(255,120,120),(0,220,120)];f=np.cross(OV[OT[:,1]]-OV[OT[:,0]],OV[OT[:,2]]-OV[OT[:,0]]);I=Image.new('RGB',(1800,900),(128,128,128));d=ImageDraw.Draw(I)
    for ox,ax,sg in((300,0,1),(900,0,-1),(1500,1,1)):
        view=c[:,1]*sg if ax==0 else -c[:,0];face=(f[:,1]*sg<0) if ax==0 else f[:,0]>0
        for t in np.argsort(-view):
            if face[t]:d.polygon([(ox+p[ax]*sg*5.2,885-p[2]*5.2) for p in OV[OT[t]]],fill=CO[COMP[t]])
    I.save('t/comp.png')
