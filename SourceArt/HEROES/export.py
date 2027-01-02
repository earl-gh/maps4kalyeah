"""python export.py HERO DIR POLISH OUT : writes what the game loads.
OUT/HERO.bytes (bones, clips, three meshes; layout in HeroData.cs), OUT/T_HERO_C.png (colour) and T_HERO_N.png (normal).
Places go from the heroes' own space (x own left, -y forward, z up, cm) to Unity (-x, z, -y, metres, scaled to game height)."""
import sys,json,base64,struct,os,numpy as np
from PIL import Image
h,D,POL,OUT=sys.argv[1:5];d=json.load(open(f'{D}/{h}.static.json'));lod=json.load(open(f'{D}/{h}.lod.json'));keep=np.array(lod['keep']);z=np.load(f'{D}/{h}.fit.npz')
S=d['scale']/100;CV=np.array([[-1,0,0],[0,0,1],[0,-1,0]],float);names=d['names'];pa=d['pa'];body=list(z['body']);nB=int(z['nB']);clip=z['clip'];F=len(clip)
Q=z['Q'];T=z['T'];bone=z['bone'];wt=z['w'];X=z['X'];P0=z['P0'];NF=Q.shape[1]-nB
quat=lambda M:_q(M)
def _q(M):
    m=M.reshape(-1,3,3);q=np.empty((len(m),4));t=np.stack([1+m[:,0,0]-m[:,1,1]-m[:,2,2],1-m[:,0,0]+m[:,1,1]-m[:,2,2],1-m[:,0,0]-m[:,1,1]+m[:,2,2],1+m[:,0,0]+m[:,1,1]+m[:,2,2]],1);k=t.argmax(1)
    for c in range(4):
        i=np.where(k==c)[0]
        if not len(i):continue
        a=m[i];s=np.sqrt(t[i,c])*2
        if c==3:v=[(a[:,2,1]-a[:,1,2])/s,(a[:,0,2]-a[:,2,0])/s,(a[:,1,0]-a[:,0,1])/s,s/4]
        if c==0:v=[s/4,(a[:,0,1]+a[:,1,0])/s,(a[:,0,2]+a[:,2,0])/s,(a[:,2,1]-a[:,1,2])/s]
        if c==1:v=[(a[:,0,1]+a[:,1,0])/s,s/4,(a[:,1,2]+a[:,2,1])/s,(a[:,0,2]-a[:,2,0])/s]
        if c==2:v=[(a[:,0,2]+a[:,2,0])/s,(a[:,1,2]+a[:,2,1])/s,s/4,(a[:,1,0]-a[:,0,1])/s]
        q[i]=np.stack(v,1)
    return (q/np.linalg.norm(q,axis=1,keepdims=True)).reshape(M.shape[:-2]+(4,))
# bones that carry points, and everything above them
used=set(np.unique(bone[wt>.004]));bi={b:i for i,b in enumerate(body)};need=set(i for i in used if i<nB)
extra=['pelvis','spine_01','spine_05','head','hand_l','hand_r','foot_l','foot_r','spine_03'];need|={bi[names.index(e)] for e in extra}
free=[k for k in range(NF) if nB+k in used]
wp=lambda b:z['bP'][:,b]                                          # place of a body bone in every picture
# the body bone a free piece moves with the most
anch=[i for i in range(nB) if names[body[i]] in('pelvis','spine_02','spine_03','spine_05','head','hand_l','hand_r','thigh_l','thigh_r','upperarm_l','upperarm_r','neck_01')]
FA,FC=[],[]
for k in free:
    w=(wt*(bone==nB+k)).sum(1);c=(w[:,None]*X).sum(0)/w.sum();best=None;p=np.einsum('fij,j->fi',Q[:,nB+k],c)+T[:,nB+k]
    for a in anch:
        r=np.einsum('fji,fj->fi',Q[:,a],p-wp(a));R=np.einsum('fji,fjk->fik',Q[:,a],Q[:,nB+k]);s=r.std(0).sum()+R.std(0).sum()*3
        if best is None or s<best[0]:best=(s,a)
    FA.append(best[1]);FC.append(c);need.add(best[1])
par=lambda i:bi.get(pa[body[i]],-1)
for i in list(need):
    while i>=0:need.add(i);i=par(i)
