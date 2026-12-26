"""lays a finished head on the traced sheet. Works on the page data of any hero, not on his build scripts.
python3 facefit.py nar|jum : reads keep_*/ (the hero before), writes s*/ . Lines: lines.py"""
import sys,json,base64,collections,numpy as np,scipy.sparse as sp
from scipy.interpolate import PchipInterpolator,RBFInterpolator
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from scipy import ndimage as nd
import lines
W='__WORK__/w/';D0=700.
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1));nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
dec=lambda s,t:np.frombuffer(base64.b64decode(s),t).copy();enc=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def curve(P,n=120):
    P=np.asarray(P,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t/=t[-1];return PchipInterpolator(t,P)(np.linspace(0,1,n))
class Cam:
    def __init__(s,L):s.K=L['K'];s.cz=L['ez']-185/s.K
    def pj(s,V):k=s.K*D0/(D0+V[...,1]+10);return np.stack([720+V[...,0]*k,540-(V[...,2]-s.cz)*k],-1)
    def un(s,p,y):k=s.K*D0/(D0+y+10);return np.stack([(p[...,0]-720)/k,y,s.cz+(540-p[...,1])/k],-1)
class Hero:
    def __init__(h,n):
        h.n=n;h.L=L=getattr(lines,n);h.f={'nar':'narda','jum':'jumong'}[n];h.J=J=json.load(open(f'keep_{n}/j.json'));B=np.load(W+'n43/base.npz',allow_pickle=True)
        dx=L['DX'];sh=lambda P:[(x+dx,y) for x,y in P];h.EYE={q:{k:sh(v) for k,v in e.items()} for q,e in L['EYE'].items()};h.LINE=sh(L['LINE']);h.LIPT=sh(L['LIPT']);h.LIPB=sh(L['LIPB']);h.JAW=sh(L['JAW']);h.EAR={q:sh(v) for q,v in L['EAR'].items()}
        h.LASH={q:sh(v) for q,v in L.get('LASH',{}).items()};h.BROW={q:(sh(a),sh(b)) for q,(a,b) in L.get('BROW',{}).items()};h.cam=Cam(L)
        h.v=dec(J['v'],np.float32).reshape(-1,3).astype(float);h.nn=dec(J['nn'],np.float32).reshape(-1,3).astype(float);h.uv=dec(J['uv'],np.float32).reshape(-1,2);h.src=dec(J['src'],np.int32);h.T=dec(J['T'],np.uint16).reshape(-1,3).astype(int);h.part=np.array(J['part'])
        nh=len(B['htag']);ho=int(np.where(B['VP']==[str(x) for x in B['parts']].index('head'))[0][0]);q=B['F'][B['FP']==[str(x) for x in B['parts']].index('head')];h.F=np.where(q>=0,q-ho,-1)
        h.m=np.where(h.part=='head')[0];h.o=int(h.src[h.m].min());assert h.src[h.m].max()-h.o==nh-1,(h.o,h.src[h.m].max(),nh);h.loc=h.src[h.m]-h.o;h.V=np.zeros((nh,3));h.V[h.loc]=h.v[h.m]
        tg=[str(t) for t in B['htag']];h.tag=np.array([t.split("'")[1] if "'" in t else '' for t in tag_(tg)]);h.row=np.array([int(t.split(',')[1]) if ',' in t else -1 for t in tg]);h.ball=np.char.startswith(h.tag,'ball');h.c=np.array(J['eyes']['l']['c'],float);h.bl=np.zeros((nh,3))
        i=np.array(J['blink']['i'])-h.o;ok=(i>=0)&(i<nh);assert ok.all();h.bl[i]=np.array(J['blink']['d']).reshape(-1,3)
        # the ball in the data: way of its points from its middle
        h.R0=np.median(np.linalg.norm(h.V[h.tag=='balll']-h.c,axis=1));E=collections.Counter(tuple(sorted(e)) for f in h.F for e in zip([a for a in f if a>=0],np.roll([a for a in f if a>=0],-1)));h.E=np.array(list(E));h.bd=np.zeros(nh,bool);h.bd[[i for e,k in E.items() if k==1 for i in e]]=True
        I=h.E;A=sp.coo_matrix((np.ones(2*len(I)),(np.r_[I[:,0],I[:,1]],np.r_[I[:,1],I[:,0]])),(nh,nh)).tocsr();h.A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    def halves(h,V,i,s,up):
        p=h.cam.pj(V[i]);a,b=np.argmin(p[:,0]*s),np.argmax(p[:,0]*s);c=p[a]+(p[b]-p[a])*np.clip((p[:,0]-p[a,0])/(p[b,0]-p[a,0]),0,1)[:,None];k=(p[:,1]<c[:,1])==up;k[[a,b]]=True;j=np.where(k)[0];j=j[np.argsort(p[j,0]*s)];q=p[j];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];return i[j],t/t[-1]
    def order(h,i):
        S=set(i.tolist());nx={}
        for f in h.F:
            q=[a for a in f if a>=0]
            for a,b in zip(q,q[1:]+q[:1]):
                if a in S and b in S:nx.setdefault(a,set()).add(b);nx.setdefault(b,set()).add(a)
        o=[int(i[0])];p=None
        while 1:
            c=[x for x in nx[o[-1]] if x!=p and x not in o]
            if not c:return np.array(o)
            p=o[-1];o.append(c[0])
    def fit(h):
        V=h.V;cam=h.cam;tg,R,ball,bd=h.tag,h.row,h.ball,h.bd;L=h.L;H={};RJ=L['RJ'];h.RJ=RJ;cN=h.c+[0,RJ-h.R0,0];h.cN=cN;ring=np.isin(tg,('eyel','eyer','mouth'))
        for q,s in(('l',1),('r',-1)):
            cc=cN*[s,1,1]
            for r in(3,4):
                i=np.where((tg=='eye'+q)&(R==r))[0]
                for k in('up','lo'):
                    j,t=h.halves(V,i,s,k=='up');C=curve(h.EYE[q][k],200);u=np.linspace(0,1,200);G=np.c_[np.interp(t,u,C[:,0]),np.interp(t,u,C[:,1])]
                    if k=='lo' and L.get('LOW'):G=G-np.c_[0*u[:len(G)] if len(G)<=200 else 0,L['LOW']*np.sin(np.pi*t.clip(0,1))**.6]      # the rim of the lid is thick: its lower edge shows lower than the line
                    if r==4:G=G+[0,-3 if k=='up' else 3]
                    y=V[j,1].copy();gap=np.maximum(np.linalg.norm(V[j]-h.c*[s,1,1],axis=1)-h.R0,.05)
                    for _ in range(6):g=cam.un(G,y);w=(RJ+gap)**2-((g-cc)[:,[0,2]]**2).sum(1);y=np.where(w>.3,cc[1]-np.sqrt(np.maximum(w,.3)),y)
                    for a,b in zip(j,cam.un(G,y)):H[a]=b
        # lips closed on the traced line. The rim behind goes over it, so no gap opens
        i0=np.where((tg=='mouth')&(R==0))[0];p0=cam.pj(V[i0]);sk=np.where((tg!='mouth')&~ball&(V[:,1]<h.c[1]+1)&(np.abs(cam.pj(V)[:,0]-720)<330)&(cam.pj(V)[:,1]>600)&(cam.pj(V)[:,1]<900))[0];q=np.r_[i0,sk];ys=RBFInterpolator(V[q][:,[0,2]],V[q,1],smoothing=.3);ln=curve(h.LINE,300)
        for r in(3,4):
            i=np.where((tg=='mouth')&(R==r))[0];o=h.order(i);x=V[o,0];a,b=np.argmin(x),np.argmax(x);n=len(o);A=[o[(a+k)%n] for k in range((b-a)%n+1)];B=[o[(a-k)%n] for k in range((a-b)%n+1)]
            if V[A,2].mean()<V[B,2].mean():A,B=B,A
            for P_,s in((A,-1),(B,1)):
                P_=np.array(P_);t=(V[P_,0]-x.min())/np.ptp(x);gx=ln[0,0]+(ln[-1,0]-ln[0,0])*t;gy=np.interp(gx,ln[:,0],ln[:,1])+s*(1.2 if r==3 else -1.5);y=V[P_,1].copy();g=cam.un(np.c_[gx,gy],y);y=y+(ys(g[:,[0,2]])-ys(V[P_][:,[0,2]]))*.9
                for k,v in zip(P_,cam.un(np.c_[gx,gy],y)):H[k]=v
        # row 0 to 2 of the lips: the outer edge of the red follows the traced lips where the mesh has its rows
        p=cam.pj(V)
        if L['NOSE']:
            z0,z1=L['NOSE']['z'];f=np.where((V[:,1]<h.c[1]-2.2)&(p[:,1]>z0-60)&(p[:,1]<z1+40)&(np.abs(p[:,0]-720)<130)&~ring&~ball)[0];wd=np.abs(p[f,0]-720)[(p[f,1]>z0)&(p[f,1]<z1)];now=L['NOSE']['now'];k=L['NOSE']['w']/now-1;print('nose half width',now,'to',L['NOSE']['w'])
            for i in f:
                if np.abs(p[i,0]-720)<now+4:H[i]=V[i]+[V[i,0]*k*sm((p[i,1]-z0+55)/50),0,0]
        hi=np.array(list(H));Hg=np.array([H[k] for k in hi]);far=np.where((bd&~ring)|(~ball&((p[:,1]<70)|(V[:,1]>4.5)|(p[:,1]>1100))))[0];far=far[~np.isin(far,hi)];P=V.copy();k=np.r_[hi,far];d=np.r_[Hg-V[hi],np.zeros((len(far),3))];_,ix=np.unique(np.round(V[k],3),axis=0,return_index=True);P[~ball]+=RBFInterpolator(V[k][ix],d[ix],kernel='linear')(V[~ball])
        fx=ball.copy();fx[hi]=fx[far]=True
        def soft(o,n):
            for _ in range(n):o=np.where(fx[:,None],o,.4*o+.6*(h.A@o))
            return o
        P=V+soft(P-V,12);hold=sm(cKDTree(V[hi]).query(V)[0]/2.)*sm(cKDTree(V[far]).query(V)[0]/1.6);hold[ball]=0;ear=(np.abs(V[:,0])>np.abs(V[~ball,0]).max()*.80)&(V[:,1]>-6)&(p[:,1]>150)&(p[:,1]<760)
        if L.get('BIAS'):      # the net has few points: aim a little outside the line where the last score still showed a gap
            for nm,(cx,cy) in dict(JAW=(720,600)).items():
                c=np.array(h.JAW,float);g=np.interp(c[:,0],*np.array(L['BIAS'],float).T);d_=c-[cx,cy];c+=d_/np.linalg.norm(d_,axis=1)[:,None]*g[:,None];h.JAW=c
            for q in'lr':c=np.array(h.EAR[q],float);c[:,0]+=(1 if q=='l' else -1)*(7*sm((620-c[:,1])/170)+(.5 if q=='l' else -3.5*sm((c[:,1]-520)/80)));h.EAR[q]=c
        for it in range(34):
            p=cam.pj(P);mx=[];Bk=[];S_=[]
            for C0,m_ in((h.JAW,(~ear)&(V[:,1]<3)&(p[:,1]<1080)&~ball),(h.EAR['r'],ear&(V[:,0]<0)),(h.EAR['l'],ear&(V[:,0]>0))):
                C=curve(C0,60);tn=nz(np.gradient(C,axis=0));nn=np.c_[-tn[:,1],tn[:,0]];nn*=np.sign(((C-C.mean(0))*nn).sum(1).mean());J=np.where(m_)[0]
                for a,n_,t_ in zip(C[2:-2],nn[2:-2],tn[2:-2]):
                    q=p[J]-a;w=np.abs(q@t_)<26
                    if not w.any():continue
                    e=(q@n_)-1e3*(~w);b=J[np.argmax(e)];g=e.max()
                    if abs(g)>(75 if L['EARS'] or C0 is h.JAW else -1):continue
                    mx.append(abs(g));s_=cam.K*D0/(D0+P[b,1]+10);Bk.append(b);S_.append([-g*n_[0]/s_,0,g*n_[1]/s_])
            dd=np.linalg.norm(V[:,None]-V[np.array(Bk)][None],axis=2);w=np.exp(-(dd/1.3)**2);st=(w@np.array(S_))/np.maximum(w.sum(1),1e-9)[:,None]*np.exp(-(dd.min(1)/2.6)**2)[:,None];P+=.6*st*hold[:,None]
            if it in(8,16,24):P=V+soft(P-V,3)
            if it%11==0 or it==33:print('outline',it,'mean',round(np.mean(mx),1),'largest',round(max(mx),1),'dots')
        if not L['EARS']:w=(sm((np.abs(V[:,0])-10.2)/1.6)*sm((V[:,1]+6.5)/2)*~ball)[:,None];P=V+(P-V)*(1-w)      # these ears are right already
        if L.get('WARP'):      # each ear moves, tilts and grows as one piece until its outline lies on the sheet
            for q,s in(('l',1),('r',-1)):
                C=curve(h.EAR[q],80);tn=nz(np.gradient(C,axis=0));nn=np.c_[-tn[:,1],tn[:,0]];nn*=np.sign(((C-C.mean(0))*nn).sum(1).mean());X0=9.6;ot=np.maximum(V[:,0]*s-X0,0);z0=V[(V[:,0]*s>11.5)&~ball][:,2].mean();up=sm(ot/3.2);bs=np.stack([ot,up*(V[:,2]-z0),up,up*(V[:,2]-z0)],1)*(~ball[:,None]);J_=np.where((V[:,0]*s>11)&~ball)[0];z=np.zeros(4);P0=P.copy()
                for it in range(12):
                    q_=cam.pj(P[J_]);k_=cam.K*D0/(D0+P[J_,1]+10);A_=[];B_=[]
                    for a,n_,t_ in list(zip(C,nn,tn))[6:-10]:
                        wn=np.where(np.abs((q_-a)@t_)<12)[0]
                        if not len(wn):continue
                        g=(q_[wn]-a)@n_;u=wn[np.argmax(g)]
                        if abs(g.max())<30:A_.append([s*bs[J_[u],0]*n_[0]*k_[u],-bs[J_[u],1]*n_[1]*k_[u],-bs[J_[u],2]*n_[1]*k_[u],s*bs[J_[u],3]*n_[0]*k_[u]]);B_.append(-g.max())
                    A_=np.array(A_);B_=np.array(B_);z=np.clip(z+.6*np.linalg.solve(A_.T@A_+np.diag([200,200,40.,200]),A_.T@B_),[-.25,-.25,-.7,-.25],[.35,.30,.7,.25]);P=P0.copy();P[:,0]+=s*(bs[:,0]*z[0]+bs[:,3]*z[3]);P[:,2]+=bs[:,1]*z[1]+bs[:,2]*z[2]
                for it in range(5):      # what is left: the rim follows the line softly
                    q_=cam.pj(P[J_]);G=np.zeros(len(C));ok=np.zeros(len(C))
                    for i_,(a,n_,t_) in enumerate(zip(C,nn,tn)):
                        wn=np.where(np.abs((q_-a)@t_)<12)[0]
                        if len(wn) and 5<i_<len(C)-9 and abs(((q_[wn]-a)@n_).max())<30:G[i_]=-((q_[wn]-a)@n_).max();ok[i_]=1
                    G=nd.gaussian_filter1d(G,3)/np.maximum(nd.gaussian_filter1d(ok,3),.15);dd,ii=cKDTree(C).query(q_);wt=sm((45-dd)/40)*sm(ot[J_]/2.5);k_=cam.K*D0/(D0+P[J_,1]+10);P[J_,0]+=.6*wt*G[ii]*nn[ii,0]/k_;P[J_,2]-=.6*wt*G[ii]*nn[ii,1]/k_
                    B_=G[6:-10]
                print('ear',q,'wider',z.round(2),'gap',np.abs(B_).mean().round(1),'largest',np.abs(B_).max().round(1))
        if L.get('CHIN'):      # the neck never moves with the face, or it opens gaps beside hair and towel
            lk=sm((126.8-V[:,2])/2.2)*sm((V[:,1]+8)/2);print('neck moved cm',np.linalg.norm((P-V)*lk[:,None],axis=1).max().round(2));P=V+(P-V)*(1-lk[:,None])
            for s,g in((-1,.2),(1,.08)):P[:,0]+=s*g*sm((V[:,0]*s-7.6)/1.6)*sm((3-np.abs(V[:,2]-135.6))/2)*sm((V[:,1]+10)/2.5)*~ball
        if L.get('CHIN'):      # the tip of the chin goes down to the line and stays round
            P[:,2]-=L['CHIN']*sm((2.7-np.abs(V[:,0]+.1))/1.7)*sm((130.2-V[:,2])/2.6)*sm((-4.5-V[:,1])/4)*sm((V[:,2]-121)/3)*~ball
        # the eyeball grows behind the same front
        for q,s in(('l',1),('r',-1)):m=tg=='ball'+q;P[m]=(V[m]-h.c*[s,1,1])*RJ/h.R0+cN*[s,1,1]
        if L.get('TIP'):      # the nose seen from the side: a short tip that points a little up, the lips come out to the line of a child
            T_=L['TIP'];p=cam.pj(P);mid=~ball&(np.abs(P[:,0])<4)&(P[:,1]<h.c[1]+1);e_=np.where(mid&(p[:,1]>440)&(p[:,1]<660))[0];tip=P[e_[np.argmin(P[e_,1])]];b0=np.percentile(P[mid&(np.abs(P[:,0])>2.4)&(p[:,1]>480)&(p[:,1]<640),1],50);out=np.clip((b0-P[:,1])/(b0-tip[1]),0,1);g=np.exp(-(P[:,0]/1.9)**2)*sm((p[:,1]-400)/110)*sm((668-p[:,1])/50)*mid;w=sm(out)*g;P[:,1]+=T_['back']*w;P[:,2]+=T_['up']*w*sm((out-.35)/.5);print('tip of the nose',tip.round(2),'cheek line',b0.round(2))
            w=np.exp(-(P[:,0]/3.6)**2)*np.exp(-((p[:,1]-728)/62)**2)*mid;P[:,1]-=T_['lip']*w
        # no skin inside the ball
        Q4=[np.array([a for a in f if a>=0]) for f in h.F];in4=np.isin(tg,('eyel','eyer'))&(R>=4);Q4=[q for q in Q4 if not ball[q].any() and not in4[q].any()]
        for s in(1,-1):
            cc=cN*[s,1,1];near=[q for q in Q4 if (np.linalg.norm(P[q]-cc,axis=1)<RJ+1.4).all() and (P[q,1]<cc[1]+.5).all()]
            for _ in range(14):
                for q in near:
                    for sub in[[k] for k in range(len(q))]+[[k,(k+1)%len(q)] for k in range(len(q))]+[list(range(len(q)))]:
                        m=P[q[sub]].mean(0)-cc;g=(RJ+.05)**2-m[0]**2-m[2]**2
                        if g>.3 and m[1]>-np.sqrt(g):P[q[sub],1]-=m[1]+np.sqrt(g)
        h.P=P;print('largest step cm',np.abs(P-V)[~ball].max(0).round(2));h.blink();return h
    def blink(h):      # the upper edge lands on the lower one from corner to corner, the skin between edge and brow follows evenly
        V,P=h.V,h.P;d=np.zeros_like(V);mg=np.linalg.norm(h.bl,axis=1);n=len(V)
        for q,s in(('l',1),('r',-1)):
            c=h.cN*[s,1,1];fix=np.ones(n,bool);fix[(mg>.01)&(V[:,0]*s>0)&~h.ball]=0;val=np.zeros_like(V)
            for r in(3,4):
                i=np.where((h.tag=='eye'+q)&(h.row==r))[0];lo,_=h.halves(V,i,s,False);up,_=h.halves(V,i,s,True);fix[i]=1;o=np.argsort(P[lo,0]);L=P[lo[o]]
                p=P[up];g=np.stack([np.interp(p[:,0],L[:,0],L[:,k]) for k in range(3)],1)+([0,-.03,-.03] if r==3 else [0,.0,-.03]);g[[0,-1]]=p[[0,-1]];val[up]=g-p
            if h.n=='jum':      # the brow stays: skin at and above its lower edge does not go down with the lid
                pj=h.cam.pj(P);b_=curve(h.BROW[q][1],200);b_=b_[np.argsort(b_[:,0])];fix[(V[:,0]*s>0)&~h.ball&(pj[:,1]<np.interp(pj[:,0],b_[:,0],b_[:,1])+3)]=1;fade=sm((pj[:,1]-np.interp(pj[:,0],b_[:,0],b_[:,1])-3)/26);fade[np.isin(h.tag,['eyel','eyer'])]=1
            fr=np.where(~fix)[0];A=h.A;d1=val.copy()
            for _ in range(400):d1[fr]=(A[fr]@d1)
            if h.n=='jum':d1*=fade[:,None]
            for _ in range(3):
                e=P+d1-c;r_=np.linalg.norm(e,axis=1);mv=(np.linalg.norm(d1,axis=1)>.02)&(e[:,1]<0);k=np.where(mv&(r_<h.RJ+.07),(h.RJ+.07)/r_,1);d1+=e*(k-1)[:,None]
            d+=d1
        h.BL=d
    def save(h):
        J=h.J;v=h.v.copy();v[h.m]=h.P[h.loc]
        def nor(X):
            m=np.zeros(len(X),bool);m[h.m]=1;T=h.T[m[h.T].all(1)];_,w=np.unique(np.round(h.v,3),axis=0,return_inverse=True);w=w.ravel();n=np.zeros((w.max()+1,3));fn=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]])
            for i in range(3):e1,e2=nz(X[T[:,(i+1)%3]]-X[T[:,i]]),nz(X[T[:,(i+2)%3]]-X[T[:,i]]);np.add.at(n,w[T[:,i]],nz(fn)*np.arccos(np.clip((e1*e2).sum(1),-1,1))[:,None])
            return nz(n)[w]
        nn=h.nn.copy();nn[h.m]=nz(h.nn[h.m]+(nor(v)-nor(h.v))[h.m]);h.v2=v;h.nn2=nn;J['v']=enc(v.astype(np.float32));J['nn']=enc(nn.astype(np.float32))
        i=np.where(np.abs(h.BL).max(1)>.004)[0];J['blink']=dict(i=(i+h.o).tolist(),d=np.round(h.BL[i],4).ravel().tolist())
        for q,s in(('l',1),('r',-1)):J['eyes'][q]['c']=(h.cN*[s,1,1]).tolist()
        k=h.R0/h.RJ
        if abs(k-1)>.01:num=J['K']['sl'].setdefault('num',{});num['eye']=num.get('eye') or [round(x*k,1) for x in(-12,-3,14)]
        if h.n=='jum':      # only head, blink and eyes go into the hero as he is now
            Q=json.load(open('../jum/site/jumong.json'));qs=dec(Q['src'],np.int32);qp=np.array(Q['part'],object);a=np.where(qp=='head')[0];assert (qs[a]==h.src[h.m]).all();qv=dec(Q['v'],np.float32).reshape(-1,3);qn=dec(Q['nn'],np.float32).reshape(-1,3);qv[a]=v[h.m];qn[a]=nn[h.m];Q['v']=enc(qv);Q['nn']=enc(qn);Q['blink']=J['blink'];Q['eyes']=J['eyes'];J=Q
        json.dump(J,open(f's{h.n}/{h.f}.json','w'))
def tag_(t):return t
if __name__=='__main__':
    h=Hero(sys.argv[1]);print('ball',h.R0.round(2),'eye',h.c.round(2));h.fit().save()
    if '-geo' not in sys.argv:
        import facepaint;facepaint.run(h)
