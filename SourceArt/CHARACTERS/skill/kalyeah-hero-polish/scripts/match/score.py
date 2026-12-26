"""every part of a face as a silhouette, from the sheet and from the model with the same cutter, one on the other. python3 score.py MODEL.png OUT
green: both. red: only the sheet. blue: only the model. The score is the overlap; dist is the largest and the mean gap of the edges in dots (46 dots are 1 cm)"""
import sys,json,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree,ConvexHull
import lines;from facefit import curve
L=lines.jum;Y,X=np.mgrid[0:1080,0:1440]
def poly(P):im=Image.new('L',(1440,1080),0);ImageDraw.Draw(im).polygon([tuple(p) for p in P],fill=1);return np.asarray(im)>0
def grow(m,n):return nd.binary_dilation(m,iterations=n) if n>0 else nd.binary_erosion(m,iterations=-n)
def big(m,n=1):
    l,k=nd.label(m)
    if not k:return m
    s=nd.sum(m,l,range(1,k+1));return np.isin(l,1+np.argsort(s)[::-1][:n])
half=lambda q:(X>720) if q=='l' else (X<=720)
WB={q:grow(poly(np.r_[curve(L['BROW'][q][0]),curve(L['BROW'][q][1])[::-1]]),24) for q in'lr'}
WE={q:grow(poly(np.r_[curve(L['LASH'][q]),curve(L['EYE'][q]['lo'])[::-1]])|poly(np.r_[curve(L['EYE'][q]['up']),curve(L['EYE'][q]['lo'])[::-1]]),16) for q in'lr'}
def parts(f,sheet):
    a=np.asarray(Image.open(f).convert('RGB')).astype(float);a=nd.gaussian_filter(a,(1.6,1.6,0) if sheet else (2.2,2.2,0));lum=a@[.3,.6,.1]
    # skin around, so light and tone of the two pictures do not count
    sk=np.ones((1080,1440),bool)
    for q in'lr':sk&=~grow(WB[q],4)&~grow(WE[q],2)
    sk&=(X>330)&(X<1110)&(Y>170)&(Y<900)&~((np.abs(X-722)<150)&(Y>520)&(Y<670))&~((Y>640)&(Y<810)&(X>490)&(X<990));n=nd.gaussian_filter(sk*1.,55);base=nd.gaussian_filter(lum*sk,55)/np.maximum(n,1e-4);r=lum/np.maximum(base,1);O={}
    for q in'lr':
        n_='his left' if q=='l' else 'his right';O['brow '+n_]=nd.binary_fill_holes(big(WB[q]&(r<.66)))
        w=WE[q];dark=w&(r<.60);sat=(a.max(2)-a.min(2))/np.maximum(a.max(2),1);op=poly(np.r_[curve(L['EYE'][q]['up']),curve(L['EYE'][q]['lo'])[::-1]]);wh=w&(sat<.36)&(r>.5)&grow(op,1)
        cx=487 if q=='r' else 948;ir=w&(r<.66)&(np.hypot(X-cx,Y-352)<80);eye=nd.binary_fill_holes(big(nd.binary_closing(dark|wh|ir|(op if sheet else False),iterations=5)));eye=nd.binary_opening(eye,iterations=2);O['eye '+n_]=eye
        core=ir&grow(op,2);d=nd.distance_transform_edt(core);c_=big(nd.binary_opening(core,iterations=12));pp=np.argwhere(c_);hl=pp[ConvexHull(pp).vertices][:,::-1];hm=poly(hl);ed=np.argwhere(hm&~nd.binary_erosion(hm));ed=ed[(nd.distance_transform_edt(eye)[ed[:,0],ed[:,1]]>14)&(ed[:,0]>335)];M_=np.c_[2*ed[:,1],2*ed[:,0],np.ones(len(ed))];c3=np.linalg.lstsq(M_,(ed**2).sum(1),rcond=None)[0];R_=np.sqrt(c3[2]+c3[0]**2+c3[1]**2);O['iris '+n_]=(np.hypot(X-c3[0],Y-c3[1])<R_)&eye;print('   ','sheet' if sheet else 'model',n_,'iris',c3[:2].round(1),R_.round(1),end='')
        gx,gy=(460,338) if q=='r' else (920,339);nr=np.hypot(X-gx,Y-gy)<20;O['glint '+n_]=big(nr&(lum>lum[nr].max()*.66));gg=np.argwhere(O['glint '+n_]);print(' glint',gg.mean(0)[::-1].round(1),len(gg))
    nz_=(np.abs(X-722)<125)&(Y>560)&(Y<665);O['nose shadow']=nd.binary_fill_holes(big(nz_&(r<.70)));O['nostrils']=big(nz_&(r<.50)&(Y<640),2)
    m=(X>500)&(X<985)&(Y>640)&(Y<770);rr=np.where((Y>655)&(Y<755),nd.gaussian_filter(r,1.5),9);lc=curve(L['LINE'],900);ly=np.interp(np.arange(1440),lc[:,0],lc[:,1]);rr=np.where(np.abs(Y-ly[None])<14,rr,9);yy=nd.median_filter(rr.argmin(0),15);O['mouth line']=(np.abs(Y-yy[None])<=4)&(X>556)&(X<922);O['corners of mouth']=(r<.68)&(((X>495)&(X<560)&(Y>675)&(Y<735))|((X>918)&(X<985)&(Y>640)&(Y<692)));O['upper lip']=big(m&(r<.80)&(X>560)&(X<925))
    O['shade under lip']=big((np.abs(X-730)<160)&(Y>765)&(Y<830)&(r<.84))
    O['wings of the nose']=(r<.86)&(np.abs(X-722)>55)&(np.abs(X-722)<125)&(Y>490)&(Y<615)
    O['shade of the lids']=(r<.86)&(((X>560)&(X<650))|((X>790)&(X<880)))&(Y>225)&(Y<330)&~WE['l']&~WE['r']&~WB['l']&~WB['r']
    O['line under eyes']=(r<.88)&(Y>408)&(Y<445)&(((X>380)&(X<590))|((X>850)&(X<1060)))
    skin=(a[...,0]>a[...,2]*1.42)&(a[...,0]>75)
    for q,(x0,x1) in dict(r=(60,250),l=(1190,1400)).items():
        w=skin&(X>x0)&(X<x1)&(Y>315)&(Y<690);w=big(nd.binary_opening(w,iterations=3));o_=np.zeros_like(w)
        for y_ in np.where(w.any(1))[0]:
            xs=np.where(w[y_])[0]
            if q=='r':o_[y_,xs[0]:x1]=1
            else:o_[y_,x0:xs[-1]]=1
        O['ear '+('his left' if q=='l' else 'his right')]=o_&(Y>345)&(Y<640)
    # the outline of cheek, jaw and chin: traced on the sheet, on the model from the mesh in this moment
    if sheet:C=curve(L['JAW'],300);O['cheeks, jaw, chin']=poly(np.r_[C,[[C[-1,0],480],[C[0,0],480]]])&(Y>610)
    else:O['cheeks, jaw, chin']=jaw()&(Y>610)
    O['_r']=r;return O,a
