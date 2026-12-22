# Pure numpy skirt solver, run in parallel without opening Blender: solve.py geo.npz job.npz ...
import numpy as np,sys,json,time
NC,NJ=8,5
CAPS=[('thigh_l','calf_l'),('calf_l','foot_l'),('thigh_r','calf_r'),('calf_r','foot_r'),('foot_l','ball_l'),('foot_r','ball_r')]
NS=7
def nrm(v):return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def swing(a,b):
    """Smallest rotation from direction a to b."""
    v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c+1e-6)
def upright(R):
    """Which way she faces, taken from the hip line, so leaning or sitting back never flips front and back."""
    x=R[:,0].copy();x[2]=0;x=nrm(x);z=np.array([0,0,1.]);return np.stack([x,np.cross(z,x),z],1)
class S:
    def __init__(s,g):
        s.rest=g['rest'];s.pinv=np.linalg.inv(g['pel']);s.rad=np.r_[np.array(g['rad']),[[.036,.03],[.036,.03]]];s.L=np.linalg.norm(np.diff(s.rest,axis=1),axis=2);s.ring=np.linalg.norm(s.rest-np.roll(s.rest,-1,0),axis=2)
        s.caprest=dict(l=g['tl'],r=g['tr'])
        W=[];O=[];RS=[];cen=s.rest[:,0].mean(0);o0=s.rest[:,2]-cen;o0[:,2]=0;s.o0=nrm(o0)
        for i in range(NC):
            for a in(0,.25,.5,.75):
                o=nrm(s.o0[i]*(1-a)+s.o0[(i+1)%NC]*a)
                for q in np.linspace(0,4,17)[2:]:
                    j=min(int(q),3);t=q-j;w=np.zeros((NC,NJ));k=(i+1)%NC
                    w[i,j]+=(1-a)*(1-t);w[i,j+1]+=(1-a)*t;w[k,j]+=a*(1-t);w[k,j+1]+=a*t;W.append(w.ravel());O.append(o);RS.append(min(1,.35+.42*q))
        s.W=np.array(W);s.O=np.array(O);s.RS=np.array(RS);m=np.ones((NC,NJ));m[:,0]=0;f=m.ravel()
        den=(s.W**2*f).sum(1);s.Wd=s.W*f/np.maximum(den,1e-6)[:,None]
    def spheres(s,m):
        C=[];R=[]
        for k,(a,b) in enumerate(CAPS):
            A,Bp=m[a][:3,3],m[b][:3,3]
            for t in np.linspace(.08 if 'thigh' in a else 0,1 if 'thigh' in a else .92,NS):C.append(A+(Bp-A)*t);R.append(s.rad[k][0]*(1-t)+s.rad[k][1]*t)
        return np.array(C),np.array(R)
    def outward(s,m,Rp):
        """For each leg part: which way is outside, per sample point. It turns with the leg only on the side the leg swings to."""
        U=s.O@upright(Rp).T;r=[]
        # outside is judged from an upright waist, so sitting back does not tip it over
        for k,(a,b) in enumerate(CAPS):
            d=nrm(m[b][:3,3]-m[a][:3,3]);down=np.array([0,0,-1.]);
            if d@down>.999 or 'foot' in a:r.append(r[1 if a=='foot_l' else 3] if 'foot' in a else U);continue
            Q=swing(down,d) if d@down>-.95 else np.eye(3);T=U@Q.T
            h=d.copy();h[2]=0;h=h/(np.linalg.norm(h)+1e-9);ah=(U@h);w=np.clip(np.where(ah>0,ah*2.2+.15,-ah*2.2 if 'thigh' in a else 0),0,1)[:,None];r.append(nrm(U*(1-w)+T*w))
        return np.array(r)
    def solve(s,F,loop=False,wind=(0,0,0),sub=4,it=8,gap=.008,lift=26,pre=22,fps=30,hold0=None):
        nF=len(F);dt=1/fps/sub;g=np.array([0,0,-7.5]);wind=np.array(wind,float)
        if loop:seq=list(range(nF-1))*4+[nF-1];start=(nF-1)*3
        else:seq=[0]*pre+list(range(nF));start=pre
        out=np.zeros((nF,NC,NJ,3));tf=lambda M,P:P@M[:3,:3].T+M[:3,3]
        P=tf(F[seq[0]]['pelvis']@s.pinv,s.rest);V=np.zeros_like(P);pr=seq[0]
        stiff=np.array([1,.16,.07,.04,.03])[None,:,None]
        for n_,k in enumerate(seq):
            a,b=F[pr],F[k];Ca,R=s.spheres(a);Cb,_=s.spheres(b);pa,pb=a['pelvis']@s.pinv,b['pelvis']@s.pinv
            Oa=s.outward(a,pa[:3,:3]);Ob=s.outward(b,pb[:3,:3]);lim=np.radians(s.lim(b,pb,lift));Ta,Tb=s.target(a,pa),s.target(b,pb);Oh=s.o0@upright(pb[:3,:3]).T;Of=s.seat(b,pb)
            for q in range(1,sub+1):
                u=q/sub;pm=pa*(1-u)+pb*u;U_,_,Vt=np.linalg.svd(pm[:3,:3]);pm[:3,:3]=U_@Vt;tgt=Ta*(1-u)+Tb*u;C=Ca*(1-u)+Cb*u;Od=nrm(Oa*(1-u)+Ob*u)
                Os=np.repeat(Od,NS,0)                       # sphere, sample, xyz
                old=P.copy();V+=dt*(g+2.4*(wind-V));sp=np.linalg.norm(V,axis=2,keepdims=True);V*=np.minimum(1,5/np.maximum(sp,1e-6));P=P+V*dt
                P+=(tgt-P)*stiff;P[:,0]=tgt[:,0]
                for _ in range(it):
                    # straight as cloth is: no zigzag down a chain
                    for j in(1,2,3):
                        mid=(P[:,j-1]+P[:,j+1])/2 if j<4 else P[:,j];P[:,j]+=(mid-P[:,j])*.10
                    e=np.roll(P,-1,0)-P;l=np.linalg.norm(e,axis=2);c=np.clip(l,.5*s.ring,1.28*s.ring);k_=((l-c)/np.maximum(l,1e-6)*.5)[...,None]*e;k_[:,0]=0;P+=k_;P-=np.roll(k_,1,0)
                    X=s.W@P.reshape(-1,3)
                    D=X[None]-C[:,None];al=(D*Os).sum(2);pe2=(D*D).sum(2)-al*al;rr=(R+gap)[:,None]*s.RS;h=np.sqrt(np.maximum(rr*rr-pe2,0));pen=np.where(pe2<rr*rr,h-al,0)
                    pen=np.clip(pen,0,.2);w=pen.max(0)
                    if w.max()>1e-5:
                        b_=pen.argmax(0);dv=Os[b_,np.arange(len(X))]*w[:,None];hit=w>1e-5
                        nW=(np.abs(s.Wd)>0)&hit[:,None];
                        # strongest push wins, softened, so one knee does not lift the whole skirt
                        T=s.Wd[:,:,None]*dv[:,None];mg=np.linalg.norm(T,axis=2);wt=mg**2;P+=(((wt[:,:,None]*T).sum(0))/np.maximum(wt.sum(0),1e-12)[:,None]).reshape(P.shape)*.7
                    P[:,1:,2]=np.maximum(P[:,1:,2],.012)
                    for j in range(1,NJ):
                        dv=nrm(P[:,j]-P[:,j-1]);ang=np.arccos(np.clip(-dv[:,2],-1,1));lm=lim[j];o=ang>lm
                        if o.any():
                            hz=dv.copy();hz[:,2]=0;hz=nrm(hz);dv[o]=(hz*np.sin(lm)[:,None]-np.array([0,0,1.])*np.cos(lm)[:,None])[o]
                        # cloth may fold in a little, never swing over to the other side
                        t_=(dv*Oh).sum(1);tl_=np.where(lim[1]>1.22,-.05,-.38);b_=t_<tl_
                        if b_.any():dv[b_]=nrm(dv[b_]+Oh[b_]*(tl_-t_)[b_][:,None])
                        P[:,j]=s.lay(P[:,j-1],dv,s.L[:,j-1],Of)
                V=(P-old)/dt*.98
            if n_>=start:out[n_-start]=P
            pr=k
        # light smoothing over time removes solver buzz, never changes the hips
        def sm(o):
            q=o.copy()
            if loop:c=o[:-1];q[:-1]=.25*np.roll(c,1,0)+.5*c+.25*np.roll(c,-1,0);q[-1]=q[0]
            else:q[1:-1]=.25*o[:-2]+.5*o[1:-1]+.25*o[2:]
            return q
        rel=out-out[:,:,:1];
        if loop:
            e=rel[-1]-rel[0]
            for f in range(nF):rel[f]-=e*(f/(nF-1))
        rel=sm(rel);o2=out.copy()
        for f in range(nF):
            for j in range(1,NJ):
                dv=nrm(rel[f][:,j]-rel[f][:,j-1]);o2[f][:,j]=s.lay(o2[f][:,j-1],dv,s.L[:,j-1],s.seat(F[f],F[f]['pelvis']@s.pinv))
        return o2
    def seat(s,m,pm):
        """Which way cloth spreads on the floor: outward when she stands, along the legs when she sits on it."""
        v=sum(nrm(m['calf_'+q][:3,3]-m['thigh_'+q][:3,3]) for q in'lr')/2;v[2]=0
        return nrm(s.o0@upright(pm[:3,:3]).T+2.6*v)
    def lay(s,p,dv,L,O,fl=.012):
        """Next node down a chain. If it would go through the floor, the cloth spreads out along the floor instead."""
        q=p+dv*L[:,None];u=q[:,2]<fl
        if u.any():
            dz=np.clip(fl-p[u,2],-L[u]*.999,L[u]*.999);h=dv[u].copy();h[:,2]=0;h=nrm(h*.4+O[u]);q[u]=p[u]+h*np.sqrt(L[u]**2-dz**2)[:,None];q[u,2]=p[u,2]+dz
        return q
    def target(s,m,pm):
        """Rest shape that sits on the thighs: each chain turns with the thigh it hangs over."""
        T=s.rest@pm[:3,:3].T+pm[:3,3];o=s.o0@upright(pm[:3,:3]).T;down=np.array([0,0,-1.]);out=T.copy()
        side=np.clip(.5+s.o0[:,0]*1.2,0,1);acc=np.zeros_like(T);cur={}
        for sd,wt in(('l',side),('r',1-side)):
            d=nrm(m['calf_'+sd][:3,3]-m['thigh_'+sd][:3,3]);h=d.copy();h[2]=0;h=h/(np.linalg.norm(h)+1e-9);d0=nrm(pm[:3,:3]@nrm(s.caprest[sd]))
            Q=swing(d0,d) if d0@d>-.95 else np.eye(3);w=np.clip((o@h)*1.6+.2,0,1)[:,None,None]*min(1,np.linalg.norm(d-down)*2)
            off=T-T[:,:1];acc+=wt[:,None,None]*(T[:,:1]+off*(1-w)+(off@Q.T)*w)
        # the lower half also turns with a shin that swings back
        for sd,wt in(('l',side),('r',1-side)):
            d=nrm(m['foot_'+sd][:3,3]-m['calf_'+sd][:3,3]);h=d.copy();h[2]=0;l=np.linalg.norm(h);h=h/(l+1e-9)
            if l>.3 and d[2]>-.95:
                Q=swing(down,d);w=(np.clip((o@h)*1.5-.1,0,1)*wt*min(1,(l-.3)*3))[:,None,None];off=acc[:,2:]-acc[:,2:3];acc[:,2:]=acc[:,2:3]+off*(1-w)+(off@Q.T)*w
        # sitting: cloth on top of a raised leg lies along the thigh, then along the shin, instead of standing off it
        for sd,wt in(('l',side),('r',1-side)):
            t_,c_=m['thigh_'+sd][:3,3],m['calf_'+sd][:3,3];d=nrm(c_-t_);e=nrm(m['foot_'+sd][:3,3]-c_);h=d.copy();h[2]=0;h=h/(np.linalg.norm(h)+1e-9);up=np.clip((d[2]+.72)/.35,0,1)*np.clip((e@h-.15)/.25,0,1)
            if up>0:
                w=(np.clip((o@h)*1.5-.2,0,1)*np.clip(wt*1.5,0,1)*up)[:,None];seg=np.diff(acc,axis=1);ln=np.linalg.norm(seg,axis=2,keepdims=True)
                for j in range(4):
                    dn=d if j<2 else nrm(e+np.array([0,0,-.25]));seg[:,j]=nrm(nrm(seg[:,j])*(1-w)+dn*w)*ln[:,j]
                acc[:,1:]=acc[:,:1]+np.cumsum(seg,1)
        for j in range(1,NJ):
            if j==1:src=acc.copy()
            acc[:,j]=s.lay(acc[:,j-1],nrm(src[:,j]-src[:,j-1]),s.L[:,j-1],s.seat(m,pm))
        return acc
    def lim(s,m,pm,lift):
        a=np.zeros(NC)+lift;o=s.o0@upright(pm[:3,:3]).T
        for x,y in(('thigh_l','calf_l'),('thigh_r','calf_r')):
            v=nrm(m[y][:3,3]-m[x][:3,3]);an=np.degrees(np.arccos(np.clip(-v[2],-1,1)));h=v.copy();h[2]=0;l=np.linalg.norm(h)
            if l>1e-3:a=np.maximum(a,lift+an*np.clip((o@(h/l))*1.3+.35,0,1))
        A=np.tile(np.minimum(a,132),(NJ,1));over=np.clip((a-lift-30)/40,0,1)      # past a raised knee the cloth hangs again
        A[3]=A[3]*(1-over)+np.minimum(A[3],52)*over;A[4]=A[4]*(1-over)+np.minimum(A[4],24)*over
        # below the knee the cloth may also follow a shin that swings up behind her
        for x,y in(('calf_l','foot_l'),('calf_r','foot_r')):
            v=nrm(m[y][:3,3]-m[x][:3,3]);an=np.degrees(np.arccos(np.clip(-v[2],-1,1)));h=v.copy();h[2]=0;l=np.linalg.norm(h)
            if l>1e-3:
                c=lift*.5+an*np.clip((o@(h/l))*1.4+.2,0,1)
                for j,k in((2,.55),(3,.95),(4,1.)):A[j]=np.maximum(A[j],np.minimum(c*k,96))
        return A
if __name__=='__main__':
    g=np.load(sys.argv[1]);s=S(g)
    for f in sys.argv[2:]:
        z=dict(np.load(f,allow_pickle=True));kw=json.loads(str(z.pop('kw')));n=len(z['pelvis']);F=[{k:z[k][i] for k in z} for i in range(n)]
        np.save(f.replace('.npz','_out.npy'),s.solve(F,**kw))
