"""paint of the fitted head, dot for dot from the sheet through the same camera. Only the color sheet changes"""
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
def curve(P,n=160):
    from facefit import curve as c;return c(P,n)
def raster(h,parts,R):
    """texels of these parts: place in the sheet, triangle, weights"""
    I=[];TI=[];B=[];m=np.isin(h.part,parts)
    for t in np.where(m[h.T].all(1))[0]:
        u=h.uv[h.T[t]].astype(float);p=np.c_[u[:,0]*R-.5,(1-u[:,1])*R-.5];x0,y0=np.floor(p.min(0)-1).astype(int);x1,y1=np.ceil(p.max(0)+1).astype(int);X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1));d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9:continue
        a=((X-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d;b=((p[1,0]-p[0,0])*(Y-p[0,1])-(X-p[0,0])*(p[1,1]-p[0,1]))/d;w=np.stack([1-a-b,a,b],-1);L=np.sqrt(abs(d));k=(w.min(-1)>-1.2/L*1.2)&(X>=0)&(X<R)&(Y>=0)&(Y<R)
        I.append(np.c_[Y[k],X[k]]);TI.append(np.full(k.sum(),t));B.append(w[k])
    I,TI,B=np.concatenate(I),np.concatenate(TI),np.concatenate(B);o=np.argsort(B.min(1));key=I[:,0]*R+I[:,1];last=np.full(R*R,-1);last[key[o]]=o;s=last[last>=0];return I[s],h.T[TI[s]],B[s]
def field(poly,q=2):
    im=Image.new('L',(1440*q,1080*q),0);ImageDraw.Draw(im).polygon([(x*q,y*q) for x,y in poly],fill=1);m=np.asarray(im)>0;d=(nd.distance_transform_edt(m)-nd.distance_transform_edt(~m))/q;return lambda p:nd.map_coordinates(d,[p[...,1]*q,p[...,0]*q],order=1,mode='nearest')
def healed(h):
    """the sheet without glasses, hair, brows and eyes. What one side hides comes from the other side, the rest from round about"""
    a=np.asarray(Image.open(f'ref_{h.n}.png').convert('RGB')).astype(float);Y,X=np.mgrid[0:1080,0:1440];lum=nd.gaussian_filter(a.mean(2),1.5);bad=np.zeros((1080,1440),bool)
    mid=(np.abs(X-720)<330)&(Y>520);bad|=nd.binary_dilation((lum<116)&~mid,iterations=16)
    im=Image.new('L',(1440,1080),0);d=ImageDraw.Draw(im)
    for q in 'lr':d.polygon([tuple(x) for x in np.r_[curve(h.BROW[q][0]),curve(h.BROW[q][1])[::-1]]],fill=1)
    bad|=nd.binary_dilation(np.asarray(im)>0,iterations=16);im=Image.new('L',(1440,1080),0);d=ImageDraw.Draw(im)
    for s in(1,-1):d.rounded_rectangle([720+x for x in ((-440,) if s<0 else (54,))]+[250]+[720+x for x in ((-54,) if s<0 else (440,))]+[518],40,fill=1)
    d.rectangle([600,325,840,378],fill=1);d.rectangle([270-60,300,300,380],fill=1);d.rectangle([1140,300,1230,380],fill=1);bad|=np.asarray(im)>0
    J=np.r_[np.array([(268,60),(268,480)]),curve(h.JAW),np.array([(1170,480),(1170,60)])];j=field(J,1)(np.stack([X,Y],-1).astype(float));bad|=j<14;b2=bad[:,::-1];a2=a[:,::-1]
    # one light for both sides: the picture turned over, matched in tone
    k=(~bad)&(~b2);a2=a2*(nd.gaussian_filter(np.where(k[...,None],a,0),(60,60,0))+1)/(nd.gaussian_filter(np.where(k[...,None],a2,0),(60,60,0))+1);o=np.where(bad[...,None],a2,a);bad=bad&b2;w=(~bad).astype(float)
    res=np.zeros_like(o);got=np.zeros_like(w)
    for s in(6,14,32,70,150):
        n=nd.gaussian_filter(w,s);v=nd.gaussian_filter(o*w[...,None],(s,s,0))/np.maximum(n,1e-6)[...,None];k=np.clip(n/.18,0,1)*(1-got);res+=v*k[...,None];got+=k
    res/=np.maximum(got,1e-6)[...,None];e=sm(nd.distance_transform_edt(w>0)/14)[...,None];return res*(1-e)+o*e
def healed_j(h):
    """the sheet of Jumong: only brows, eyes, hair and what lies outside the face go out. Nose, lids and corners of the mouth stay as drawn"""
    a=np.asarray(Image.open('ref_jum.png').convert('RGB')).astype(float);a=nd.gaussian_filter(a,(1.2,1.2,0));Y,X=np.mgrid[0:1080,0:1440];lum=nd.gaussian_filter(a.mean(2),2);im=Image.new('L',(1440,1080),0);d=ImageDraw.Draw(im)
    for q in 'lr':
        d.polygon([tuple(x) for x in np.r_[curve(h.EYE[q]['up']),curve(h.EYE[q]['lo'])[::-1]]],fill=1)
    WBR=Image.new('L',(1440,1080),0);dq=ImageDraw.Draw(WBR);[dq.polygon([tuple(p_) for p_ in np.r_[curve(h.BROW[q][0]),curve(h.BROW[q][1])[::-1]]],fill=1) for q in'lr'];WBR=nd.binary_dilation(np.asarray(WBR)>0,iterations=14);bad=nd.binary_erosion(np.asarray(im)>0,iterations=3);bad|=nd.binary_dilation((lum<100)&((np.abs(X-720)>425)|(Y<205))&~WBR,iterations=14);J=np.r_[np.array([(261,60),(261,480)]),curve(h.JAW),np.array([(1178,480),(1178,60)])];bad|=field(J,1)(np.stack([X,Y],-1).astype(float))<22;w=(~bad).astype(float);res=np.zeros_like(a);got=np.zeros_like(w)
    for s in(5,12,30,70,150):n=nd.gaussian_filter(w,s);v=nd.gaussian_filter(a*w[...,None],(s,s,0))/np.maximum(n,1e-6)[...,None];k=np.clip(n/.18,0,1)*(1-got);res+=v*k[...,None];got+=k
    res/=np.maximum(got,1e-6)[...,None];e=sm(nd.distance_transform_edt(w>0)/4)[...,None];o=res*(1-e)+a*e      # sharp where something is drawn, even skin everywhere else
    f=np.asarray(im)>0;f=nd.binary_dilation(f|(WBR>0),iterations=16)|((np.abs(X-722)<125)&(Y>470)&(Y<665))|((X>490)&(X<985)&(Y>630)&(Y<835))|((np.abs(X-720)>90)&(np.abs(X-720)<400)&(Y>390)&(Y<440));f=nd.gaussian_filter(f*1.,14)[...,None];n=nd.gaussian_filter(w,9);sf=nd.gaussian_filter(o,(9,9,0));return o*f+sf*(1-f)
def above_brows(h,rel):
    """the sheet has shade of the hair and band on the skin above the brows and at their outer ends. Only that goes out; every other shade stays"""
    Y,X=np.mgrid[0:1080,0:1440].astype(float);M=np.zeros((1080,1440));rim=np.zeros((1080,1440))
    for q in'lr':
        s=1 if q=='l' else -1;u=(X-720)*s;t=curve(h.BROW[q][0]);b=curve(h.BROW[q][1]);tu=(t[:,0]-720)*s;o=np.argsort(tu);tu,ty=tu[o],t[o,1];e=tu[-1]
        im=Image.new('L',(1440,1080),0);ImageDraw.Draw(im).polygon([tuple(p) for p in np.r_[t,b[::-1]]],fill=1);d=nd.distance_transform_edt(~(np.asarray(im)>0))
        top=np.interp(u,tu,ty);up=sm((top+4-Y)/6)*sm((u-tu[0]+10)/45);end=sm((u-e+16)/14)*sm((ty[-1]+34-Y)/26)      # above the top edge, and past the outer end
        rim=np.maximum(rim,np.maximum(up,end)*(d<18)*(u>0))
        M=np.maximum(M,np.maximum(up,end)*sm((d-2)/7)*(u>0))
    rel=rel*(1-rim[...,None])+np.minimum(rel,1)*rim[...,None]      # no pale rim along the brow
    return rel*(1-M[...,None])+M[...,None]
def run(h):
    R=2048;im=np.asarray(Image.open(f'keep_{h.n}/a.png' if h.n!='jum' else '../jum/accepted_face/a.png').convert('RGB')).astype(float);C0=im.copy();I,TV,w=raster(h,['head'],R);print('dots of the head',len(I));at=lambda A:(A[TV]*(w[...,None] if A.ndim>1 else w)).sum(1)
    V=at(h.v2);N=at(h.nn2);N/=np.linalg.norm(N,axis=1)[:,None];loc=np.zeros(h.src.max()+1,int)-1;full=lambda A:np.where(np.isin(np.arange(len(h.v)),h.m),A[np.clip(h.src-h.o,0,len(A)-1)],0)
    ball=at(full(h.ball*1.))>.5;rim={k:at(full(((h.tag==k)&(h.row>=4))*1.)) for k in('eyel','eyer','mouth')};P=h.cam.pj(V);C=im[I[:,0],I[:,1]].copy();x,y=P.T;fr=V[:,1]<h.c[1]+2.
    def lay(d,soft,col,am,off=0.,m=True):
        k=(sm((d+off)/soft+.5)*am*m)[:,None];C[:]=C*(1-k)+np.array(col,float)*k;return k[:,0]
    face=fr&~ball&(np.abs(x-720)<520)
    if h.n=='nar':
        SHE=healed(h);Image.fromarray(SHE.clip(0,255).astype(np.uint8)).save('healed.png');SK=np.median(SHE[840:900,650:790].reshape(-1,3),0)*.5+np.median(SHE[100:170,640:800].reshape(-1,3),0)*.5
        nk=(V[:,2]<h.v2[h.m][:,2].min()+3)&(V[:,1]<0);NOW=np.median(C[nk],0);GAIN=np.array([.98,.945,.88]);TO=SK*GAIN;rt=TO/NOW;print('skin now',NOW.round(),'sheet',SK.round(),'factor',rt.round(2))
        # one skin for the whole child: head, arms and legs change by the same factor
        C*=rt;Is,_,_=raster(h,['arm_l','arm_r','leg'],R);q=im[Is[:,0],Is[:,1]];k=sm((q[:,0]-q[:,2]-28)/22)[:,None];im[Is[:,0],Is[:,1]]=q*(1-k)+q*rt*k
        cs=np.stack([nd.map_coordinates(SHE[...,c],[y,x],order=1,mode='nearest') for c in range(3)],1)*GAIN;edge=field(np.r_[np.array([(284,40),(284,480)]),curve(h.JAW),np.array([(1157,480),(1157,40)])],1)(P)
        k=(sm((-N[:,1]+.05)/.4)*sm((edge-4)/60)*sm((y-40)/50)*(1-sm((np.abs(x-720)-285)/90)*sm((360-y)/70))*(~ball)*fr)[:,None];k=np.maximum(k,((np.abs(x-720)<150)*(y>380)*(y<640)*fr*~ball)[:,None]*1.);C[:]=C*(1-k)+cs*k
        # above the brows the old paint of the forehead stays out too: even skin up to the hair
        k=(sm((130-y)/80)*(np.abs(x-720)<560)*sm((3-V[:,1])/3)*~ball)[:,None];C[:]=C*(1-k)+TO*k
    if h.n=='jum':      # one even skin, then the drawn light and shade of the sheet on it, in the tone he has now
        SHE=healed_j(h);Image.fromarray(SHE.clip(0,255).astype(np.uint8)).save('healed.png');SK=np.median(SHE[470:560,400:560].reshape(-1,3),0)*.5+np.median(SHE[470:560,880:1020].reshape(-1,3),0)*.5;ch=face&(y>470)&(y<560)&(np.abs(np.abs(x-720)-230)<70);nk=(V[:,2]<h.v2[h.m][:,2].min()+1.5)&~ball;NOW=np.median(C[ch],0);NK=np.median(C[nk],0);TO=(NOW*.6+NK*.4)*[1.03,1.05,1.09];print('skin cheek',NOW.round(),'neck',NK.round(),'sheet',SK.round())
        lo=sm((h.v2[h.m][:,2].min()+4.5-V[:,2])/3.5);dn=sm((-N[:,2]-.15)/.5)*sm((3.5-V[:,1])/3);old=np.clip(C.mean(1)/NK.mean(),.72,1.05)
        warm=np.exp(-((np.abs(x-720)-255)/105)**2-((y-520)/85)**2)*fr;ev=TO*(1-.10*dn)[:,None]*(1-warm[:,None]*np.array([-.01,.06,.08]));hairy=sm((C.mean(1)-62)/30);k=((1-lo)*~ball)[:,None];C[:]=C*(1-k)+ev*k
        BW=Image.new('L',(1440,1080),0);dq=ImageDraw.Draw(BW);[dq.polygon([tuple(p_) for p_ in np.r_[curve(h.BROW[q][0]),curve(h.BROW[q][1])[::-1]]],fill=1) for q in'lr'];BW=nd.gaussian_filter(nd.binary_dilation(np.asarray(BW)>0,iterations=10)*1.,3)
        rel=(SHE/SK).clip(.1,1.35);lr=rel.mean(-1,keepdims=True);rel=rel**(np.array([.76,.74,.72])+(1-np.array([.76,.74,.72]))*sm((.78-lr)/.25));import os;CO=np.load('corr.npy') if os.path.exists('corr.npy') else np.ones((1080,1440));rel=rel*CO[...,None]**np.array([.85,1.,1.1]);rel=above_brows(h,rel);cs=np.stack([nd.map_coordinates(rel[...,c],[y,x],order=1,mode='nearest') for c in range(3)],1)*TO;edge=field(np.r_[np.array([(261,40),(261,480)]),curve(h.JAW),np.array([(1178,480),(1178,40)])],1)(P)
        k=sm((-N[:,1]+.02)/.42)*sm((edge-8)/85)*np.maximum(sm((y-95)/60),nd.map_coordinates(BW,[y.clip(0,1079),x.clip(0,1439)],order=1))*(1-sm((np.abs(x-720)-(330+95*sm((430-y)/60)))/60))*~ball*fr;k=np.maximum(k,(np.abs(x-720)<118)*sm((y-400)/70)*sm((672-y)/24)*fr*~ball*1.)[:,None];C[:]=C*(1-k)+cs*k
        rs=np.asarray(Image.open('ref_jum.png').convert('RGB')).astype(float);YY,XX=np.mgrid[0:1080,0:1440];EARM=np.ones_like(rs)
        for q in'lr':
            po=curve(h.EAR[q]);f_=field(np.r_[po],1)(np.stack([XX,YY],-1).astype(float));lm=rs.mean(2);m_=nd.binary_erosion((f_>4)&(rs[...,0]>rs[...,2]*1.35)&(lm>62),iterations=4).astype(float);re_=np.zeros_like(rs);gt=np.zeros_like(m_)
            for sg in(3,8,20,60):n_=nd.gaussian_filter(m_,sg);v_=nd.gaussian_filter(rs/SK*m_[...,None],(sg,sg,0))/np.maximum(n_,1e-6)[...,None];kk=np.clip(n_/.25,0,1)*(1-gt);re_+=v_*kk[...,None];gt+=kk
            hs=(XX>720)==(q=='l');EARM[hs]=(re_/np.maximum(gt,1e-6)[...,None])[hs]
        EARM=EARM.clip(.5,1.12)
        # the ears: warm shell and a soft dark hollow, by the shape itself
        ea=(np.abs(V[:,0])>10.4)&(V[:,1]>-6)&(V[:,1]<4)&~ball&(y>240)&(y<700);er=np.stack([nd.map_coordinates(EARM[...,c],[y.clip(0,1079),x.clip(0,1439)],order=1) for c in range(3)],1);k=(ea*sm((-N[:,1]+.05)/.6)*sm((np.abs(V[:,0])-10.4)/.9)*sm((3.5-V[:,1])/2)*.8)[:,None];C[:]=C*(1-k)+TO*er**.75*k
        g=np.linalg.norm(h.BL,axis=1);wl=sm((at(full(g))-.10)/.35)*fr*~ball;ly_=C.mean(1);k=(0*wl)[:,None];C[:]=C*(1-k)+TO*np.array([.93,.90,.88])*k
    if h.n=='nar':      # old paint of the forehead and the temples: one even skin
        k=(sm((250-y)/40)*sm((np.abs(x-720)-290)/60)*sm((3-V[:,1])/3)*(np.abs(x-720)<560)*~ball)[:,None];C[:]=C*(1-k)+TO*k
    # lips
    LINE=curve(h.LINE,300);ly=np.interp(x,LINE[:,0],LINE[:,1]);inx=(x>LINE[0,0])&(x<LINE[-1,0]);top=field(np.r_[curve(h.LIPT),LINE[::-1]]);bot=field(np.r_[LINE,curve(h.LIPB)[::-1]])
    cu,cl,cd,am=dict(nar=((160,92,74),(184,106,86),(104,50,38),(.62,.58)),jum=((158,92,66),(196,128,98),(92,46,32),(.55,.38)))[h.n]
    if h.n=='nar':lay(top(P),12,cu,am[0],m=face);lay(bot(P),16,cl,am[1],m=face)
    else:lay(bot(P),16,(206,136,104),.22,m=face)
    d=np.abs(y-ly);t=np.clip((x-LINE[0,0])/np.ptp(LINE[:,0]),0,1);k=(np.exp(-(d/(3.2+3.0*np.sin(np.pi*t)))**2)*sm(np.minimum(t,1-t)/.03)*inx*face*(.88 if h.n=='nar' else .35))[:,None];C[:]=C*(1-k)+np.array(cd,float)*k;k=(sm((rim['mouth']-.3)/.3)*.9)[:,None];C[:]=C*(1-k)+np.array(cd,float)*.9*k
    for e in(LINE[0],LINE[-1]):k=(np.exp(-((x-e[0])/19)**2-((y-e[1])/12)**2)*face*(.50 if h.n=='nar' else 0.))[:,None];C[:]=C*(1-k)+np.array(cd,float)*k
    if 0 and h.n=='jum':      # the old raised brows go out: even skin from the lash up to the band
        up=np.r_[curve(h.EYE['r']['up']),curve(h.EYE['l']['up'])];up=up[np.argsort(up[:,0])];lim=np.interp(x,up[:,0],up[:,1]);r_=np.median(C[face&(np.abs(np.abs(x-720)-425)<30)&(y>340)&(y<420)],0)
        k=(sm((lim-24-y)/(12+45*sm((np.abs(x-720)-370)/30)))*sm((480-np.abs(x-720))/50)*sm((y-20)/30)*(sm((np.abs(x-720)-50)/30))*sm((4-V[:,1])/2)*~ball)[:,None];C[:]=C*(1-k)+r_*k
    if h.BROW and h.n=='nar':
        for q in'lr':
            f=field(np.r_[curve(h.BROW[q][0]),curve(h.BROW[q][1])[::-1]]);s=1 if q=='l' else -1;u=(x-720)*s;tp=curve(h.BROW[q][0]);bt=curve(h.BROW[q][1]);o1,o2=np.argsort(tp[:,0]),np.argsort(bt[:,0]);yt,yb=np.interp(x,tp[o1,0],tp[o1,1]),np.interp(x,bt[o2,0],bt[o2,1]);rel=np.clip((y-yt)/np.maximum(yb-yt,6),-.4,1.4)
            # hairs rise from the lower edge and lean outward; they lie flat toward the tip
            lean=u-(1-rel)*(34+60*sm((u-150)/200));z=2.2*np.sin(lean*.043+1)+1.3*np.sin(lean*.117+rel*1.3)+.8*np.sin(y*.09);hair=.5+.20*np.sin(lean*.47+z)+.16*np.sin(lean*.83-z*1.4+rel)+.14*np.sin(lean*.29+2.1*z);inn=sm((u-72)/75);out=1-.35*sm((u-370)/60);dd=f(P);soft=18-7*sm((u-130)/80);k=lay(dd,soft,(54,38,31),1.,off=(hair-.5)*2.6-2,m=face*((.42+.50*inn) if h.n=='nar' else (.86+.10*inn))*out*(.95+.05*hair)*(1-.22*sm((rel-.45)/.6)))
    if h.LASH:
        OPN={}
        for q in'lr':
            up,lo=curve(h.EYE[q]['up']),curve(h.EYE[q]['lo']);op=field(np.r_[up,lo[::-1]])(P);da=field(np.r_[curve(h.LASH[q]),up[::-1]])(P);s=1 if q=='l' else -1;zone=face&(x*s>720*s);u1,l1=up[np.argsort(up[:,0])],lo[np.argsort(lo[:,0])];mu=np.interp(x,*u1.T);ml=np.interp(x,*l1.T)
            la=curve(h.LASH[q]);la=la[:np.argmax((la[:,0]-720)*s)+1];la=la[np.argsort(la[:,0])];yt=np.interp(x,*la.T);wd=(x>la[0,0])&(x<la[-1,0])
            if h.n=='jum':zone=zone&False
            k=(np.exp(-((y-(yt-20))/5.5)**2)*wd*zone*.30*sm((np.abs(x-720)-135)/60))[:,None];C[:]=C*(1-k*np.array([.75,1,1.05]))      # the fold of the lid
            k=(sm((yt-y)/3+.5)*sm((y-(yt-20))/14)*wd*zone*.10)[:,None];C[:]=C*(1-k*np.array([.6,1,1.]))
            tp=sm(((mu+ml)/2-y)/8+.5);lay(np.maximum(da,np.where(tp>.5,op,-9)),5,(46,28,24),.95,m=zone);k=(np.exp(-(np.clip(-op,0,99)/5.5)**2)*(1-tp)*zone*.36)[:,None];C[:]=C*(1-k)+np.array([122,68,54.])*k
            k=(np.exp(-((y-(ml+30))/9)**2)*zone*(x>l1[0,0]+20)*(x<l1[-1,0]-10)*.13)[:,None];C[:]=C*(1-k*np.array([.7,1,1.]))
            for x0,y0,dx,dy in() if h.n=='jum' else ((408,316,-9,-16),(392,322,-14,-17),(376,329,-18,-16),(360,336,-20,-13),(346,344,-20,-8),(424,311,-4,-13)):      # single lashes at the outer corner
                X0=720+s*(720-(x0+16));ex=-dx*s;t_=np.clip(((x-X0)*ex+(y-y0)*dy)/(dx*dx+dy*dy),0,1);bx=X0+t_*ex-s*5*t_*(1-t_);by=y0+t_*dy+7*t_*(1-t_);k=(sm((3.2*(1-t_)+.3-np.hypot(x-bx,y-by))/1.8+.5)*zone*.85)[:,None];C[:]=C*(1-k)+np.array([52,32,27.])*k
            k=(sm((rim['eye'+q]-.25)/.3)*.9)[:,None];C[:]=C*(1-k)+np.array([72,42,36.])*k
            # the eye: dark brown iris of the sheet
            e=np.where(ball&(V[:,0]*s>0))[0];c0=h.cN*[s,1,1];r=V[e]-c0;r/=np.linalg.norm(r,axis=1)[:,None];X,Z=r[:,0]*h.RJ,r[:,2]*h.RJ;IQ=dict(r=(.27,.12,1.55),l=(-.33,.03,1.46))[q] if h.n=='jum' else (0,0,1.10);X=X-IQ[0];Z=Z-IQ[1];ro=np.where(r[:,1]<0,np.hypot(X,Z),9);an=np.arctan2(Z,X);IR=IQ[2];ec=(np.array([226,208,196.]) if h.n=='nar' else np.array([205,184,170.]))*(1-.42*sm((Z-.05)/.9)-.25*sm((ro-1.5)/1.1))[:,None]*np.array([1,.975,.965])
            g=np.clip((Z+IR)/(2*IR),0,1)[:,None];fib=.5+.5*np.sin(an*23+2.1*np.sin(an*7));ic=(np.array([116,80,56.])*(1-g)+np.array([56,38,32.])*g) if h.n=='nar' else np.array([126,92,40.])*(1-g)+np.array([50,38,20.])*g;ic*=(.94+.10*fib*np.clip(ro/IR,0,1))[:,None];ic*=1-.40*sm((ro-.86)/.22)[:,None];ic+=(np.array([38,25,22.])-ic)*(.92*sm(((.60 if h.n=='nar' else .82)-ro)/.20))[:,None];
            if h.n=='jum':
                ic=np.array([104,74,34.])*(1-g)+np.array([54,44,24.])*g;ic*=(.95+.08*fib*np.clip(ro/IR,0,1))[:,None];ic*=1-.30*sm((ro-IR+.30)/.26)[:,None];pu=np.hypot(X-(.05 if q=='r' else 0),Z+.02);ic+=(np.array([30,24,19.])-ic)*(.93*sm((.72-pu)/.28))[:,None]
                pk=sm((-X*s-1.55)/.75)*sm((.15-Z)/.6);ec+=(np.array([196,132,104.])-ec)*(.75*pk)[:,None]
            k=sm((IR-ro)/.07)[:,None];ec=ec*(1-k)+ic*k
            for hx,hz,hr,a in(((.30,.28,.155,.96),(-.30,-.36,.09,.22)) if h.n=='nar' else (((-.53,.10,.19,1.) if q=='r' else (-.62,.14,.205,1.)),)):k=sm((hr-(np.hypot(X-hx,Z-hz) if h.n=='nar' else np.hypot((X-hx)/1.06,(Z-hz)/.87)))/.06)[:,None]*a;ec=ec*(1-k)+np.array([250,244,238.])*k
            C[e]=ec*(1 if h.n=='nar' else np.where(ro[:,None]<IR,1-.34*sm((Z[:,None]-.1)/1.),1.)*np.array([.97,.955,.94]))
    if h.n=='jum':      # even skin where the ear grows out of the jaw
        k=sm((np.abs(V[:,0])-6.8)/.7)*sm((9.9-np.abs(V[:,0]))/.7)*sm((V[:,1]+4)/.8)*sm((.8-V[:,1])/.8)*sm((V[:,2]-131)/1)*sm((135.6-V[:,2])/.8);C[:]=C*(1-k[:,None])+np.minimum(C,[156,109.5,77])*k[:,None];r_=np.sqrt((np.abs(V[:,0])-8.5)**2+(V[:,1]+1.5)**2+(V[:,2]-134.4)**2);C[:]=C*(1-.40*sm((1.5-r_)/1.1))[:,None]
    im[I[:,0],I[:,1]]=C.clip(0,255)
    # the colors run a little over the edge of each island
    m=np.zeros((R,R),bool);m[I[:,0],I[:,1]]=1;d,(iy,ix)=nd.distance_transform_edt(~m,return_indices=True);u=np.zeros((R,R),bool);A,_,_=raster(h,sorted(set(h.part.tolist())-{'head','prop','hair','band','towel','rope'}),R);u[A[:,0],A[:,1]]=1;g=(d>0)&(d<14)&~u;im[g]=im[iy[g],ix[g]]
    Image.fromarray(im.clip(0,255).astype(np.uint8)).save(f's{h.n}/a.png')
