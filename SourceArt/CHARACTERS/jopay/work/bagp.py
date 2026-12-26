"""the fluffy creature bag of Jopay in clean quads. Same round body, face, wide mouth, two low teeth, round ears and teal feet as the ORIGINAL bag. New: carabao horns in place of the red ones. Writes bag.pkl"""
import pickle,sys,numpy as np
from fit import *
from pv import tri
from scipy.interpolate import CubicSpline,PchipInterpolator
SC=.73;LG=2.2;PW=3.1      # size of the whole creature, how far the face and the rump go apart, and how square it is: a soft round cube
C0=np.array([26.,1.,74.6]);R0=np.array([13.2,10.6,14.2]);YAW=0.      # it stands along the left hip and looks ahead, as the hero does

fw=np.array([np.sin(YAW),-np.cos(YAW),0]);rt=np.array([np.cos(YAW),np.sin(YAW),0]);up=np.array([0,0,1.])      # rt: to the left hand of the hero
ss=lambda y:np.sin(np.pi/2*np.clip(np.asarray(y)/6.,-1,1));st1=lambda y:1+LG*np.pi/12*np.cos(np.pi/2*np.clip(np.asarray(y)/6.,-1,1))      # the round body pulled long: the ends keep their shape
def pull(P):P=np.array(P,float);P[...,1]=P[...,1]+LG*ss(P[...,1]);return P
raw=lambda P:SC*(np.asarray(P)[...,:1]*rt+np.asarray(P)[...,1:2]*fw+np.asarray(P)[...,2:3]*up)+C0      # side, forward, up
loc=lambda P:raw(np.asarray(P)+[0,LG,0])      # parts of the face end
VV=[];FF=[];UU=[];PP=[];TF=[];_o=0
BOX=dict(body=(0,0,1.,.75),mouth=(0,.75,.25,.25),ear=(.25,.75,.2,.25),horn=(.45,.75,.2,.25),tongue=(.65,.75,.15,.25),foot=(.8,.75,.1,.25),tooth=(.9,.75,.05,.25),eye=(.95,.75,.05,.25))
MOUTH=(7.7,5.9,-.8);EZ=7.6;GM=.03;NL=11;TH=2.7      # half width, half height and middle of the mouth, height of the eyes, border in the picture, layers of wool and their depth
def add(V,F,U,part,tid=-1):
    """U per point, 0..1 in the box of its part, or per corner"""
    global _o
    V=np.asarray(V,float);F=np.asarray(F);U=np.asarray(U,float);U=U if U.ndim==3 else U[np.maximum(F,0)];b=BOX[part];m=.012;U=np.array([b[0]+m,b[1]+m])+U*np.array([b[2]-2*m,b[3]-2*m]);F=F if part=='mouth' else F[:,::-1];U=U if part=='mouth' else U[:,::-1];VV.append(V);FF.append(np.where(F>=0,F+_o,-1));UU.append(U);PP.extend([part]*len(V));TF.extend([tid]*len(V));_o+=len(V)
def outward(V,F,c):
    p=V[F];n=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]);return F if (n*(p.mean(1)-c)).sum()>0 else F[:,::-1]
def tube(C,W,D,N,M=8,pw=2.2):
    """rings along C with half width W along B and half thickness D along N; both ends closed by ladders of quads"""
    n=len(C);T=nz(np.gradient(C,axis=0));N=nz(N-T*(N*T).sum(1)[:,None]);B=np.cross(T,N);a=np.arange(M)*2*np.pi/M+np.pi/M;V=(C[:,None]+B[:,None]*(np.cos(a)*W[:,None])[...,None]+N[:,None]*(np.sin(a)*D[:,None])[...,None]).reshape(-1,3)
    F=[[i*M+j,i*M+(j+1)%M,(i+1)*M+(j+1)%M,(i+1)*M+j] for i in range(n-1) for j in range(M)];U=[[[j/M,i/(n-1)],[(j+1)/M,i/(n-1)],[(j+1)/M,(i+1)/(n-1)],[j/M,(i+1)/(n-1)]] for i in range(n-1) for j in range(M)]
    for r,e in((0,0.),((n-1)*M,1.)):
        for i in range(M//2-1):q=[r+i,r+i+1,r+M-2-i,r+M-1-i];F.append(q if e else q[::-1]);u=[[((x-r)+.5)/M,e] for x in q];U.append(u if e else u[::-1])
    F=np.array(F);U=np.array(U);p=V[F];nn=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]);c=p.mean(1);m=C[np.linalg.norm(c[:,None]-C[None],axis=2).argmin(1)];s=((c-m)*nn).sum()
    return V,(F if s>0 else F[:,::-1]),(U if s>0 else U[:,::-1])
