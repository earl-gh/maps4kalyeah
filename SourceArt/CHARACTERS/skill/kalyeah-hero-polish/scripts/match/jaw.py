# slices through jaw and chin: now against the face before the trace, and a gray picture. python3 jaw.py out.png
import sys,numpy as np,importlib;from PIL import Image,ImageDraw
import trace as T
HD=np.load('head.npz',allow_pickle=True);V=HD['V'];F=HD['F'];PF=T.face(HD);W=V+PF;q=F[:,3]>=0;TR=np.r_[F[:,:3],F[q][:,[0,2,3]]]
tg=np.array([str(t) for t in HD['tag']]);TR=TR[~np.char.startswith(tg[TR[:,0]],'ball')]
def cut(P,ax,c):
    o=[]
    for t in P[TR]:
        d=t[:,ax]-c;s=[]
        for a,b in((0,1),(1,2),(2,0)):
            if d[a]*d[b]<0:u=d[a]/(d[a]-d[b]);s.append(t[a]+(t[b]-t[a])*u)
        if len(s)==2:o.append(s)
    return o
im=Image.new('RGB',(2100,1400),'white');d=ImageDraw.Draw(im)
for n,(ax,c) in enumerate(((0,.1),(0,2.5),(0,5),(0,-5),(0,7),(1,-9.5))):
    ox,oy=(n%3)*700,(n//3)*700
    for P,co in((V,(200,200,200)),(W,(220,30,30))):
        for a,b in cut(P,ax,c):
            h=lambda p:(ox+(p[1]+19)*30 if ax==0 else ox+350+p[0]*30,oy+690-(p[2]-113)*30);d.line([h(a),h(b)],fill=co,width=3)
    d.text((ox+10,oy+10),'xyz'[ax]+'='+str(c),fill='black')
im.save(sys.argv[1])
