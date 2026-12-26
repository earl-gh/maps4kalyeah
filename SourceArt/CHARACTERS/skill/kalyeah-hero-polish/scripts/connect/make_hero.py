# Turns the read hero into data for the motion code. The joints are translated by NAME, so it fits all 12 heroes. Run: python3 make_hero.py hero.npz kid.json hero.json
import numpy as np,json,base64,sys,re
Z=np.load(sys.argv[1]);K=json.load(open(sys.argv[2]));out=sys.argv[3];N=[str(x) for x in Z['names']];ix={n:i for i,n in enumerate(N)};nz=lambda v:np.asarray(v,float)/np.linalg.norm(v)
floor=Z['v0'][:,2].min();kid=dict(zip(K['names'],K['H']));hip=Z['H'][ix['thigh_l'],2]-floor;S=kid['thigh_l'][2]/hip      # legs as long as those of the gray kid: same steps, same speed
TALL=float(np.ptp(Z['v0'][:,2]));TALL=1. if abs(TALL-1)<.02 else TALL      # a file is 1 unit tall. Another height goes into the size of the hero
off=np.array([0,0,floor]);H=(Z['H']-off)*S;H[ix['root']]=0
def Rz(a):a=np.radians(a);return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
V={n:H[ix[n]].copy() for n in N};FC={}
fd=nz(V['ball_l']-V['foot_l']+V['ball_r']-V['foot_r']);assert fd[1]<-.5,('hero must look along minus y, looks along',fd.round(2))
for q in'lr':      # feet that stand turned out: the motion code wants them straight ahead
    d=V['ball_'+q]-V['foot_'+q];FC[q]=float(np.degrees(np.arctan2(d[0],-d[1])));V['ball_'+q]=V['foot_'+q]+Rz(-FC[q])@d
AL={'Root':'root','spine_01':'spine_01','spine_1b':'spine_02','spine_02':'spine_03','spine_2b':'spine_04','spine_03':'spine_05','neck_01':'neck_01','neck_1b':'neck_02'}
kn=K['names'];kp={n:(kn[p] if p>=0 else None) for n,p in zip(kn,K['pa'])};kp.update({'spine_1b':'spine_01','spine_02':'spine_1b','spine_2b':'spine_02','spine_03':'spine_2b','neck_1b':'neck_01','head':'neck_1b'})
names=kn+['spine_1b','spine_2b','neck_1b'];al={n:AL.get(n,n) for n in names};miss=[al[n] for n in names if al[n] not in ix];assert not miss,('bones missing',miss)
HH=np.array([V[al[n]] for n in names]);hh=lambda n:HH[names.index(n)];A={}
for q in'lr':
    s=1 if q=='l' else -1;d1,d2=hh('lowerarm_'+q)-hh('upperarm_'+q),hh('hand_'+q)-hh('lowerarm_'+q);u,f=nz(d1),nz(d2);ax=nz(np.cross(u,(0,-1,0)));fwd=nz(np.cross(ax,u));f0=np.degrees(np.arctan2(f@fwd,f@u));k=nz(hh('index_01_'+q)-hh('pinky_01_'+q));g=nz(hh('middle_01_'+q)-hh('hand_'+q));ins=nz(fwd-f*(fwd@f));kk=nz(k-f*(k@f));of=np.degrees(np.arctan2(np.cross(kk,ins)@f,kk@ins));k=nz(k-g*(k@g))
    A[q]=dict(s=s,u=u.tolist(),f=f.tolist(),ax=ax.tolist(),f0=float(f0),b=(-fwd).tolist(),k=k.tolist(),g=g.tolist(),pn=(nz(np.cross(k,g))*s).tolist(),off=float(of),L1=float(np.linalg.norm(d1)),L2=float(np.linalg.norm(d2)))
b=lambda a:base64.b64encode(np.ascontiguousarray(a).tobytes()).decode();P=[];grp=[];t0=0
for k,nm in enumerate(Z['parts']):
    v,uv,cn,lv,T=(Z[f'v{k}']-off)*S,Z[f'uv{k}'],Z[f'cn{k}'],Z[f'lv{k}'],Z[f'T{k}'];key=np.c_[lv,np.round(uv*8192),np.round(cn*200)].astype(int);_,fi,inv=np.unique(key[T.ravel()],axis=0,return_index=True,return_inverse=True);c=T.ravel()[fi];P.append(dict(v=v[lv[c]],uv=uv[c],n=cn[c],src=lv[c] if k==0 else np.full(len(c),-1),T=inv.reshape(-1,3),wi=Z[f'wi{k}'][lv[c]],ww=Z[f'ww{k}'][lv[c]]));grp.append([t0,len(T)*3,'body' if k==0 else 'rope']);t0+=len(T)*3
of=np.cumsum([0]+[len(p['v']) for p in P]);cat=lambda k:np.concatenate([p[k] for p in P]);T=np.concatenate([p['T']+o for p,o in zip(P,of)]);assert of[-1]<65536
# flow: the waist bends and the chest turns. knee and heel: the free foot stays 30 cm below the hip, or the knee folds past 150 degrees and snaps. low: cm the hip stays higher in the crouch, so the knee lies on the floor
own=sorted({re.split('_',n)[0] for n in N if re.match('(skirt|cape|hair|bag|pig|tail|strap)',n)})
json.dump(dict(K=dict(names=names,pa=[names.index(kp[n]) if kp[n] else -1 for n in names],H=HH.tolist(),spine=['spine_01','spine_1b','spine_02','spine_2b','spine_03'],neck=['neck_01','neck_1b','head'],A=A,flow=1,knee=70,heel=30,low=4,speed=1.075,tempo=1.07,size=round(S*TALL/149.6817,4)),S=S,names=N,pa=Z['pa'].tolist(),H=H.tolist(),al={v:k for k,v in al.items()},FC=FC,loose=own,n=int(of[-1]),v=b(cat('v').astype('f4')),nn=b(cat('n').astype('f4')),uv=b(cat('uv').astype('f4')),src=b(cat('src').astype('i4')),T=b(T.astype('u2')),wi=b(cat('wi').astype('u1')),ww=b(cat('ww').astype('f4')),grp=grp),open(out,'w'))
ex=[n for n in N if n not in al.values() and not re.search('twist|metacarpal|pouch',n)]
print(out,'scale',round(S,2),'height',round(float(cat('v')[:,2].max()),1),'feet turned out',{q:round(a,1) for q,a in FC.items()},'elbow rest bend',{q:round(A[q]['f0'],1) for q in A},'| moving parts that need their own rule:',own or 'none','| bones that only follow their parent:',ex or 'none')
