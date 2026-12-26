"""new hair, items and head skin on the moving hero.  python3 putwear.py nar|jum|ing SITE_IN SITE_OUT HAIR_START [ITEMS]
Points keep their order, so everything that counts on it (slingshot, pouch, folds) goes on. New points take their bones from the nearest old point of the same thing"""
import sys,json,base64,os,shutil,numpy as np
from scipy.spatial import cKDTree
from collections import Counter
k,A,B,HS=sys.argv[1:5];IT=sys.argv[5] if len(sys.argv)>5 else None;f=dict(nar='narda',jum='jumong',ing='inggo')[k]
d=lambda s,t:np.frombuffer(base64.b64decode(s),t).copy();e=lambda a:base64.b64encode(a.tobytes()).decode();f4,u4=np.float32,np.uint32
shutil.copytree(A,B,dirs_exist_ok=True);N=json.load(open(f'{A}/{f}.json'));q=json.load(open(HS+'.json'))
NAPE=float(os.environ.get('NAPE','.75'))
V=d(q['hp'],f4).reshape(-1,3);V0=d(N['v'],f4).reshape(-1,3);
HD=np.array(N['part'],object)=='head';V[HD]=V0[HD]      # the hair file holds an older face: the head always comes from the hero as he is now
if k=='jum':V[np.isin(np.array(N['part'],object),['chest','tank'])]=V0[np.isin(np.array(N['part'],object),['chest','tank'])]
nn=d(N['nn'],f4).reshape(-1,3);uv=d(N['uv'],f4).reshape(-1,2);T=d(N['T'],np.uint16).reshape(-1,3).astype(int);src=d(N['src'],np.int32);wi=d(N['wi'],np.uint8).reshape(-1,4);ww=d(N['ww'],f4).reshape(-1,4);pt=np.array(N['part'],object)
GR={g[2]:T[g[0]//3:(g[0]+g[1])//3] for g in N['grp']};names=[g[2] for g in N['grp']];old={'hair','band','cord','stone','wrap','glasses'} if k=='nar' else {'hair','band','wrist','bracelets','fringe'} if k=='jum' else {'hair'};dead={'hair'}|({'glass','lens','tips','pads'} if k=='nar' else set())
gone=np.isin(pt,list(old));kt={n:t for n,t in GR.items() if n not in dead};
if k=='jum':kt['towel']=kt['towel'][~gone[kt['towel']].any(1)]
kt['body']=kt['body'][~gone[kt['body']].any(1)]
for n in dead:gone[np.setdiff1d(GR[n],np.concatenate(list(kt.values())))]=True
keep=np.where(~gone)[0];mp=np.full(len(V),-1);mp[keep]=np.arange(len(keep));P=[V[keep]];NN=[nn[keep]];U=[uv[keep]];WI=[wi[keep]];WW=[ww[keep]];PT=list(pt[keep]);TR={n:mp[t] for n,t in kt.items()};no=len(keep);J=len(N['names'])
def bones(p,ref,kn=14,soft=0,tri=None):
    """bones of the near old points, mixed by distance"""
    D,I=cKDTree(V0[ref]).query(p,k=min(kn,len(ref)));w=1/(D+.12)**2;w/=w.sum(1,keepdims=True);full=np.zeros((len(ref),J));
    for a in range(4):np.add.at(full,(np.arange(len(ref)),wi[ref,a]),ww[ref,a])
    W=np.einsum('ij,ijk->ik',w,full[I])
    if soft:      # one weight for all copies of a point, then a few soft passes over the net
        _,c=np.unique(p.round(3),axis=0,return_inverse=True);c=c.ravel();n=c.max()+1;X=np.zeros((n,J));ct=np.bincount(c)
        np.add.at(X,c,W);X/=ct[:,None];E=np.unique(np.sort(np.vstack([c[tri[:,[0,1]]],c[tri[:,[1,2]]],c[tri[:,[2,0]]]]),1),axis=0);E=E[E[:,0]!=E[:,1]]
        import scipy.sparse as sp;M=sp.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr();M=sp.diags(1/np.maximum(np.asarray(M.sum(1)).ravel(),1))@M
        for _ in range(soft):X=.5*X+.5*(M@X)
        W=X[c]
    o=np.argsort(-W,1)[:,:4];g=np.take_along_axis(W,o,1);g/=g.sum(1,keepdims=True);return o.astype(np.uint8),g.astype(f4)
def put(name,part,p,n,u,i,w):
    global no
    P.append(p.astype(f4));NN.append(n.astype(f4));U.append(u.astype(f4));WI.append(w[0]);WW.append(w[1]);PT.extend([part]*len(p));TR[name]=np.vstack([TR[name],i+no]) if name in TR else i+no;no+=len(p)
g=lambda j,a,t,c:d(j[a],t).reshape(-1,c);hp,hn,hu,hi=g(q,'p',f4,3),g(q,'n',f4,3),g(q,'u',f4,2),g(q,'i',u4,3).astype(int)
hr=np.where(pt=='hair')[0];hw=bones(hp,hr,soft=6 if k=='nar' else 0,tri=hi);sm=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1))
if k=='jum':      # long hair on the nape lies on the neck: its lower end goes half with the neck, so a head that tips back does not press it into the towel
    b=[N['names'].index(x) for x in('neck_02','neck_01')];t=sm((132-hp[:,2])/9)*sm((hp[:,1]+3)/6)*NAPE;hw=(np.zeros_like(hw[0]),np.zeros_like(hw[1]));hw[0][:]=[N['names'].index('head'),*b,0];hw[1][:]=np.stack([1-t,t*.6,t*.4,0*t],1)
