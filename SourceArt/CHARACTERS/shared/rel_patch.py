import re
p='__WORK__/bp/bk/core_rel0.js';s=open(p).read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]);s=s.replace(a,b)
# 1 the measure: how hard is this arm pose for a person
rep("  pole(q,u,k){","""  // how hard an arm pose is for a person, for one place of the elbow. Limits of the shoulder, the forearm and the wrist (JL), and the elbow stays outside the chest. o is the hand {p,R}
  strain(q,o,pole,hw=1){const a=this.A[q],s=a.s,C=this.R.spine_03,T=tr(C),S=this.P['upperarm_'+q],l1=a.L1,l2=a.L2;let v=sub(o.p,S),D=len(v);const mx=(l1+l2)*.985;if(D>mx){v=mul(v,mx/D);D=mx}D=Math.max(D,9);const u=nz(v),x=(l1*l1-l2*l2+D*D)/(2*D),h=Math.sqrt(Math.max(l1*l1-x*x,0)),pl=nz(sub(pole,mul(u,dot(pole,u)))),K=add(add(S,mul(u,x)),mul(pl,h)),d=nz(sub(K,S)),fw=nz(sub(add(S,v),K)),bow=mul(nz(sub(fw,mul(d,dot(fw,d)))),-1),fl=angv(d,fw),E=mm(mm(fr(d,bow),a.F0t),rot(a.ax,fl-a.f0)),Q=mm(tr(E),o.R),w=[Q[7]-Q[5],Q[2]-Q[6],Q[3]-Q[1]],tw=wrap(2*Math.atan2(dot(w,a.f),1+Q[0]+Q[4]+Q[8])/D2),L=mm(E,rot(a.f,cl(tw,-JL.tw[1],JL.tw[1]))),r=rvec(mm(tr(L),o.R)),wf=dot(r,a.k),wd=dot(r,a.pn);
    const H=mv(T,d),lift=Math.acos(cl(-H[2],-1,1))/D2,back=H[1]>0?Math.asin(cl(H[1],0,1))/D2:0,over=H[0]*s<0?Math.asin(cl(-H[0]*s,0,1))/D2:0,c=[-H[1],H[0],0],sn=Math.hypot(c[0],c[1]),b=sn>1e-6?mv(rot(mul(c,-1/sn),Math.acos(cl(-H[2],-1,1))/D2),[0,-1,0]):[0,-1,0],f=mv(T,fw),g=nz(sub(f,mul(H,dot(f,H)))),b1=nz(sub(b,mul(H,dot(b,H)))),turn=Math.atan2(dot(cross(H,b1),g),dot(b1,g))/D2*s;
    const e=mv(T,sub(K,this.P.spine_03)),bd=Math.max(0,1.05-Math.hypot((e[0])/JL.bx,(e[1]-1)/JL.by))*70+Math.max(0,(e[1]>0?JL.ex:JL.ef)-e[0]*s)*1.6,hg=(x,k)=>x>k[0]?((x-k[0])/(k[1]-k[0]))**2:0;
    return{J:hg(back,JL.back)+hg(lift,back>6?JL.lift:JL.up)+hg(over,JL.over)+hg(turn,JL.tin)+hg(-turn,JL.tout)+hw*(hg(Math.abs(tw),JL.tw)+hg(Math.abs(wf),JL.wf)+hg(Math.abs(wd),JL.wd))+(bd/10)**2+.15*(lift/90)**2,lift,back,over,turn,tw,wf,wd,el:fl,L,K,e}}
  // the elbow goes where the pose is easiest, and gets there without a jump. The place is kept in the space of the chest
  easy(q,o,dt,hw,tg,w=0,pe=null,k0=1){const C=this.R.spine_03,T=tr(C),S=this.P['upperarm_'+q],u=nz(sub(o.p,S)),M=this.ez=this.ez||{},e1=nz(cross(u,Math.abs(u[2])<.9?[0,0,1]:[0,1,0])),e2=cross(u,e1),pr=M[q]?mv(C,M[q].p):pe,p0=pr&&nz(sub(pr,mul(u,dot(pr,u))));if(!M[q]&&pe)M[q]={p:mv(T,pe)};const pf=pe&&nz(sub(pe,mul(u,dot(pe,u)))),tp=tg&&nz(sub(tg,mul(u,dot(tg,u))));let b=1e9,bp=null;const at=a=>add(mul(e1,Math.cos(a*D2)),mul(e2,Math.sin(a*D2))),J=a=>{const k=at(a);return(w<.999?this.strain(q,o,k,hw).J*(1-w):0)+(w>0?JL.aim*w*(angv(k,tp)/60)**2:0)+(pf&&k0<1?JL.aim*(1-k0)*(angv(k,pf)/60)**2:0)+(p0?JL.keep*(angv(k,p0)/60)**2:0)};
    for(let a=0;a<360;a+=12){const j=J(a);if(j<b){b=j;bp=a}}for(let w=6;w>1;w/=2)for(const a of[bp-w,bp+w]){const j=J(a);if(j<b){b=j;bp=a}}let k=at(bp);
    if(p0){const fs=this.sh&&this.sh.s!=5?2:1,an=angv(p0,k),mxa=Math.min(an*(1-Math.exp(-dt*JL.quick*fs)),JL.fast*fs*dt);if(an>.01)k=nz(mv(rot(u,Math.sign(dot(cross(p0,k),u)||1)*mxa),p0));if(w>.5){const z=sm((w-.5)*2),c=angv(k,tp);if(c>.01)k=nz(mv(rot(u,Math.sign(dot(cross(k,tp),u)||1)*c*z),k))}if(pf&&k0<.5){const z=sm(1-k0*2),c=angv(k,pf);if(c>.01)k=nz(mv(rot(u,Math.sign(dot(cross(k,pf),u)||1)*c*z),k))}}M[q]={p:mv(T,k)};return k}
  // the hand gives in before the wrist or the forearm passes its limit. pin is the point between the fingers that stays in place
  soft(q,o,pole,pin){let R=o.R,p=o.p;for(let i=0;i<3;i++){const m=this.strain(q,{p,R},pole),a=this.A[q],z=(x,k)=>{const y=Math.abs(x);return y<=k[0]?x:Math.sign(x)*(k[0]+(k[1]-k[0])*.6*(1-Math.exp(-(y-k[0])/((k[1]-k[0])*.6))))},v=add(mul(a.k,z(m.wf,JL.wf)),mul(a.pn,z(m.wd,JL.wd))),l=len(v);const pt=add(p,mv(R,pin));R=l>.01?mm(m.L,rot(mul(v,1/l),l)):m.L;p=sub(pt,mv(R,pin))}return{p,R}}
  pole(q,u,k){""")
