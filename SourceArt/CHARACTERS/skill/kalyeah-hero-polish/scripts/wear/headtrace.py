"""headtrace: lay the head of a normal person over the hair and measure how far the hair stands off it.
HERO=hero.json python3 headtrace.py OUT_hi.pkl picture.png [chin_z] . Side, front and back. White: the head as it should be. Orange: hair further out than the style allows."""
import sys;from hairsculpt import *;from PIL import ImageDraw,ImageFont
class Head:
    """a normal head fitted to the face. Real child: 14.2 wide, 19.1 high (own table), about 18 long. Eyes a little under the middle. brow: y of the brow, ear: y of the ear"""
    def __init__(o,chin,eye,brow):
        o.h=(eye-chin)/.485;o.top=chin+o.h;o.l=o.h*18./19.1;o.w=o.h*14.2/19.1;o.brow=brow;o.back=brow+o.l;o.c=V(0,brow+o.l/2,o.top-.40*o.h);o.r=V(o.w/2,o.l/2,o.top-o.c[2]);o.chin=chin
    def f(o,d,p=2.25):
        """way from the middle to the skull. Under the middle the back runs in to the neck"""
        d=np.asarray(d,float);return (np.abs(d/o.r)**p).sum(-1)**(-1/p)
    def ray(o,c,d,h=0.):
        """the same skull (plus h) as seen from another point c inside it: way from c to it"""
        d=nz(np.asarray(d,float));a=np.zeros(d.shape[:-1]);b=a+30.
        for _ in range(26):m=(a+b)/2;q=c+d*m[...,None]-o.c;R=np.linalg.norm(q,axis=-1);i=R<o.f(q/np.maximum(R,1e-9)[...,None])+h;a=np.where(i,m,a);b=np.where(i,b,m)
        return (a+b)/2
    def at(o,d,h=0.):d=nz(np.asarray(d,float));return o.c+d*(o.f(d)+h)[...,None]
    def outline(o,view):
        t=np.radians(np.arange(-38,181 if view=='side' else 219,2.));z0=np.zeros_like(t);d=np.stack([z0,np.cos(t),np.sin(t)],-1) if view=='side' else np.stack([np.cos(t),z0,np.sin(t)],-1);return o.at(d)
def limit(view,t):
    """hair the style may put on the skull, in cm, for the way round (0 back or side, 90 top, 180 front). Spikes stand up in front and on top, the back lies close"""
    return np.interp(t,[-40,-20,0,25,45,65,85,110,180],[2.2,2.6,3.2,3.4,3.9,5.0,8.,13.,13.]) if view=='side' else np.full_like(t,99.)
def reach(P,H,view,t):
    """how far the outline of the hair goes in the way t"""
    q=P-H.c;a,b=(q[:,1],q[:,2]) if view=='side' else (q[:,0],q[:,2]);an=np.degrees(np.arctan2(b,a));r=np.hypot(a,b);return np.array([r[np.abs((an-x+180)%360-180)<1.].max(initial=0) for x in t])
if __name__=='__main__':
    import trimesh;D=json.load(open(os.environ['HERO']));v=np.frombuffer(base64.b64decode(D['v']),np.float32).reshape(-1,3).astype(float);part=np.array(D['part']);T=np.frombuffer(base64.b64decode(D['T']),np.uint16).reshape(-1,3);eye=float(np.mean([D['eyes'][k]['c'][2] if 'c' in D['eyes'][k] else v[D['eyes'][k]['i']][:,2].mean() for k in 'lr']))
    f=v[(part=='head')&(abs(v[:,0])<1.5)];chin=float(sys.argv[3]) if len(sys.argv)>3 else 123.3;H=Head(chin,eye,float(f[(abs(f[:,2]-eye-4)<2)][:,1].min()));print(f'head of a normal person: {H.w:.1f} wide, {H.h:.1f} high, {H.l:.1f} deep, top at {H.top:.1f}, back at {H.back:.1f}')
    a,b=pickle.load(open(sys.argv[1],'rb'));hair=trimesh.Trimesh(a,b,process=False);hd=trimesh.Trimesh(v,T[np.isin(part,['head'])[T].all(1)],process=False);SC=15.5;W=700;im=Image.new('RGB',(3*W,760));font=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
    for n,view in enumerate(('side','front','back')):
        ax,sg,fl=((0,1,1),(1,-1,1),(1,1,-1))[n];x=lambda p:W/2+(p[...,1-ax]*fl-(0 if ax else 1))*SC;y=lambda p:760-(p[...,2]-120)*SC;pic=np.zeros((760,W,3))+150;Z=np.full((760,W),-1e9)
        for m,c in((hd,(222,170,122)),(hair,(120,82,60))):
            P,i=m.sample(900000,return_index=True);nn=m.face_normals[i];d=P[:,ax]*sg;X,Y=x(P).astype(int),y(P).astype(int);k=np.where((X>=0)&(X<W)&(Y>=0)&(Y<760))[0];k=k[np.argsort(d[k])];k=k[d[k]>Z[Y[k],X[k]]];L=.45+.55*np.clip(nn[k]@nz(V(sg,.0,.7) if ax==0 else V(.3,sg,.7)),0,1);Z[Y[k],X[k]]=d[k];pic[Y[k],X[k]]=np.array(c)*L[:,None]
        S=Image.fromarray(nd.median_filter(pic,(3,3,1)).astype(np.uint8)).convert('RGBA');ov=Image.new('RGBA',S.size);g=ImageDraw.Draw(ov);P=hair.sample(900000)
        if view=='side':
            t=np.arange(-40,181,2.);r=reach(P,H,view,t);u=np.stack([0*t,np.cos(np.radians(t)),np.sin(np.radians(t))],-1);sk=H.f(u);th=r-sk;lim=limit(view,t);pt=lambda q:[(float(x(p)),float(y(p))) for p in q];big=np.maximum(th-lim,0);A=H.c+u*(sk+np.minimum(th,lim))[:,None];B=H.c+u*r[:,None]
            for j in range(len(t)-1):
                if max(big[j],big[j+1])>.15:g.polygon(pt([A[j],A[j+1],B[j+1],B[j]]),fill=(255,120,0,165))
            for q in range(-30,181,15):
                j=np.abs(t-q).argmin();e=H.c+u[j]*(r[j]+1.1);g.line(pt([H.c+u[j]*sk[j],B[j]]),fill=(255,255,255,170),width=1);g.text((float(x(e))-14,float(y(e))-8),f'{th[j]:.1f}',font=font(17),fill=(255,90,0,255) if big[j]>.15 else (20,60,20,255))
            print('way',*[int(q) for q in range(-30,181,15)]);print('cm ',*[round(float(th[np.abs(t-q).argmin()]),1) for q in range(-30,181,15)]);print('over',*[round(float(big[np.abs(t-q).argmin()]),1) for q in range(-30,181,15)],'| most',round(float(big.max()),1),'cm, area',round(float((big*r).sum()*np.radians(2)),1),'cm2')
        o=H.outline(view);g.line([(float(x(p)),float(y(p))) for p in o],fill=(255,255,255,255),width=5);S=Image.alpha_composite(S,ov).convert('RGB');g=ImageDraw.Draw(S);g.text((14,10),view.upper(),font=font(26),fill=(255,255,255));im.paste(S,(n*W,0))
    im.save(sys.argv[2])