def sil(P):
    o=np.full((1080,1440,3),24,np.uint8)
    for k in sorted(P,key=lambda k:-P[k].sum()):o[P[k]]=95 if k[:3] in('che','ear') else 235
    for k in P:
        if k[:4] in('iris','nost'):o[P[k]]=(70,110,170)
        if k[:5]=='glint':o[P[k]]=255
    return o
def jaw():
    import base64;J=json.load(open('../new_jum/site/jumong.json'));d=np.array(json.load(open('rest.json')));T=np.frombuffer(base64.b64decode(J['T']),np.uint16).reshape(-1,3).astype(int);P=np.zeros((J['n'],3));P[d[:,0].astype(int)]=d[:,1:];ok=np.zeros(J['n'],bool);ok[d[:,0].astype(int)]=1
    import facefit;p=facefit.Cam(L).pj(P);pt=np.array(J['part'],object)=='head';T=T[(ok&pt&(np.abs(P[:,0])<10.4)&(P[:,2]>112))[T].all(1)];Z=np.full((1080,1440),1e3)      # a depth picture: the jaw ends where the surface jumps back to the neck
    for t in T:
        q=p[t];x0,y0=np.floor(q.min(0)).astype(int).clip(0);x1,y1=np.ceil(q.max(0)).astype(int);x1,y1=min(x1,1439),min(y1,1079);D=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1])
        if x1<x0 or y1<y0 or abs(D)<1e-6:continue
        xx,yy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));u=((xx-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(yy-q[0,1]))/D;v=((q[1,0]-q[0,0])*(yy-q[0,1])-(xx-q[0,0])*(q[1,1]-q[0,1]))/D
        k=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6);d_=P[t,1]@np.stack([1-u-v,u,v]).reshape(3,-1);z=Z[y0:y1+1,x0:x1+1];d_=np.where(k,d_.reshape(xx.shape),1e3);np.minimum(z,d_,out=z)
    gy=np.zeros_like(Z);gy[1:]=np.abs(np.diff(Z,axis=0));gx=np.zeros_like(Z);gx[:,1:]=np.abs(np.diff(Z,axis=1));lb,_=nd.label((Z<900)&(gy<.7)&(gx<.7));f=lb==lb[620,1000]
    return nd.binary_fill_holes(nd.binary_dilation(f))