bl=sorted(need);ni={b:i for i,b in enumerate(bl)};nb=len(bl)+len(free);new=np.zeros(nB+NF,int)
for b,i in ni.items():new[b]=i
for j,k in enumerate(free):new[nB+k]=len(bl)+j
assert all(par(b)<0 or ni[par(b)]<ni[b] for b in bl) and names[body[bl[0]]]=='pelvis',names[body[bl[0]]]
parent=[ni[par(b)] if par(b)>=0 else -1 for b in bl]+[ni[a] for a in FA]
rest=np.array([P0[body[b]] for b in bl]+FC)
# turns in root space for the body, against the anchor for free pieces; places only where the chain does not give them
RT=np.concatenate([Q[:,bl],np.stack([np.einsum('fji,fjk->fik',Q[:,a],Q[:,nB+k]) for a,k in zip(FA,free)],1)],1)
PL=np.concatenate([wp(bl[0])[:,None]]+[np.einsum('fji,fj->fi',Q[:,a],np.einsum('fij,j->fi',Q[:,nB+k],c)+T[:,nB+k]-wp(a))[:,None] for a,k,c in zip(FA,free,FC)],1)
qq=quat(CV@RT@CV.T);PL=PL@CV.T*S;restU=rest@CV.T*S
# which half a bone belongs to: 1 arms, chest and head (aiming), 0 hips and legs
up=np.zeros(nb,int);s1=ni[bi[names.index('spine_01')]]
for i in range(nb):
    if i==s1 or (parent[i]>=0 and up[parent[i]]):up[i]=1
info={c:json.load(open(f'{D}/rec/{h}.{c}.json')) for c in z['order']}
# the stone between the fingers, against the right hand
hr=bi[names.index('hand_r')];Y=[]
for c in z['order']:
    f=np.where(clip==c)[0]
    for i,o in zip(f,info[c]):
        if o['y']:Y.append(Q[i,hr].T@(np.array(o['y'])-wp(hr)[i]))
Y=np.array(Y);stone=Y.mean(0)@CV.T*S;print(h,'bones',len(bl),'+',len(free),'of',nB+NF,'| stone in the hand moves',Y.std(0).round(2),'cm')
def samp(q,p,t):
    """pictures at any time t, neighbours mixed"""
    a=np.clip(np.floor(t).astype(int),0,len(q)-1);b=np.minimum(a+1,len(q)-1);u=(t-a)[:,None,None];return mix(q[a],q[b],u),p[a]*(1-u)+p[b]*u
def mix(a,b,u):
    s=np.sign((a*b).sum(-1,keepdims=True));s[s==0]=1;q=a*(1-u)+b*s*u;return q/np.linalg.norm(q,axis=-1,keepdims=True)
clips=[]
for c in z['order']:
    f=np.where(clip==c)[0];q,p,I=qq[f],PL[f],info[c];fps=30.;loop=0
    if c.startswith(('jog','run','creep')):
        ph=np.array([i['ph'] for i in I]);ph=np.unwrap(ph*2*np.pi)/2/np.pi;ph-=np.floor(ph[0]);N=16 if c[0]=='r' else 20;g=np.arange(N)/N;idx=np.arange(len(ph))
        over=ph[-1]-1-ph[0];assert over>.05,(c,over);first=np.where(g<ph[0],g+1,g);q1,p1=samp(q,p,np.interp(first,ph,idx))
        two=(first+1<=ph[-1]);q2,p2=samp(q,p,np.interp(np.minimum(first+1,ph[-1]),ph,idx));u=np.where(two,1-(first-ph[0])/over,0).clip(0,1);u=(u*u*(3-2*u))[:,None,None]
        q,p=mix(q1,q2,u),p1*(1-u)+p2*u;loop=1;per=(len(ph)-1)/(ph[-1]-ph[0])/30;fps=N/per
    elif c in('idle','crouch'):
        N={'idle':90,'crouch':60}[c];o=len(f)-N;u=np.zeros(N);u[:o]=1-np.arange(o)/o;u=(u*u*(3-2*u))[:,None,None];j=np.minimum(np.arange(N)+N,len(f)-1);q,p=mix(q[:N],q[j],u),p[:N]*(1-u)+p[j]*u;loop=1
        q,p=q[::2],p[::2];fps=15
    elif c.startswith('look'):q,p=q[:1],p[:1]
    clips.append((c,fps,loop,q,p))
