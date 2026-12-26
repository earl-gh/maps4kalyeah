"""the character sheet traced by hand, and the step that lays the head on those lines. All numbers are dots of the sheet crop: 1440 x 1080, 47.6 dots a cm.
The camera of hcam.js looks at the head with the same ruler, so sheet and model lie on top of each other dot for dot"""
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from scipy.interpolate import RBFInterpolator,PchipInterpolator
K=47.6;D=700.;CHIN=1.25;SMILE=1.      # 1 the open smile of the sheet, 0 the same line with closed lips
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
# r his right side (left in the picture), l his left side. up and lo run from the inner to the outer corner
EYE=dict(r=dict(up=[(568,404),(558,380),(540,346),(515,314),(480,300),(440,296),(400,304),(360,322),(338,336),(322,352)],lo=[(568,404),(540,406),(505,413),(470,419),(435,418),(400,411),(365,397),(340,379),(322,352)]),
 l=dict(up=[(866,403),(880,372),(898,342),(925,316),(960,299),(1000,294),(1045,299),(1080,316),(1102,334),(1117,354)],lo=[(866,403),(900,406),(935,413),(973,417),(1010,412),(1050,402),(1085,390),(1106,374),(1117,354)]))
LASH=dict(r=[(577,411),(575,392),(554,350),(527,317),(488,291),(437,284),(388,290),(347,309),(320,328),(305,344),(309,357)],l=[(858,409),(862,392),(881,352),(909,316),(952,290),(1005,282),(1053,288),(1093,307),(1118,325),(1131,341),(1127,354)])
BROW=dict(l=([(813,240),(818,205),(840,177),(870,160),(920,143),(970,130),(1030,125),(1070,130),(1110,150),(1140,180),(1160,208),(1167,224)],[(813,240),(835,252),(860,251),(890,242),(930,225),(970,207),(1010,194),(1060,187),(1110,191),(1140,203),(1167,224)]),
 r=([(612,268),(612,232),(605,212),(585,190),(560,178),(500,155),(458,144),(420,141),(375,147),(335,163),(300,190),(280,214)],[(612,268),(600,276),(585,273),(540,255),(500,235),(450,212),(400,200),(350,195),(315,200),(280,214)]))
LIPU=[(516,719),(560,732),(600,731),(700,726),(800,718),(900,703),(958,686)];LIPL=[(516,719),(560,740),(600,757),(650,768),(700,772),(760,769),(820,757),(870,739),(905,720),(958,686)]
LIPT=[(516,712),(560,713),(600,705),(660,695),(720,690),(800,683),(880,681),(930,679),(958,682)];LIPB=[(516,722),(550,746),(600,772),(650,783),(720,787),(790,783),(850,765),(900,738),(958,690)]
JAW=[(247,560),(247,640),(258,690),(278,722),(300,758),(330,805),(370,845),(410,880),(460,916),(500,942),(560,970),(640,1001),(720,1016),(800,1003),(880,974),(960,933),(1000,908),(1050,873),(1090,838),(1120,795),(1150,745),(1176,692),(1187,640),(1189,560)]
EAR=dict(r=[(80,286),(50,298),(28,328),(10,365),(3,415),(8,470),(27,532),(60,588),(100,630),(134,656)],l=[(1335,293),(1365,287),(1390,300),(1412,330),(1428,370),(1435,420),(1432,470),(1417,525),(1390,580),(1355,625),(1310,656)])
def curve(P,n=80):
    P=np.asarray(P,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t/=t[-1];return PchipInterpolator(t,P)(np.linspace(0,1,n))
def pj(V,zz=137.5):
    s=K*D/(D+V[...,1]+10);cz=zz-185/K;return np.stack([720+V[...,0]*s,540-(V[...,2]-cz)*s],-1)
def un(p,y,zz=137.5):
    s=K*D/(D+y+10);cz=zz-185/K;return np.stack([(p[...,0]-720)/s,y,cz+(540-p[...,1])/s],-1)
def lips(n=120):      # upper and lower edge of the lips after the setting SMILE
    x=np.linspace(516,958,n);a=curve(LIPU,300);b=curve(LIPL,300);u=np.interp(x,a[:,0],a[:,1]);l=np.interp(x,b[:,0],b[:,1]);m=u*.45+l*.55;return x,m+(u-m)*SMILE,m+(l-m)*SMILE
def field(poly,q=2):
    """signed way to the edge of a traced shape in dots, inside is plus"""
    im=Image.new('L',(1440*q,1080*q),0);ImageDraw.Draw(im).polygon([(x*q,y*q) for x,y in poly],fill=1);m=np.asarray(im)>0;d=(nd.distance_transform_edt(m)-nd.distance_transform_edt(~m))/q;return lambda p:nd.map_coordinates(d,[p[...,1]*q,p[...,0]*q],order=1,mode='nearest')
import json
_row=None
def rows():
    global _row
    if _row is None:_row=np.array([int(q.split(',')[1]) if ',' in q else -1 for q in map(str,np.load('../n43/base.npz')['htag'])])
    return _row
def halves(V,i,s,up):      # points of a ring that belong to the upper or lower edge, from the inner corner to the outer one, as share of the way
    p=pj(V[i]);a,b=(np.argmin(p[:,0]*s),np.argmax(p[:,0]*s));c=p[a]+(p[b]-p[a])*np.clip((p[:,0]-p[a,0])/(p[b,0]-p[a,0]),0,1)[:,None]
    h=(p[:,1]<c[:,1])==up;h[[a,b]]=True;j=np.where(h)[0];j=j[np.argsort(p[j,0]*s)];q=p[j];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];return i[j],t/t[-1]
