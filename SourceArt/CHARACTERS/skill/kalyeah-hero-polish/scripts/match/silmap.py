"""silhouette map of a finished face against its sheet, only measuring. python3 map.py nar|ing OUT.npz"""
import sys,json,base64,numpy as np,importlib.util as u
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree,ConvexHull
import lines;from facefit import curve,Cam
n=sys.argv[1];Y,X=np.mgrid[0:1080,0:1440]
if n=='nar':
    N=lines.nar;dx=N['DX'];sh=lambda P:[(x+dx,y) for x,y in P];L=dict(K=N['K'],ez=N['ez'],EYE={q:{k:sh(v) for k,v in e.items()} for q,e in N['EYE'].items()},LASH={q:sh(v) for q,v in N['LASH'].items()},BROW={q:(sh(a),sh(b)) for q,(a,b) in N['BROW'].items()},LU=sh(N['LINE']),LL=sh(N['LINE']),LIPT=sh(N['LIPT']),LIPB=sh(N['LIPB']),JAW=sh(N['JAW']),EAR={q:sh(v) for q,v in N['EAR'].items()})
    ref,mod,js,rs,mx,NY,UL=('../face/ref_nar.png','map/nar_b.png','../new_nrd/site/narda.json','map/nar.json',722,(500,630),(810,870))
else:
    sp=u.spec_from_file_location('tr','../ing/trace.py');t=u.module_from_spec(sp);sp.loader.exec_module(t);L=dict(K=47.6,ez=137.5,EYE=t.EYE,LASH=t.LASH,BROW=t.BROW,LU=t.LIPU,LL=t.LIPL,LIPT=t.LIPT,LIPB=t.LIPB,JAW=t.JAW,EAR=t.EAR)
    ref,mod,js,rs,mx,NY,UL=('../ing/ref_big.png','map/ing_b.png','../new_ing/site/inggo.json','map/ing.json',720,(530,640),(795,870))
def poly(P):im=Image.new('L',(1440,1080),0);ImageDraw.Draw(im).polygon([tuple(map(float,p)) for p in P],fill=1);return np.asarray(im)>0
grow=lambda m,k:nd.distance_transform_edt(~m)<=k if k>0 else nd.distance_transform_edt(m)>-k
def big(m,k=1):
    l,c=nd.label(m)
    if not c:return m
    s=nd.sum(m,l,range(1,c+1));return np.isin(l,1+np.argsort(s)[::-1][:k])
