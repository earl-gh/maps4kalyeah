# six hair bones after the 114: left, back and right lock, two bones each. Writes hair.npz and puts them into narda.json
import numpy as np,json,base64,sys
Wd='__CHARS__/narda/work/';S=149.68;C=np.load(Wd+'clips0.npz');F=np.load('fix.npz');N=[str(x) for x in C['names']];co=F['co']*S;h=F['hair'];p=co[h]
CH={'l':[[10.6,6.0,134],[12.6,8.0,117],[11.4,10.2,99]],'b':[[.3,12.2,134],[.3,14.2,117],[.3,12.8,97.5]],'r':[[-10.0,6.0,134],[-12.0,8.0,117],[-10.8,10.2,99]]};names=[f'hair_{c}_0{k}' for c in CH for k in(1,2)]
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
x,y,z=p.T;b=sm(1-np.abs(x-.3)/11.5);l=(1-b)*(x>.3);r=(1-b)*(x<=.3);top=sm((144-z)/22);lo=sm((125-z)/17);front=sm((y+4)/5);top=top*front
W=np.zeros((len(h),7));W[:,0]=1-top
for k,w in enumerate((l,b,r)):W[:,1+2*k]=top*w*(1-lo);W[:,2+2*k]=top*w*lo
ids=np.array([N.index('head')]+[114+i for i in range(6)]);o=np.argsort(-W,1)[:,:4];wi=ids[o];ww=np.take_along_axis(W,o,1);ww/=ww.sum(1)[:,None];print('hair points',len(h),'most bones',(W>1e-4).sum(1).max())
WI=F['wi'].astype(int).copy();WW=F['ww'].astype(float).copy();WI[h]=wi;WW[h]=ww
# how each joint follows head, neck and chest when nothing swings (the rule of the last version)
def mixw(y,z):
    c=sm((126-z)/30)*(.35+.65*sm((y+3)/7))*.86;w=[max(1-abs(c-k)/.33,0) for k in(0,.33,.66,1.)];s=sum(w);return [round(float(a/s),4) for a in w]
nod={c:[dict(p=q,w=mixw(q[1],q[2])) for q in v] for c,v in CH.items()}
json.dump(nod,open('hair_nod.json','w'))
np.savez('hair.npz',wi=WI,ww=WW.astype(np.float32),names=names,head=np.array([CH[n[5]][int(n[-1])-1] for n in names])/S,tail=np.array([CH[n[5]][int(n[-1])] for n in names])/S,par=['head' if n.endswith('1') else n[:-1]+'1' for n in names])
if len(sys.argv)>1:
    f=sys.argv[1];J=json.load(open(f));src=np.frombuffer(base64.b64decode(J['src']),np.int32);a=np.frombuffer(base64.b64decode(J['wi']),np.uint8).reshape(-1,4).copy();c=np.frombuffer(base64.b64decode(J['ww']),np.float32).reshape(-1,4).copy();m=np.isin(src,h);a[m]=WI[src[m]];c[m]=WW[src[m]]
    J['names']=J['names'][:114]+names;J['pa']=J['pa'][:114]+[N.index('head') if n.endswith('1') else 113+i for i,n in enumerate(names)];J['H']=J['H'][:114]+[CH[n[5]][int(n[-1])-1] for n in names];J['B0']=J['B0'][:114]+[np.eye(3).tolist()]*6;J['hair']=nod
    e=lambda q:base64.b64encode(np.ascontiguousarray(q).tobytes()).decode();J['wi']=e(a);J['ww']=e(c)
    if len(sys.argv)>2:
        old=np.load(sys.argv[2])['co']*S;v=np.frombuffer(base64.b64decode(J['v']),np.float32).reshape(-1,3).copy();g=src>=0;v[g]+=(co-old)[src[g]];J['v']=e(v.astype('f4'))
    J['K']['knee']=3;J['K']['heel']=40;J['K']['tempo']=1.07;J['K']['speed']=1.075
    if 'col' not in J:J['col']=json.load(open('narda_fix.json'))['col']
    json.dump(J,open(f,'w'),default=float);print('written',f,len(J['names']))
