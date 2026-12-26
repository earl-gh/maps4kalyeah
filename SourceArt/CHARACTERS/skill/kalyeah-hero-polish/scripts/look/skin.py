"""one clean skin for a finished hero, painted the way the guide asks (13.4, 13.9): one base tone, wide soft zones, no old light or patches.
python3 skin.py nar|jum|ing HERO.json A_IN.png A_OUT.png . Brows, lashes, lips, lines and creases stay"""
import sys,json,base64,numpy as np
sys.path.insert(0,'__WORK__/w/face')
from PIL import Image
from scipy.spatial import cKDTree
from scipy import ndimage as nd
import facepaint as FP
sm=FP.sm;dec=lambda s,t:np.frombuffer(base64.b64decode(s),t).copy()
BASE=dict(nar=(212,162,130),jum=(156,109,77),ing=(171,116,72))
class H:pass
def run(n,js,a,b):
    J=json.load(open(js));h=H();h.part=np.array(J['part']);h.uv=dec(J['uv'],np.float32).reshape(-1,2);h.T=dec(J['T'],np.uint16).reshape(-1,3).astype(int);v=dec(J['v'],np.float32).reshape(-1,3).astype(float)
    im=np.asarray(Image.open(a).convert('RGB')).astype(float);R=len(im);base=np.array(BASE[n],float);ball=(np.isin(dec(J['src'],np.int32),J['eyes']['l']['i']+J['eyes']['r']['i'])&(h.part=='head'))*1.;c=np.array(J['eyes']['l']['c']);first=im.copy()
    for part in('head','arm_l','arm_r','leg','leg_cap','chest'):
        if not(h.part==part)[h.T].all(1).any():continue
        try:I,TV,w=FP.raster(h,[part],R)
        except ValueError:print(n,part,'has no faces');continue
        C=im[I[:,0],I[:,1]];X=(v[TV]*w[...,None]).sum(1);isb=(ball[TV]*w).sum(1)>.5;lum=C.mean(1);med=np.median(C[~isb],0)
        ok=(~isb)&(C[:,0]-C[:,2]>22)&(lum>med.mean()*.56)&(lum<med.mean()*1.5)&(C[:,1]<C[:,0]*.93)
        # the paint without its small forms: a round mean over the real surface, about 1 cm
        g=.8 if part=='head' else 1.6;q=np.floor(X/(g*.45)).astype(int);k,ix=np.unique(q,axis=0,return_inverse=True);ix=ix.ravel();s=lambda a:np.bincount(ix,a,len(k));cnt=s(ok*1.);cm=np.stack([s(C[:,j]*ok) for j in range(3)],1);xm=np.stack([s(X[:,j]) for j in range(3)],1)/s(np.ones(len(ix)))[:,None]
        T=cKDTree(xm);nb=T.query_ball_point(xm,g*2.2);low=np.zeros_like(cm)
        for i,z in enumerate(nb):
            z=np.array(z);e=np.exp(-((xm[z]-xm[i])**2).sum(1)/(2*g*g));low[i]=(e@cm[z]+med*1e-3)/(e@cnt[z]+1e-3)
        d,z=T.query(X,k=6);e=np.exp(-(d/(g*.6))**2)+1e-9;L=(low[z]*e[...,None]).sum(1)/e.sum(1)[:,None]
        # what the skin should be here
        t=np.ones((len(X),3))*base;Z=X[:,2]-c[2];x=np.abs(X[:,0]);fr=sm((-X[:,1]+c[1]+3)/3)
        if part=='head':
            f={'nar':1.,'jum':1.18,'ing':1.16}[n]
            red=.95*np.exp(-((x-5.6*f)/(2.5*f))**2-((Z+4.7*f)/(1.8*f))**2)*fr*(1. if n=='nar' else .75)+.8*np.exp(-(x/1.7)**2-((Z+4.6*f)/1.3)**2)*fr+.6*sm((x-9.6*f)/1.)*sm((Z+9)/3);t*=1+red[:,None]*np.array([.015,-.105,-.115])
            t*=1+(.45*sm((Z-1.5)/3)*fr)[:,None]*np.array([.03,.035,-.02]);jw=sm((-Z-8.6*f)/3.2)[:,None];t*=1-jw*np.array([.055,.065,.045])
            so=np.exp(-((x-c[0])/3.1)**2-((Z-1.9)/1.3)**2)*fr;t*=1-so[:,None]*np.array([.045,.10,.10])          # a soft warm lid
        else:
            t*=np.array([.985,.975,.97]) if part!='chest' else 1.
        keep=.16 if part=='head' else .22;goal=t*(1-keep)+keep*L*(base/med);G=goal/np.maximum(L,20)
        r=(C/np.maximum(L,20)).mean(1);skin=sm((r-.62)/.20)*sm((C[:,0]-C[:,2]-14)/16)*~isb;
        far=sm(2.2-1.8*np.abs(np.log(np.maximum(L.mean(1),20)/med.mean())))
        G=np.clip(G,.6,2.0);k=(skin*far)[:,None];q=C/np.maximum(L,20);q=1+(q-1)*(.25+.75*sm((np.abs(q-1).max(1)-.05)/.12))[:,None];new=C*(1-k)+L*q*G*k
        if part=='head':
            f={'nar':1.,'jum':1.18,'ing':1.16}[n];mo={'nar':-7.6,'jum':-8.2,'ing':-8.4}[n];box=sm((3.6*f-x)/.5)*sm(((1.9 if n!='jum' else 1.0)-np.abs(Z-mo))/.4)*fr
            lip=box*sm(((C[:,0]/np.maximum(C[:,1],1))/(med[0]/med[1])-1.05)/.10)*~isb;new=new*(1-lip[:,None])+C*(base/med)*np.array([1.,.96,.97] if n!='jum' else [.93,1.0,1.1])*lip[:,None]      # the red of the lips stays
            k=(sm((Z-(3.95 if n=='nar' else 5.6))/.35)*fr*sm((lum-70)/25)*~isb)[:,None] if n!='ing' else 0.;new=new*(1-k)+t*k      # forehead: nothing but skin
            if n=='jum':      # one even skin from the lid to the band, under the lip and under the jaw. Dark brows and lashes stay
                t0=t/(1-so[:,None]*np.array([.045,.10,.10]))*(1-.10*np.exp(-((x-c[0])/3.4)**2-((Z-2.3)/1.)**2)*fr)[:,None]*np.array([1.,1.,1.])
                k=np.maximum.reduce([np.maximum(sm((9.4-x)/1.)*sm((Z-1.7)/.5)*sm((lum-58)/20),sm((9.4-x)/1.)*sm((x-1.6)/.6)*sm((Z+.15)/.3)*sm((lum-74)/18))*fr,sm((-Z-1.05)/.35)*sm((Z+3.6)/.9)*sm((x-1.5)/.6)*sm((9.4-x)/1.)*fr*sm((lum-64)/16)*.92,sm((-Z-9.1)/.35)*sm((4.6-x)/.8)*fr,sm((-Z-10.2)/1.)*sm((lum-50)/20)])*~isb;k=k[:,None];new=new*(1-k)+t0*k
        im[I[:,0],I[:,1]]=new
        if part=='head':head=(I,TV,w,X,Z,x)
        print(n,part,'tone was',med.round(),'is',np.median(new[ok],0).round())
    if len(sys.argv)>6:      # old dents in the normal picture of the face go out
        na=np.asarray(Image.open(sys.argv[5]).convert('RGB')).astype(float);q=R//len(na);i=head[0]//q;na[i[:,0],i[:,1]]=na[i[:,0],i[:,1]]*.2+np.array([128,128,255.])*.8;Image.fromarray(na.round().astype(np.uint8)).save(sys.argv[6])
    # colors run on past the edge of every island
    Image.fromarray(im.clip(0,255).round().astype(np.uint8)).save(b)
if __name__=='__main__':run(*sys.argv[1:5])
