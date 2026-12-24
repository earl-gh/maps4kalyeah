# spheres on the bones that wrap her real legs and feet, for the skirt. rest = the straightened rest of narda.json
import json,numpy as np,base64
N=json.load(open('narda.json'));L=json.load(open('lab.json'));H=np.array(N['H']);ix={b:i for i,b in enumerate(N['names'])}
V=np.frombuffer(base64.b64decode(N['v']),np.float32).reshape(-1,3);src=np.frombuffer(base64.b64decode(N['src']),np.int32);leg=np.isin(src,L['legs'])
wi=np.frombuffer(base64.b64decode(N['wi']),np.uint8).reshape(-1,4);ww=np.frombuffer(base64.b64decode(N['ww']),np.float32).reshape(-1,4)
out=[]
for q,s in(('l',1),('r',-1)):
    P=np.unique(np.round(V[leg&(V[:,0]*s>0)],3),axis=0)
    for a,b,n in(('thigh','calf',6),('calf','foot',6)):
        A,B=H[ix[a+'_'+q]],H[ix[b+'_'+q]];d=B-A;l=np.linalg.norm(d);d/=l;t=(P-A)@d/l
        if a=='calf':ok=P[:,2]>B[2]+1
        else:ok=np.ones(len(P),bool)
        for k in range(n+1):
            u=k/n;m=ok&(np.abs(t-u)<.6/n)
            if m.sum()<6:continue
            p=P[m];o=p-A-np.outer((p-A)@d,d);c=(np.quantile(o,.02,0)+np.quantile(o,.98,0))/2;c-=d*(c@d);r=np.quantile(np.linalg.norm(o-c,axis=1),.97);out.append([a+'_'+q,*(A+d*l*u+c),r])
    F=P[P[:,2]<H[ix['foot_'+q]][2]+1];ys=np.linspace(F[:,1].min(),F[:,1].max(),8);bl=H[ix['ball_'+q]][1]
    for y0,y1 in zip(ys[:-1],ys[1:]):
        p=F[(F[:,1]>=y0-.3)&(F[:,1]<=y1+.3)];h=p.max(0)[2];w=np.ptp(p[:,0])
        r=min(max(h/2,1.5),4.2);xs=[p[:,0].mean()] if w<2.6*r else [p[:,0].min()+r,p[:,0].max()-r]
        for x in xs:out.append([('ball_' if (y0+y1)/2<bl else 'foot_')+q,x,(y0+y1)/2,h-r if h<2*r else h/2,r])
N['col']=[[o[0]]+[round(float(x),2) for x in o[1:]] for o in out];json.dump(N,open('narda.json','w'))
print(len(out));[print(o) for o in N['col'] if o[0].endswith('l')]
