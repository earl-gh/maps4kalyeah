# joints of the hand turned one by one, weights, and pictures of poses. Same rules as hands.js
import json,sys
import numpy as np
import hsdf as S
from hsdf import FN,rot,nz
sm=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
BN=['hand']+[f+'_m' for f in FN]+[f'{f}_{i}' for f in FN+['thumb'] for i in(1,2,3)];IX={b:i for i,b in enumerate(BN)}
MC=S.MC
swing=lambda a,b:(lambda v,c:np.eye(3)+np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])+(lambda K:K@K)(np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]))/(1+c))(np.cross(a,b),a@b)
D0=nz(S.J['thumb'][1]-S.J['thumb'][0]);E0=np.degrees(np.arcsin(-D0[2]));A0=np.degrees(np.arctan2(D0[1],D0[0]))
# what real joints allow (degrees). Thumb root: lift out of the palm, way to the side, roll that belongs to it
LIM=dict(flex=[(-30,94),(-4,117),(-6,86)],spread=20.,cup=(8.,15.),lift=(-5,61),side=(-8,63),roll=(-23,6),tm=(-10,60),ti=(-14,85))
CONV={'index': 1.0, 'middle': -3.0, 'ring': -10.0, 'pinky': -20.2}   # the path a finger takes as it closes: the tips run together toward the thumb root
def spr(f,mcp,a):
    # sideways play of a knuckle: free up to 45, nearly gone at 90
    return a*(1-.85*sm((mcp-45)/45))+CONV[f]*sm(mcp/85)
def fk(p):
    """p: finger -> [knuckle, middle, end, sideways]; thumb -> [lift out of the palm, way to the side, roll, middle, end]; cup -> [ring, little]"""
    T={'hand':(np.eye(3),np.zeros(3))}
    def child(par,b,R,o,po):Rp,pp=T[par];T[b]=(Rp@R,pp+Rp@(np.array(o,float)-np.array(po,float)))
    cu=p.get('cup',[0,0])
    for f in FN:
        # palm bones: index and middle stand still, ring gives a little, little finger gives most and turns to the thumb while it does
        c={'ring':cu[0],'pinky':cu[1]}.get(f,0);m=nz(np.array(S.K[f])-MC[f]);ax=nz(np.cross([0,0,1.],m));child('hand',f+'_m',rot(ax,c)@rot(m,-c*(.75 if f=='pinky' else .35)),MC[f],[0,0,0])
        a=p[f];sp=spr(f,a[0],a[3])-S.SPR[f];child(f+'_m',f+'_1',rot([0,0,1],sp)@rot(S.AX[f],a[0]-S.BEND[f][0]),S.J[f][0],MC[f])
        for i in(1,2):child(f'{f}_{i}',f'{f}_{i+1}',rot(S.AX[f],a[i]-S.BEND[f][i]),S.J[f][i],S.J[f][i-1])
    t=p['thumb'];e,b=np.radians(t[0]),np.radians(t[1]);d=np.array([np.cos(e)*np.cos(b),np.cos(e)*np.sin(b),-np.sin(e)]);child('hand','thumb_1',rot(d,t[2])@swing(D0,d),S.J['thumb'][0],[0,0,0])
    child('thumb_1','thumb_2',rot(S.AX['thumb'],t[3]),S.J['thumb'][1],S.J['thumb'][0]);child('thumb_2','thumb_3',rot(S.AX['thumb'],t[4]),S.J['thumb'][2],S.J['thumb'][1]);return T