rep("const SHOT={","""// limits of a child's arm in degrees [easy up to, end]: behind the back, lift while behind the back, lift in front, across the chest, twist in and out, forearm, wrist to the palm and to the side. bx, by: half of the chest with the arm
const JL={back:[30,50],lift:[45,75],up:[75,130],over:[25,50],tin:[45,75],tout:[45,85],tw:[55,85],wf:[40,68],wd:[14,28],bx:16.5,by:12.5,ex:19,ef:19.5,keep:.25,quick:16,aim:3,fast:620};
const CN=.2,LW=1.5,RW=.25;
const rvec=R=>{const w=[R[7]-R[5],R[2]-R[6],R[3]-R[1]],l=len(w);if(l<1e-6)return[0,0,0];return mul(w,Math.atan2(l,R[0]+R[4]+R[8]-1)/D2/l)};
const SHOT={""")
# 2 use it
rep("dip=-1.0*dig","dip=-.4*dig")
rep("B.h('pelvis')))),w1=(b,c)=>sm(cl((t-b)/(c-b),0,1)),dn=","B.h('pelvis')))),w1=(b,c)=>sm(cl((t-b)/(c-b),0,1)),rt=(()=>{if(S.ps!==5||!S.r0){const h=this.rh,C=tr(R.spine_03);S.r0=h?{p:h.p,R:h.R,v:h.v}:{p:mv(C,sub(P.hand_r,cs)),R:mm(C,R.hand_r),v:[0,0,0]};S.of=null;S.rt=cl(.15+len(sub(goR(ph,Ra).p,add(cs,mv(R.spine_03,S.r0.p))))/150,.24,.44)}return S.rt})(),dn=")
rep("w1(.45,.6)","w1(rt,rt+.15)")
rep("w1(.12,.42)","w1(0,rt)")
rep("(1-w1(.28,.46))*7","(1-w1(rt*.55,rt*1.15))*4.6")
rep("w1(.30,.5)","w1(rt*.55,rt*1.1)")
# the forearm leaves the elbow at a small angle of its own; without this the hand lands beside its target
rep("const gr_=m.ik.o;","if(m.ik.cx>.001){let p=m.ik.p;for(let k=0;k<3;k++){p=add(p,mul(sub(m.ik.p,P['hand_'+q]),k?1:1));this.reach(q,{p:add(mul(m.ik.p,1-m.ik.cx),mul(p,m.ik.cx)),R:m.ik.R,pole:m.ik.pole})}}const gr_=m.ik.o;")
rep("this.sh.s==5&&this.sh.t>.1&&this.sh.t<1.7","this.sh.s==5&&this.sh.t<1.7")
# the reload starts at the hand as it is on the screen: place, turn and speed, kept in the space of the chest
rep("if(S.r0===undefined||S.s==5&&S.t<=dt*1.5)S.r0=S.last||tR;const f0={R:S.r0.R,p:add(cs,S.r0.o||sub(S.r0.p,cs))};let q=mixF(f0,base,w1(0,.44));","""const C=R.spine_03,x=cl((t+dt)/S.rt,0,1),e=sm(x),f0={R:mm(C,S.r0.R),p:add(cs,mv(C,add(S.r0.p,mul(S.r0.v,x*(1-x)**5*S.rt))))};let q=mixF(f0,base,e);
      if(x<1){/* the straight way, only pushed out where it would go through the body */const z=mv(tr(C),sub(q.p,cs)),k=Math.hypot(z[0]/17,(z[1]-1)/14.5);if(k<1&&z[2]<16&&k>.05){const g=1+(1/k-1)*sm(cl(Math.min(x,1-x)*5,0,1));q={R:q.R,p:add(cs,mv(C,[z[0]*g,1+(z[1]-1)*g,z[2]]))}}}""")
