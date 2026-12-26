"""the side view of a finished face. Only the depth changes, the front view stays dot for dot on the sheet.
python3 profile.py nar|jum|ing IN.json OUT.json . Nose and lips go back, the chin comes forward, the lips lie flatter round the jaw. Zero at eyes, brow, ears, neck"""
import sys,json,base64,numpy as np
from scipy.interpolate import RBFInterpolator
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1));nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
dec=lambda s,t:np.frombuffer(base64.b64decode(s),t).copy();enc=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
# (x, height over the eye, step): plus is back, minus is forward, in cm. x is mirrored
P=dict(
 nar=[(0,-1.3,.0),(0,-2.4,.30),(0,-3.4,.50),(0,-4.8,.50),(1.6,-4.4,.30),(0,-6.0,.55),(0,-7.3,.62),(1.6,-7.3,.35),(3.2,-7.3,-.05),(0,-8.3,.50),(1.6,-8.3,.25),(0,-9.4,-.10),(0,-10.4,-.45),(1.8,-10.2,-.45),(3.2,-9.3,-.35),(4.8,-7.8,-.25),(5.2,-5.2,-.15),(4.6,-3.4,.0)],
 jum=[(0,-1.4,.0),(0,-3.0,.35),(0,-4.8,.70),(0,-6.2,.75),(1.8,-5.4,.45),(0,-7.4,.75),(0,-8.4,.70),(2.0,-8.6,.40),(4.0,-8.8,-.20),(0,-9.6,.62),(2.0,-9.6,.35),(0,-10.6,.0),(0,-12.0,-.65),(0,-13.0,-.70),(2.2,-12.2,-.65),(4.0,-11.2,-.55),(5.8,-9.6,-.45),(6.2,-6.8,-.25),(5.4,-4.4,.0)],
 ing=[(0,-1.2,.0),(0,-2.6,.35),(0,-3.8,.60),(0,-5.4,.65),(1.8,-4.6,.40),(0,-6.6,.70),(0,-7.8,.65),(2.0,-7.8,.40),(4.6,-7.6,-.05),(0,-9.6,.45),(2.0,-9.6,.25),(0,-11.0,-.05),(0,-12.4,-.55),(0,-13.4,-.60),(2.2,-12.4,-.55),(4.4,-11.2,-.45),(6.2,-9.4,-.35),(6.6,-6.4,-.15),(5.6,-4.0,.0)])
def field(n,c):
    q=[];d=[]
    for x,z,s in P[n]:
        for g in({1,-1} if x else {1}):q.append((x*g,z));d.append(s)
    for x in np.arange(-14,14.1,2):
        for z in(1.2,3.5,7,-21):q.append((x,z));d.append(0)
    a=c[0]
    for g in(1,-1):
        for t in np.linspace(0,2*np.pi,14,False):q.append((g*a+3.1*np.cos(t),2.0*np.sin(t)));d.append(0)
        for z in np.arange(-20,1,2.5):q.append((g*(9.6+.0*z),z));d.append(0);q.append((g*13,z));d.append(0)
    return RBFInterpolator(np.array(q,float),np.array(d,float),kernel='linear',smoothing=.02)
def soft(f,q):      # a round field: the mean of nine places round about
    r=.55;o=[(0,0)]+[(r*np.cos(t),r*np.sin(t)) for t in np.linspace(0,2*np.pi,8,False)];return sum(f(q+np.array(k)) for k in o)/9
def run(n,J):
    v=dec(J['v'],np.float32).reshape(-1,3).astype(float);nn=dec(J['nn'],np.float32).reshape(-1,3).astype(float);T=dec(J['T'],np.uint16).reshape(-1,3).astype(int);p=np.array(J['part']);c=np.array(J['eyes']['l']['c']);b=np.isin(dec(J['src'],np.int32),J['eyes']['l']['i']+J['eyes']['r']['i'])&(p=='head')
    m=np.where(np.isin(p,('head','teeth'))&~b)[0];q=np.c_[v[m,0],v[m,2]-c[2]];f=soft(field(n,c),q);y0=c[1]
    k=sm((y0+3.5-v[m,1])/5.5)      # full in the face, nothing at the throat and the neck
    d=np.zeros(len(v));d[m]=f*k;w=v.copy();w[:,1]+=d
    # the camera of the sheet has a little perspective: the point stays on its own ray
    D=700.;g=(D+w[:,1]+10)/(D+v[:,1]+10);cz=c[2]-185/50.;w[m,0]*=g[m];w[m,2]=cz+(w[m,2]-cz)*g[m]
    t=T[np.isin(p,('head','teeth'))[T].all(1)];_,W=np.unique(np.round(v,3),axis=0,return_inverse=True);W=W.ravel()
    def nor(X):
        o=np.zeros((W.max()+1,3));fn=nz(np.cross(X[t[:,1]]-X[t[:,0]],X[t[:,2]]-X[t[:,0]]))
        for i in range(3):e1,e2=nz(X[t[:,(i+1)%3]]-X[t[:,i]]),nz(X[t[:,(i+2)%3]]-X[t[:,i]]);np.add.at(o,W[t[:,i]],fn*np.arccos(np.clip((e1*e2).sum(1),-1,1))[:,None])
        return nz(o)[W]
    if n=='nar':      # her ears stand free in front of the hair, as on the sheet
        r=lambda q:sm((q[:,1]+3.2)/1.8)*sm((5.5-q[:,1])/2.)*sm((q[:,2]-121.5)/4)*sm((139.8-q[:,2])/2.)
        e=np.where((p=='head')&(np.abs(v[:,0])>9.3))[0];w[e,0]+=np.sign(v[e,0])*.55*sm((np.abs(v[e,0])-9.3)/.9)*sm((v[e,1]+3.6)/3.)
        q=np.where((p=='hair')&(np.abs(v[:,0])>9.6))[0];x=np.abs(v[q,0]);w[q,0]=np.sign(v[q,0])*(x-r(v[q])*np.clip((x-9.6)*.80,0,2.1))
    # the lids: at rest they are rolled up, so their own normals look down and the shut eye turns dark. They take the round of the eyeball
    S_=dec(J['src'],np.int32);bi=np.array(J['blink']['i']);bd=np.array(J['blink']['d']).reshape(-1,3);mg=np.zeros(max(S_.max(),bi.max())+1);mg[bi]=np.linalg.norm(bd,axis=1);dd=np.zeros((len(mg),3));dd[bi]=bd
    for q in'lr':
        c=np.array(J['eyes'][q]['c'],float);k=np.where((p=='head')&(np.sign(w[:,0])==np.sign(c[0])))[0];g=nz(w[k]+dd[S_[k]]-c);g[:,2]*=.55;g=nz(g);u=(.85*sm((mg[S_[k]]-.10)/.7)*(g[:,1]<0))[:,None];nn[k]=nz(nn[k]*(1-u)+g*u)
    nn[m]=nz(nn[m]+(nor(w)-nor(v))[m]);J['v']=enc(w.astype(np.float32));J['nn']=enc(nn.astype(np.float32));print(n,'moved back at most',d.max().round(2),'forward',(-d.min()).round(2),'cm');return J
if __name__=='__main__':
    n,a,b=sys.argv[1:4];json.dump(run(n,json.load(open(a))),open(b,'w'))
