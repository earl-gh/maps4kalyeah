# audit of every finger in every pose: where the pad and the nail look, what the tip touches, what cuts into what
import json,sys
import numpy as np
import hpose as H,hsdf as S
from hsdf import FN,nz
AF=FN+['thumb'];z=np.load('hand.npz');P,F,G=z['Ll'],z['Fl'],z['Gl'];W=H.weights(P,G,F);PO=json.load(open('poses.json'))
RAD={f:np.array([[.74,.70],[.69,.62],[.60,.44]])*S.SC[f]*.95 for f in FN};RAD['thumb']=np.array([[1.0,.82],[.80,.76],[.76,.55]])
def segs(T):
    o={}
    for f in AF:
        p=[]
        for i in range(3):
            R,t=T[f'{f}_{i+1}'];a=t;b=t+R@(S.J[f][i+1]-S.J[f][i]);p.append((a,b,R@S.UP[f][i]))
        o[f]=p
    return o
def segseg(a,b,c,d):
    u,v,w=b-a,d-c,a-c;A,B,C,D,E=u@u,u@v,v@v,u@w,v@w;den=A*C-B*B;best=9
    s=np.linspace(0,1,13)
    pa=a+np.outer(s,u);t=np.clip(((pa-c)@v)/C,0,1);q=c+np.outer(t,v);d_=np.linalg.norm(pa-q,axis=1);i=d_.argmin();return d_[i],s[i],t[i]
def audit(n,say=True):
    p=PO[n];T=H.fk(p);g=segs(T);rows=[]
    for f in AF:
        a=p[f];e=g[f][2];nail=e[2];pad=-nail;tip=e[1];tot=sum(a[:3]) if f!='thumb' else None;V=None
        rows.append((f,np.round(a,0).tolist(),tip.round(1).tolist(),nail.round(2).tolist()))
    if say:
        print('==',n);L=H.LIM;cu=p.get('cup',[0,0]);bad=[]
        for f in FN:
            for i in range(3):
                if not L['flex'][i][0]<=p[f][i]<=L['flex'][i][1]:bad.append((f,i,p[f][i]))
            if abs(p[f][3])>L['spread']:bad.append((f,'spread',p[f][3]))
            if p[f][1]>25 and not .4<=p[f][2]/p[f][1]<=.9:bad.append((f,'end to middle joint',round(p[f][2]/p[f][1],2)))
        for k_,v in zip(('lift','side','roll','tm','ti'),p['thumb']):
            if not L[k_][0]-.1<=v<=L[k_][1]+.1:bad.append(('thumb',k_,v))
        print('  outside real limits:',bad or 'none','| sideways play left at the knuckles',[round(float(H.spr(f,p[f][0],p[f][3])-H.spr(f,p[f][0],0)),1) for f in FN])
        print('  gap between neighbours, first and middle bone:',[(f+'/'+h,[round(min(float(segseg(*g[f][x][:2],*g[h][y][:2])[0]) for y in(0,1))-RAD[f][x].mean()-RAD[h][x].mean(),2) for x in(0,1)]) for f,h in zip(FN,FN[1:])])
        for r in rows:print('  %-7s joints %s tip %s nail looks %s'%r)
        for i,f in enumerate(AF):
            for h in AF[i+1:]:
                for x in range(3):
                    for y in range(3):
                        if f==h:continue
                        d,s,t=segseg(*g[f][x][:2],*g[h][y][:2]);ra=np.interp(s,[0,1],RAD[f][x]);rb=np.interp(t,[0,1],RAD[h][y]);k=ra+rb-d
                        if k>.18 and not(x==0 and y==0):print('    cut: %s %d in %s %d by %.2f cm'%(f,x+1,h,y+1,k))
if __name__=='__main__':
    print('lengths',S.LEN)
    for n in sys.argv[1].split(','):audit(n)