c_=curve;OP={q:poly(np.r_[c_(L['EYE'][q]['up']),c_(L['EYE'][q]['lo'])[::-1]]) for q in'lr'};LA={q:poly(np.r_[c_(L['LASH'][q]),c_(L['EYE'][q]['up'])[::-1]])|poly(np.r_[c_(L['LASH'][q]),c_(L['EYE'][q]['lo'])[::-1]]) for q in'lr'};EY={q:OP[q]|LA[q] for q in'lr'};BR={q:poly(np.r_[c_(L['BROW'][q][0]),c_(L['BROW'][q][1])[::-1]]) for q in'lr'}
T,U,D,B=(c_(L[k],300) for k in('LIPT','LU','LL','LIPB'));LT,LO,LB=poly(np.r_[T,U[::-1]]),poly(np.r_[U,D[::-1]]),poly(np.r_[D,B[::-1]]);MO=LT|LO|LB
def mesh():
    J=json.load(open(js));d=np.array(json.load(open(rs)));Tr=np.frombuffer(base64.b64decode(J['T']),np.uint16).reshape(-1,3).astype(int);P=np.zeros((J['n'],3));P[d[:,0].astype(int)]=d[:,1:];ok=np.zeros(J['n'],bool);ok[d[:,0].astype(int)]=1;p=Cam(L).pj(P)
    def dep(sel):
        Z=np.full((1080,1440),1e3)
        for t in Tr[(ok&sel)[Tr].all(1)]:
            q=p[t];x0,y0=np.floor(q.min(0)).astype(int).clip(0);x1,y1=np.ceil(q.max(0)).astype(int);x1,y1=min(x1,1439),min(y1,1079);De=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1])
            if x1<x0 or y1<y0 or abs(De)<1e-6:continue
            xx,yy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));a=((xx-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(yy-q[0,1]))/De;b=((q[1,0]-q[0,0])*(yy-q[0,1])-(xx-q[0,0])*(q[1,1]-q[0,1]))/De
            k=(a>=-1e-6)&(b>=-1e-6)&(a+b<=1+1e-6);z=Z[y0:y1+1,x0:x1+1];np.minimum(z,np.where(k,P[t[0],1]*(1-a-b)+P[t[1],1]*a+P[t[2],1]*b,1e3),out=z)
        return Z
    lim=max(abs(((np.array(L['JAW'])[:,0]-720)/L['K'])))*1.04;Z=dep((np.abs(P[:,0])<lim)&(P[:,2]>L['ez']-20));gy=np.zeros_like(Z);gy[1:]=np.abs(np.diff(Z,axis=0));gx=np.zeros_like(Z);gx[:,1:]=np.abs(np.diff(Z,axis=1));lb,_=nd.label((Z<900)&(gy<.7)&(gx<.7));f=nd.binary_fill_holes(nd.binary_dilation(lb==lb[700,560]))
    return f,dep(P[:,2]>L['ez']-9)<900
def circle(m,op):
    pp=np.argwhere(m);hm=poly(pp[ConvexHull(pp).vertices][:,::-1]);ed=np.argwhere(hm&~nd.binary_erosion(hm));ed=ed[nd.distance_transform_edt(op)[ed[:,0],ed[:,1]]>8];M=np.c_[2*ed[:,1],2*ed[:,0],np.ones(len(ed))];c=np.linalg.lstsq(M,(ed**2).sum(1),rcond=None)[0];R=np.sqrt(c[2]+c[0]**2+c[1]**2);return c[0],c[1],R
def ell(x,y,a,b,t=0):t=np.radians(t);u=(X-x)*np.cos(t)+(Y-y)*np.sin(t);v=-(X-x)*np.sin(t)+(Y-y)*np.cos(t);return (u/a)**2+(v/b)**2<1
if n=='nar':
    IR=[dict(r=(500.9,352.7,59.5),l=(940,352,59)),dict(r=(501,351.7,59),l=(940,352.5,59.2))];PU=None
    GL=[dict(r=[(519,345.7,10,7,25)],l=[(958,339.7,10,8,-15)]),dict(r=[(519,345.5,9.5,7)],l=[(958,339.5,9.5,7.6)])]
    NO=[[(635,520),(626,550),(624,570),(632,592),(647,610),(680,624),(715,631),(750,627),(780,616),(800,610),(812,592),(819,570),(815,547),(805,525)],[(632,530),(627,567),(632,592),(645,610),(675,622),(700,631),(727,633),(755,630),(780,621),(807,605),(820,585),(824,565),(817,540)]]
    HO=[[(669,599,14,7,15),(777,596,14,7,-15)],[(669,599,14,7,22),(777,596,14,7,-22)]]
    MM=dict(T=[(555,707),(590,710),(625,692),(665,684),(700,684),(727,694),(755,687),(800,684),(840,699),(875,710),(890,710)],U=[(555,707),(590,727),(640,738),(700,743),(740,743),(790,738),(840,730),(890,710)],B=[(555,707),(592,747),(610,770),(635,790),(665,802),(730,810),(790,800),(830,780),(860,747),(877,730),(890,710)]);MM['D']=MM['U']
else:
    IR=[dict(r=(464.5,346,72.7),l=(973,343,73.3)),dict(r=(464.5,346,72.7),l=(973,343,73.3))];PU=[dict(r=(464,349,36),l=(974.7,348,34.7)),dict(r=(464,349,36),l=(974.7,348,34.7))]
    GL=[dict(r=[(422,334,11.5,9.5)],l=[(939.3,338,9.5,8.5)]),dict(r=[(422,334,11.5,9.5)],l=[(939.3,338,9.5,8.5)])]
    NO=[[(611,540),(605,562),(609,582),(622,600),(655,619),(690,630),(720,632),(755,627),(790,615),(817,597),(830,577),(834,560),(827,537)],[(607,540),(604,560),(609,582),(622,597),(655,612),(690,617),(720,620),(750,617),(785,613),(817,600),(832,580),(836,560),(830,537)]]
    HO=[[(662,596,22,6,25),(777,596,23,7,-25)],[(667,600,24,10,22),(770,600,24,10,-22)]]
    MM=dict(T=[(510,715),(540,712),(575,710),(605,704),(655,695),(715,689),(790,684),(865,681),(930,680),(955,686)],U=[(515,717),(532,728),(550,732),(605,731),(690,726),(790,718),(850,710),(900,702),(955,689)],D=[(515,717),(532,728),(565,747),(605,760),(650,769),(700,772),(745,770),(785,765),(840,750),(900,722),(955,689)],B=[(512,717),(520,727),(555,755),(590,770),(630,780),(700,786),(780,784),(840,772),(890,750),(935,715),(957,690)])
MM={k:c_(v,300) for k,v in MM.items()}
import os
N2=json.load(open('map/ing_mm.json')) if n=='ing' and os.path.exists('map/ing_mm.json') else None
if N2:MM={k:np.array(v) for k,v in N2['MM'].items()};NO[1]=N2['NO']
if n=='nar' and os.path.exists('map/nar_mm.json'):MM={k:np.array(v) for k,v in json.load(open('map/nar_mm.json')).items()}
def parts(f,S):
    a=np.asarray(Image.open(f).convert('RGB')).astype(float);a=nd.gaussian_filter(a,(1.6,1.6,0) if S else (2.0,2.0,0));lum=a@[.3,.6,.1];jw=poly(np.r_[c_(L['JAW'],200),[[L['JAW'][-1][0],150],[L['JAW'][0][0],150]]]);no=(np.abs(X-mx)<130)&(Y>NY[0])&(Y<NY[1]+25)
    sk=grow(jw,-45)&~no&~grow(MO,22);
    for q in'lr':sk&=~grow(EY[q],22)&~grow(BR[q],12)
    sk&=lum>np.median(lum[sk])*.72;w=nd.gaussian_filter(sk*1.,50);loc=lambda v:nd.gaussian_filter(v*sk,50)/np.maximum(w,1e-4);r=lum/np.maximum(loc(lum),1);red=(a[...,0]-a[...,1])/np.maximum(a[...,0],1);rd=red-loc(red);sat=(a.max(2)-a.min(2))/np.maximum(a.max(2),1);O={}
    for q in'lr':
        s='his left' if q=='l' else 'his right'
        O['brow '+s]=BR[q] if S else nd.binary_fill_holes(big(grow(BR[q],30)&(r<(.64 if n=='ing' else .74))))
        win=grow(EY[q],16 if n=='ing' else 11)&(Y>(0 if n=='ing' else 296));skn=np.median(sat[sk]);wh=win&(sat<skn*.62)&(r>.5)
        if S:O['eye '+s]=EY[q]
        else:O['eye '+s]=nd.binary_opening(nd.binary_fill_holes(big(nd.binary_closing(win&((r<.62)|wh)|grow(OP[q],-6),iterations=4))),iterations=5 if n=='nar' else 2)
        op=OP[q] if S else O['eye '+s]&(grow(OP[q],1));z=0 if S else 1;x0,y0,R=IR[z][q];O['iris '+s]=ell(x0,y0,R,R)&op
        if PU:x1,y1,R1=PU[z][q];O['pupil '+s]=ell(x1,y1,R1,R1)&op
        O['glint '+s]=np.any([ell(*e) for e in GL[z][q]],0)&op
        if n=='ing' and not S:      # read from the picture itself
            O['glint '+s]=big((lum>lum[op&(np.hypot(X-x0,Y-y0)<R*.9)].max()*.80)&(np.hypot(X-x0,Y-y0)<R*.9));O['pupil '+s]=nd.binary_opening(nd.binary_fill_holes(big((lum<np.median(lum[np.hypot(X-x1-8,Y-y1)<14])*1.22)&(np.hypot(X-x0,Y-y0)<R*.72)&op|O['glint '+s])),iterations=6)
            pk=np.argwhere(O['pupil '+s]);print('measured',s,'pupil',pk.mean(0)[::-1].round(1),len(pk),'glint',np.argwhere(O['glint '+s]).mean(0)[::-1].round(1),O['glint '+s].sum())
    z=0 if S else 1;C=c_(NO[z],200);no_=poly(C)&(Y>540);O['nose']=no_;O['nostrils']=(poly(c_(N2['HO'][0]+[N2['HO'][0][0]],60))|poly(c_(N2['HO'][1]+[N2['HO'][1][0]],60))) if N2 and not S else ell(*HO[z][0])|ell(*HO[z][1]);O['shade under nose']=big((np.abs(X-mx)<95)&(Y>598)&(Y<672)&~grow(no_,1)&(r<.90))
    if n=='ing' and not S:
        nw=(np.abs(X-mx)<92)&(Y>578)&(Y<616);t_=(lum[nw].min()+np.median(lum[nw]))/2;O['nostrils']=big(nw&(lum<t_),2);print('measured nostrils',np.argwhere(O['nostrils']&(X<mx)).mean(0)[::-1].round(1),np.argwhere(O['nostrils']&(X>mx)).mean(0)[::-1].round(1),O['nostrils'].sum())
    sh_=(np.abs(X-mx)<170)&(Y>UL[0])&(Y<UL[1])&~grow(MO,3);O['shade under lip']=big(sh_&(r<.90))
    Q=dict(T=T,U=U,D=D,B=B) if S else MM;O['upper lip']=poly(np.r_[Q['T'],Q['U'][::-1]]);O['lower lip']=poly(np.r_[Q['D'],Q['B'][::-1]])
    if n=='nar':
        yy=np.interp(np.arange(1440),Q['U'][:,0],Q['U'][:,1]);O['line of the lips']=(np.abs(Y-yy[None])<=4)&(X>562)&(X<882)
    else:
        lo=poly(np.r_[Q['U'],Q['D'][::-1]]);O['open mouth']=lo;skn=np.median(sat[sk]);O['teeth']=big(nd.binary_opening(lo&(sat<skn*.72)&(r>.60),iterations=2))
    for e,s in((T[0],'his right'),(T[-1],'his left')):O['mouth corner '+s]=big((np.hypot(X-e[0]-(10 if s=='his left' else -10),(Y-e[1]))<30)&(r<.80)&~(lo if n=='ing' else X<0))
    if S:O['cheeks, jaw, chin']=jw&(Y>L['JAW'][0][1]+60);E={q:poly(np.r_[c_(L['EAR'][q],150)]) for q in'lr'}
    else:f,E_=mesh();O['cheeks, jaw, chin']=f&(Y>L['JAW'][0][1]+60);E=dict(l=E_,r=E_)
    for q in'lr':
        e=np.array(L['EAR'][q]);xl=(max(e[0,0],e[-1,0])+4 if q=='l' else min(e[0,0],e[-1,0])-4) if n=='nar' else (1335 if q=='l' else 98);O['ear '+('his left' if q=='l' else 'his right')]=E[q]&((X>xl) if q=='l' else (X<xl))&(Y>e[:,1].min()+(25 if n=='nar' else 45))&(Y<e[:,1].max()-20)
    return O,a
A,ra=parts(ref,1);Bm,rb=parts(mod,0);edge=lambda m:np.argwhere(m&~nd.binary_erosion(m));im=np.full((1080,1440,3),24,np.uint8);out={}
for k in sorted(A,key=lambda k:-A[k].sum()):
    a,b=A[k],Bm[k];im[a&b]=(40,95,58) if k[:3] in('che','ear') else (60,170,90);im[a&~b]=(255,60,60);im[b&~a]=(70,130,255);ea,eb=edge(a),edge(b);d=np.r_[cKDTree(ea).query(eb)[0],cKDTree(eb).query(ea)[0]] if len(ea) and len(eb) else np.array([99.]);out[k]=[round(100*(a&b).sum()/max((a|b).sum(),1),1),round(float(np.percentile(d,98)),1)];mv=(np.argwhere(b).mean(0)-np.argwhere(a).mean(0))[::-1].round(1).tolist() if a.any() and b.any() else None;out[k].append(mv);print(f'{k:24s}{out[k][0]:6.1f}  gap {out[k][1]:5.1f}  middle {mv}')
print('mean',round(np.mean([v[0] for v in out.values()]),1));json.dump(out,open(f'map/{n}_score.json','w'))
def sil(P):
    o=np.full((1080,1440,3),24,np.uint8)
    for k in sorted(P,key=lambda k:-P[k].sum()):o[P[k]]=95 if k[:3] in('che','ear') else ((25,40,75) if k[:4]=='pupi' else (70,110,170)) if k[:4] in('iris','nost','pupi') else 255 if k[:5] in('glint','teeth') else (170,170,170) if k in('open mouth',) else 235
    return Image.fromarray(o)
sil(A).save(f'map/{n}_A.png');sil(Bm).save(f'map/{n}_B.png');Image.fromarray(im).save(f'map/{n}_O.png')
