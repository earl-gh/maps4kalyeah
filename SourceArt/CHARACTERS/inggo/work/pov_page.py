# the small camera of the film: his head to chest, close, always from the front. It turns with him softly and goes to his right side for the reload
p='site/film.html';s=open(p).read();a="window.aim2=k=>{"
if "k=='upper'" not in s:
    assert s.count(a)==1
    s=s.replace(a,"""window.upS=()=>{const B=P.B.P,S=P.sh||{},rl=S.s==5&&S.t<3.1?1:0,U=window.UP||(window.UP={q:0});ai=S.s>=1&&S.s<=4?1:0;U.q+=(rl-U.q)*.06;U.g=(U.g||0)+(ai-(U.g||0))*.09;const w=P.cy+14-26*U.q+-50*U.g*(1-U.q),c=[B.pelvis[0]*.12+B.head[0]*.88,B.pelvis[1]*.12+B.head[1]*.88,B.pelvis[2]*.12+B.head[2]*.88+14];U.y=U.y==null?w:U.y+(((w-U.y+540)%360+360)%360-180)*.12;U.m=U.m&&Math.hypot(U.m[0]-c[0],U.m[1]-c[1])<120?[c[0]*.8+U.m[0]*.2,c[1]*.8+U.m[1]*.2,U.m[2]+(c[2]-U.m[2])*.65]:c};"""+a+"""if(k=='upper'){if(!window.UP)upS();const U=window.UP,a=U.y*D2,d=132,m=U.m;cam2.position.set(m[0]+Math.sin(a)*d,m[1]-Math.cos(a)*d,m[2]+6);cam2.lookAt(...m);return}""")
    open(p,'w').write(s)