O={'hand':[0,0,0]};O.update({f+'_m':MC[f] for f in FN});O.update({f'{f}_{i+1}':S.J[f][i] for f in S.J for i in range(3)})
def weights(P,G,F=None):
    n=len(P);W=np.zeros((n,len(BN)));al=np.arange(n)
    # palm: hand and palm bones
    ky=np.array([S.K[f][1] for f in FN]);u=np.clip((P[:,0]-1.9)/5.2,0,1.1);hw=np.zeros_like(W);pm=np.zeros_like(W)
    for i,f in enumerate(FN):pm[:,IX[f+'_m']]=np.interp(-P[:,1],-ky,np.eye(4)[i])
    c=(sm(u/.55)*.9)[:,None];hw[:,0]=1;hw=hw*(1-c)+pm*c
    # fingers
    FW=np.zeros_like(W);am=np.zeros(n)
    dist=np.array([S.cap(P,S.J[f][0],S.J[f][1],.0,.0) for f in FN]).T;ow=dist.argmin(1);ow=np.where(G[:,0]>=0,G[:,0],ow)
    for i,f in enumerate(FN+['thumb']):
        J=S.J[f];D=[nz(J[k+1]-J[k]) for k in range(3)];m=(ow==i);q=P[m];b2=sm(((q-J[1])@nz(D[0]+D[1])+.52)/1.04);b3=sm(((q-J[2])@nz(D[1]+D[2])+.42)/.84);b2=np.maximum(b2,b3);X=np.zeros((m.sum(),len(BN)));X[:,IX[f+'_1']]=1-b2;X[:,IX[f+'_2']]=b2-b3;X[:,IX[f+'_3']]=b3;FW[m]=X
        if f!='thumb':pl=sm((-(q-J[0])@S.UP[f][0]+.15)/.7);am[m]=sm(((q-J[0])@D[0]+.42-.32*pl)/(1.0+pl))   # under the finger the skin folds at the crease, past the knuckle
        else:am[m]=1
    W=hw*(1-am[:,None])+FW*am[:,None]
    # ball of the thumb and the web: the share of the thumb runs evenly from the thumb bone to the pointing finger's bone, so the skin opens like a fan
    J=S.J['thumb'];ax=J[1]-J[0];t=np.clip((P-J[0])@ax/(ax@ax),0,1.15);d1=np.maximum(np.linalg.norm(P-J[0]-np.outer(t,ax),axis=1)-.72,0);a2,b2_=MC['index'],np.array(S.K['index'],float);v=b2_-a2;t2=np.clip((P-a2)@v/(v@v),-.4,1);d2=np.maximum(np.linalg.norm(P-a2-np.outer(t2,v),axis=1)-.62,0)
    pal=G[:,0]<0;fan=d2/np.maximum(d1+d2,1e-6);near=sm((2.6-d1)/2.0);root=sm((t+.05)/.42);tw=sm(fan*1.05)*near*root;o=np.zeros_like(W);o[:,IX['thumb_1']]=1;W=np.where(pal[:,None],W*(1-tw[:,None])+o*tw[:,None],W)
    if F is not None:
        A=[set() for _ in range(n)]
        for t_ in F:
            for k in range(4):A[t_[k]].add(t_[(k+1)%4]);A[t_[(k+1)%4]].add(t_[k])
        rel=np.where(G[:,0]<0,.45,0);rel[(G[:,1]==0)]=.3
        for _ in range(4):W=W+(np.array([W[list(a)].mean(0) for a in A])-W)*rel[:,None]
    return W/W.sum(1,keepdims=True)
def balls():
    # bent joints stay round: a ball of bone at every knuckle and finger joint holds the skin of the back out
    o=[]
    for f in FN:
        o.append((f+'_m',f'{f}_1',S.J[f][0],(.77 if f!='pinky' else .68)*S.SC[f]**.5,1.2))
        o.append((f'{f}_1',f'{f}_2',S.J[f][1],.715*S.SC[f]*.95,.95));o.append((f'{f}_2',f'{f}_3',S.J[f][2],.575*S.SC[f]*.95,.75))
    o.append(('thumb_1','thumb_2',S.J['thumb'][1],.83,1.1));o.append(('thumb_2','thumb_3',S.J['thumb'][2],.70,.9));return o
# flesh: when a finger folds, its soft palm side has nowhere to go and swells into the hollow, and the sides press on the next finger. cm in the frame of the bone at rest
FL={'under':(.46,.22,.22),'side':(.10,.09,.05),'from':40.,'over':62.,'palm':.42,'web':.85,'webc':[4.7,2.1,-1.5],'webd':[.75,-.15,-.65]}
def flesh(P,G):
    o=[]
    for i,f in enumerate(FN):
        m=np.where(G[:,0]==i)[0]
        for k in range(3):
            a,b=S.J[f][k],S.J[f][k+1];d=nz(b-a);u=S.UP[f][k];s=np.cross(d,u);L=np.linalg.norm(b-a);q=P[m]-a;t=q@d/L;h_=q@u;w=q@s;r=np.hypot(h_,w)+1e-6
            # every point belongs to its nearest bone
            bump=[sm((t+.06)/.30)*sm((1.02-t)/.34),sm((t+.02)/.35)*sm((1.02-t)/.35),sm((t+.0)/.35)*sm((1.05-t)/.4)][k]*((t>-.02)&(t<1.05))
            un=sm((-h_/r-.05)/.75);sd=np.clip(np.abs(w)/r,0,1)**2*np.sign(w)
            v=(-u[None]*(FL['under'][k]*un)[:,None]+s[None]*(FL['side'][k]*sd)[:,None])*bump[:,None]*S.SC[f];z_=np.linalg.norm(v,axis=1)>.004
            o.append((f'{f}_{k+1}',f'{f}_{max(k,1)}',f'{f}_{max(k,1)+1}',m[z_],v[z_]))
    # the pads of the palm under the finger roots swell too when the knuckles fold, and the thumb web closes on the pointing finger
    pa=np.where(G[:,0]<0)[0]
    for i,f in enumerate(FN):
        c=np.array(S.K[f])+[.35,0,-1.15];d=np.linalg.norm((P[pa]-c)*[1,1.15,1.],axis=1);w=sm((1.35-d)/1.0)*sm((-(P[pa,2]-S.K[f][2])-.35)/.5);v=np.outer(w*FL['palm']*S.SC[f],nz(np.array([.35,0,-1.])));z_=w>.02;o.append((f+'_m',f+'_m',f+'_1',pa[z_],v[z_]))
    c=np.array(FL['webc']);m=np.where((G[:,0]<0)|((G[:,0]==4)&(G[:,1]<=1)))[0];d=np.linalg.norm((P[m]-c)*[.85,1.,1.],axis=1);w=sm((2.1-d)/1.5)*sm((-P[m,2]+.1)/.7);v=np.outer(w*FL['web'],nz(np.array(FL['webd'])));z_=w>.02;o.append(('hand','index_m','index_1',m[z_],v[z_]))
    return o
