"""an even net for a face whose rows are squeezed. Same layout of points, new places: the round form and the spacing of a clean head, moved to the marks of the own sheet.
Ears, skull and neck stay. python3 clean.py OWN.json CLEAN.json OUT.json"""
import sys,json,base64,numpy as np,scipy.sparse as sp
from scipy.interpolate import RBFInterpolator
from scipy.sparse.linalg import splu
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1));nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
dec=lambda s,t:np.frombuffer(base64.b64decode(s),t).copy();enc=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
B=np.load('../n43/base.npz',allow_pickle=True);tg=[str(t) for t in B['htag']];tag=np.array([t.split("'")[1] if "'" in t else '' for t in tg]);row=np.array([int(t.split(',')[1]) if ',' in t else -1 for t in tg]);ball=np.char.startswith(tag,'ball');N=len(tag)
def head(f):
    J=json.load(open(f));p=np.array(J['part']);m=np.where(p=='head')[0];s=dec(J['src'],np.int32);v=dec(J['v'],np.float32).reshape(-1,3).astype(float);o=s[m].min();V=np.zeros((N,3));V[s[m]-o]=v[m];return J,V,m,s[m]-o,v,dec(J['T'],np.uint16).reshape(-1,3).astype(int)
J,O,m,loc,v,T=head(sys.argv[1]);_,I,_,_,_,_=head(sys.argv[2]);Ci=json.load(open(sys.argv[2]))['eyes']['l']['c'];Cj=J['eyes']['l']['c']
A=I-[0,Ci[1],Ci[2]];Q=O-[0,Cj[1],Cj[2]]
# marks of the clean head
mo=np.where((tag=='mouth')&(row==3))[0];cl,cr=mo[A[mo,0].argmax()],mo[A[mo,0].argmin()];fr=np.where(~ball&(tag!='mouth')&(A[:,1]<-1)&(np.abs(A[:,0])<.35))[0]
nose=fr[(A[fr,2]<-1.5)&(A[fr,2]>-6)];tip=nose[A[nose,1].argmin()];up=mo[(np.abs(A[mo,0])<.6)];zu,zl=A[up,2].max(),A[up,2].min();front=fr[A[fr,2]<-9];chin=front[A[front,2].argmin()]
w=np.where(~ball&(np.abs(A[:,2]-A[tip,2])<.7)&(np.abs(A[:,0])<4)&(A[:,1]<-3))[0]
print('clean head: nose tip',A[tip].round(2),'mouth',A[cl].round(2),A[cr].round(2),'middle',zu.round(2),zl.round(2),'chin',A[chin].round(2),'own tip/chin',Q[np.where(~ball)[0][Q[~ball,1].argmin()]].round(2))
K=1/46.3;Z=lambda y:(355-y)*K
S=[];D=[]
def mark(a,b):S.append(a);D.append(np.array(b,float)-np.array(a,float))
tz=A[tip,2]
mark([0,A[tip,2]],[0,Z(548)]);mark([0,-5.5],[0,Z(630)]);mark([0,0],[0,.0]);mark([0,2.5],[0,2.5])
for s in(1,-1):
    mark([s*Ci[0],0],[s*Cj[0],0]);mark([s*2.0,tz-.3],[s*1.95,Z(566)]);mark([s*9.,-1],[s*9.2,-1]);mark([s*8.6,-6],[s*8.8,-6])
