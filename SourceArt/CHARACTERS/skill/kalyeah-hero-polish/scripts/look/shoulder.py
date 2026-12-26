"""the slope from the neck to the shoulder as on the sheet: skin and straps rise together, so nothing sinks. python3 shoulder.py HERO.json OUT.json [cm]"""
import sys,json,base64,numpy as np
dec=lambda s,t:np.frombuffer(base64.b64decode(s),t).copy();enc=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1));nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
J=json.load(open(sys.argv[1]));A=float(sys.argv[3]) if len(sys.argv)>3 else 1.7
v=dec(J['v'],np.float32).reshape(-1,3).astype(float);nn=dec(J['nn'],np.float32).reshape(-1,3).astype(float);p=np.array(J['part']);m=np.isin(p,('head','chest','arm_l','arm_r','tank'))&(v[:,2]<127)
def up1(q):x=np.abs(q[:,0]);z=q[:,2];return A*sm((x-4.6)/5.)*(1-sm((x-12.5)/10.5))*sm((z-103)/15.)*(1-sm((z-123)/3.))
# the muscle beside the neck: only skin, so the strap comes to lie on it instead of bridging a dip
B=float(sys.argv[4]) if len(sys.argv)>4 else 1.5;sk=~(p[m]=='tank')
def up(q):
    x=np.abs(q[:,0]);y=q[:,1];z=q[:,2];f=sm((x-3.6)/2.6)*(1-sm((x-6.4)/2.7))*sm((z-114)/7.)*(1-sm((z-124.5)/3.5))*sm((y+3.5)/5.);return up1(q)+B*f*sk
w=v.copy();w[m,2]+=up(v[m]);h=.02;g=np.stack([(up(v[m]+[h,0,0])-up(v[m]-[h,0,0]))/(2*h),0*w[m,0],(up(v[m]+[0,0,h])-up(v[m]-[0,0,h]))/(2*h)],1)
n=nn[m];nz_=n[:,2]/(1+g[:,2]);nn[m]=nz(np.c_[n[:,0]-g[:,0]*nz_,n[:,1],nz_])
J['v']=enc(w.astype(np.float32));J['nn']=enc(nn.astype(np.float32));json.dump(J,open(sys.argv[2],'w'));print('shoulder slope up by',np.round((w-v)[:,2].max(),2),'cm')

T=dec(J['T'],np.uint16).reshape(-1,3).astype(int)
def prof(parts,w):
    t=T[np.isin(p,parts)[T].all(1)];X=np.einsum('kj,ijc->ikc',np.random.default_rng(0).dirichlet((1,1,1),20),w[t]).reshape(-1,3);X=X[(np.abs(X[:,1]-Y)<.8)&(X[:,2]<131)];return [round(float(X[np.abs(X[:,0]-x)<.4,2].max()),1) if (np.abs(X[:,0]-x)<.4).any() else None for x in range(4,18)]
for Y in(0,3,6):print('y',Y,'skin',prof(('head','chest','arm_l'),w),'strap',prof(('tank',),w))