rep("q={R:q.R,p:add(q.p,at3(7*Math.sin(Math.PI*w1(0,.44)),0,0))};tR=q}","tR=q}")
rep("if(S.ps!==S.s&&S.lz&&wr>.02","if(S.ps!==S.s&&S.s!=5&&S.lz&&wr>.02")
rep("const kr=wr,","const kr=S.s==5&&S.t<3?1:wr,")
rep("if(!S||S.wl<=0&&S.wr<=0)return;","if(!S||S.wl<=0&&S.wr<=0&&S.s!=5)return;")
rep("if(this.K.sl&&!this.hold)this.sling(aim,dt);this.B.solve(this.pose);","""if(this.K.sl&&!this.hold)this.sling(aim,dt);this.B.solve(this.pose);if(this.K.sl){const B=this.B,C=tr(B.R.spine_03),p=mv(C,sub(B.P.hand_r,B.P[(B.K.spine||[]).slice(-1)[0]]||B.P.spine_03)),o=this.rh;let v=o?mul(sub(p,o.p),1/dt):[0,0,0];const l=len(v);if(l>450)v=mul(v,450/l);this.rh={p,R:mm(C,B.R.hand_r),v}}""")
rep("add(mul(sl_.p,.5),at3(5,4,4))","add(mul(sl_.p,.5),at3(...SHN(this.K).va))")
rep("w1(1.32,1.6)*7)","w1(1.32,1.6)*SHN(this.K).uz)")
rep("can=SHN(this.K).cant*D2","can=SHN(this.K).cant*mix(CN,1,sm(S.dk))*D2")
rep("const hk=sm(S.hd),re=","{const q=S.s==5?sm(cl((S.t-.1)/.4,0,1))*(1-sm(cl((S.t-1.35)/.6,0,1))):0;if(q>.001)ps.Rc=mm(mm(rot(u,SHN(this.K).ty*q),rot(a,SHN(this.K).tl*q)),ps.Rc)}\n    const hk=sm(S.hd),re=")
rep("dn=pinR(at3(...SHN(this.K).dg),at3(-1,.55,.05))","dn=pinR(at3(...SHN(this.K).dg),at3(...SHN(this.K).dk_))")
rep("dp:[0,4.0,1.5]}","dp:[0,4.0,1.5],dk_:[.5,.7,.6],va:[3,8,0],uz:3,ty:-14,tl:-7,lt:[-5,27,2],lf:[-.42,1,.10],lu:[.25,.22,1],pf:[-.62,.9,.18],pk:[-.6,.1,.8]}")
rep("dg:[-.2,.55,-1]","dg:[-.35,.61,-.71]")
rep("lt=add(cs,at3(-5,27,2+3*","lt=add(cs,at3(SHN(this.K).lt[0],SHN(this.K).lt[1],SHN(this.K).lt[2]+3*")
rep("nz(at3(-.42,1,.10)),nz(at3(.25,.22,1))","nz(at3(...SHN(this.K).lf)),nz(at3(...SHN(this.K).lu))")
rep("pinR(at3(-.62,.9,.18),at3(-.6,.1,.8))","pinR(at3(...SHN(this.K).pf),at3(...SHN(this.K).pk))")
rep("if(kl>.001)ik('l',H,kl,mixv(at3(-1,-.05,-.3),at3(...SHN(this.K).pl),sm(S.dk)));if(kr>.001)ik('r',tR,kr,S.s==5?at3(1,-.55,-.45):mixv(at3(...SHN(this.K).pg),lev(),sm(S.dk)))}",
"""const dk_=sm(S.dk),nw=!B.ez||this.ezf!==this.nf-1;if(nw)B.ez=null;this.ezf=this.nf;
    const go2=(q,t,k,hw,tg,w,sf)=>{const f=FL[q],ax0=nz(sub(f.p,f.s)),ef=sub(f.e,f.s),pe=nz(sub(ef,mul(ax0,dot(ef,ax0))));let o=mixF(f,t,k);const kk=B.easy(q,o,dt,hw,tg,w,pe,k);if(sf>.001)o=mixF(o,B.soft(q,o,kk,q=='r'?mv(Mr,Q.pin):sub(Q.t,hl)),sf*sm(k*2));ps.arm[q].ik={p:o.p,R:o.R,pole:kk,cx:Math.max(1-sm(cl(k,0,1)),q=='r'&&S.s==5?1-sm(cl(S.t/(S.rt||.4),0,1)):0)}};
    if(kl>.001)go2('l',H,kl,LW,at3(...SHN(this.K).pl),dk_,1-kl);if(kr>.001)go2('r',tR,kr,RW,lev(),dk_,(1-dk_)*(S.s==5?sm(cl(S.t/.16,0,1)):1))}""")