UPJ={f+'_m':np.array([0,0,1.]) for f in FN};UPJ.update({f'{f}_{i+1}':S.UP[f][i] for f in S.J for i in range(3)})
def skin(P,W,T,ball=True,G=None):
    o=np.zeros_like(P)
    for b in BN:R,t=T[b];o+=W[:,IX[b]][:,None]*((P-np.array(O[b],float))@R.T+t)
    if G is not None:
        global _FL
        if '_FL' not in globals() or _FL[0]!=len(P):_FL=(len(P),flesh(P,G))
        for b,ja,jb,m,v in _FL[1]:
            an=np.degrees(np.arccos(np.clip((T[ja][0]@UPJ[ja])@(T[jb][0]@UPJ[jb]),-1,1)));o[m]+=sm((an-FL['from'])/FL['over'])*v@T[b][0].T
    if ball:
        for a,b,c,r,w in balls():
            Ra,Rb=T[a][0],T[b][0];ctr=T[b][1];n=nz(Ra@UPJ[a]+Rb@UPJ[b]);an=np.degrees(np.arccos(np.clip(((Ra@UPJ[a])*(Rb@UPJ[b])).sum(),-1,1)));k=sm((an-18)/50)
            if k<=0:continue
            near=np.linalg.norm(P-c,axis=1)<w*1.6;own=(W[:,IX[a]]+W[:,IX[b]])>.5;q=o-ctr;d=np.linalg.norm(q,axis=1);bk=sm(((q@n)/np.maximum(d,1e-6)+.05)/.55);m=near&own
            ax=nz(np.cross(Ra@UPJ[a],Rb@UPJ[b]));h=q@ax;rad=q-np.outer(h,ax);dr=np.linalg.norm(rad,axis=1);R_=np.sqrt(np.maximum(r*r*1.02-(h*.80)**2,.04));fall=sm((w*1.6-np.linalg.norm(P-c,axis=1))/(w*.9))
            g=(R_/np.maximum(dr,1e-6)-1);g=np.clip(g,-.35,.6)*k*bk*fall*m;o=o+rad*g[:,None]
    return o
POSE=json.load(open('poses.json'))
if __name__=='__main__':
    import subprocess
    z=np.load('hand.npz');P,F,G=z['Ll'],z['Fl'],z['Gl'];k=(P[F][:,:,0]>-3).all(1);W=weights(P,G,F);nm=sys.argv[1].split(',');vs=[("0,0,1;1,0,0"),("0,0,-1;1,0,0"),("0.1,1,.1;1,0,0"),(".55,.62,-.55;1,0,0")] if len(sys.argv)<3 else sys.argv[2:]
    import os
    ps=[]
    for n in nm:
        np.savez(f'_p_{n}.npz',V=skin(P,W,fk(POSE[n]),G=G),F=F[k],ce=json.loads(os.environ.get('CE','[6.3,0.2,-1.5]')),sz=float(os.environ.get('SZ','18.5')));ps.append(subprocess.Popen(['blender','-b','-P','hv.py','--',f'_p_{n}.npz',f'_p_{n}.png',*vs],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=dict(os.environ,TAG=n)))
    [p.wait() for p in ps]
    from PIL import Image
    I=[Image.open(f'_p_{n}.png') for n in nm];o=Image.new('RGB',(I[0].width,sum(i.height for i in I)));y=0
    for i in I:o.paste(i,(0,y));y+=i.height
    o.resize((o.width*2//3,o.height*2//3)).save('hp.png')