put('hair','hair',hp,hn,hu,hi,hw)
if k=='nar':
    one=lambda n:(np.tile(np.uint8([N['names'].index('head'),0,0,0]),(n,1)),np.tile(f4([1,0,0,0]),(n,1)))
    for s,name in(('cloth','cloth'),('metal','glass')):
        j=json.load(open(f'{IT}/{s}/prop.json'));p,n,u,i=g(j,'p',f4,3),g(j,'n',f4,3),g(j,'u',f4,2),g(j,'i',u4,3).astype(int);own=np.array(j['own']);W=one(len(p))
        if s=='cloth':
            for a,nm in enumerate(j['parts']):
                m=own==a
                if nm=='band':continue
                if nm.startswith('rope'):tr=np.where(m[i].all(1))[0];w=bones(p[m],np.where(((pt=='head')&(V0[:,2]<123))|((pt=='shirt')&(V0[:,2]>104)&(src>=0)))[0],14,soft=8,tri=np.searchsorted(np.where(m)[0],i[tr]))      # between skin and cloth; cordlie.js lifts it out of both
                else:r=np.where(pt=='stone')[0];w=bones(p[m].mean(0)[None]*0+V0[r].mean(0),r,8);w=tuple(np.repeat(x,m.sum(),0) for x in w)      # stone, tie and drop are one hard thing
                W[0][m],W[1][m]=w
            # the rope goes over into the hard drop without a step
            d0=np.where(np.isin(own,[a for a,x in enumerate(j['parts']) if not x.startswith(('band','rope'))]))[0];ro=np.where(np.isin(own,[a for a,x in enumerate(j['parts']) if x.startswith('rope')]))[0];t=np.clip((p[ro,2]-110.6)/2.2,0,1);t=t*t*(3-2*t);X=np.zeros((len(ro),J))
            for a in range(4):np.add.at(X,(np.arange(len(ro)),W[0][ro,a]),W[1][ro,a]*t);np.add.at(X,(np.arange(len(ro)),np.full(len(ro),W[0][d0[0],a])),W[1][d0[0],a]*(1-t))
            o=np.argsort(-X,1)[:,:4];gg=np.take_along_axis(X,o,1);W[0][ro]=o;W[1][ro]=gg/gg.sum(1,keepdims=True)
        put(name,'band' if s=='cloth' else 'glasses',p,n,u,i,W)
        if s=='cloth':
            c0=no-len(p);
            for a,nm in enumerate(j['parts']):
                if nm!='band':
                    for x in np.where(own==a)[0]:PT[c0+x]='cord' if nm.startswith('rope') else 'stone'
        for c in'cnr':shutil.copy(f'{IT}/{s}/prop_{c}.png',f'{B}/{s}_{c}.png')
    z=np.load(IT+'/glass.npz');v,i=z['v'],z['i'].astype(int);fn=np.cross(v[i[:,1]]-v[i[:,0]],v[i[:,2]]-v[i[:,0]]);vn=np.zeros_like(v);[np.add.at(vn,i[:,a],fn) for a in range(3)];vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-9;put('lens','lens',v,vn,z['u'],i,one(len(v)))
    for n in('tips','pads'):TR[n]=np.zeros((1,3),int)      # empty now, the place in the list stays