rep("  sling(aim,dt){","  sling(aim,dt){this.nf=(this.nf||0)+1;")
rep("reset(){this.sh=null;","reset(){this.sh=null;this.B.ez=null;")
rep(".6*Math.sin(t*6.5)*dig","1.0*Math.sin(t*6.5)*dig")
rep("rot(u,9*Math.sin(t*6.5)*dig)","rot(u,14*Math.sin(t*6.5)*dig)")
# 3 the reload is only the search in the pouch: no berry in the hand, nothing is put on the sling
SE=2.78
rep("rb=rl&&S.t<3.06",f"rb=rl&&S.t<{SE+.14:.2f}")
rep(":rl?sm(cl((S.t-2.12)/.10,0,1))*(1-sm(cl((S.t-3.02)/.06,0,1))):0;",":0;")
rep("rl?(S.t<.40?['open','rest',.35]:S.t<1.42?['dig','dig2',.5+.5*Math.sin(S.t*13)]:S.t<2.05?'draw':S.t<3.04?'draw':['open','rest',.6]):null",f"rl?(S.t<(S.rt||.4)*.9?['open','rest',.35]:S.t<{SE+.05:.2f}?['dig','dig2',.5+.5*Math.sin(S.t*11+1.3*Math.sin(S.t*2.9))]:['open','rest',.6]):null")
rep("(1-sm(cl((S.t-1.35)/.6,0,1))):0;if(q>.001)",f"(1-sm(cl((S.t-{SE})/.6,0,1))):0;if(q>.001)")
# the eyes find the pouch, then look ahead while the fingers feel
rep("rs=S.s==5?sm(cl((S.t-1.95)/.3,0,1))*(1-sm(cl((S.t-2.75)/.35,0,1))):0","rs=0")
rep("+3*Math.sin(cl(S.t-2,0,1)*Math.PI)*S.lo","")
rep("const kr=S.s==5&&S.t<3?1:wr,","const kr=S.s==5&&S.t<.6?1:wr,")
rep("this.sh.s==5&&this.sh.t<1.7","this.sh.s==5")
rep("reload: down to the waist pouch, feel for stones twice, up to the sling, press one in, a short tug","reload: from where the hand is down into the waist pouch, feel for berries, then the arm goes back to its own swing")
rep("dig=(1-w1(1.28,1.42))*w1(rt,rt+.15),dip=-.4*dig*(1+.75*Math.sin((t-.5)*9.4))",f"dig=(1-w1({SE-.1:.2f},{SE+.04:.2f}))*w1(rt,rt+.15),ds=Math.sin((t-.5)*8.2+1.1*Math.sin(t*2.6)),dip=-.4*dig*(1+.75*ds)")
rep("w1(0,rt)*(1-w1(1.36,1.62))","w1(0,rt)")
rep("w1(1.32,1.6)*SHN(this.K).uz",f"w1({SE},{SE+.26:.2f})*SHN(this.K).uz")
# the left arm has no reload pose: it keeps the motion of the move she is in
rep("to('ql',on||rb?1:0,.12,.30)","to('ql',on?1:0,.12,.30)")
rep("to('lo',rl?1:on?0:S.lo,.40,.16)","S.lo=0")
# the eyes never roll by themselves in the reload, only the head bows
i=s.index("S.gd=nz(add(add(mul(");j=s.index("S.gw=Math.max(hk,re,rs);",i);s=s[:i]+"S.gd=a;S.gw=hk;"+s[j+len("S.gw=Math.max(hk,re,rs);"):]
a=s.index(",tug=6.5*w1(");b=s.index("S.open=w1(",a);s=s[:a]+";const base=pou;"+s[b:]
rep("(1-w1(1.35,1.62));S.dig",f"(1-w1({SE+.08:.2f},{SE+.36:.2f}));S.dig")
# the resting left arm: a number per hero (lift, side, bend, tilt of the hand). A big head comes down close to the slingshot
_a="m.R=mm(rot([1,0,0],(26*ce+3.6*g*idl)),m.R);return m})()";assert s.count(_a)==1
s=s.replace(_a,"const il=q=='l'&&this.K.sl&&this.K.sl.num&&this.K.sl.num.il||[0,0,0,0];m.s=m.s.map((v,i)=>v+(il[i]||0));m.R=mm(rot([1,0,0],(26*ce+3.6*g*idl)+il[3]),m.R);return m})()")
open('__WORK__/nrd/core.js','w').write(s)
