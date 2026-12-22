# Skirt solver: 8 chains of 4 bones, simulated against her real leg sizes, then baked to normal bone keys.
# Works in model units (hero is 1.00 tall here, 1.30 m in the game).
import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
import n
C8=['f','fl','l','bl','b','br','r','fr'];NC,NJ=8,5
SK=['skirt_%s_%02d'%(c,j) for c in C8 for j in range(1,5)]
def M4(m):return np.array(m,dtype=float)
class Skirt:
    def __init__(s,a,b):
        s.a=a;s.bones=a.data.bones;bn=s.bones
        s.rest=np.zeros((NC,NJ,3))
        for i,c in enumerate(C8):
            for j in range(4):s.rest[i,j]=bn['skirt_%s_%02d'%(c,j+1)].head_local
            s.rest[i,4]=bn['skirt_%s_04'%c].tail_local
        s.pel=M4(bn['pelvis'].matrix_local);s.pinv=np.linalg.inv(s.pel)
        s.L=np.linalg.norm(np.diff(s.rest,axis=1),axis=2)              # segment lengths
        s.ring=np.linalg.norm(s.rest-np.roll(s.rest,-1,0),axis=2)      # gap between neighbours
        s.F0=s.frames(s.rest,np.eye(3));s.off={}
        for i,c in enumerate(C8):
            for j in range(4):s.off[i,j]=s.F0[i,j].T@M4(bn['skirt_%s_%02d'%(c,j+1)].matrix_local)[:3,:3]
        s.capsules(b)
        # sample points between the chains: weights on the 40 nodes
        W=[]
        for i in range(NC):
            for a_ in(0,.25,.5,.75):
                for q in np.linspace(0,4,17)[2:]:
                    j=min(int(q),3);t=q-j;w=np.zeros((NC,NJ));k=(i+1)%NC
                    w[i,j]+=(1-a_)*(1-t);w[i,j+1]+=(1-a_)*t;w[k,j]+=a_*(1-t);w[k,j+1]+=a_*t;W.append(w.ravel())
        s.W=np.array(W);m=np.ones((NC,NJ));m[:,0]=0;s.free=m.ravel();den=(s.W**2*s.free).sum(1);s.Wd=s.W*s.free/np.maximum(den,1e-6)[:,None]
        s.cnt=np.maximum((s.W*s.free>0).sum(0),1)
    def frames(s,P,Rp):
        """One rotation per bone: Y along the chain, Z outward."""
        d=np.diff(P,axis=1);d/=np.linalg.norm(d,axis=2,keepdims=True)+1e-9
        mid=(P[:,1:]+P[:,:-1])/2;t=np.roll(mid,-1,0)-np.roll(mid,1,0)
        r0=(s.rest[:,1:]+s.rest[:,:-1])/2;tr=(np.roll(r0,-1,0)-np.roll(r0,1,0))@Rp.T
        t=t+.6*tr;t-=d*(t*d).sum(2,keepdims=True);t/=np.linalg.norm(t,axis=2,keepdims=True)+1e-9
        o=np.cross(t,d);return np.stack([t,d,o],axis=3)
    def capsules(s,b):
        G={g.index:g.name for g in b.vertex_groups};me=b.data
        # the leg piece is found by a foot vertex, so skirt vertices never count
        par=list(range(len(me.vertices)))
        def f(i):
            while par[i]!=i:par[i]=par[par[i]];i=par[i]
            return i
        for e in me.edges:par[f(e.vertices[0])]=f(e.vertices[1])
        dom=[G[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in me.vertices]
        roots={};
        for i,dn in enumerate(dom):
            if dn in('calf_l','calf_r','thigh_l','thigh_r'):roots[f(i)]=roots.get(f(i),0)+1
        s.legroot=max(roots,key=roots.get);s.legs=[i for i in range(len(par)) if f(i)==s.legroot]
        sk={}
        for i,dn in enumerate(dom):
            if dn.startswith('skirt_'):sk[f(i)]=sk.get(f(i),0)+1
        s.skirtroot=max(sk,key=sk.get);s.cloth=[i for i in range(len(par)) if f(i)==s.skirtroot]
        s.caps=[];s.R={}
        for sd in'lr':
            for nm,ch in(('thigh','calf'),('calf','foot')):
                A0=np.array(s.bones[f'{nm}_{sd}'].head_local);A1=np.array(s.bones[f'{ch}_{sd}'].head_local);ax=A1-A0;L=np.linalg.norm(ax);ax/=L
                P=np.array([me.vertices[i].co for i in s.legs if (me.vertices[i].co.x>0)==(A0[0]>0)]);t=(P-A0)@ax/L;r=np.linalg.norm(P-A0-np.outer((P-A0)@ax,ax),axis=1)
                R=[np.percentile(r[(t>=u)&(t<v)],92) for u,v in((.15,.45),(.5,.95))]
                s.R[nm+'_'+sd]=R;s.caps.append((f'{nm}_{sd}',f'{ch}_{sd}',R[0],R[1]))
    def sample(s,clip,sub=1):
        f0,f1=act(clip) if isinstance(clip,str) else clip;S=[]
        need=['pelvis','spine_01','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r']
        for f in range(f0,f1+1):
            bpy.context.scene.frame_set(f);S.append({k:M4(s.a.pose.bones[k].matrix) for k in need})
        return S
    def solve(s,S,loop=False,wind=(0,0,0),rootvel=None,floor=True,sub=6,it=10,gap=.010,lift=28,fps=30):
        """S: list of bone matrices per frame. Returns node positions for each frame."""
        nF=len(S);dt=1/fps/sub;g=np.array([0,0,-7.5]);wind=np.array(wind,float)
        order=list(range(nF))
        if loop:seq=order[:-1]*4+[nF-1];start=(nF-1)*3
        else:seq=[0]*24+order;start=24
        out=np.zeros((nF,NC,NJ,3))
        tf=lambda M,P:P@M[:3,:3].T+M[:3,3]
        def world(k):
            m=S[k];pm=m['pelvis']@s.pinv;return pm,[(m[a_][:3,3],m[b_][:3,3]) for a_,b_,_,_ in s.caps]
        P=tf(world(seq[0])[0],s.rest);V=np.zeros_like(P)
        stiff=np.array([1,.22,.08,.045,.03])[None,:,None]
        pr=seq[0]
        for n_,k in enumerate(seq):
            pa,ca=world(pr);pb,cb=world(k)
            for q in range(1,sub+1):
                u=q/sub;pm=pa*(1-u)+pb*u;U,_,Vt=np.linalg.svd(pm[:3,:3]);R=U@Vt;pm[:3,:3]=R
                tgt=tf(pm,s.rest);caps=[(x0*(1-u)+y0*u,x1*(1-u)+y1*u) for (x0,x1),(y0,y1) in zip(ca,cb)]
                old=P.copy()
                V+=dt*(g+2.6*(wind-V));sp=np.linalg.norm(V,axis=2,keepdims=True);V*=np.minimum(1,6/np.maximum(sp,1e-6))
                P=P+V*dt
                P+= (tgt-P)*stiff;P[:,0]=tgt[:,0]
                # highest lift allowed: a little above the thigh on that side, never above that
                down=np.array([0,0,-1.]);
                for i_ in range(it):
                    # pushed out by the legs
                    X=s.W@P.reshape(-1,3);D=np.zeros_like(X);best=np.zeros(len(X))
                    for (c0,c1),(_,_,r0,r1) in zip(caps,s.caps):
                        ax=c1-c0;t=np.clip((X-c0)@ax/(ax@ax),0,1);v=X-c0-t[:,None]*ax;d=np.linalg.norm(v,axis=1);r=r0+(r1-r0)*t+gap;pen=r-d
                        # push out the way the cloth already faces, so it never ends up between the legs
                        cen=tgt[:,0].mean(0);h=pen>best
                        if h.any():
                            nn=v[h]/np.maximum(d[h],1e-5)[:,None];D[h]=nn*pen[h][:,None];best[h]=pen[h]
                    if best.max()>0:P+=((s.Wd.T@D)/np.maximum(((s.Wd>0)&(best>0)[:,None]).sum(0),1)[:,None]).reshape(P.shape)*1.0
                    if floor:P[:,1:,2]=np.maximum(P[:,1:,2],.012)
                    # neighbours keep their distance: cloth does not stretch, and it folds instead of crossing
                    e=np.roll(P,-1,0)-P;l=np.linalg.norm(e,axis=2);c=np.clip(l,.45*s.ring,1.10*s.ring);k_=((l-c)/np.maximum(l,1e-6)*.5)[...,None]*e;k_[:,0]=0
                    P+=k_;P-=np.roll(k_,1,0)
                    # lengths and lift limit, from the waist down
                    for j in range(1,NJ):
                        dv=P[:,j]-P[:,j-1];dv/=np.linalg.norm(dv,axis=1,keepdims=True)+1e-9
                        lim=np.radians(s.liftlim(S[k],pm,lift,j));cz=-dv[:,2];ang=np.arccos(np.clip(cz,-1,1));o=ang>lim
                        if o.any():
                            hz=dv.copy();hz[:,2]=0;hz/=np.linalg.norm(hz,axis=1,keepdims=True)+1e-9
                            nd=hz*np.sin(lim)[:,None]+down*np.cos(lim)[:,None];dv[o]=nd[o]
                        P[:,j]=P[:,j-1]+dv*s.L[:,j-1][:,None]
                V=(P-old)/dt*.985
            if n_>=start:out[n_-start]=P
            pr=k
        if loop:
            # close the loop: spread the small first/last gap over the clip
            e=out[-1]-out[0]
            for f in range(nF):out[f]-=e*(f/(nF-1))
            for f in range(nF):
                for j in range(1,NJ):
                    dv=out[f][:,j]-out[f][:,j-1];out[f][:,j]=out[f][:,j-1]+dv/(np.linalg.norm(dv,axis=1,keepdims=True)+1e-9)*s.L[:,j-1][:,None]
        return out
    def liftlim(s,m,pm,lift,j):
        """Largest angle from straight down for each chain: the thigh it hangs over, plus a margin."""
        r=[]
        for sd in'lr':
            v=m['calf_'+sd][:3,3]-m['thigh_'+sd][:3,3];v=v/np.linalg.norm(v);r.append((v,np.degrees(np.arccos(np.clip(-v[2],-1,1)))))
        o=(s.rest[:,0]-s.rest[:,0].mean(0))@pm[:3,:3].T;o[:,2]=0;o/=np.linalg.norm(o,axis=1,keepdims=True)+1e-9
        a=np.zeros(NC)+lift
        for v,an in r:
            h=v.copy();h[2]=0;l=np.linalg.norm(h)
            if l>1e-3:a=np.maximum(a,lift+an*np.clip((o@(h/l))*1.3+.3,0,1))
        return np.minimum(a,97)
    def bake(s,clip,out,f0):
        """Write rotation keys for the 33 skirt bones."""
        ac=s.a.animation_data.action;bag=ac.layers[0].strips[0].channelbag(s.a.animation_data.action_slot)
        for fc in list(bag.fcurves):
            if '"skirt_' in fc.data_path:bag.fcurves.remove(fc)
        bn=s.bones;nF=len(out);Q={b:np.zeros((nF,4)) for b in SK};last={}
        for f in range(nF):
            pm=s.S[f]['pelvis']@s.pinv;Fr=s.frames(out[f],pm[:3,:3])
            for i,c in enumerate(C8):
                pa=(pm@M4(bn['skirt_root'].matrix_local))[:3,:3];pr=M4(bn['skirt_root'].matrix_local)[:3,:3]
                for j in range(4):
                    b='skirt_%s_%02d'%(c,j+1);W=Fr[i,j]@s.off[i,j];rl_=M4(bn[b].matrix_local)[:3,:3]
                    B=(rl_.T@pr)@(pa.T@W);q=Matrix(B.tolist()).to_quaternion();
                    if b in last and q.dot(last[b])<0:q=-q
                    last[b]=q;Q[b][f]=q;pa,pr=W,rl_
        for b in SK:
            s.a.pose.bones[b].rotation_mode='QUATERNION'
            for k in range(4):
                fc=bag.fcurves.new(f'pose.bones["{b}"].rotation_quaternion',index=k);fc.keyframe_points.add(nF)
                co=np.empty(nF*2);co[0::2]=np.arange(f0,f0+nF);co[1::2]=Q[b][:,k];fc.keyframe_points.foreach_set('co',co)
                for kp in fc.keyframe_points:kp.interpolation='LINEAR'
                fc.update()
    def run(s,clip,**k):
        f0,f1=act(clip);s.S=s.sample((f0,f1));o=s.solve(s.S,**k);s.bake(clip,o,f0);return o
def hidemesh(h):
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name!='ground':o.hide_viewport=h
class Check:
    """Counts leg triangles that touch the skirt surface, and how high the hem goes."""
    def __init__(s,sk):
        from mathutils.bvhtree import BVHTree
        s.B=BVHTree;me=n.B.data;L=set(sk.legs);C=set(sk.cloth);T=np.array([p.vertices[:] for p in me.polygons])
        rz=np.array([v.co.z for v in me.vertices])
        s.leg=[t.tolist() for t in T if t[0] in L and rz[t].max()<.44];s.cl=[t.tolist() for t in T if t[0] in C and rz[t].max()<.47]
        s.hem=np.array([i for i in sk.cloth if rz[i]<.19]);s.sk=sk
    def frame(s):
        v=skinned();V=v.tolist();a=s.B.FromPolygons(V,s.leg);b=s.B.FromPolygons(V,s.cl);ov=a.overlap(b)
        pb=n.A.pose.bones;hem=v[s.hem];r=[]
        for sd in'lr':
            r.append(np.array(pb['thigh_'+sd].head)*.5+np.array(pb['calf_'+sd].head)*.5)
        return len({x for x,_ in ov}),float(hem[:,2].max()-max(r[0][2],r[1][2]))
