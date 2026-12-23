from weights1 import *
SO=[tuple(t) for t in B1['sh']];SF=[*B1['keepS'],*B1['SF']]
import json,os,secrets,sys
from PIL import Image,ImageDraw,ImageFont
QN=pickle.load(open('qh.pkl','rb'))
if not os.path.exists('blind_key.json'):json.dump({'A':secrets.choice(['old','new'])},open('blind_key.json','w'))
kA=json.load(open('blind_key.json'))['A'];ORD=['old','new'] if kA=='old' else ['new','old']
M={'old':(W,tris(FO),tris(SO)),'new':(QN,tris(FN),tris(SO))};_z=np.load('/opt/khs/narda/work/new.npz');N_={k+n:_z[k+n] for k in('Q_','L_') for n in('ShootHold','Reload','Run','Idle')}
def cp(n,f):
    q=N_['Q_'+n];i=int(f*(len(q)-1));return Pose(q[i],N_['L_'+n][i])
def pose(n,x=None):return cp(n[5:],x) if n.startswith('clip ') else POSES[n](Pose())
def corner(T):
    '''which faces share the shading of each corner: only those within 55 degrees at rest, same rule for both'''
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-15);at=collections.defaultdict(list)
    for i,t in enumerate(T):
        for v in t:at[v].append(i)
    return [[[k for k in at[v] if n[k]@n[i]>np.cos(np.radians(55))] for v in t] for i,t in enumerate(T)]
CR={}
def smooth_paint(who,X,A,S,t,az,el,span,px):
    a,e=np.radians(az),np.radians(el);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]);f=-d;r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f);q=X-t;k=px/span;P=np.stack([(q@r)*k+px/2,px/2-(q@u)*k,q@f],1);T=np.r_[A,S];c=np.r_[np.tile([.88,.64,.5],(len(A),1)),np.tile([.62,.68,.92],(len(S),1))]
    fn=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]);
    if who not in CR:CR[who]=corner(T)
    L=d+.55*u-.6*r;L/=np.linalg.norm(L);Z=np.full((px,px),1e9);im=np.full((px,px,3),.86)
    for i,tr in enumerate(T):
        a_,b_,c_=P[tr];w=(b_[0]-a_[0])*(c_[1]-a_[1])-(b_[1]-a_[1])*(c_[0]-a_[0])
        if abs(w)<1e-9:continue
        x0,x1=int(max(0,min(a_[0],b_[0],c_[0]))),int(min(px-1,max(a_[0],b_[0],c_[0])+1));y0,y1=int(max(0,min(a_[1],b_[1],c_[1]))),int(min(px-1,max(a_[1],b_[1],c_[1])+1))
        if x1<x0 or y1<y0:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1]+.5;b=((xx-a_[0])*(c_[1]-a_[1])-(yy-a_[1])*(c_[0]-a_[0]))/w;g=((b_[0]-a_[0])*(yy-a_[1])-(b_[1]-a_[1])*(xx-a_[0]))/w;z=a_[2]+b*(b_[2]-a_[2])+g*(c_[2]-a_[2]);s=Z[y0:y1+1,x0:x1+1];m=(b>=-1e-6)&(g>=-1e-6)&(b+g<=1+1e-6)&(z<s)
        if not m.any():continue
        s[m]=z[m];q0,q1,q2=[(lambda y:y/(np.linalg.norm(y)+1e-15))(fn[l].sum(0)) for l in CR[who][i]];n=q0*(1-b-g)[m][:,None]+q1*b[m][:,None]+q2*g[m][:,None];n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
        sh=np.full(m.sum(),.3) if fn[i]@f>0 else .34+.72*np.clip(n@L*.6+.4,0,1)**1.3
        im[y0:y1+1,x0:x1+1][m]=c[i]*sh[:,None]
    return im.clip(0,1)
def shot(a):
    who,n,x,az,el,sp,tg,px=a;w,A,S=M[who];p=x if isinstance(x,Pose) else pose(n,x);X=skin(V,w,p);R=p.R('spine_05')@REST[IX['spine_05']][:3,:3].T;fw=R@[0,-1,0];h=np.degrees(np.arctan2(fw[0],-fw[1])) if n.startswith('clip') else 0
    t=p.pos('lowerarm_r') if tg=='e' else p.pos('upperarm_r')*.65+p.pos('lowerarm_r')*.35;return smooth_paint(who,X,A,S,t,az+h,el,sp,px)
def board(rows,out,px=480):
    from concurrent.futures import ProcessPoolExecutor as X
    J=[(w,n,x,az,el,sp,tg,px) for n,x,az,el,sp,tg,_ in rows for w in ORD]
    with X(4) as e:I=list(e.map(shot,J))
    H=44;im=Image.new('RGB',(px*2+8,(px+H)*len(rows)),'white');d=ImageDraw.Draw(im);ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
    for i,r in enumerate(rows):
        for j in(0,1):im.paste(Image.fromarray((I[2*i+j]*255).astype('uint8')),(j*(px+8),i*(px+H)+H));d.text((j*(px+8)+10,i*(px+H)+7),'AB'[j]+'   '+r[6],fill=(20,20,20),font=ft)
    im.save(out)
def film(out,px=400,n=22):
    from concurrent.futures import ProcessPoolExecutor as X
    J=[]
    for d in np.linspace(0,135,n):
        for w in ORD:J.append((w,'bend',elbow(Pose(),d),-90,10,.22,'e',px))
    R=N_['Q_Run'];m=len(R)-1;run=[int(i) for i in np.linspace(0,m,n,endpoint=False)]
    for i in run:
        for w in ORD:J.append((w,'clip Run',cp('Run',i/m),-90,10,.34,'s',px))
    with X(4) as e:I=list(e.map(shot,J,chunksize=4))
    ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26);fr=[]
    for k in range(2*n):
        im=Image.new('RGB',(px*2+8,px),'white')
        for j in(0,1):im.paste(Image.fromarray((I[2*k+j]*255).astype('uint8')),(j*(px+8),0));ImageDraw.Draw(im).text((j*(px+8)+10,8),'AB'[j],fill=(20,20,20),font=ft)
        fr.append(im)
    a=fr[:n];b=fr[n:];(q:=a+a[::-1]+b*4)[0].save(out,save_all=True,append_images=q[1:],duration=60,loop=0)
if __name__=='__main__' and sys.argv[1:]==['film']:film('blind.gif')
elif __name__=='__main__' and sys.argv[1:]==['eight']:
    from concurrent.futures import ProcessPoolExecutor as X
    from pic import sheet
    J=[('new',n,None,az,8,.24,'e' if 'elbow' in n else 's',240) for n in('elbow 100','elbow 130','arm up','aim') for az in range(-180,180,45)]
    with X(4) as e:I=list(e.map(shot,J))
    sheet([I[i:i+8] for i in range(0,32,8)],'eight.png')
elif __name__=='__main__':
    board([('elbow 60',None,-90,10,.2,'e','elbow half bent'),('elbow 100',None,-90,10,.2,'e','elbow bent'),('elbow 100',None,-140,10,.2,'e','elbow bent, from behind'),('elbow 130',None,-90,10,.2,'e','elbow fully bent')],'blind1.png')
    board([('clip ShootHold',.5,-100,10,.32,'s','game: aiming'),('clip Reload',.4,-60,15,.32,'s','game: reload'),('clip Run',.25,-90,10,.32,'s','game: run'),('clip Idle',0,-40,10,.32,'s','game: standing')],'blind2.png')
