from pvt import *
W='/opt/kalyeah-hero-study/narda/work/';C=np.load(W+'clips0.npz');T=C['tri'];uv=C['triuv'];X=np.load('../nrd/fix.npz');lab=X['lab'];co=X['co']*149.68;hair=np.zeros(len(lab),bool);hair[X['hair']]=1
im=np.asarray(Image.open('../nrd/site/a_old.png').convert('RGB'));L=lab[T[:,0]].copy();L[hair[T].sum(1)>=2]=18
def g(ls,a,c,s,**k):
    m=np.isin(L,ls);return view(co,T[m],uv[m],im,a,c,s,**k)
sheet([g([8],0,[0,0,128],36),g([8],90,[0,0,128],36),g([8,9,10,16,17],0,[0,0,130],24),g([11],0,[0,0,140],30),g([11],90,[0,0,140],30),g([6,7],0,[0,0,113],18),
 g([5],0,[0,0,95],50),g([5],180,[0,0,95],50),g([5],90,[0,0,95],50),g([18],180,[0,0,122],60),g([18],90,[0,0,122],60),g([18],0,[0,0,122],60)],6,'a.png')