def shape(d):
    """radius of the round body for directions in its own frame: side, forward, up. A soft box, a little wider below"""
    d=nz(d);p=PW;r=(np.abs(d[...,0]/R0[0])**p+np.abs(d[...,1]/R0[1])**p+np.abs(d[...,2]/R0[2])**p)**(-1/p);return r*(1-.215*np.maximum(d[...,2],0)**2)      # the chin is full and round
def body():
    n=14;u=np.tan(np.linspace(-1,1,n+1)*np.pi/4);ids={};V=[];F=[];U=[];hole=[]
    MW,MH,MZ=MOUTH      # half width and half height of the mouth, its middle
    def pt(d):
        k=tuple(np.round(nz(np.array(d,float)),5))
        if k not in ids:ids[k]=len(V);V.append(np.array(k)*shape(np.array(k)))
        return ids[k]
    face=[(lambda a,b:(a,1,b)),(lambda a,b:(-a,-1,b)),(lambda a,b:(1,-a,b)),(lambda a,b:(-1,a,b)),(lambda a,b:(a,-b,1)),(lambda a,b:(a,b,-1))]
    i0,i1,j0,j1=3,11,3,10
    for fi,g in enumerate(face):
        for i in range(n):
            for j in range(n):
                if fi==0 and i0<=i<i1 and j0<=j<j1:continue
                F.append([pt(g(u[i],u[j])),pt(g(u[i+1],u[j])),pt(g(u[i+1],u[j+1])),pt(g(u[i],u[j+1]))]);a=GM+(1-2*GM)*np.array([[i,j],[i+1,j],[i+1,j+1],[i,j+1]])/n;U.append((a+[fi%3,fi//3])/[3,2])
    ring=[(i,j0) for i in range(i0,i1)]+[(i1,j) for j in range(j0,j1)]+[(i,j1) for i in range(i1,i0,-1)]+[(i0,j) for j in range(j1,j0,-1)];rid=[pt(face[0](u[i],u[j])) for i,j in ring];V=np.array(V);m=len(rid)
    # the opening: a rounded box, upper edge a little arched, as on the original
    t=np.array([((i-(i0+i1)/2)/((i1-i0)/2),(j-(j0+j1)/2)/((j1-j0)/2)) for i,j in ring]);p=3.4;l=(np.abs(t)**p).sum(1)**(1/p);e=t/l[:,None];edge=np.c_[e[:,0]*MW,0*e[:,0],MZ+e[:,1]*MH+.5*(1-e[:,0]**2)*(e[:,1]>.5)]
    def onb(x,z):      # forward place on the body for side and up
        y=np.full(len(x),9.)
        for _ in range(30):d=np.c_[x,y,z];r=np.linalg.norm(d,axis=1);y=y+(shape(d)-r)*.9
        return y
    edge[:,1]=onb(edge[:,0],edge[:,2]);dv=edge-V[rid];k=cKDTree(V[rid]).query(V);w=np.exp(-(k[0]/3.6)**2)[:,None]*(V[:,1:2]>2);V=V+dv[k[1]]*w;V[rid]=edge
    q=V[:,1]>2;q2=q.copy();q2[rid]=False;V[q2]=V[q2]*(shape(V[q2])/np.linalg.norm(V[q2],axis=1))[:,None]
    # the mouth goes into the body: lip, wall, back
    rows=[np.array(rid)];X=[V];F2=[];nn=len(V);RR=[edge]
    prof=[(1.03,.42),(.97,.35),(.93,-.7),(.90,-2.6),(.80,-4.6),(.55,-5.6)];cz=np.array([0,0,MZ])
    MV=[edge.copy()];
    for s,d in prof:r=cz+(edge-cz)*[s,1,s];r[:,1]=edge[:,1]*(1 if d>-1 else .5)+(0 if d>-1 else .5*edge[:,1].mean())+d;MV.append(r)
    MV=np.concatenate(MV);nr=len(prof)+1;MF=[[a*m+b,a*m+(b+1)%m,(a+1)*m+(b+1)%m,(a+1)*m+b] for a in range(nr-1) for b in range(m)];MU=[[[b/m,a/nr],[(b+1)/m,a/nr],[(b+1)/m,(a+1)/nr],[b/m,(a+1)/nr]] for a in range(nr-1) for b in range(m)]
    # back wall: the last ring closed by a grid of quads
    na,nb=i1-i0,j1-j0;last=(nr-1)*m;R_=MV[last:last+m];g={};
    for k_,(i,j) in enumerate(ring):g[(i-i0,j-j0)]=last+k_
    ex=[];c=R_.mean(0)
    for i in range(1,na):
        for j in range(1,nb):
            a=(R_[ring.index((i0+i,j0))]*(1-j/nb)+R_[ring.index((i0+i,j1))]*(j/nb));b_=(R_[ring.index((i0,j0+j))]*(1-i/na)+R_[ring.index((i1,j0+j))]*(i/na));p_=(a+b_)/2;p_[1]-=.5*(1-((i/na*2-1)**2+(j/nb*2-1)**2)/2);g[(i,j)]=len(MV)+len(ex);ex.append(p_)
    MV=np.r_[MV,ex];
    for i in range(na):
        for j in range(nb):MF.append([g[(i,j)],g[(i+1,j)],g[(i+1,j+1)],g[(i,j+1)]]);MU.append([[(i+a)/na,.9+.1*(j+b)/nb] for a,b in((0,0),(1,0),(1,1),(0,1))])
    MF=np.array(MF);MU=np.array(MU);p_=MV[MF[:m]];n_=np.cross(p_[:,2]-p_[:,0],p_[:,3]-p_[:,1])
    if n_[:,1].sum()<0:MF=MF[:,::-1];MU=MU[:,::-1]
    F=np.array(F);U=np.array(U);p_=V[F];s=(np.cross(p_[:,2]-p_[:,0],p_[:,3]-p_[:,1])*p_.mean(1)).sum()
    if s<0:F=F[:,::-1];U=U[:,::-1]
    return V,F,U,MV,MF,MU,edge,(MW,MH,MZ)
NB=[];LAY=[]
def wool(V,F,U,edge):
    """thin layers over the round body. Every layer keeps only the places where the wool is higher than it"""
    import bagfur as BF
    assert edge[:,1].min()>6;q=V;P=pull(V);p_=P[F];fn=np.cross(p_[:,2]-p_[:,0],p_[:,3]-p_[:,1]);n=np.zeros_like(P);[np.add.at(n,F[:,a],fn) for a in range(4)];n=nz(n);n*=np.sign((n*(q-[0,0,0])).sum())
    fm=BF.facem(q,1.2);P=P-n*(.9*(1-fm))[:,None];t=np.clip((n[:,2]-.45)/.4,0,1)[:,None];d=np.array([0,-.3,-1.])*(1-t)+np.array([0,-1.,-.1])*t;d=nz(d-n*(d*n).sum(1)[:,None])
    H=BF.make();b=BOX['body'];m=.012;uv=np.array([b[0]+m,b[1]+m])+U*np.array([b[2]-2*m,b[3]-2*m]);lo=np.floor(uv.min(1)*[BF.RW,BF.RH]).astype(int);hi=np.ceil(uv.max(1)*[BF.RW,BF.RH]).astype(int);mx=np.array([H[a[1]:c[1]+1,a[0]:c[0]+1].max() for a,c in zip(lo,hi)]);inner=(q[F].mean(1)[:,0]<-9.5)
    for k in range(NL+1):
        h=k/(NL+.6);keep=(mx>h)&~(inner&(k>5)&(k%2==1)) if k else np.ones(len(F),bool);X=P+n*(TH*h)+d*(TH*.62*h**1.7);add(raw(X),F[keep],U[keep],'body',k);NB.extend(n);LAY.extend([h]*len(X))
def build():
    rg=np.random.default_rng(7);V,F,U,MV,MF,MU,edge,(MW,MH,MZ)=body();wool(V,F,U,edge);add(loc(MV),MF,MU,'mouth')
    at=lambda x,z:(lambda y:np.array([x,y,z]))(np.interp(0,[0],[0]) if 0 else [y for y in np.linspace(14,-2,161) if np.linalg.norm([x,y,z])<=shape(np.array([x,y,z]))][0])
    for s in(1,-1):
        # eye: a black bead, taller than wide
        c=at(5.4*s,EZ);nn=nz(c*[1/R0[0]**2,1/R0[1]**2,1/R0[2]**2]);t=np.linspace(-1,1,7);C=c+np.outer(t*1.38,nz(up-nn*nn[2]));k=np.sqrt(np.maximum(1-t**2,.02));v,f,u=tube(C,k*.98,k*.62,np.tile(nn,(7,1)),12);add(loc(v),f,u,'eye')
        # ear: round, with a hollow in front
        b=np.array([9.6*s,-.6,9.6]);ax=nz(np.array([.62*s,0,.8]));t=np.linspace(0,1,7);C=b+np.outer(t*5.4,ax);W=np.array([1.9,2.7,3.1,3.1,2.7,1.8,.55]);D=np.array([1.5,1.5,1.35,1.2,1.,.8,.35]);v,f,u=tube(C,W,D,np.tile([0,1.,0],(7,1)),12);h=np.exp(-(np.linalg.norm((v-(b+ax*2.9))*[1,0,1],axis=1)/1.7)**2);v=v-np.outer(h*1.1*(v[:,1]>b[1]),[0,1.,0]);add(loc(v),f,u,'ear')
        # young carabao horn: a short thick stub that just comes out, bends out and up, with a round tip and two soft rings
        P=np.array([[5.2,.9,9.0],[6.7,.8,11.0],[7.7,.6,13.0],[7.8,.5,15.0]])*[s,1,1];n=14;t=np.sin(np.linspace(0,1,n)*np.pi/2);qh=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];C=CubicSpline(qh,P)(t*qh[-1]);r=1.75*(1-.42*t)*np.sqrt(np.maximum(1-np.clip((t-.80)/.2,0,1)**2,.012));r=r*(1+.05*np.sin(t*4*np.pi)*(t<.6));T=nz(np.gradient(C,axis=0));N=nz(np.cross(T,np.tile([0,1.,0],(n,1))));v,f,u=tube(C,r*1.08,r*.9,N,10);add(loc(v),f,u,'horn')
        # tooth of the lower jaw
        c=np.array([4.5*s,edge[:,1].max()-.5,MZ-MH+.1]);t=np.linspace(0,1,5);C=c+np.outer(t*2.0,np.array([.05*s,.06,1.]));v,f,u=tube(C,np.array([1.0,1.02,.98,.78,.25]),np.array([.65,.66,.62,.48,.16]),np.tile([0,1.,0],(5,1)),8);add(loc(v),f,u,'tooth')
        # feet: four short chubby stubs with a split between two toes
        for fy in(4.6,-4.2):
            b=np.array([6.0*s,fy,-R0[2]+2.2]);t=np.linspace(0,1,8);C=b+np.outer(t*-5.3,up)+np.outer(t**2*.7,np.array([0,1.,0]));C[:,1]+=LG*np.sign(fy);v,f,u=tube(C,np.array([1.7,1.9,2.1,2.3,2.4,2.2,1.6,.6]),np.array([1.6,1.8,2.0,2.2,2.4,2.2,1.6,.6]),np.tile([0,1.,0],(8,1)),12);x_=v[:,0]-b[0];lo_=np.clip((b[2]-1.8-v[:,2])/2.6,0,1);v[:,1]-=1.0*np.exp(-(x_/.55)**2)*lo_*(v[:,1]>C[:,1].mean());add(raw(v),f,u,'foot')
    # tongue: a soft pillow with a line in the middle
    n=9;t=np.linspace(0,1,n);C=np.c_[0*t,1.0+t*(edge[:,1].min()-2.2),MZ-MH+1.0+1.2*np.sin(np.pi*np.minimum(t*.9+.15,1))];W=np.array([4.2,4.9,5.2,5.3,5.2,4.9,4.3,3.2,1.2]);D=np.array([1.0,1.2,1.3,1.35,1.3,1.2,1.05,.85,.4]);v,f,u=tube(C,W,D,np.tile([0,0,1.],(n,1)),12);v[:,2]-=.35*np.exp(-(v[:,0]/.6)**2)*(v[:,2]>np.interp(v[:,1],C[:,1],C[:,2]));add(loc(v),f,u,'tongue')
def fit_body(V,part,tid):
    """behind, the bag lies flat against shirt and shorts: nothing goes into the hero"""
    P=pickle.load(open('parts.pkl','rb'))['P'];A=P['tee'],P['shorts'];SV=np.concatenate([a[0] for a in A]);ST_=np.concatenate([tri(A[0][1]),tri(A[1][1])+len(A[0][0])]);tn=nz(np.cross(SV[ST_[:,1]]-SV[ST_[:,0]],SV[ST_[:,2]]-SV[ST_[:,0]]));tr=cKDTree(SV[ST_].mean(1));q=closest(SV,ST_,V,30)
    # the outline of the hero along the push direction, smooth
    ph=nz(np.array([1.,-.12,0]));o=V-ph*40;h=ray(SV,ST_,o,np.tile(ph,(len(V),1)),'far');dep=np.where(np.isfinite(h),h-40,-99)+.45;inn=dep>0;dd=np.where(inn,dep,0);return dd,ph
if __name__=='__main__':
    build();V=np.concatenate(VV);F=np.concatenate(FF);U=np.concatenate(UU);part=np.array(PP);tid=np.array(TF)
    dd,ph=fit_body(V,part,tid);y=(V-C0)@ph;lo=y.min();print('deepest in the hero',dd.max().round(1),'cm')
    k=np.clip(dd,0,None);V=V+np.outer(k,ph)
    # soft light: a lock takes most of its light from the round body under it, so wool reads as one soft mass
    p_=V[F];fn=np.cross(p_[:,2]-p_[:,0],p_[:,3]-p_[:,1]);NN=np.zeros_like(V);[np.add.at(NN,F[:,a],fn) for a in range(4)];NN=nz(NN);nb=np.array(NB);tm=part=='body';NN[tm]=nz(nb[:,:1]*rt+nb[:,1:2]*fw+nb[:,2:3]*up);lay=np.zeros(len(V));lay[tm]=LAY
    u_=np.unique(F);mp=np.full(len(V),-1);mp[u_]=np.arange(len(u_));F=mp[F];V,NN,part,tid,lay=V[u_],NN[u_],part[u_],tid[u_],lay[u_];k_=1-lay      # inner layers are in the shade of the wool above them
    COL=np.c_[1-.30*k_**1.3,1-.31*k_**1.3,1-.20*k_**1.3,np.where(lay>0,.1/np.maximum(lay,1e-3),60.)];COL[part!='body']=1
    b_=V[(part=='body')&(lay<.8)];e_=np.ptp(b_,0);print('length %.1f height %.1f thick %.1f, length to height %.2f'%(e_[1],e_[2],e_[0],e_[1]/e_[2]))
    print('points',len(V),'quads',len(F),V.min(0).round(1),V.max(0).round(1));pickle.dump(dict(V=V,F=F,UV=U,N=NN,COL=COL,part=part,tid=tid,BOX=BOX,C0=C0,fw=fw,rt=rt),open('bag.pkl','wb'))
