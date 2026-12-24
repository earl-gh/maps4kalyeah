# four small shapes that keep the volume of knees and elbows: what a true turn around the joint gives, minus what plain skinning gives
import numpy as np
S=149.68;F=np.load('base.npz');N=[str(x) for x in F['names']];C=np.load('/opt/kalyeah-hero-study/narda/work/clips0.npz');pa=list(C['parent'])+[-1]*6;H=F['H'];ix={b:i for i,b in enumerate(N)};co=F['V'];wi,ww=F['wi'],F['ww'].astype(float);NOT=np.isin(F['VP'],[i for i,x in enumerate(F['parts']) if str(x) in('skirt','shirt','hair')])
nz=lambda v:v/np.linalg.norm(v)
def rot(a,t):
    X=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);t=np.atleast_1d(t);return np.eye(3)+np.sin(t)[:,None,None]*X+(1-np.cos(t))[:,None,None]*(X@X)
def sub(k):
    o={k}
    for i in range(len(N)):
        if pa[i] in o:o.add(i)
    return o
def shape(q,u,l,e,T,forward):
    J,A,E=H[ix[l+q]],H[ix[u+q]],H[ix[e+q]];d=nz(J-A);ax=nz(np.cross(d,[0,-1,0]));ax=ax if forward else -ax   # + bends the lower part forward (elbow) or back (knee)
    low=sub(ix[l+q]);w=(ww*np.isin(wi,list(low))).sum(1);m=(w>.004)&(w<.996)&~NOT;t=np.radians(T);R=rot(ax,t)[0];p=co[m];W=w[m][:,None];r=p-J;lb=J+(1-W)*r+W*(r@R.T);Q=rot(ax,w[m]*t);tg=J+np.einsum('nij,nj->ni',Q,r);M=(1-W)[:,:,None]*np.eye(3)+W[:,:,None]*R;dl=np.linalg.solve(M,(tg-lb)[:,:,None])[:,:,0]
    # the closed side of the fold keeps less, so that skin does not press through skin
    side=np.cross(ax,d);k=np.clip(-(r@side)/3,-1,1) if forward else np.clip(-(r@side)/3,-1,1);dl*=(.75+.25*k)[:,None]
    f=np.zeros_like(co);f[m]=dl;print(l+q,'points',m.sum(),'most cm',np.linalg.norm(dl,axis=1).max().round(2),'axis',ax.round(2),'rest bend',np.degrees(np.arccos(np.clip(d@nz(E-J),-1,1))).round(1));return f,ax
o={}
for q in'lr':
    o['knee_'+q],o['kax_'+q]=shape(q,'thigh_','calf_','foot_',120,False);o['elbow_'+q],o['eax_'+q]=shape(q,'upperarm_','lowerarm_','hand_',110,True)
np.savez('bend.npz',**o)