if k=='jum':
    EX={};c0=no
    for s,name in(('gear','gear'),('towel','cloth')):
        j=json.load(open(f'{IT}/{s}/prop.json'));p,n,u,i=g(j,'p',f4,3),g(j,'n',f4,3),g(j,'u',f4,2),g(j,'i',u4,3).astype(int);own=np.array(j['own']);nm=np.array(j['parts'],object)[own];b=np.zeros((len(p),4),np.uint8);w=np.tile(f4([1,0,0,0]),(len(p),1))
        if s=='gear':
            b[:,0]=N['names'].index('head')
            for a in('wristband','blue','red','yellow'):m=nm==a;r=np.where(pt==('wrist' if a=='wristband' else 'bracelets'))[0];x=bones(p[m],r,24);b[m],w[m]=x
            part=['wrist' if x=='wristband' else 'bracelets' if x in('blue','red','yellow') else 'band' for x in nm]
            tl=np.where(np.char.startswith(nm.astype(str),'tail'))[0];sr_=np.array(N['tf']['i']);ff=np.array(N['tf']['f']);at={int(x):y for x,y in zip(src,range(len(src)))};D_,I_=cKDTree(V[[at[int(x)] for x in sr_]]).query(p[tl],k=6);w6=1/(D_+.1);EX['tfn']=[[int(no+x),round(float(y),3)] for x,y in zip(tl,(ff[I_]*w6).sum(1)/w6.sum(1))]
        else:
            q_=np.load(f'{IT}/towel/bind.npz');EX['towb']=dict(o=no,n=len(p),b=e(q_['b'].astype(f4)),f=int(np.argmax(q_['fringe'])));b[:,0]=N['names'].index('spine_05');part=['towelskin']*len(p)
        P.append(p);NN.append(n);U.append(u);WI.append(b);WW.append(w);PT.extend(part);TR[name]=i+no;no+=len(p)
        for c in'cnr':shutil.copy(f'{IT}/{s}/prop_{c}.png',f'{B}/{s}_{c}.png')
grp=[];T2=[];a=0
for n in names+[x for x in TR if x not in names]:t=TR[n];grp.append([a*3,len(t)*3,n]);T2.append(t);a+=len(t)
T2=np.vstack(T2);assert no<65536 and T2.min()>=0,(no,T2.min());P,NN,U,WI,WW=(np.vstack(x) for x in(P,NN,U,WI,WW))
M=dict(N);M.update(n=no,nb=int((keep<N['nb']).sum()),v=e(P.astype(f4)),nn=e(NN.astype(f4)),uv=e(U.astype(f4)),T=e(T2.astype(np.uint16)),src=e(np.r_[src[keep],np.full(no-len(keep),-1)].astype(np.int32)),wi=e(WI.astype(np.uint8)),ww=e(WW.astype(f4)),part=PT,grp=grp)
if k=='jum':M.update(EX)
def rng(lo,hi):
    m=mp[lo:hi];assert (m>=0).all() and (np.diff(m)==1).all();return int(m[0]),int(m[-1])+1