def face(HD,F=None,verbose=0):
    V=HD['V'].astype(float);tg=np.array([str(t) for t in HD['tag']]);R=rows();F=HD['F'] if F is None else F;ball=np.char.startswith(tg,'ball');c=np.array(HD['CJ'],float)
    H={}                                      # point: goal in space
    import collections
    E=collections.Counter(tuple(sorted(e)) for f in F for e in zip([a for a in f if a>=0],np.roll([a for a in f if a>=0],-1)));bd=np.zeros(len(V),bool);bd[[i for e,k in E.items() if k==1 for i in e]]=True
    ring=np.isin(tg,('eyel','eyer','mouth'))
    for q,s in(('l',1),('r',-1)):
        cc=c*[s,1,1]
        for r in(3,4):
            i=np.where((tg=='eye'+q)&(R==r))[0];z=halves(V,i,s,True),halves(V,i,s,False)
            for (j,t),k in zip(z,('up','lo')):
                L=curve(EYE[q][k],200);u=np.linspace(0,1,200);G=np.c_[np.interp(t,u,L[:,0]),np.interp(t,u,L[:,1])]
                if r==4:G=G+np.array([0,-3 if k=='up' else 3])
                y=V[j,1].copy();r0=np.linalg.norm(V[j]-cc,axis=1)
                for _ in range(6):
                    g=un(G,y);w=r0**2-((g-cc)[:,[0,2]]**2).sum(1);y=np.where(w>1,cc[1]-np.sqrt(np.maximum(w,1)),y)      # stays as far from the eyeball as before
                if r==4:y=y+.30-(y-np.interp(t,*last[k]))      # the rim goes back into the eye right behind the edge
                else:last=last if k!='up' else {};last[k]=(t,y)
                for a,b in zip(j,un(G,y)):H[a]=b
    # lips
    i=np.where((tg=='mouth')&(R==0))[0];sk=np.where((tg!='mouth')&~ball&(V[:,1]<-8)&(np.abs(V[:,0])<8)&(V[:,2]>124.5)&(V[:,2]<133))[0];ys=RBFInterpolator(np.r_[V[i],V[sk]][:,[0,2]],np.r_[V[i],V[sk]][:,1],smoothing=.3)
    lx,lu,ll=lips();a0={}
    for r in(3,4):
        i=np.where((tg=='mouth')&(R==r))[0];w=np.abs(V[i,0]).max()
        zm=np.median(V[i,2])
        # upper or lower: the ring runs round, so the order along the ring decides
        o=order(F,i);x=V[o,0];a,b=np.argmin(x),np.argmax(x);n=len(o);A=[o[(a+k)%n] for k in range((b-a)%n+1)];B=[o[(a-k)%n] for k in range((a-b)%n+1)]
        if V[A,2].mean()<V[B,2].mean():A,B=B,A
        for L,e in((A,lu),(B,ll)):
            L=np.array(L);t=(V[L,0]+w)/(2*w);gx=516+(958-516)*t;gy=np.interp(gx,lx,e)
            y=V[L,1].copy();g=un(np.c_[gx,gy],y);base=ys(V[L][:,[0,2]]);y=y+(ys(g[:,[0,2]])-base)*.9
            if r==4:gy=gy+(-3 if e is lu else 3)
            for k,v in zip(L,un(np.c_[gx,gy],y)):H[k]=v
    for i in np.where((np.abs(V[:,0])<3.3)&(V[:,1]<-13.3)&(V[:,2]>132.05)&(V[:,2]<135.4))[0]:H[i]=V[i]+[.10*V[i,0]*sm((135.6-V[i,2])/1.2),0,0]      # the nose keeps its height, the wings go to the traced width
    P=V.copy();free=~ball&~bd
    hi=np.array(list(H));Hg=np.array([H[k] for k in hi]);far=np.where((bd&~ring)|(~ball&((V[:,2]>143.5)|(V[:,1]>4.5)|(V[:,2]<120.5))))[0];far=far[~np.isin(far,hi)]
    ear=(np.abs(V[:,0])>10.2)&(V[:,1]>-6)&(V[:,2]>128)&(V[:,2]<141.5);OH={}
    from scipy.spatial import cKDTree
    k=np.r_[hi,far];d=np.r_[Hg-V[hi],np.zeros((len(far),3))];u,ix=np.unique(np.round(V[k],3),axis=0,return_index=True);m=~ball;P[m]=V[m]+RBFInterpolator(V[k][ix],d[ix],kernel='linear')(V[m])
    # the step runs out softly over the mesh, so no single point sticks out
    I=np.array([e for e in E]);fx=np.zeros(len(V),bool);fx[hi]=fx[far]=True;fx|=ball;import scipy.sparse as sp
    A_=sp.coo_matrix((np.ones(2*len(I)),(np.r_[I[:,0],I[:,1]],np.r_[I[:,1],I[:,0]])),(len(V),)*2).tocsr();A_=sp.diags(1/np.maximum(np.asarray(A_.sum(1)).ravel(),1))@A_
    def soft(o,n):
        for _ in range(n):o=np.where(fx[:,None],o,.4*o+.6*(A_@o))
        return o
    P=V+soft(P-V,14)
    hold=sm(cKDTree(V[hi]).query(V)[0]/2.2)*sm(cKDTree(V[far]).query(V)[0]/1.8);hold[ball]=0
    def outline(n_it,P):
      for it in range(n_it):
          p=pj(P);mx=[];B=[];S_=[]
          for L,m_ in((JAW,(~ear)&(V[:,1]<3)&(V[:,2]>121)&~ball),(EAR['r'],ear&(V[:,0]<0)),(EAR['l'],ear&(V[:,0]>0))):
              C=curve(L,60);tn=np.gradient(C,axis=0);tn/=np.linalg.norm(tn,axis=1)[:,None];nn=np.c_[-tn[:,1],tn[:,0]];mid=C.mean(0);nn*=np.sign(((C-mid)*nn).sum(1).mean());J=np.where(m_)[0]
              for a,n_,t_ in zip(C[2:-2],nn[2:-2],tn[2:-2]):
                  q=p[J]-a;h=np.abs(q@t_)<24
                  if not h.any():continue
                  e=(q@n_)-1e3*(~h);b=J[np.argmax(e)];g=e.max()
                  if abs(g)>45:continue
                  mx.append(abs(g));s_=K*D/(D+P[b,1]+10);B.append(b);S_.append([-g*n_[0]/s_,0,g*n_[1]/s_])
          B=np.array(B);S_=np.array(S_);dd=np.linalg.norm(V[:,None]-V[B][None],axis=2);w=np.exp(-(dd/1.3)**2);st=(w@S_)/np.maximum(w.sum(1),1e-9)[:,None]*np.exp(-(dd.min(1)/2.6)**2)[:,None];P+=.6*st*hold[:,None]
          if it in(8,16,22):P=V+soft(P-V,3)
          if verbose and it%5==0:print('outline',it,'mean',round(np.mean(mx),1),'largest',round(np.max(mx),1),'dots')
      return P
    P=outline(30,P)
    # the lips from the side: a soft double curve over the line from nose to chin, no beak
    i0=np.where((tg=='mouth')&(R==0))[0];yb=RBFInterpolator(P[i0][:,[0,2]],P[i0,1],kernel='thin_plate_spline',smoothing=.02);xc=(P[i0,0].min()+P[i0,0].max())/2;hw=np.ptp(P[i0,0])/2
    for r,of_ in((1,-.16),(2,-.34),(3,-.10),(4,.50)):
        i=np.where((tg=='mouth')&(R==r))[0];k=np.clip(1-((P[i,0]-xc)/hw)**2,0,1);P[i,1]=yb(P[i][:,[0,2]])+np.where(r==4,of_,of_*k)
    # one jaw line: a round chin, and one smooth surface from the cheeks over the jaw to the neck. Solved as a bent sheet that keeps its rim
    zone=(~ring)&(~ball)&(~bd)&(V[:,2]<130.6)&(V[:,2]>117.5)&(V[:,1]<2.5)&(np.abs(V[:,0])<11);ear2=(np.abs(V[:,0])>9.6)&(V[:,1]>-5)&(V[:,2]>127.2);zone&=~ear2;zone[(tg=='mouth')&(R==0)]=True
    rim=cKDTree(V[~zone&~ball]).query(V)[0];Z=np.where(zone)[0];A2=sp.coo_matrix((np.ones(2*len(I)),(np.r_[I[:,0],I[:,1]],np.r_[I[:,1],I[:,0]])),(len(V),)*2).tocsr()
    from scipy.sparse.linalg import spsolve
    for rd in range(2):
        G=P.copy()
        if rd==0:G[:,1]-=CHIN*np.exp(-((G[:,2]-125.0)/1.25)**2-(G[:,0]/3.2)**2)*(V[:,1]<-7)
        ln=np.linalg.norm(P[I[:,0]]-P[I[:,1]],axis=1);w_=1/np.maximum(ln,.25);Wg=sp.coo_matrix((np.r_[w_,w_],(np.r_[I[:,0],I[:,1]],np.r_[I[:,1],I[:,0]])),(len(V),)*2).tocsr();Lp=sp.diags(np.asarray(Wg.sum(1)).ravel())-Wg;Lp=sp.diags(1/np.maximum(np.asarray(Wg.sum(1)).ravel(),1e-9))@Lp
        chin=np.exp(-((G[:,2]-125.2)/1.6)**2-(G[:,0]/3.4)**2)*(V[:,1]<-7);dw=np.where(zone,.05+.15*chin+.9*sm((123.2-V[:,2])/1.8)+.5*sm((V[:,1]+4)/3),1e4)      # the neck keeps its width
        M_=Lp.T@Lp+sp.diags(dw);P=np.stack([spsolve(M_.tocsc(),dw*G[:,k]) for k in range(3)],1)
        P[~zone]=G[~zone];P=outline(5,P)
    # the wings of the nose end on the traced width, no point sticks out
    p=pj(P);m=(V[:,1]<-13)&(np.abs(V[:,0])<3.3)&(p[:,1]>505)&(p[:,1]<590)&(np.abs(p[:,0]-719)>112)&(np.abs(p[:,0]-719)<128);P[m,0]-=np.sign(P[m,0])*(np.abs(p[m,0]-719)-112)*.75/K
    # no skin inside the eyeball: points and the middles of the faces stay in front of it
    R0=float(HD['RJ']);Q4=[np.array([a for a in f if a>=0]) for f in F];in4=np.isin(tg,('eyel','eyer'))&(R==4);Q4=[q for q in Q4 if not ball[q].any() and not in4[q].any() and (V[q,1]<-7).all()]
    for s in(1,-1):
        cc=c*[s,1,1];near=[q for q in Q4 if (np.linalg.norm(V[q]-cc,axis=1)<R0+1.2).all()]
        for _ in range(12):
            for q in near:
                for sub in([[k] for k in range(len(q))]+[[k,(k+1)%len(q)] for k in range(len(q))]+[list(range(len(q)))]+([[0,2],[1,3]] if len(q)>3 else [])):
                    m=P[q[sub]].mean(0)-cc;g=(R0+.07)**2-m[0]**2-m[2]**2
                    if g>.3 and m[1]>-np.sqrt(g):P[q[sub],1]-=(m[1]+np.sqrt(g))
    o=P-V;o[ball]=0;return o