# ---- picture sheets: every sheet of the hero gets a tile
A=lambda s:np.frombuffer(base64.b64decode(s[1]),np.float32).reshape(-1,s[0]);a={k:A(v) for k,v in d['a'].items()};at={k:(v[keep] if len(v)>keep.max() else np.pad(v,((0,keep.max()+1-len(v)),(0,0)))[keep]) for k,v in a.items()}
W=2048;C=Image.new('RGB',(W,W),(128,110,95));NM=Image.new('RGB',(W,W),(128,128,255))
SLOT={'body':(0,0,1024,1024),'wear':(1024,0,1024,1024),'cbag':(1024,0,1024,1024),'hair':(0,1024,1024,1024)};rest_=[(1024,1024,512,512),(1536,1024,512,512),(1024,1536,512,512)];SMALL=[(1536,1536,256,256),(1792,1536,256,256)];ROPE=(1536,1792,512,128)
if h=='jumong':rest_.insert(0,(1536,1536,512,256));SMALL=[(1536,1920,512,128)]        # he has a towel more and no glasses
# Inggo's goggles are a model of their own on the head bone (goggles.mjs); the old flat lenses under them go
if os.path.exists(f'{D}/{h}.goggles.json'):
    pn=np.frombuffer(base64.b64decode(d['part']),np.uint8);old=np.isin(np.pad(pn,(0,max(0,keep.max()+1-len(pn))),constant_values=255)[keep],[d['parts'].index(q) for q in ('lens',)])
    for l in lod['lods']:
        for x in l:t=np.array(x['ix']).reshape(-1,3);x['ix']=t[~old[t].any(1)].ravel()
    v,u=np.mgrid[1:0:-128j,0:1:128j];q=((u*.75+v*.28)*1.05+.18)%1;st=lambda a,b,x:np.clip((x-a)/(b-a),0,1);w=st(.10,.12,q)*(1-st(.27,.29,q))+.55*st(.345,.355,q)*(1-st(.40,.41,q))  # the streaks of glass.js over the dark behind it
    Image.fromarray((np.array([44,41,40])*(1-.1*v[...,None])+np.array([165,168,168])*(w*(.6+.5*v))[...,None]).clip(0,255).astype(np.uint8)).save(f'{D}/glass_c.png')
    hb=[i for i,b in enumerate(body) if names[b]=='head'][0]
    for m in json.load(open(f'{D}/{h}.goggles.json')):
        n0=len(X);V=np.array(m['P']).reshape(-1,3);n=len(V);X=np.concatenate([X,V]);bone=np.concatenate([bone,np.full((n,bone.shape[1]),hb)]);wt=np.concatenate([wt,np.eye(wt.shape[1])[[0]*n]]);keep=np.concatenate([keep,np.full(n,10**6)])
        for k in at:
            z_={'position':V,'normal':np.array(m['N']).reshape(-1,3),'uv':np.array(m['U']).reshape(-1,2)}.get(k);at[k]=np.concatenate([at[k],z_ if z_ is not None else np.full((n,at[k].shape[1]),0. if k in('mk','pit') else 1.)])
        gi=len(d['grp']) if not m['glass'] or d['grp'][-1][2]!='glassy' else len(d['grp'])-1
        if gi==len(d['grp']):d['grp'].append([0,0,'glassy' if m['glass'] else 'goggles']);d['flip'].append([os.path.abspath(f'{D}/glass_c.png'),True,None,None,.12,0,1] if m['glass'] else ['gog_c.png',False,'gog_n.png','gog_r.png',1,0,1])
        for l,ix in zip(lod['lods'],m['lods']):l.append({'gi':gi,'nm':d['grp'][gi][2],'ix':np.array(ix)+n0})
