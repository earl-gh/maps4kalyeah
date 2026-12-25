import numpy as np,json,base64,sys
from PIL import Image
m=np.load('nrd/m.npz',allow_pickle=True);print({k:m[k].shape for k in m.files if k.startswith('b_')})
O=m['b_v']*149.68;lv=m['b_lv'];ps,pt=m['b_ps'],m['b_pt'];OT=[];LT=[]
for p,t in zip(ps,pt):
    for k in range(1,t-1):OT.append([lv[p],lv[p+k],lv[p+k+1]]);LT.append([p,p+k,p+k+1])
OT=np.array(OT);LT=np.array(LT);uvk=[k for k in m.files if k.startswith('b_') and 'uv' in k];uv=m[uvk[0]].reshape(-1,2);al=np.asarray(Image.open('h12/characters/C01_Narda/textures/T_C01_Narda_Albedo.png').convert('RGB'))/255.
u=uv[LT].mean(1);ox=al[(np.clip(1-u[:,1]%1,0,.9999)*al.shape[0]).astype(int),(u[:,0]%1*al.shape[1]).astype(int)]
N=json.load(open(sys.argv[1]));D=lambda k,t:np.frombuffer(base64.b64decode(N[k]),t);V=D('v',np.float32).reshape(-1,3);T=D('T',np.uint16).reshape(-1,3);g=N['grp'][0];T=np.r_[T[:g[1]//3]];U=D('uv',np.float32).reshape(-1,2)[T].mean(1);a=np.asarray(Image.open('nrd/site/a.png').convert('RGB'))/255.
nx=a[(np.clip(1-U[:,1]%1,0,.9999)*a.shape[0]).astype(int),(U[:,0]%1*a.shape[1]).astype(int)]
def draw(V,T,C,az,el,c,w=9.,S=560):
    az,el=np.radians([az,el]);f=np.array([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)]);r=np.array([np.cos(az),np.sin(az),0]);up=np.cross(f,r);P=(V-c);x=(P@r/w+1)*S/2;y=(1-P@up/w)*S/2;d=P@f;I=np.full((S,S,3),.6);Z=np.full((S,S),-1e9);n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);l=nz=f*.6+up*.6+r*.5;l=l/np.linalg.norm(l);sh=.45+.55*np.abs(n@l)
    X=x[T];Y=y[T];k=np.where((X.max(1)>0)&(X.min(1)<S)&(Y.max(1)>0)&(Y.min(1)<S))[0]
    for t in k:
        x0,x1=int(max(X[t].min(),0)),int(min(X[t].max()+1,S-1));y0,y1=int(max(Y[t].min(),0)),int(min(Y[t].max()+1,S-1));gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);A,B,E=[(X[t,i],Y[t,i]) for i in range(3)];q=(B[0]-A[0])*(E[1]-A[1])-(B[1]-A[1])*(E[0]-A[0])
        if abs(q)<1e-9:continue
        u=((gx-A[0])*(E[1]-A[1])-(gy-A[1])*(E[0]-A[0]))/q;v=((B[0]-A[0])*(gy-A[1])-(B[1]-A[1])*(gx-A[0]))/q;z=d[T[t,0]]*(1-u-v)+d[T[t,1]]*u+d[T[t,2]]*v;s=(u>=-.01)&(v>=-.01)&(u+v<=1.01)&(z>Z[y0:y1+1,x0:x1+1]);Z[y0:y1+1,x0:x1+1][s]=z[s];I[y0:y1+1,x0:x1+1][s]=C[t]*sh[t]
    return I
views=[(0,0,(0,0,108),20),(0,25,(0,-3,113),10),(40,15,(0,-3,112),14),(90,5,(0,0,108),18)]
hO=O[OT].mean(1);kO=~((hO[:,2]>104)&(hO[:,2]<135)&(ox.max(1)<.33)&(hO[:,1]>-6))
part=np.array(N['part'])[T[:,0]];kN=~np.isin(part,['hair','band'])
R=np.concatenate([np.concatenate([draw(V_,T_,C_,az,el,np.array(c),w) for az,el,c,w in views],1) for V_,T_,C_ in((O,OT[kO],ox[kO]),(V,T[kN],nx[kN]))]);Image.fromarray((np.clip(R,0,1)*255).astype(np.uint8)).save('bp/on.png')