c=(abs(A[cl,0])+abs(A[cr,0]))/2
for q,s in((cl,1),(cr,-1)):mark(A[q,[0,2]],[s*3.36,Z(712)])
mark([0,zu],[0,Z(712)]);mark([0,zl],[0,Z(724)]);mark(A[chin,[0,2]],[0,Z(976)]);mark([0,zl-1.6],[0,Z(800)])
S,D=np.array(S,float),np.array(D);R=RBFInterpolator(S,D,kernel='thin_plate_spline',smoothing=.02);P=A.copy();d=R(A[:,[0,2]]);P[:,0]+=d[:,0];P[:,2]+=d[:,1]
# both sides equal: the depth is the mean of left and right
f=np.where(~ball&(A[:,1]<4)&~((tag=='mouth')&(row>3))&~(np.char.startswith(tag,'eye')&(row>3)))[0];d=np.unique(np.r_[P[f][:,[0,2]],P[f][:,[0,2]]*[-1,1]].round(3),axis=0,return_index=True)[1]
q=np.r_[P[f],P[f]*[-1,1,1]][d];F=RBFInterpolator(q[:,[0,2]],q[:,1],neighbors=24,smoothing=.03,kernel='thin_plate_spline');ok=np.zeros(N,bool);ok[f]=(P[f,1]<0);dy=np.clip(F(P[ok][:,[0,2]])-P[ok,1],-.5,.5);P[ok,1]+=dy*sm((-P[ok,1])/2.)*sm((P[ok,2]+12.2)/1.2)
# a round, short nose: the tip comes back a little
P[ok,1]+=.75*np.exp(-(P[ok,0]/1.9)**2-((P[ok,2]+4.4)/1.9)**2)
# where the new form counts: the face. Ears, skull and neck keep their own points, between them the step runs out softly
face=ok&(Q[:,1]<-.5)&(np.abs(Q[:,0])<9.2)&(Q[:,2]<5)&(Q[:,2]>-13.6)&(P[:,1]<0)|(tag=='mouth')|np.char.startswith(tag,'eye')
keep=(np.abs(Q[:,0])>10.4)|(Q[:,1]>4)|(Q[:,2]>7.5)|((Q[:,2]<-12)&(Q[:,1]>-1.0))|ball;face&=~keep
E=set()
for f_ in B['F'][B['FP']==[str(x) for x in B['parts']].index('head')]:
    a=[int(x) for x in f_ if x>=0];o=int(np.where(B['VP']==[str(x) for x in B['parts']].index('head'))[0][0]);a=[x-o for x in a]
    for x,y in zip(a,a[1:]+a[:1]):E.add((min(x,y),max(x,y)))
E=np.array(list(E));L=sp.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(N,N)).tocsr();L=sp.diags(np.asarray(L.sum(1)).ravel()+1e-9)-L
fix=face|keep;U=np.zeros((N,3));U[face]=(P-Q)[face];fr_=~fix;U[fr_]=splu(L[fr_][:,fr_].tocsc()).solve(-(L[fr_][:,fix]@U[fix]));X=Q+U
# the step from own to new runs out over a few rows
soft=U.copy();Ad=sp.diags(1/np.maximum(np.asarray((L!=0).sum(1)).ravel()-1,1))@(sp.diags(L.diagonal())-L)
d=np.array([np.linalg.norm(Q[k]-Q[keep&~ball],axis=1).min() for k in range(N)]);g=sm(1-d/3.)[:,None]*(~ball)[:,None]
for _ in range(20):soft=np.where(keep[:,None],0,Ad@soft)*g+U*(1-g)
X=Q+soft;X[ball]=Q[ball];un=(X[:,2]<-10.6)&(X[:,1]<4.5)&~ball&(tag!='mouth')&(np.abs(X[:,0])<9);gg=(sm((-X[:,2]-10.4)/1.2)*un*~((np.abs(Q[:,2]+16)<1.2)))[:,None]
for _ in range(14):X=X+(Ad@X-X)*.6*gg
v2=v.copy();v2[m]=X[loc]+[0,Cj[1],Cj[2]];t=T[(np.array(J['part'])[T]=='head').all(1)];_,W=np.unique(np.round(v2,3),axis=0,return_inverse=True);W=W.ravel();n=np.zeros((W.max()+1,3));fn=nz(np.cross(v2[t[:,1]]-v2[t[:,0]],v2[t[:,2]]-v2[t[:,0]]))
for i in range(3):e1,e2=nz(v2[t[:,(i+1)%3]]-v2[t[:,i]]),nz(v2[t[:,(i+2)%3]]-v2[t[:,i]]);np.add.at(n,W[t[:,i]],fn*np.arccos(np.clip((e1*e2).sum(1),-1,1))[:,None])
nn=dec(J['nn'],np.float32).reshape(-1,3).astype(float);b=np.isin(loc,np.where(ball)[0]);k=m[~b];nn[k]=nz(n)[W][k]
J['v']=enc(v2.astype(np.float32));J['nn']=enc(nn.astype(np.float32));json.dump(J,open(sys.argv[3],'w'));print('points moved',int((np.linalg.norm(U,axis=1)>.05).sum()),'most',np.linalg.norm(U,axis=1).max().round(2))
