"""the fluffy creature bag of Jopay in clean quads. Same round body, face, wide mouth, two low teeth, round ears and teal feet as the ORIGINAL bag. New: carabao horns in place of the red ones. Writes bag.pkl"""
import pickle,sys,numpy as np
from fit import *
from pv import tri
from scipy.interpolate import CubicSpline,PchipInterpolator
SC=.73;LG=15.4      # size of the whole creature, and how far the face and the rump go apart: 2 long to 1 high
C0=np.array([26.,1.,73.5]);R0=np.array([13.6,10.6,11.4]);YAW=0.      # it stands along the left hip and looks ahead, as the hero does

fw=np.array([np.sin(YAW),-np.cos(YAW),0]);rt=np.array([np.cos(YAW),np.sin(YAW),0]);up=np.array([0,0,1.])      # rt: to the left hand of the hero
ss=lambda y:np.sin(np.pi/2*np.clip(np.asarray(y)/6.,-1,1));st1=lambda y:1+LG*np.pi/12*np.cos(np.pi/2*np.clip(np.asarray(y)/6.,-1,1))      # the round body pulled long: the ends keep their shape
def pull(P):P=np.array(P,float);P[...,1]=P[...,1]+LG*ss(P[...,1]);return P
raw=lambda P:SC*(np.asarray(P)[...,:1]*rt+np.asarray(P)[...,1:2]*fw+np.asarray(P)[...,2:3]*up)+C0      # side, forward, up
loc=lambda P:raw(np.asarray(P)+[0,LG,0])      # parts of the face end
VV=[];FF=[];UU=[];PP=[];TF=[];_o=0
BOX=dict(body=(0,0,.5,.5),tuft=(.5,0,.25,.5),mouth=(.75,0,.25,.25),ear=(.75,.25,.25,.25),horn=(0,.5,.5,.25),foot=(.5,.5,.25,.25),tooth=(.75,.5,.12,.25),eye=(.875,.5,.125,.25),tongue=(0,.75,.25,.25))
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
    d=nz(d);p=2.35;r=(np.abs(d[...,0]/R0[0])**p+np.abs(d[...,1]/R0[1])**p+np.abs(d[...,2]/R0[2])**p)**(-1/p);return r*(1-.05*d[...,2])
