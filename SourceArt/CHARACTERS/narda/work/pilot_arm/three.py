from blind import *
from girth import along
B0=pickle.load(open('b1_round2.pkl','rb'));V0=B0['V'];Q0=pickle.load(open('qh_round2.pkl','rb'));SETS=[('original',V,W,tris(FO)),('last round',V0,Q0,tris(FN)),('now',V,pickle.load(open('qh.pkl','rb')),tris(FN))]
import blind as bl
def go(a):
    k,n,x,az,sp,tg=a;nm,VV,w,T=SETS[k];M['s%d'%k]=(w,T,tris(SO));keep=bl.V;bl.V=VV;globals()['V']=VV
    try:return bl.shot(('s%d'%k,n,x,az,10,sp,tg,400))
    finally:bl.V=keep
def gi(a):
    k,d=a;nm,VV,w,T=SETS[k];p=elbow(Pose(),d) if d else Pose();return along(VV,T,w,p,'upperarm_r','lowerarm_r',[.6,.7,.8,.88]),along(VV,T,w,p,'lowerarm_r','hand_r',[.15,.25,.35])
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as X
    rows=[('elbow 60',None,-90,.2,'e','elbow half bent'),('elbow 100',None,-90,.2,'e','elbow bent'),('elbow 130',None,-90,.2,'e','elbow fully bent'),('clip ShootHold',.5,-100,.3,'s','game: aiming'),('clip Run',.25,-90,.3,'s','game: run'),('clip Idle',0,-40,.3,'s','game: standing')]
    J=[(k,)+r[:5] for r in rows for k in(0,1,2)]
    with X(4) as e:I=list(e.map(go,J));G=list(e.map(gi,[(k,d) for d in(0,60,100) for k in(0,1,2)]))
    px,H=400,38;im=Image.new('RGB',(3*px+16,len(rows)*(px+H)),'white');d=ImageDraw.Draw(im);ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',21)
    for i,r in enumerate(rows):
        for j in range(3):im.paste(Image.fromarray((I[3*i+j]*255).clip(0,255).astype('uint8')),(j*(px+8),i*(px+H)+H));d.text((j*(px+8)+8,i*(px+H)+7),SETS[j][0].upper()+'  '+r[5],fill=(20,20,20),font=ft)
    im.save('three.png')
    for (k,dg),(u,f) in zip([(k,d) for d in(0,60,100) for k in(0,1,2)],G):print(f'bend {dg:3d} {SETS[k][0]:11s} upper arm girth {u.round(1)}  forearm {f.round(1)}')
