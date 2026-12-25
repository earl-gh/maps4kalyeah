# fixes on a copy: hair follows the head, hidden leggings get thinner, never more than 4 bones a point
import numpy as np,collections
Wd='__CHARS__/narda/work/';C=np.load(Wd+'clips0.npz');W=np.load(Wd+'weights.npz');lab=W['lab'].copy();S=149.68;co=C['co']*S;N=[str(x) for x in C['names']];ix={b:i for i,b in enumerate(N)}
wi=W['wi'].astype(int).copy();ww=W['ww'].astype(float).copy();new=co.copy();T=C['tri']
# the hair: the pieces of part 5 that reach above the neck
t=T[(lab[T]==5).all(1)];ed=collections.defaultdict(list)
for i,x in enumerate(t):
    for a,b in((0,1),(1,2),(2,0)):ed[tuple(sorted((x[a],x[b])))].append(i)
p=list(range(len(t)))
def fd(a):
    while p[a]!=a:p[a]=p[p[a]];a=p[a]
    return a
for v in ed.values():
    for a in v[1:]:p[fd(a)]=fd(v[0])
g=collections.defaultdict(list)
for i in range(len(t)):g[fd(i)].append(i)
cs=[np.unique(t[v]) for v in g.values()];hair=np.unique(np.concatenate([c for c in cs if co[c,2].max()>125]));shirt=np.unique(np.concatenate([c for c in cs if co[c,2].max()<=125]))
sh=np.intersect1d(hair,shirt);print('hair',len(hair),'shirt',len(shirt),'shared',len(sh),co[sh]);hair=np.setdiff1d(hair,shirt)
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
z=co[hair,2];y=co[hair,1]
c=sm((126-z)/30)*(.35+.65*sm((y+3)/7))   # 0 at the scalp, 1 at the tips on the back, less for the locks beside the face
KEY=np.array([0,.33,.66,1.]);bones=['head','neck_02','neck_01','spine_05'];rowI=np.zeros((len(hair),4),int);rowW=np.zeros((len(hair),4));x=c*.86
for k,b in enumerate(bones):rowI[:,k]=ix[b];rowW[:,k]=np.clip(1-np.abs(x-KEY[k])/.33,0,1)
wi[hair]=rowI;ww[hair]=rowW/rowW.sum(1)[:,None]
# leggings that the skirt always covers
leg=np.where(lab==2)[0]
for q,s in(('l',1),('r',-1)):
    m=leg[co[leg,0]*s>0];A,B=[C['rest'][ix[b+q],:3,3]*S for b in('thigh_','calf_')];d=(B-A)/np.linalg.norm(B-A);u=(co[m]-A)@d;L=np.linalg.norm(B-A);k=(.17+.4*sm((co[m,2]-46)/7)*sm((5-co[m,1])/5))*sm((L-2-u)/9)*sm((co[m,2]-38)/8);ax=A+np.outer(u,d);cen=np.zeros_like(ax)
    for i in range(len(m)):
        n=np.abs(u-u[i])<3;o=co[m[n]]-ax[n];cen[i]=ax[i]+(o.max(0)+o.min(0))/2*(1-np.abs(d))
    new[m]=co[m]+(cen-co[m])*k[:,None]
print('moved',int((np.abs(new-co).max(1)>.01).sum()),'max cm',np.linalg.norm(new-co,axis=1).max().round(2),'bones a point',(ww>1e-4).sum(1).max())
np.savez('fix.npz',wi=wi,ww=ww.astype(np.float32),lab=lab,co=(new/S).astype(np.float32),hair=hair)