def body():
    n=14;u=np.tan(np.linspace(-1,1,n+1)*np.pi/4);ids={};V=[];F=[];U=[];hole=[]
    MW,MH,MZ=7.6,4.7,-.6      # half width and half height of the mouth, its middle
    def pt(d):
        k=tuple(np.round(nz(np.array(d,float)),5))
        if k not in ids:ids[k]=len(V);V.append(np.array(k)*shape(np.array(k)))
        return ids[k]
    face=[(lambda a,b:(a,1,b)),(lambda a,b:(-a,-1,b)),(lambda a,b:(1,-a,b)),(lambda a,b:(-1,a,b)),(lambda a,b:(a,-b,1)),(lambda a,b:(a,b,-1))]
    i0,i1,j0,j1=3,11,4,10
    for fi,g in enumerate(face):
        for i in range(n):
            for j in range(n):
                if fi==0 and i0<=i<i1 and j0<=j<j1:continue
                F.append([pt(g(u[i],u[j])),pt(g(u[i+1],u[j])),pt(g(u[i+1],u[j+1])),pt(g(u[i],u[j+1]))]);a=np.array([[i,j],[i+1,j],[i+1,j+1],[i,j+1]])/n;U.append((a+[fi%3,fi//3])/[3,2])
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
def grow(p,d,L,w,lift,tk=.42,n=5,M=6,nn=None):
    """a curl of fluff: starts under the fur at p, runs along d and stands off at the tip"""
    nn=nz(p) if nn is None else nn;d=nz(d-nn*(d@nn));u=np.linspace(0,1,n);C=p+np.outer(u*L,d)+np.outer(-.7+1.3*np.sin(np.minimum(u*1.5,1)*np.pi/2)+(lift-.6)*u**2.2,nn);C=C*(1-.0*u[:,None]);W=np.array([.75,1.,.95,.62,.10])*w;D=np.array([.8,1.,.9,.6,.14])*w*tk;return tube(C,W,D,np.tile(nn,(n,1)),M)
def build():
    rg=np.random.default_rng(7);V,F,U,MV,MF,MU,edge,(MW,MH,MZ)=body();assert edge[:,1].min()>6;add(raw(pull(V)),F,U,'body');add(loc(MV),MF,MU,'mouth')
    # fluff, in rings from the bottom to the top like tiles on a roof
    tid=0;rows=[(-60,9,3.6,2.4),(-44,13,5.0,2.5),(-27,16,5.0,2.45),(-10,17,4.9,2.4),(7,17,4.8,2.35),(24,16,4.7,2.3),(41,13,4.4,2.2),(58,9,4.1,2.1),(76,5,3.8,2.0)]
    ES=np.array([[5.4,0,7.0],[-5.4,0,7.0]])
    for k,(el,m,L,w) in enumerate(rows):
        L*=1.36;w*=1.45;al=np.linspace(0,2*np.pi,721);dl=np.c_[np.sin(al)*np.cos(np.radians(el)),np.cos(al)*np.cos(np.radians(el)),0*al+np.sin(np.radians(el))];pl=pull(dl*shape(dl)[:,None]);ql=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pl,axis=0),axis=1))];m=int(round(ql[-1]/(w*1.52)))
        for i in range(m):
            a=np.interp((i+.5*(k%2)+rg.uniform(-.13,.13))/m%1*ql[-1],ql,al);e=np.radians(el+rg.uniform(-3,3));d=np.array([np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e)]);p=d*shape(d)
            if p[1]>3:      # the face stays free: mouth and eyes
                x,z=p[0],p[2]
                if abs(x)<MW+1.6 and MZ-MH-1.0<z<MZ+MH+3.8:continue
                if z>MZ+MH-1 and np.hypot(x-np.sign(x)*5.4,z-7.0)<2.4+L*.55:continue
                if abs(x)<4.6 and 5<z<9.5:continue
            dn=np.array([d[0]*.55,d[1]*.3,-1.]) if el<52 else np.array([d[0]*1.4+.05,d[1]*1.2,-.1])
            if p[1]>3 and p[2]<MZ-MH-1 and abs(p[0])<MW+1:dn=np.array([d[0]*.5,0,-1.])
            nn=nz(p*[1,1/st1(p[1]),1]);dn=dn*[1,.6 if abs(p[1])<6 else 1,1];v,f,u=grow(pull(p),dn,L*rg.uniform(.9,1.1),w*rg.uniform(.92,1.08),rg.uniform(.9,1.5),nn=nn);add(raw(v),f,u,'tuft',tid);tid+=1
    # short curls frame the mouth and the brow
    for x,z,dx,dz,L,w in((-9.2,2.6,-1,-.35,3.2,1.5),(9.2,2.6,1,-.35,3.2,1.5),(-9.4,-2.,-1,-.6,3.3,1.6),(9.4,-2.,1,-.6,3.3,1.6),(-7.6,-6.,-.7,-1,3.2,1.6),(7.6,-6.,.7,-1,3.2,1.6),(-4.,-6.7,-.3,-1,3.2,1.7),(4.,-6.7,.3,-1,3.2,1.7),(0,-6.9,0,-1,3.3,1.8),(-1.9,10.4,-.4,1,3.,1.4),(1.9,10.4,.4,1,3.,1.4),(0,9.8,.05,1,3.6,1.5),(-8.8,8.2,-1,.5,3.2,1.5),(8.8,8.2,1,.5,3.2,1.5)):
        y=9.
        for _ in range(30):d=np.array([x,y,z]);y+=(shape(d)-np.linalg.norm(d))*.9
        v,f,u=grow(np.array([x,y,z]),np.array([dx,0,dz]),L,w,.9);add(loc(v),f,u,'tuft',tid);tid+=1
    at=lambda x,z:(lambda y:np.array([x,y,z]))(np.interp(0,[0],[0]) if 0 else [y for y in np.linspace(14,-2,161) if np.linalg.norm([x,y,z])<=shape(np.array([x,y,z]))][0])
    for s in(1,-1):
        # eye: a black bead, taller than wide
        c=at(5.4*s,6.7);nn=nz(c*[1/R0[0]**2,1/R0[1]**2,1/R0[2]**2]);t=np.linspace(-1,1,7);C=c+np.outer(t*1.38,nz(up-nn*nn[2]));k=np.sqrt(np.maximum(1-t**2,.02));v,f,u=tube(C,k*.98,k*.62,np.tile(nn,(7,1)),12);add(loc(v),f,u,'eye')
        # ear: round, with a hollow in front
        b=np.array([9.6*s,-.6,9.6]);ax=nz(np.array([.62*s,0,.8]));t=np.linspace(0,1,7);C=b+np.outer(t*5.4,ax);W=np.array([1.9,2.7,3.1,3.1,2.7,1.8,.55]);D=np.array([1.5,1.5,1.35,1.2,1.,.8,.35]);v,f,u=tube(C,W,D,np.tile([0,1.,0],(7,1)),12);h=np.exp(-(np.linalg.norm((v-(b+ax*2.9))*[1,0,1],axis=1)/1.7)**2);v=v-np.outer(h*1.1*(v[:,1]>b[1]),[0,1.,0]);add(loc(v),f,u,'ear')
        # carabao horn: out to the side, back and up in one wide curve, thick and flat at the base, with rings
        P=np.array([[3.6,.6,9.4],[5.9,.3,11.6],[8.4,-.5,13.0],[10.9,-1.4,14.7],[12.4,-1.9,17.2],[12.1,-1.7,19.8]])*[s,1,1];q=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=20;t=np.linspace(0,1,n);C=CubicSpline(q,P)(t*q[-1]);r=1.62*(1-t)**.6+.07;r=r*(1+.045*np.cos(t*n*np.pi)*(t<.72));T=nz(np.gradient(C,axis=0));N=nz(np.cross(T,np.tile([0,1.,0],(n,1))));v,f,u=tube(C,r*1.12,r*.80,N,10);add(loc(v),f,u,'horn')
        # tooth of the lower jaw
        c=np.array([4.5*s,edge[:,1].max()-.5,MZ-MH+.1]);t=np.linspace(0,1,5);C=c+np.outer(t*2.1,np.array([.05*s,.06,1.]));v,f,u=tube(C,np.array([.95,.92,.8,.55,.12]),np.array([.6,.58,.5,.36,.1]),np.tile([0,1.,0],(5,1)),8);add(loc(v),f,u,'tooth')
        # feet: four soft stubs of two toes
        for fy in(4.2,-3.6):
            for tx in(-1.0,1.0):
                b=np.array([6.6*s+tx,fy+.25*(tx*s),-R0[2]+1.0]);t=np.linspace(0,1,6);C=b+np.outer(t*-5.6,up)+np.outer(t*.3,np.array([0,1.,0]));C[:,1]+=LG*np.sign(fy);v,f,u=tube(C,np.array([1.0,1.12,1.2,1.15,.85,.35]),np.array([1.1,1.25,1.4,1.35,1.0,.4]),np.tile([0,1.,0],(6,1)),8);add(raw(v),f,u,'foot')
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
    b_=V[(part=='body')|(part=='tuft')];e_=np.ptp(b_,0);print('length %.1f height %.1f thick %.1f, length to height %.2f'%(e_[1],e_[2],e_[0],e_[1]/e_[2]))
    print('points',len(V),'quads',len(F),V.min(0).round(1),V.max(0).round(1));pickle.dump(dict(V=V,F=F,UV=U,part=part,tid=tid,BOX=BOX,C0=C0,fw=fw,rt=rt),open('bag.pkl','wb'))