M['pg']=list(rng(*N['pg']));L=len(N['sl']['w']);M['sl']=dict(N['sl'],o=rng(N['sl']['o'],N['sl']['o']+L)[0])
for n in('shade','inside'):
    if n in N:M[n]=[[int(mp[i]),v] for i,v in N[n] if mp[i]>=0]
json.dump(M,open(f'{B}/{f}.json','w'));shutil.copy(HS+'_skin.png',B+'/a.png')
for c,o in zip('cnr',('h','hn','hr')):shutil.copy(f'{HS}_{c}.png',f'{B}/{o}.png')
print(f,'points',N['n'],'->',no,'triangles',len(T),'->',len(T2),dict((x[2],x[1]//3) for x in grp))
# the pages: a map of its own for hair, items and glass; the first dot of these pictures is above
def sub(s,a,b,c=1):
    assert s.count(a)==c,(s.count(a),a[:70]);return s.replace(a,b)
if k=='nar':      # the locks at the side lie on the shoulder: the push of the shoulder begins higher
    j=open(B+'/narda.js').read();j=sub(j,"D.part[i]=='hair'&&V[i*3+2]<121","D.part[i]=='hair'&&V[i*3+2]<HZ");j=sub(j,"sm(cl((121-V[i*3+2])/5,0,1))","sm(cl((HZ-V[i*3+2])/4,0,1))");j=sub(j,"class Hero{","const HZ=126;\nclass Hero{");j+='\n'+open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cordlie.js')).read();open(B+'/narda.js','w').write(j)
if k=='jum':      # the ends of the bandana swing by their new numbers, the towel hangs on its net
    j=open(B+'/jumong.js').read();j=sub(j,"const bk=mv(R,[0,1,0]),d=dot(b,bk)","if(D.tfn&&!this.TF.n_){this.TF=D.tfn;this.TF.n_=1}const bk=mv(R,[0,1,0]),d=dot(b,bk)");j+='\n'+open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'towelskin.js')).read();open(B+'/jumong.js','w').write(j)
p=open(B+'/film.html').read()
p=sub(p,"hc=await tx('h.png',1),hn=await tx('hn.png',0)","tw_=async(u,c)=>{const t=await tx(u,c);t.flipY=false;t.anisotropy=8;t.needsUpdate=true;return t},hc=await tw_('h.png',1),hn=await tw_('hn.png',0),hro=await tw_('hr.png',0)"+(",clo=await Promise.all(['cloth_c','cloth_n','cloth_r','metal_c','metal_n','metal_r'].map((n,i)=>tw_(n+'.png',i%3?0:1)))" if k=='nar' else ",clo=await Promise.all(['gear_c','gear_n','gear_r','towel_c','towel_n','towel_r'].map((n,i)=>tw_(n+'.png',i%3?0:1)))" if k=='jum' else ''))
import re
m=re.findall(r"mt\(hc,\{normalMap:hn,roughness:[.\d]+[^}]*\}\)",p);print(m);p=sub(p,m[0],"mt(hc,{normalMap:hn,roughnessMap:hro,roughness:1})"+(",mt(clo[0],{normalMap:clo[1],roughnessMap:clo[2],roughness:1})" if k=='nar' else ",mt(clo[0],{normalMap:clo[1],roughnessMap:clo[2],roughness:1}),mt(clo[3],{normalMap:clo[4],roughnessMap:clo[5],roughness:1})" if k=='jum' else ''))
if k=='jum':p=sub(p,'cot(tw,twn)',"Object.assign(cot(tw,twn),{visible:false})")
if k=='nar':p=sub(p,"new T3.MeshStandardMaterial({color:'#c3c8d0',roughness:.24,metalness:1,envMap:studioEnv(),envMapIntensity:1.15,side:T3.DoubleSide})","new T3.MeshStandardMaterial({map:clo[3],normalMap:clo[4],roughnessMap:clo[5],roughness:1,metalness:.92,envMap:studioEnv(),envMapIntensity:1.15,side:T3.DoubleSide})")
open(B+'/film.html','w').write(p)