def order(F,i):
    S=set(i.tolist());nx={}
    for f in F:
        q=[a for a in f if a>=0]
        for a,b in zip(q,q[1:]+q[:1]):
            if a in S and b in S:nx.setdefault(a,set()).add(b);nx.setdefault(b,set()).add(a)
    s=int(i[0]);o=[s];p=None
    while 1:
        c=[x for x in nx[o[-1]] if x!=p and x not in o]
        if not c:return np.array(o)
        p=o[-1];o.append(c[0])
def blink(HD,PF):      # from the open eye of the sheet to the closed one: the upper lid lands on the lower lid
    V=HD['V'];tg=np.array([str(t) for t in HD['tag']]);R=rows();bl=HD['bl'].sum(0);d=np.zeros_like(V)
    for q,s in(('l',1),('r',-1)):
        i=np.where((tg=='eye'+q)&(R==3))[0];lo,_=halves(V,i,s,False);o=np.argsort(V[lo,0]);m=np.where((np.abs(bl).max(1)>.01)&(V[:,0]*s>0))[0]
        g=np.stack([np.interp(V[m,0],V[lo[o],0],PF[lo[o],k]) for k in range(3)],1);w=np.clip(np.linalg.norm(bl[m],axis=1)/np.maximum(np.interp(V[m,0],*top(V,bl,i,s)),.05),0,1)[:,None];d[m]=bl[m]+w*(g-PF[m]);c=np.array(HD['CJ'],float)*[s,1,1];e=V[m]+PF[m]+d[m]-c;r=np.linalg.norm(e,axis=1);r0=np.minimum(np.linalg.norm(V[m]-c,axis=1),np.linalg.norm(V[m]+PF[m]-c,axis=1));k=np.maximum(1,r0/r);d[m]+=e*(k-1)[:,None]
    return d
