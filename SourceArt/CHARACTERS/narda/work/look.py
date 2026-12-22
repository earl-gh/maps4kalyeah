import sys;sys.path.insert(0,'/opt/kalyeah-hero-study/narda/work')
from n import *
import n
# look.py -- file outname cols step clip[:az,az] ...
f,out,k=argv[:3];n.opn(f);k=int(k)
if len(argv)>3 and argv[3].startswith('tex='):n.TEX=argv.pop(3)[4:]
co=review(260,300);n.fast() if not os.environ.get('NICE') else None;P=[]
t=time.time()
for c in argv[3:]:
    c,_,v=c.partition(':');P+=frames(co,c,lambda a,b:np.linspace(a,b,k).round(),[int(x) for x in (v or '60').split(',')],tag=out)
jsheet(P,k,f'{N}/out/{out}.jpg');print('OUT',len(P),'pictures',round(time.time()-t,1),'s')
