import numpy as np,sys
z=np.load('armh.npz',allow_pickle=True);o={};R=float(sys.argv[1]) if len(sys.argv)>1 else .3
for q in'lr':
    V,F,W=z['V'+q],z['F'+q],z['W'+q];h=W[:,2:].sum(1);k=(h[F]>.5).all(1)
    # the largest piece only
    G=F[k];vs=np.unique(G);m=np.full(len(V),-1);m[vs]=np.arange(len(vs));o['V'+q]=V[vs];o['F'+q]=m[G];o['I'+q]=vs
    e=np.sort(np.concatenate([G[:,[i,(i+1)%4]] for i in range(4)]),1);u,c=np.unique(e,axis=0,return_counts=True);b=np.unique(u[c==1]);bb=np.zeros(len(V),bool);bb[b]=1
    j=np.sort(W,1);p=np.ones(len(vs));p[bb[vs]]=.25;o['P'+q]=p;print(q,'hand quads',len(G),'border points',len(b),'spread along arm',np.ptp(V[b],0).round(1))
o['ratio']=R;np.savez('handhi.npz',**o)
