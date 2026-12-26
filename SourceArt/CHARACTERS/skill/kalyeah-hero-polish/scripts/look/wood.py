"""the frame of the goggles as a light brown wooden board, cut by hand: flat faces, a chiseled edge, straight cut corners. Same points and faces, so everything else stays. python3 wood.py INGGO.json OUT.json"""
import sys,os,json,base64,numpy as np
W='__WORK__/w/';os.chdir(W+'ing');sys.path.insert(0,W+'ing')
src=open('gog.py').read();old="    R=["+src.split("    R=[",1)[1].split("\n",1)[0]
new="""    # corners cut with a chisel: straight sides between ten marks, an even cut at each corner of the board
    d=np.abs(np.angle(np.exp(1j*(np.roll(np.unwrap(np.arctan2(*(np.roll(O,-1,0)-O).T[::-1])),0)-np.roll(np.unwrap(np.arctan2(*(np.roll(O,-1,0)-O).T[::-1])),1)))));w=d+np.roll(d,1)+np.roll(d,-1);pk=[]
    for q in np.argsort(-w):
        if all(min((q-e)%N,(e-q)%N)>=5 for e in pk):pk.append(int(q))
        if len(pk)==4:break
    mk=sorted({(e+a)%N for e in pk for a in(-1,1)});
    def cut(P):
        Q=P.copy()
        for a,b in zip(mk,mk[1:]+[mk[0]+N]):
            for c in range(a,b+1):t=(c-a)/(b-a);Q[c%N]=P[a%N]*(1-t)+P[b%N]*t
        return Q
    c_=lambda t:cut(on(t,0))
    R=[(c_(.17),2.5),(c_(.17),2.3),(c_(.17),.66),(c_(.19),.58),(c_(.36),.14),(c_(.40),.10),(c_(.74),.10),(c_(.78),.14),(B-nB*.02,.52),(B-nB*.03,.95)]
    # the soft rim closes around the thinner board
    G=[(on(.30,0),4.6),(on(.14,.03),4.6),(on(.02,.24),4.2),(cut(on(.0,.30)),3.4),(cut(on(0,.28)),2.5),(cut(on(.03,.12)),1.75),(cut(on(.10,.0)),1.45),(cut(on(.21,0)),1.6)]"""
def frame(s):
    s=s.replace("    # gasket drops lower","    G0=1\n    # gasket drops lower")
    g={'__name__':'gog_'};exec(compile(s.split('\ndef turnout')[0],'gog','exec'),g);V,F,P,_=g['eye']();return V,{k:np.unique(F[P==n]) for n,k in((0,'gasket'),(1,'frame'))}
A,ia=frame(src);B,ib=frame(src.replace(old,new));assert len(A)==len(B)
from scipy.spatial import cKDTree
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
dec=lambda s,t:np.frombuffer(base64.b64decode(s),t).copy();enc=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def run(J):
    v=dec(J['v'],np.float32).reshape(-1,3).astype(float);nn=dec(J['nn'],np.float32).reshape(-1,3).astype(float);T=dec(J['T'],np.uint16).reshape(-1,3).astype(int);p=np.array(J['part']);
    for q_ in('frame','gasket'):v,nn=one(q_,v,nn,p,T)
    J['v']=enc(v.astype(np.float32));J['nn']=enc(nn.astype(np.float32));return J
def one(q_,v,nn,p,T):
    m=np.where(p==q_)[0];i=ia[q_]
    s=np.where(v[m,0]<0,-1,1)[:,None]*[1,0,0]+[0,1,1];d,k=cKDTree(A[i]).query(v[m]*s);print(q_,'points',len(m),'way to their twins',d.max().round(4));assert d.max()<.02
    w=v.copy();w[m]=B[i][k]*s;t=T[(p==q_)[T].all(1)];_,W=np.unique(np.round(v,3),axis=0,return_inverse=True);W=W.ravel();o=np.zeros((W.max()+1,3));fn=np.cross(w[t[:,1]]-w[t[:,0]],w[t[:,2]]-w[t[:,0]])
    for q in range(3):np.add.at(o,W[t[:,q]],fn)
    f=nz(o)[W][m]
    if (f*nn[m]).sum(1).mean()<0:f=-f
    nn[m]=f;return w,nn
def paint(J,a,r,n):
    """light brown wood: the grain runs along the board, chisel edges are a little paler, the seam to the strap a little darker"""
    from PIL import Image;sys.path.insert(0,W+'face');import facepaint as FP
    class H:pass
    h=H();h.part=np.array(J['part']);h.uv=dec(J['uv'],np.float32).reshape(-1,2);h.T=dec(J['T'],np.uint16).reshape(-1,3).astype(int);v=dec(J['v'],np.float32).reshape(-1,3).astype(float);im=np.asarray(Image.open(a).convert('RGB')).astype(float);R=len(im);I,TV,w=FP.raster(h,['frame'],R);X=(v[TV]*w[...,None]).sum(1)
    from scipy import ndimage as nd
    rng=np.random.default_rng(5);lo=X.min(0)-.5;G=np.array([.30,.10,.05]);sh=np.ceil((X.max(0)-lo)/G).astype(int)+2
    def noise(s):z=nd.gaussian_filter(rng.standard_normal(sh),np.array(s)/G);return nd.map_coordinates(z/z.std(),((X-lo)/G).T,order=1)
    wv=noise((3.,1.2,.9));f=X[:,2]*1.0+X[:,1]*.55+.42*wv;ring=.5+.5*np.sin(f*2*np.pi/.62);ring=ring**2.2;fine=noise((1.6,.12,.05));big=noise((2.5,1.5,1.2))
    c=np.array([160,111,64.])*(1+.045*big+.03*fine)[:,None];c=c*(1-.26*ring[:,None]*np.array([.75,1.,1.2]))
    # paler on the cut faces: there the fresh wood shows
    nn=dec(J['nn'],np.float32).reshape(-1,3).astype(float);N_=(nn[TV]*w[...,None]).sum(1);N_/=np.linalg.norm(N_,axis=1)[:,None]+1e-9;e=1-np.abs(np.abs(N_).max(1)-.82)/.2;c*=(1+.07*np.clip(e,0,1))[:,None]
    im[I[:,0],I[:,1]]=c;Image.fromarray(im.clip(0,255).round().astype(np.uint8)).save(a)
    k=Image.open(r);ra=np.asarray(k).copy();q=R//len(ra);ra[I[:,0]//q,I[:,1]//q]=168;Image.fromarray(ra).save(r)
    na=np.asarray(Image.open(n).convert('RGB')).copy();na[I[:,0],I[:,1]]=[128,128,255];Image.fromarray(na).save(n)
if __name__=='__main__':
    os.chdir(W+'look');J=run(json.load(open(sys.argv[1])));json.dump(J,open(sys.argv[2],'w'))
    if len(sys.argv)>3:paint(J,*sys.argv[3:6])
