# Body sizes of real children at 1.30 m, from the AnthroKids list. Run: python3 -I kid.py individuals.csv
import csv,sys,json,numpy as np
r=list(csv.reader(open(sys.argv[1],encoding='latin1')))
h=[x.strip() for x in r[0]]; d=[x for x in r[2:] if len(x)>=90]
A=np.array([[float(v or 0) if v.strip().replace('.','',1).replace('-','',1).isdigit() else 0 for v in x[:len(h)][1:93]] for x in d]); H=h[1:93]
ix={}
for i,n in enumerate(H): ix.setdefault(n,i)
st=A[:,ix['STATURE']]; age=A[:,ix['AGE IN YEARS']]/1000.; sex=A[:,ix['SEX']]
print(len(A),'ages',age[age>0].min(),age.max(),'sex',np.unique(sex,return_counts=True))
b=(st>1200)&(st<1400); n=(st>1270)&(st<1330)
print('in band',b.sum(),'near',n.sum(),'age near: median',np.median(age[n]),np.percentile(age[n],[10,90]))
out={}
for nme,i in ix.items():
    if nme in('SEX',): continue
    v=A[:,i]; m=b&(v>0)
    if m.sum()<30: continue
    p=np.polyfit(st[m]-1300,v[m],1); res=v[m]-np.polyval(p,st[m]-1300)
    f=[np.polyfit(st[m&(sex==s)]-1300,v[m&(sex==s)],1)[1] if (m&(sex==s)).sum()>15 else 0 for s in(1,2)]
    out[nme]=dict(at130=p[1],sd=res.std(),n=int(m.sum()),boy=f[0],girl=f[1])
    print(f"{nme:34s} n{m.sum():5d} {p[1]:8.1f} sd {res.std():6.1f}  boy {f[0]:7.1f} girl {f[1]:7.1f}  %h {p[1]/13:.1f}")
