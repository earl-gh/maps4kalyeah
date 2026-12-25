import numpy as np,json,base64
def load(p):
    N=json.load(open(p));D=lambda k,t:np.frombuffer(base64.b64decode(N[k]),t);V=D('v',np.float32).reshape(-1,3).astype(float);T=D('T',np.uint16).reshape(-1,3).astype(int);T=T[:N['grp'][0][1]//3];return N,V,T,np.array(N['part'])
def orig():
    m=np.load('nrd/m.npz',allow_pickle=True);O=m['b_v']*149.68;lv=m['b_lv'];T=np.array([[lv[p],lv[p+k],lv[p+k+1]] for p,t in zip(m['b_ps'],m['b_pt']) for k in range(1,t-1)]);LT=np.array([[p,p+k,p+k+1] for p,t in zip(m['b_ps'],m['b_pt']) for k in range(1,t-1)]);from PIL import Image
    al=np.asarray(Image.open('h12/characters/C01_Narda/textures/T_C01_Narda_Albedo.png').convert('RGB'))/255.;u=m['b_uv'].reshape(-1,2)[LT].mean(1);c=al[(np.clip(1-u[:,1]%1,0,.9999)*al.shape[0]).astype(int),(u[:,0]%1*al.shape[1]).astype(int)];return O,T,c
def ray(V,T,o,d):      # all hits of one ray: distance, triangle
    A,B,C=V[T[:,0]],V[T[:,1]],V[T[:,2]];e1,e2=B-A,C-A;p=np.cross(d,e2);q=(e1*p).sum(1);q=np.where(np.abs(q)<1e-12,1e-12,q);s=o-A;u=(s*p).sum(1)/q;r=np.cross(s,e1);v=(r@d)/q;t=(e2*r).sum(1)/q;k=(u>=0)&(v>=0)&(u+v<=1)&(t>0);return t[k],np.where(k)[0]
if __name__=='__main__':
    O,OT,oc=orig();c_=O[OT].mean(1);hair=(oc.max(1)<.33)&(c_[:,1]>-6);white=(oc.min(1)>.42);skin=(oc[:,0]-oc[:,2]>.13)&(oc[:,0]>.3)
    N,V,T,part=load('nrd/narda.json');S=T[part[T[:,0]]=='shirt'];OS=OT[white]
    for y in(-3,0,3):
        for s in(1,-1):
            f=lambda V_,T_,x:(lambda h:130-h[0].min() if len(h[0]) else np.nan)(ray(V_,T_,np.array([s*x,y,130.]),np.array([0,0,-1.])))
            print('y',y,'side',s,'original',[round(float(f(O,OS,x)),1) for x in range(6,24,2)],'new',[round(float(f(V,S,x)),1) for x in range(6,24,2)])
    d=np.array([0,1.,0])
    for z in(118,116,114,112,110,108,105,100,95):print('front z',z,'original',[(lambda h:round(-40+h[0].min(),1) if len(h[0]) else None)(ray(O,OT[~hair],np.array([x+.01,-40,z]),d)) for x in(0,3,6,9,12)],'new',[(lambda h:round(-40+h[0].min(),1) if len(h[0]) else None)(ray(V,S,np.array([x+.01,-40,z]),d)) for x in(0,3,6,9,12)])