def top(V,bl,i,s):
    j,_=halves(V,i,s,True);o=np.argsort(V[j,0]);return V[j[o],0],np.linalg.norm(bl[j[o]],axis=1)
def teeth(HD,PF):
    """one calm white band behind the lips, no single teeth, as on the sheet. Points, faces, uv"""
    V=HD['V']+PF;tg=np.array([str(t) for t in HD['tag']]);i=np.where((tg=='mouth')&(rows()==3))[0];lx,lu,ll=lips();n,m=27,6;X=np.linspace(lx[0]+3,lx[-1]-3,n);o=np.argsort(V[i,0]);p=pj(V[i]);y=np.polyval(np.polyfit(p[:,0],V[i,1],4),X)+.42;e_=6+10*sm((205-np.abs(X-737))/60);u=np.interp(X,lx,lu)-e_;l=np.interp(X,lx,ll)+e_;Q=[]
    for k in range(m):t=k/(m-1);Q.append(un(np.c_[X,u+(l-u)*t],y+.10*(2*t-1)**2))
    P=np.concatenate(Q);F=np.array([[k*n+j,(k+1)*n+j,(k+1)*n+j+1,k*n+j+1] for k in range(m-1) for j in range(n-1)]);a=P[F[0]];U=np.c_[P[:,0],P[:,2]]
    if np.cross(a[1]-a[0],a[2]-a[0])[1]>0:F=F[:,::-1]
    return P,F,U[F]
if __name__=='__main__':
    HD=np.load('head.npz',allow_pickle=True);PF=face(HD,verbose=1);V=HD['V'];print('step max',np.abs(PF).max(0).round(2));T=teeth(HD,PF);print('teeth',T[0].min(0).round(2),T[0].max(0).round(2));b=blink(HD,PF);print('blink',np.abs(b).max(0).round(2))
    im=Image.open('ref_big.png').convert('RGB');dr=ImageDraw.Draw(im)
    for f in HD['F']:
        q=[a for a in f if a>=0]
        if (V[q,1]<3).all() and not any(str(HD['tag'][a]).startswith('ball') for a in q):dr.polygon([tuple(x) for x in pj((V+PF)[q])],outline=(0,255,90))
    im.save('../../tr.png')
