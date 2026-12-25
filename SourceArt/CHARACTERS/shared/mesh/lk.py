from wire import *
b=np.load('base.npz');nm=[str(x) for x in b['parts']];V=b['V'];F=b['F'];import sys
pal=dict(skirt=(190,200,235),leg=(235,200,170),head=(245,205,175),band=(255,90,80),hair=(150,120,90),shirt=(235,235,235),strap=(120,90,60),glasses=(150,170,220),cord=(190,150,90),stone=(120,130,140),wrap=(120,90,60))
col=np.array([pal.get(nm[i],(240,200,170)) for i in b['FP']],float);k=np.isin(b['FP'],[nm.index(x) for x in sys.argv[2].split(',')]) if len(sys.argv)>2 else np.ones(len(F),bool)
v=lambda a,c,h,e=0:view(V,F[k],a,np.array(c),h,el=e,color=col[k],tint=False)
sheet([v(0,[0,0,72],150),v(90,[0,0,72],150),v(180,[0,0,72],150),v(180,[0,0,132],40),v(180,[0,0,140],36,50),v(0,[0,0,130],36),v(60,[0,0,130],36),v(0,[0,0,50],50)],4,sys.argv[1])