tile={};gr=[]
for g in range(len(d['grp'])):
    nm=d['grp'][g][2];f=d['flip'][g];
    if nm in('lens','tips','pads'):continue
    key=f[0]
    if key not in tile:
        if nm=='rope':r=ROPE
        elif nm in SLOT and SLOT[nm] not in [t[0] for t in tile.values()]:r=SLOT[nm]
        elif nm in('pouch','glass','glassy') :r=SMALL.pop(0)
        else:r=rest_.pop(0)
        uv=at['uv'][np.unique(np.concatenate([x['ix'] for l in lod['lods'] for x in l if x['gi']==g]))];lo=np.clip(uv.min(0)-.004,0,1);hi=np.clip(uv.max(0)+.004,0,1)
        if nm=='rope':lo,hi=np.zeros(2),np.array([4.,1.])
        tile[key]=(r,lo,hi)
        im=Image.open(os.path.join(POL,f[0])).convert('RGB');nn=Image.open(f'{POL}/{f[2]}').convert('RGB') if f[2] else None;pad=4
        def put(im,dst,nrm):
            if not f[1]:im=im.transpose(Image.FLIP_TOP_BOTTOM) if 0 else im
            w_,h_=im.size
            if nm=='rope':
                t=Image.new('RGB',(w_*4,h_))
                for i in range(4):t.paste(im,(i*w_,0))
                box=(0,0,w_*4,h_);src=t
            else:
                v0,v1=(1-hi[1],1-lo[1]) if f[1] else (lo[1],hi[1]);box=(lo[0]*w_,v0*h_,hi[0]*w_,v1*h_);src=im
            s=src.resize((r[2]-2*pad,r[3]-2*pad),Image.LANCZOS,box=box);e=np.pad(np.asarray(s),((pad,pad),(pad,pad),(0,0)),'edge').copy()
            if nrm:
                v=e/127.5-1
                if not f[1]:v[...,1]*=-1                       # sheets stored upside down: up and down of the relief change
                v/=np.maximum(np.linalg.norm(v,axis=2,keepdims=True),.01);e=((v+1)*127.5).round().astype(np.uint8)
            dst.paste(Image.fromarray(e),(r[0],r[1]))
        put(im,C,0)
        if nn:put(nn,NM,1)
    gr.append(g)
def place(key,uv,flip):
    r,lo,hi=tile[key];u=((uv-lo)/(hi-lo)).clip(0,1);v=u[:,1] if flip else 1-u[:,1]       # v up in the tile
    return np.stack([(r[0]+4+u[:,0]*(r[2]-8))/W,1-(r[1]+r[3]-4-v*(r[3]-8))/W],1)
os.makedirs(OUT,exist_ok=True);C.save(f'{OUT}/T_{h}_C.png',optimize=True);NM.save(f'{OUT}/T_{h}_N.png',optimize=True)
from cover import cover
rp=np.concatenate([np.fromfile(f'{D}/rec/{h}.{c}.pos',np.float32).reshape(int((clip==c).sum()),-1,3) for c in z['order']]);rp=np.pad(rp,((0,0),(0,len(X)-rp.shape[1]),(0,0)))
out_,move,ns,nu=cover(d,keep,lod['lods'][0],at['mk'][:,0],at['normal'],X,bone,wt,Q,T,clip,rp);print('   skin points',ns,'always under cloth',nu,'left out',int(out_.sum()))
XU=(X+move)@CV.T*S;NU=at['normal']@CV.T;meshes=[]
rough={}
for g in gr:
    f=d['flip'][g];m=1. if f[4] is None else f[4]
    if f[3]:m*=np.asarray(Image.open(f'{POL}/{f[3]}').convert('RGB'))[...,1].mean()/255
    rough[g]=m
