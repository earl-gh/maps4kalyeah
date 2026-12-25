import wire;from wire import *;from qk import *
z=np.load('base_v43.npz');V=z['V'];F=np.load('q_head.npy')
# loose pieces
p={}
def f(a):
    p.setdefault(a,a)
    while p[a]!=a:p[a]=p[p[a]];a=p[a]
    return a
for a,b in edges(F):p[f(a)]=f(b)
g=collections.defaultdict(list)
for i,t in enumerate(F):g[f(t[0])].append(i)
col=np.zeros((len(F),3));pal=[(205,222,255),(255,210,120),(150,230,150),(240,160,200),(180,160,240),(255,255,120),(120,220,230),(230,230,230)]
for k,(r,l) in enumerate(sorted(g.items(),key=lambda x:-len(x[1]))):
    u=np.unique(F[l][F[l]>=0]);print(k,len(l),V[u].min(0).round(1),V[u].max(0).round(1));col[l]=pal[k%8]
w=lambda a,c,h,e=0:wire.view(V,F,a,c,h,el=e,color=col,W=640,H=640)
C=np.load('/opt/kalyeah-hero-study/narda/work/clips0.npz');OC=C['co']*149.68
from PIL import Image
im=np.asarray(Image.open('../nrd/site/a_old.png').convert('RGB'))
TT=C['tri'];lab=np.load('../nrd/fix.npz')['lab'];hr=np.zeros(len(lab),bool);hr[np.load('../nrd/fix.npz')['hair']]=1;mm=np.isin(lab[TT[:,0]],[8,9,10,16,17])&(hr[TT].sum(1)<2)
t=lambda a,c,s:view2(a,c,s)
import pvt
def view2(a,c,s):return pvt.view(OC,TT[mm],C['triuv'][mm],im,a,c,s)
ims=[w(0,[4.3,0,133],7),w(35,[4.3,-9,133],7),w(0,[0,0,126.3],7),w(90,[0,0,126.3],7)]
tx=[view2(0,[4.3,0,133],7),view2(0,[-4.3,0,133],7),view2(0,[0,0,126.3],7),view2(0,[0,0,131],24)]
sheet(ims+[x.resize((640,640)) for x in tx],4,'w_a.png')