if __name__=='__main__':
    A,ra=parts('ref_jum.png',1);B,rb=parts(sys.argv[1],0);im=np.full((1080,1440,3),24,np.uint8);out={}
    RA,RB=A.pop('_r'),B.pop('_r')
    edge=lambda m:np.argwhere(m&~nd.binary_erosion(m))
    order=sorted(A,key=lambda k:-A[k].sum())
    for k in order:
        a,b=A[k],B[k];im[a&b]=(40,95,58) if k[:3] in('che','ear') else (60,170,90);im[a&~b]=(255,60,60);im[b&~a]=(70,130,255);ea,eb=edge(a),edge(b)
        if len(ea)and len(eb):d=np.r_[cKDTree(ea).query(eb)[0],cKDTree(eb).query(ea)[0]];out[k]=(round(100*(a&b).sum()/(a|b).sum(),1),round(np.percentile(d,98),1),round(d.mean(),1))
        else:out[k]=(0,99,99)
        print(f'{k:18s} overlap {out[k][0]:5.1f}%  gap {out[k][1]:5.1f} largest {out[k][2]:4.1f} mean   middle dx {(np.argwhere(b).mean(0)-np.argwhere(a).mean(0))[::-1].round(1) if a.any() and b.any() else None}')
    print('mean',round(np.mean([v[0] for v in out.values()]),1));W=[Image.fromarray(sil(P)) for P in(A,B)];c=Image.new('RGB',(1800,1200))
    f=lambda i,s:i.crop((60,110,1400,1000)).resize(s,Image.LANCZOS)
    c.paste(f(W[0],(900,600)),(0,0));c.paste(f(W[1],(900,600)),(900,0));c.paste(f(Image.fromarray(im),(900,600)),(0,600));c.paste(f(Image.blend(Image.fromarray(ra.astype(np.uint8)),Image.fromarray(im),.45),(900,600)),(900,600));c.save(sys.argv[2])
    if len(sys.argv)>3:      # what the paint must change so that both cutters see the same: goes into corr.npy
        import os;CO=np.load('corr.npy') if os.path.exists('corr.npy') else np.ones((1080,1440));f_=lambda z:nd.gaussian_filter(z,1.5);q=(f_(RA)/np.maximum(f_(RB),.05)).clip(.5,2)**float(sys.argv[3]);op=np.zeros((1080,1440),bool)
        for k_ in'lr':op|=poly(np.r_[curve(L['EYE'][k_]['up']),curve(L['EYE'][k_]['lo'])[::-1]])
        g=grow(op,2);fe=WB['l']|WB['r']|WE['l']|WE['r']|((np.abs(X-722)<130)&(Y>480)&(Y<680))|((X>480)&(X<1000)&(Y>625)&(Y<840))|((X>370)&(X<1070)&(Y>395)&(Y<450))|((((X>550)&(X<660))|((X>780)&(X<890)))&(Y>210)&(Y<340));w=nd.gaussian_filter((fe&~g)*1.,5)*(1-nd.gaussian_filter(((Y<200)&~(WB['l']|WB['r']))*1.,6));CO=CO*(1+(q-1)*w);CO=np.where(Y<470,nd.gaussian_filter(CO,.8).clip(.35,1.10),CO.clip(.35,1.6));np.save('corr.npy',CO)      # may darken, hardly ever lighten: lighter rims look like a halo