for l in lod['lods']:
    VV={};vs=[];tri=[]
    def vert(key,rec):
        i=VV.get(key)
        if i is None:i=VV[key]=len(vs);vs.append(rec)
        return i
    for x in l:
        g=x['gi'];f=d['flip'][g];nm=x['nm'];ix=np.array(x['ix']).reshape(-1,3);ix=ix[~out_[ix].all(1)];uv=at['uv'][ix]
        if nm=='rope':                                         # the cord repeats its picture along its length: every face takes its own four turns
            uv=uv.copy();uv[...,0]-=np.floor(uv[...,0].min(1,keepdims=True)+1e-4);uv=np.clip(uv,0,[4,1])
        puv=place(f[0],uv.reshape(-1,2),f[1]).reshape(-1,3,2)
        for t in range(len(ix)):
            tri.append([vert((int(ix[t,c]),g,round(float(puv[t,c,0]),5),round(float(puv[t,c,1]),5)),(int(ix[t,c]),puv[t,c],g)) for c in range(3)])
    tri=np.array(tri);vi=np.array([v[0] for v in vs]);vu=np.array([v[1] for v in vs]);vg=np.array([v[2] for v in vs]);p=XU[vi];n=NU[vi]/np.maximum(np.linalg.norm(NU[vi],axis=1,keepdims=True),1e-6)
    e1,e2=p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]];d1,d2=vu[tri[:,1]]-vu[tri[:,0]],vu[tri[:,2]]-vu[tri[:,0]];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    sg=np.where(np.abs(det)<1e-12,0,np.sign(det))[:,None]*1.;tu=(e1*d2[:,1:]-e2*d1[:,1:])*sg;tv=(e2*d1[:,:1]-e1*d2[:,:1])*sg;ln=lambda v:v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9);ar=np.linalg.norm(np.cross(e1,e2),axis=1,keepdims=True)
    TU=np.zeros_like(p);TV=np.zeros_like(p)
    for c in range(3):np.add.at(TU,tri[:,c],ln(tu)*ar);np.add.at(TV,tri[:,c],ln(tv)*ar)
    TU-=n*(TU*n).sum(1,keepdims=True);none=np.linalg.norm(TU,axis=1)<1e-9;TU[none]=np.cross(n[none],[.3,.9,.2]);TU=ln(TU);sgn=np.where((np.cross(n,TU)*TV).sum(1)<0,-1.,1.)
    # colour: painted shade, skin mark, light on the inner side, roughness
    shade=at['color'][vi].mean(1) if 'color' in at else np.ones(len(vi));mk=at['mk'][vi][:,0];ins=at['ins'][vi][:,0] if 'ins' in at else np.ones(len(vi));nmv=np.array([d['grp'][g][2] for g in vg])
    back=np.where(nmv=='hair',.5,np.where(nmv=='wear',.66+.3*np.clip((ins-.15)/.8,0,1),ins))
    col=np.stack([shade/1.2,mk/2,back,np.array([rough[g] for g in vg])],1).clip(0,1)
    b=new[bone[vi]];w=wt[vi].copy();w[w<.004]=0;b[w==0]=0;w/=w.sum(1,keepdims=True);wi=np.floor(w*255).astype(int);o=255-wi.sum(1);wi[np.arange(len(wi)),w.argmax(1)]+=o
    V=np.zeros(len(vi),dtype=[('p','<f4',3),('n','i1',4),('t','i1',4),('c','u1',4),('u','<u2',2),('b','u1',4),('w','u1',4)]);V['p']=p;V['n'][:,:3]=(n*127).round();V['t'][:,:3]=(TU*127).round();V['t'][:,3]=sgn*127;V['c']=(col*255).round();V['u']=(vu*65535).round();V['b']=b;V['w']=wi
    meshes.append((V,tri.astype('<u2')));assert len(V)<65536
with open(f'{OUT}/{h}.bytes','wb') as o:
    s=lambda t:o.write(struct.pack('<B',len(t))+t.encode());o.write(b'KHR1');o.write(struct.pack('<iii',nb,len(free),len(clips)))
    for i in range(nb):s(names[body[bl[i]]] if i<len(bl) else 'free');o.write(struct.pack('<hBfff',parent[i],up[i],*restU[i]))
    o.write(struct.pack('<fff',*stone))
    gx,gy,_=info['plant'][0]['pl']['p'];o.write(struct.pack('<ff',-gx*S,-gy*S))   # where the Splitter stands for the kneeling hero: to the right, ahead
    for c,fps,loop,q,p in clips:
        s(c);lo,hi=p.min((0,1)),p.max((0,1));ext=max(float(np.abs(p).max()),1e-6);o.write(struct.pack('<fBif',fps,loop,len(q),ext));o.write((q*32767).round().astype('<i2').tobytes());o.write((p/ext*32767).round().astype('<i2').tobytes())
    o.write(struct.pack('<i',len(meshes)))
    for V,t in meshes:o.write(struct.pack('<ii',len(V),t.size));o.write(V.tobytes());o.write(t.tobytes())
import zlib;B=open(f'{OUT}/{h}.bytes','rb').read();print('  ',len(B)//1024,'KB, packed',len(zlib.compress(B,9))//1024,'KB | points',[len(V) for V,_ in meshes],'triangles',[len(t) for _,t in meshes],'| uppers',int(up.sum()),'| anchors',sorted(set(names[body[a]] for a in FA)))
