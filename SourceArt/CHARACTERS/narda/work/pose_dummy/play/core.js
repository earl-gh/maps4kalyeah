// The gray kid: movement in the style of Deadlock, and a body that reacts to it. No recorded motion is played.
// Lengths are cm, z is up, forward at yaw 0 is -y. U turns Deadlock units into cm for a 136 cm kid.
(function(G){
const U=136/72,D2=Math.PI/180;
const TUNE={run:268*U,sprint:63*U,accel:10,minAccel:400*U,friction:4,stopSpeed:100*U,gravity:800*U,jump:300*U,
  dashSpeed:635*U,dashTime:.62,djOpen:.30,djClose:.55,djSpeed:611*U,djUp:365*U,airDashSpeed:732*U,airDashTime:.43,airFast:50*U,airSlow:80*U,
  stamina:3,regen:4.5,coyote:.10,buffer:.15,radius:20,step:28};
// ---- small maths. Matrices are 9 numbers, row by row
const cl=(x,a,b)=>x<a?a:x>b?b:x,mix=(a,b,t)=>a+(b-a)*t,sm=x=>{x=cl(x,0,1);return x*x*(3-2*x)},wrap=a=>{a=(a+180)%360;return(a<0?a+360:a)-180};
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],len=a=>Math.hypot(a[0],a[1],a[2]),nz=a=>{const l=len(a)||1;return[a[0]/l,a[1]/l,a[2]/l]},mixv=(a,b,t)=>[mix(a[0],b[0],t),mix(a[1],b[1],t),mix(a[2],b[2],t)];
const I=[1,0,0,0,1,0,0,0,1],mm=(a,b)=>{const o=new Array(9);for(let i=0;i<3;i++)for(let j=0;j<3;j++)o[i*3+j]=a[i*3]*b[j]+a[i*3+1]*b[3+j]+a[i*3+2]*b[6+j];return o},mv=(m,v)=>[m[0]*v[0]+m[1]*v[1]+m[2]*v[2],m[3]*v[0]+m[4]*v[1]+m[5]*v[2],m[6]*v[0]+m[7]*v[1]+m[8]*v[2]],tr=m=>[m[0],m[3],m[6],m[1],m[4],m[7],m[2],m[5],m[8]];
const rot=(a,deg)=>{a=nz(a);const t=deg*D2,c=Math.cos(t),s=Math.sin(t),k=1-c,[x,y,z]=a;return[c+x*x*k,x*y*k-z*s,x*z*k+y*s,y*x*k+z*s,c+y*y*k,y*z*k-x*s,z*x*k-y*s,z*y*k+x*s,c+z*z*k]};
const RX=d=>rot([1,0,0],d),RY=d=>rot([0,1,0],d),RZ=d=>rot([0,0,1],d),eul=(lean,tip,turn)=>mm(RZ(turn),mm(RY(tip),RX(lean)));
const swing=(a,b)=>{a=nz(a);b=nz(b);const c=cross(a,b),n=len(c);return n<1e-8?I:rot(c,Math.atan2(n,dot(a,b))/D2)};
const fr=(d,b)=>{d=nz(d);b=nz(sub(b,mul(d,dot(b,d))));const c=cross(d,b);return[d[0],b[0],c[0],d[1],b[1],c[1],d[2],b[2],c[2]]};
const angOf=m=>Math.acos(cl((m[0]+m[4]+m[8]-1)/2,-1,1))/D2,slerp=(a,b,t)=>{const m=mm(tr(a),b),g=angOf(m);if(g<1e-4)return a;const v=[m[7]-m[5],m[2]-m[6],m[3]-m[1]];return len(v)<1e-9?a:mm(a,rot(v,g*t))};
const wv=v=>[v[0],-v[1],v[2]],angv=(a,b)=>Math.acos(cl(dot(nz(a),nz(b)),-1,1))/D2;
const spring=(s,T,w,z,dt)=>{const n=Math.max(1,Math.ceil(dt*w/.5)),h=dt/n;for(let k=0;k<n;k++)for(let i=0;i<T.length;i++){s.v[i]+=(w*w*(T[i]-s.x[i])-2*z*w*s.v[i])*h;s.x[i]+=s.v[i]*h}return s.x};
const spr=x=>({x:x.slice(),v:x.map(()=>0)});
// ---- the body
class Body{
  constructor(K){this.K=K;const n=K.names;this.ix={};n.forEach((b,i)=>this.ix[b]=i);this.H=K.H;this.R={};this.P={};this.TW={};this.A=K.A;for(const q of'lr'){const a=K.A[q];a.F0t=tr(fr(a.u,mul(nz(sub(a.f,mul(a.u,dot(a.f,a.u)))),-1)))}
    this.l1={};this.l2={};for(const q of'lr'){this.l1[q]=len(sub(this.h('calf_'+q),this.h('thigh_'+q)));this.l2[q]=len(sub(this.h('foot_'+q),this.h('calf_'+q)))}}
  h(b){return this.H[this.ix[b]]}
  kid(b,M){const p=this.K.names[this.K.pa[this.ix[b]]];this.R[b]=M;this.P[b]=add(this.P[p],mv(this.R[p],sub(this.h(b),this.h(p))))}
  // c: pel (place), Rp, Rc, Rh, arm{l,r}:{d,bow,fl,pr,wr,cu,sh}, leg{l,r}:{ball,bz,pit,yaw,kn}
  solve(c){const R=this.R,P=this.P,h=b=>this.h(b);R.Root=I;P.Root=[0,0,0];R.pelvis=c.Rp;P.pelvis=c.pel;for(let i=1;i<4;i++)this.kid('spine_0'+i,slerp(c.Rp,c.Rc,i/3));const ch=R.spine_03;let lk=mm(tr(ch),c.Rh);const a=angOf(lk);if(a>72)lk=slerp(I,lk,72/a);this.kid('neck_01',mm(ch,slerp(I,lk,.45)));this.kid('head',mm(ch,lk));
    for(const q of'lr'){const a=this.A[q],s=a.s,m=c.arm[q],Ua=mm(fr(wv(m.d),wv(m.bow)),a.F0t),d=mv(Ua,a.u),el=Math.asin(cl(d[2],-1,1))/D2;this.kid('clavicle_'+q,mm(ch,mm(RY(-s*cl((el+35)*.24+(m.sh||0),-6,32)),RZ(-s*cl(-d[1]*14,-12,14)))));const Gm=mm(ch,Ua);this.kid('upperarm_'+q,Gm);const E=mm(Gm,rot(a.ax,cl(m.fl,3,140)-a.f0)),tw=a.off-s*cl(m.pr,-85,80);this.kid('lowerarm_'+q,mm(E,rot(a.f,tw)));this.TW[q]=[Gm,E,tw];this.kid('hand_'+q,mm(R['lowerarm_'+q],rot(a.k,-s*cl(m.wr,-60,60))));this.fingers(q,m.cu);this.leg(q,c.leg[q])}}
  fingers(q,cu){const a=this.A[q],s=a.s,R=this.R,FN=['index','middle','ring','pinky'];for(let j=0;j<4;j++){const c=cl(cu[j],0,1);[94,112,58].forEach((m,i)=>{const p=i?FN[j]+'_0'+i+'_'+q:'hand_'+q;let M=rot(a.k,-s*m*c);if(!i)M=mm(rot(a.pn,s*(1.5-j)*(7*cu[5]*(1-c)-3*c)),M);this.kid(FN[j]+'_0'+(i+1)+'_'+q,mm(R[p],M))})}
    const th=cu[4],t1=this.h('thumb_01_'+q),t2=this.h('thumb_02_'+q),t3=this.h('thumb_03_'+q),d0=nz(sub(t2,t1)),tg=nz(sub(sub(mul(a.g,.86),mul(a.k,.05)),mul(a.pn,.62))),S=swing(d0,nz(add(mul(d0,1-th),mul(tg,th))));this.kid('thumb_01_'+q,mm(R['hand_'+q],S));const ax=nz(cross(nz(sub(t3,t2)),mv(tr(S),mul(a.k,-1))));this.kid('thumb_02_'+q,mm(R['thumb_01_'+q],rot(ax,52*th)));this.kid('thumb_03_'+q,mm(R['thumb_02_'+q],rot(ax,42*th)))}
  // the knee may swing round the leg only so fast
  pole(q,u,k){const K0=(this.kp=this.kp||{})[q];if(K0){const o=nz(sub(K0,mul(u,dot(K0,u)))),a=angv(o,k),m=1500*(this.dt||.0167);if(a>m)k=nz(mv(rot(u,Math.sign(dot(cross(o,k),u)||1)*m),o))}return this.kp[q]=k}
  leg(q,g){const R=this.R,P=this.P,hb=this.h('ball_'+q),hf=this.h('foot_'+q),hc=this.h('calf_'+q),ht=this.h('thigh_'+q),Rz=RZ(g.yaw),Rf=mm(Rz,RX(g.pit)),ball=[g.ball[0],g.ball[1],g.ball[2]+hb[2]];let an=sub(ball,mv(Rf,sub(hb,hf)));this.kid('thigh_'+q,I);const hp=P['thigh_'+q],l1=this.l1[q],l2=this.l2[q];let v=sub(an,hp),D=len(v);const mx=(l1+l2)*.9985;if(D>mx){an=add(hp,mul(v,mx/D));v=sub(an,hp);D=mx}D=Math.max(D,Math.abs(l1-l2)+6);
    const x=(l1*l1-l2*l2+D*D)/(2*D),y=Math.sqrt(Math.max(l1*l1-x*x,0)),u=nz(v),k=this.pole(q,u,nz(cross(u,[Math.cos(g.kn*D2),Math.sin(g.kn*D2),0]))),kp=add(add(hp,mul(u,x)),mul(k,y)),fw=[0,-1,0],sd=cross(k,u),td=sub(kp,hp),cd=sub(an,kp);this.kid('thigh_'+q,mm(fr(td,cross(td,sd)),tr(fr(sub(hc,ht),fw))));this.kid('calf_'+q,mm(fr(cd,cross(cd,sd)),tr(fr(sub(hf,hc),fw))));this.kid('foot_'+q,Rf);this.kid('ball_'+q,mm(Rz,RX(g.ball[2]-g.gz<1?Math.max(g.pit-45,0):g.pit*.6)))}
}
// ---- the player
const REST=[.22,.28,.36,.42,.15,.4],GRIP=[.62,.66,.7,.74,.75,0],PINCH=[.5,.55,.85,.92,.62,0],OPEN=[.02,.05,.1,.15,.05,.9],FLK=[.12,.86,.35,.42,.72,.2],FLK2=[.1,.02,.25,.35,.15,.4],FIST=[1,1,1,1,.95,0];
const A5=(d,bow,fl,pr,wr)=>[...nz(d),...nz(bow),fl,pr,wr];
class Player{
  constructor(K,world){this.T=TUNE;this.B=new Body(K);this.world=world||[];this.events=[];this.reset()}
  reset(){this.p=[0,0,0];this.v=[0,0,0];this.ground=true;this.stam=TUNE.stamina;this.dash=null;this.airJ=1;this.airD=1;this.tAir=0;this.tMove=0;this.tCalm=9;this.jbuf=0;this.dbuf=0;this.t=0;this.pelYaw=-10;this.pelV=0;this.back=false;this.ph=0;this.gait=0;this.lean=spr([0,0]);this.acc=[0,0];this.drop=spr([0]);this.pz=spr([70]);this.twist=spr([0,0,0]);this.act=null;this.w=0;this.fireT=9;this.fireW=0;this.idleYaw=-10;this.lead='l';this.off=0;
    this.arm={l:spr(A5([.3,.6,-.95],[.9,-.7,-.1],78,5,0)),r:spr(A5([-.4,.05,-1],[-.6,-1,0],66,15,8))};this.cu={l:GRIP.slice(),r:REST.slice()};
    this.foot={l:{p:[10,-12,0],pit:0,yaw:0,plant:true,sw:null},r:{p:[-11,9,0],pit:4,yaw:-36,plant:true,sw:null}}}
  emit(k,o){this.events.push(Object.assign({k},o||{}))}
  gz(x,y,z){let g=0;for(const b of this.world)if(x>b[0]&&x<b[1]&&y>b[2]&&y<b[3]&&b[4]<=z+TUNE.step)g=Math.max(g,b[4]);return g}
  // input: mx (right), my (forward), yaw, pitch, jump, dash, toss, flick, duel (true on the press), fire (held)
  move(i,dt){const T=TUNE,v=this.v,p=this.p,y=i.yaw*D2,f=[Math.sin(y),-Math.cos(y)],r=[-Math.cos(y),-Math.sin(y)];let wx=f[0]*i.my+r[0]*i.mx,wy=f[1]*i.my+r[1]*i.mx,wl=Math.hypot(wx,wy);if(wl>1){wx/=wl;wy/=wl;wl=1}
    this.jbuf=i.jump?T.buffer:this.jbuf-dt;this.dbuf=i.dash?T.buffer:this.dbuf-dt;this.tCalm=(this.act||i.fire)?0:this.tCalm+dt;this.tMove=wl>.6&&this.ground?this.tMove+dt:(this.ground?0:this.tMove);this.stam=Math.min(T.stamina,this.stam+dt/T.regen);if(!this.ground)this.tAir+=dt;
    if(this.dbuf>0&&!this.dash&&this.stam>=1&&(this.ground||this.airD>0)){let d=wl>.1?[wx/wl,wy/wl]:f.slice();this.dash={t:0,d,air:!this.ground};if(!this.ground)this.airD--;this.stam--;this.dbuf=0;this.emit('dash');this.startDash()}
    const D=this.dash;
    if(D){D.t+=dt;const s=D.air?T.airDashSpeed:T.dashSpeed,L=D.air?T.airDashTime:T.dashTime;v[0]=D.d[0]*s;v[1]=D.d[1]*s;if(D.air)v[2]=0;
      if(!D.air&&D.t>=T.djOpen&&D.t<=T.djClose&&this.jbuf>0&&this.stam>=1){this.stam--;v[0]=D.d[0]*T.djSpeed;v[1]=D.d[1]*T.djSpeed;v[2]=T.djUp;this.dash=null;this.jbuf=0;this.leave('dashjump')}
      else if(!D.air&&D.t<T.djOpen&&this.jbuf>0)this.jbuf=T.buffer;         // an early press waits for the window
      else if(D.t>=L){this.dash=null;const e=D.air?Math.max(T.run,s*.6):T.run*1.12;v[0]=D.d[0]*e;v[1]=D.d[1]*e}}
    else{const calm=this.tCalm>1.5?sm((this.tMove-.8)/1.2):0,want=(T.run+T.sprint*calm)*wl;
      if(this.ground){let s=Math.hypot(v[0],v[1]);if(s>.1){const dr=Math.max(s,T.stopSpeed)*T.friction*(wl>.1?1:1.6)*dt,k=Math.max(s-dr,0)/s;v[0]*=k;v[1]*=k}else v[0]=v[1]=0;this.accel(wx,wy,wl,want,Math.max(want,T.minAccel)*T.accel*dt)}
      else if(wl>.05){const s=Math.hypot(v[0],v[1]),cap=s>T.run?T.airFast:T.airSlow;this.accel(wx,wy,wl,Math.min(want,cap),T.run*T.accel*dt)}
      if(this.jbuf>0){if(this.ground||(this.tAir<T.coyote&&v[2]<=0)){v[2]=T.jump;this.jbuf=0;this.leave('jump')}else if(this.airJ>0&&this.stam>=1&&this.tAir>.12){this.airJ--;this.stam--;v[2]=T.jump*1.02;if(wl>.1){const s=Math.max(Math.hypot(v[0],v[1]),T.run*.8);v[0]=wx/wl*s;v[1]=wy/wl*s}this.jbuf=0;this.leave('airjump')}}}
    if(!this.ground&&!(this.dash&&this.dash.air))v[2]-=T.gravity*dt;
    p[0]+=v[0]*dt;p[1]+=v[1]*dt;p[2]+=v[2]*dt;const rd=T.radius;
    for(const b of this.world){if(p[2]>=b[4]-T.step)continue;const x0=b[0]-rd,x1=b[1]+rd,y0=b[2]-rd,y1=b[3]+rd;if(p[0]>x0&&p[0]<x1&&p[1]>y0&&p[1]<y1){const d=[p[0]-x0,x1-p[0],p[1]-y0,y1-p[1]],m=d.indexOf(Math.min(...d));if(m==0){p[0]=x0;v[0]=Math.min(v[0],0)}if(m==1){p[0]=x1;v[0]=Math.max(v[0],0)}if(m==2){p[1]=y0;v[1]=Math.min(v[1],0)}if(m==3){p[1]=y1;v[1]=Math.max(v[1],0)}}}
    const g=this.gz(p[0],p[1],p[2]);
    if(p[2]<=g&&v[2]<=0){if(!this.ground){this.ground=true;this.land(-v[2])}this.off+=g-p[2]>1&&g-p[2]<T.step+2?p[2]-g:0;p[2]=g;v[2]=0;this.airJ=1;this.airD=1;this.tAir=0}else if(this.ground&&p[2]>g+.5){if(v[2]<=0&&p[2]-g<T.step){this.off+=p[2]-g;p[2]=g}else{this.ground=false;this.tAir=0}}
    this.wish=[wx,wy,wl]}
  accel(wx,wy,wl,want,k){if(wl<.05)return;const x=wx/wl,y=wy/wl,a=want-(this.v[0]*x+this.v[1]*y);if(a<=0)return;k=Math.min(k,a);this.v[0]+=x*k;this.v[1]+=y*k}
  leave(k){this.ground=false;this.tAir=0;this.emit(k);this.drop.v[0]+=k=='airjump'?-60:90;const F=this.foot;this.lead=F.l.plant&&!F.r.plant?'r':!F.l.plant?'l':(this.lead=='l'?'r':'l');this.jk=k}
  land(vz){this.emit('land',{v:vz});this.drop.v[0]-=vz*.42;this.ph=(this.lead=='l'?0:.5);for(const q of'lr'){const f=this.foot[q];f.sw=null;f.plant=false}if(Math.hypot(this.v[0],this.v[1])<60)for(const q of'lr')this.stepTo(q,.09,3)}
  startDash(){const F=this.foot,d=this.dash.d,a=dot([...d,0],F.l.p),b=dot([...d,0],F.r.p),du=.12;this.ph=a<b?du:du+.5;for(const q of'lr'){F[q].sw=null}if(!this.dash.air)this.drop.v[0]-=150}
  cast(k){if(this.act&&this.act.t<.22&&this.act.k!=k){this.cbuf=[k,.25];return}if(this.act&&this.act.k==k&&this.act.t<.3)return;this.act={k,t:0,done:false}}
  home(q){const y=this.pelYaw*D2,f=[Math.sin(y),-Math.cos(y)],l=[Math.cos(y),Math.sin(y)],a=q=='l'?[14,10,12]:[-12,-12,-30];return{x:this.p[0]+f[0]*a[0]+l[0]*a[1],y:this.p[1]+f[1]*a[0]+l[1]*a[1],yaw:this.pelYaw+a[2]}}
  stepTo(q,dur,lift){const f=this.foot[q];f.sw={t:0,dur,lift,from:f.p.slice(),yaw:f.yaw,pit:f.pit};f.plant=false}
  animate(i,dt){const T=TUNE,p=this.p,v=this.v,F=this.foot,D=this.dash;this.t+=dt;const sp=Math.hypot(v[0],v[1]),dir=sp>8?[v[0]/sp,v[1]/sp]:(this.ldir||[0,-1]);if(sp>8)this.ldir=dir;const aim=i.yaw,pit=i.pitch,run=sm((sp-140)/330),mv_=sm(sp/110);
    // which way the body travels against the eyes: 0 forward, + own left, 180 back
    const ta=wrap(Math.atan2(dir[0],-dir[1])/D2-aim);if(mv_>.2)this.back=Math.abs(ta)>(this.back?92:112);const hipOff=(this.back?wrap(ta-180)*.72:cl(ta,-78,78)*.86)*mv_,ct=Math.cos(ta*D2),st=Math.sin(ta*D2);
    // skills and shooting: how much the hands are busy
    if(this.cbuf){this.cbuf[1]-=dt;if(this.cbuf[1]<=0)this.cbuf=null;else if(!this.act||this.act.t>=.22){const k=this.cbuf[0];this.cbuf=null;this.cast(k)}}
    if(this.act){this.act.t+=dt}const ac=this.act,LEN={toss:.52,flick:.46,duel:.66};
    this.fireW=cl(this.fireW+(i.fire&&!ac?dt/.07:-dt/.16),0,1);this.fireT+=dt;const fw=sm(this.fireW);if(i.fire&&!ac&&this.fireW>=1&&this.fireT>.5){this.fireT=0;this.emit('shoot');this.drop.v[0]-=16}
    // pelvis turns with travel; when you stand it waits, then the feet step round
    let yT;if(mv_>.25||!this.ground)yT=aim+hipOff-fw*22;else{const df=wrap(aim-10-fw*22-this.idleYaw);if(Math.abs(df)>42||(this.act||fw>.5)&&Math.abs(df)>18)this.idleYaw=aim-10-fw*22;yT=this.idleYaw}if(mv_>.25)this.idleYaw=yT;
    const s1={x:[0],v:[this.pelV]},w1=mv_>.25?17:13;spring(s1,[wrap(yT-this.pelYaw)],w1,.85,dt);const st_=cl(s1.x[0],-900*dt,900*dt);this.pelYaw+=st_;this.pelV=cl(s1.v[0],-900,900);
    // slant: speed holds it, acceleration throws it
    const pv=this.pv||[v[0],v[1]],ka=1-Math.exp(-dt/.035);for(const k of[0,1])this.acc[k]+=((v[k]-pv[k])/Math.max(dt,.001)-this.acc[k])*ka;this.pv=[v[0],v[1]];let base=6*mv_+10*run+5*sm((sp-T.run)/(T.sprint))*(D?0:1);if(D)base=mix(34,20,sm((D.t-.38)/.24))*(this.back?.42:1);else if(this.back)base*=.30;if(!this.ground&&!D)base*=.75;let ax=this.acc[0]*.0042,ay=this.acc[1]*.0042,al=Math.hypot(ax,ay),am=D?10:20;if(al>am){ax*=am/al;ay*=am/al}if(!this.ground)ax=ay=0;
    const L=spring(this.lean,[dir[0]*base+ax,dir[1]*base+ay],D?26:15,.62,dt),sl=Math.hypot(L[0],L[1]),ld=sl>.01?[L[0]/sl,L[1]/sl]:[0,-1],axis=[-ld[1],ld[0],0],Sl=k=>sl>.01?rot(axis,sl*k):I;
    // ---- feet
    const duty=D?.12:mix(.60,.31,run),cad=D?1/T.dashTime:(2.5+Math.min(sp,700)/330)/2,Tc=1/cad,reach=D?40:Math.min(39,sp*duty*Tc/2),moving=this.ground&&(sp>45||!!D);let bob=0,str=0;const py=this.pelYaw*D2,pf=[Math.sin(py),-Math.cos(py)],pl=[Math.cos(py),Math.sin(py)];
    if(moving){if(!this.gait&&!D){const a=dir[0]*F.l.p[0]+dir[1]*F.l.p[1],b=dir[0]*F.r.p[0]+dir[1]*F.r.p[1];this.ph=a<b?duty+.02:duty+.52;for(const q of'lr')F[q].sw=null}this.gait=1;this.ph=(this.ph+dt*cad)%1;const wd=mix(8.5,4.5,run)+(D?4:0);
      for(const q of'lr'){const f=F[q],s=q=='l'?1:-1,ph=(this.ph+(q=='l'?0:.5))%1,tg=[pl[0]*s*wd+pf[0]*6,pl[1]*s*wd+pf[1]*6],fy=this.pelYaw+s*mix(7,3,run),G=()=>this.gz(f.p[0],f.p[1],p[2]);
        if(ph>=duty)f.early=false;else if(f.plant&&Math.hypot(f.p[0]-p[0],f.p[1]-p[1])>(D?46:54))f.early=true;
        if(ph<duty&&!f.early){const u=ph/duty;if(!f.plant){f.plant=true;f.sw=null;f.p[2]=G();f.u0=u;this.lead=q=='l'?'r':'l';this.emit('step',{v:sp,q})}f.p[2]=G();f.pit=mix(-6*(1-run),0,sm(u*4))+sm((u-.45)/.55)*mix(38,52,run);f.yaw+=wrap(fy-f.yaw)*(1-Math.exp(-dt*3))}
        else{const u=(ph-duty)/(1-duty),rel=[f.p[0]-p[0],f.p[1]-p[1],f.p[2]-p[2]];if(f.plant||!f.sw||f.sw.dur){f.plant=false;f.sw={r0:rel,u0:Math.max(u,0),p0:f.pit,y0:f.yaw,z0:rel[2]}}const w=f.sw,k=cl((u-w.u0)/(1-w.u0),0,1),e=mix(k,sm(k),.75),tx=dir[0]*reach+tg[0],ty=dir[1]*reach+tg[1],H=D?mix(10,17,Math.abs(ct)):mix(9,40,run)*(this.back?.55:1);f.p[0]=p[0]+mix(w.r0[0],tx,e);f.p[1]=p[1]+mix(w.r0[1],ty,e);const bump=Math.pow(Math.sin(Math.PI*Math.pow(k,.72)),1.25);f.p[2]=p[2]+w.z0*(1-sm(k*1.2))+H*bump;f.pit=mix(w.p0,-8*mix(.8,1.3,run),sm((k-.25)/.7))+bump*mix(18,34,run)*(1-k);f.yaw=w.y0+wrap(fy-w.y0)*sm(k*1.5)}}
      bob=-Math.cos(4*Math.PI*(this.ph-duty/2))*(D?1.5:mix(-1.3,4.2,run))*mv_;str=mv_*(D?.5:1)}
    else{this.gait=0;if(this.ground){let busy=F.l.sw||F.r.sw,best=null,bd=0;for(const q of'lr'){const f=F[q],h=this.home(q);if(f.sw&&!f.sw.dur)this.stepTo(q,.13,3);if(!f.sw){f.plant=true;f.pit*=Math.exp(-dt*14);if(q=='r')f.pit=Math.max(f.pit,5);const d=Math.hypot(h.x-f.p[0],h.y-f.p[1])+Math.abs(wrap(h.yaw-f.yaw))*.28;if(d>bd){bd=d;best=q}f.p[2]=this.gz(f.p[0],f.p[1],p[2])}}
        if((!busy||bd>40)&&best&&bd>9)this.stepTo(best,bd>40?.12:.15,4+Math.min(bd*.12,5));for(const q of'lr'){const f=F[q],w=f.sw;if(!w)continue;w.t+=dt;const k=cl(w.t/w.dur,0,1),e=sm(k),h=this.home(q),g=this.gz(h.x,h.y,p[2]);f.p[0]=mix(w.from[0],h.x+v[0]*.05,e);f.p[1]=mix(w.from[1],h.y+v[1]*.05,e);f.p[2]=mix(w.from[2],g,e)+Math.sin(Math.PI*k)*w.lift;f.yaw=w.yaw+wrap(h.yaw-w.yaw)*e;f.pit=mix(w.pit,q=='r'?5:0,e)+Math.sin(Math.PI*k)*14;if(k>=1){f.sw=null;f.plant=true;this.emit('step',{v:80,q})}}}
      else{// in the air: drive one knee up, stretch the other leg, then both reach for the ground
        const g=this.gz(p[0],p[1],p[2]),vz=v[2],hh=Math.max(p[2]-g,0),tl=(vz+Math.sqrt(vz*vz+2*T.gravity*hh))/T.gravity,ld_=sm((.24-tl)/.2)*(vz<0?1:0),op=sm(this.tAir/.10),fwd=mix(.35,1,run)*(this.back?-.6:1),dj=D?1.45:this.jk=='dashjump'?1.25:1;
        for(const q of'lr'){const f=F[q],s=q=='l'?1:-1,A=q==this.lead,go_=D?0:sm(this.tAir/.75),o=A?[mix(30,17,go_)*fwd*dj,mix(-34,-58,go_)]:[mix(-36,6,go_)*fwd*dj,mix(-50,-40,go_)],e=[mix(o[0],A?20*fwd+4:-6,ld_),mix(D?(A?-38:-44):o[1],-71,ld_)],w=8.5,tx=dir[0]*e[0]+pl[0]*s*w+pf[0]*6,ty=dir[1]*e[0]+pl[1]*s*w+pf[1]*6,tz=this.pz.x[0]+e[1],k=1-Math.exp(-dt*mix(20,26,ld_)*op),rel=[f.p[0]-p[0],f.p[1]-p[1],f.p[2]-p[2]];if(this.pp){rel[0]=f.p[0]-this.pp[0];rel[1]=f.p[1]-this.pp[1];rel[2]=f.p[2]-this.pp[2]}f.p=[p[0]+mix(rel[0],tx,k),p[1]+mix(rel[1],ty,k),p[2]+Math.max(mix(rel[2],tz,k),g-p[2])];f.pit+=((A?18:62)*(1-ld_)-f.pit)*k;f.yaw+=wrap(this.pelYaw+s*4-f.yaw)*k;f.plant=false;f.sw=null}}}
    this.pp=p.slice();
    // ---- hips and chest
    const br=Math.sin(this.t*2.1),c2=Math.cos(2*Math.PI*this.ph),s2=Math.sin(2*Math.PI*this.ph),sg=this.back?-1:1;spring(this.drop,[0],15,.55,dt);this.drop.x[0]=cl(this.drop.x[0],-24,9);const crouch=D?mix(17,9,sm((D.t-.4)/.2)):mix(6.5,6+sl*.10,mv_),pzT=74.5-crouch;spring(this.pz,[pzT],D?24:16,.9,dt);this.off*=Math.exp(-dt*14);
    const pel=[p[0]+ld[0]*Math.sin(sl*D2)*24+(mv_<.5?(1-mv_)*pl[0]*1.2*Math.sin(this.t*1.05):0),p[1]+ld[1]*Math.sin(sl*D2)*24,p[2]+this.off+this.pz.x[0]+bob+this.drop.x[0]+(1-mv_)*br*.45];
    let lo=1e9;for(const q of'lr'){const f=F[q];if(!f.plant)continue;const Rf=mm(RZ(f.yaw),RX(f.pit)),an=sub([f.p[0],f.p[1],f.p[2]+this.B.h('ball_'+q)[2]],mv(Rf,sub(this.B.h('ball_'+q),this.B.h('foot_'+q)))),hx=pel[0]+pl[0]*(q=='l'?7.7:-7.7)-an[0],hy=pel[1]+pl[1]*(q=='l'?7.7:-7.7)-an[1],mx=(this.B.l1[q]+this.B.l2[q])*.992;lo=Math.min(lo,an[2]+Math.sqrt(Math.max(mx*mx-hx*hx-hy*hy,900))+1.2)}pel[2]=Math.min(pel[2],lo);
    // what the skill asks from the chest: lean, tip, turn
    let tw=[0,0,0],aw=0,al_=0,act=null;const kf=(t,K)=>{let i=0;while(i<K.length-1&&t>K[i+1][0])i++;const a=K[i],b=K[Math.min(i+1,K.length-1)],u=b===a?0:cl((t-a[0])/(b[0]-a[0]),0,1);return[a[1],b[1],b[2]?u*u:sm(u)]};
    if(ac){const t=ac.t,SK={toss:{rel:.17,arm:[[0,0],[.085,A5([-.5,-.85,-.55],[-.3,.2,-1],16,-45,12)],[.13,A5([-.38,.05,-1],[-.35,-1,-.1],12,-55,14),1],[.175,A5([-.24,1,.18],[-.5,0,-1],10,-60,-16)],[.27,A5([-.2,.95,.55],[-.5,0,-1],22,-40,-10)],[.52,0]],tw:[[0,[0,0,0]],[.085,[4,-3,-26]],[.18,[12,2,20]],[.3,[9,1,16]],[.52,[0,0,0]]],cu:t<.16?PINCH:t<.34?OPEN:REST},
        flick:{rel:.15,arm:[[0,0],[.10,A5([-.95,.35,.10],[-.3,-.4,-1],122,35,-26)],[.16,A5([-.50,1,.26],[-.5,-.1,-1],20,50,30),1],[.27,A5([-.5,1,.24],[-.5,-.1,-1],26,50,22)],[.46,0]],tw:[[0,[0,0,0]],[.10,[-2,-3,-24]],[.17,[10,-3,18]],[.28,[7,-2,13]],[.46,[0,0,0]]],cu:t<.145?FLK:t<.32?FLK2:REST},
        duel:{rel:.17,arm:[[0,0],[.10,A5([-.9,-.3,-.2],[-.4,-.6,-.6],118,40,0)],[.175,A5([-.30,1,.08],[-.7,0,-.7],6,75,0),1],[.42,A5([-.30,1,.08],[-.7,0,-.7],8,75,0)],[.66,0]],tw:[[0,[0,0,0]],[.10,[-2,-4,-32]],[.18,[12,0,28]],[.42,[10,0,25]],[.66,[0,0,0]]],cu:t<.5?FIST:REST}}[ac.k];act=SK;const a=kf(t,SK.arm);ac.a=a;const b=kf(t,SK.tw);tw=mixv(b[0],b[1],b[2]);if(!ac.done&&t>=SK.rel){ac.done=true;this.emit(ac.k)}if(t>=LEN[ac.k])this.act=null}
    const free=(1-fw)*(ac?.25:1),chY=aim+hipOff*.34*free*(D?1.3:1)+str*c2*sg*mix(4,13,run)*free+tw[2]-fw*56,chL=mix(3,7,run)+(D?(this.back?16:8):0)+tw[0]+(1-mv_)*br*.7-pit*.45-(!this.ground?cl(v[2]*.012,-7,7):0)+(this.back?7*mv_:0),TS=spring(this.twist,[wrap(chY-aim),chL,tw[1]+st*(D?-6:0)],ac||fw>0?42:26,.8,dt);
    const Rp=mm(Sl(.62),eul((D?8:3)+mv_*3,str*s2*sg*3,this.pelYaw-str*c2*sg*mix(4,9,run))),Rc=mm(Sl(.95),eul(TS[1],TS[2],aim+TS[0])),Rh=eul(-pit*.92+2,0,aim+wrap(hipOff*.06)),Raim=mm(RZ(aim),RX(-pit)),toCh=mm(tr(Rc),Raim);
    // ---- arms. Swinging arms live on the chest, busy arms live on the aim
    const arm={};for(const q of'lr'){const s=q=='l'?1:-1,sw=-s*c2*sg*str,amp=mix(22,q=='l'?34:46,run),an=mix(4,6,run)+amp*sw,idle=q=='l'?A5([.3,.6,-.95],[.9,-.7,-.1],78,5,0):A5([-.4,.05,-1],[-.6,-1,0],66,15,8),go=A5([s*mix(.26,.36,run),Math.sin(an*D2),-Math.cos(an*D2)],[s*.45,-1,0],mix(28,84,run)+mix(12,24,run)*sw+(q=='l'?14:0),q=='l'?5:12,4);let t=idle.map((x,k)=>mix(x,go[k],mv_*(q=='l'?mix(.55,1,run):1)));
      if(D){const e=sm(D.t/.06)*sm((T.dashTime-D.t)/.16),fw_=q=='l'?A5([.42,.8,-.45],[.9,-.3,-.6],74,10,0):A5([-.55,-.95,-.35],[-.5,-.3,-.9],24,20,-8),bk=A5([s*.55,.85,-.15],[s,-.2,-.6],40,15,-12),out=s*st<0?A5([s*1,-.35,-.1],[s*.2,-.4,-1],26,20,-14):A5([s*.35,.75,-.55],[s*.9,-.4,-.4],82,10,0);let d=ct>0?fw_:bk;d=d.map((x,k)=>mix(x,out[k],Math.abs(st)));t=t.map((x,k)=>mix(x,d[k],e))}
      else if(!this.ground){const up=cl(v[2]/500,-1,1),lead=(q!=this.lead)?1:0,a=lead?A5([s*.5,.8,-.35+up*.2],[s*.6,-.4,-.8],58,10,0):A5([s*.95,-.45,.05-up*.35],[s*.2,-.5,-1],34,15,-8);const fl_=sm(this.tAir/.75)*.5*(D?0:1);a[1]=mix(a[1],lead?-.1:.35,fl_);a[2]=mix(a[2],lead?-.5:.1,fl_);t=t.map((x,k)=>mix(x,a[k],sm(this.tAir/.12)*.9))}
      t.splice(0,3,...nz(t.slice(0,3)));t.splice(3,3,...nz(t.slice(3,6)));let x=spring(this.arm[q],t,q=='l'?21:19,.68,dt).slice();
      const aimed=(P,k)=>{const d=wv(mv(toCh,wv(P.slice(0,3)))),b=wv(mv(toCh,wv(P.slice(3,6))));return[...d,...b,P[6],P[7],P[8]]};
      if(ac&&q=='r'&&ac.a){const A=ac.a[0]?aimed(ac.a[0]):x,B=ac.a[1]?aimed(ac.a[1]):x;x=A.map((z,k)=>mix(z,B[k],ac.a[2]))}
      if(fw>0){const SL=[...G.KID_SL],SR=[...G.KID_SR];let g;if(q=='l')g=SL;else{const t=this.fireT,back=SR.map((z,k)=>z);const pop=A5([SR[0]-.3,SR[1]-.35,SR[2]],SR.slice(3,6),SR[6]-14,SR[7],SR[8]),nock=A5([-.15,1,-.02],[-1,-.1,-.7],88,60,0);g=t<.05?back.map((z,k)=>mix(z,pop[k],t/.05)):t<.13?pop:t<.27?pop.map((z,k)=>mix(z,nock[k],sm((t-.13)/.14))):t<.46?nock.map((z,k)=>mix(z,back[k],sm((t-.27)/.19))):back;this.draw=t<.02||t>=.27?(t>=.46||t<.02?1:sm((t-.27)/.19)):0}
        const lift=rot([1,0,0],0),Rs=mm(RZ(aim-56),I),base=mm(tr(Rc),mm(Raim,mm(RZ(-aim),Rs))),d=wv(mv(base,wv(g.slice(0,3)))),b=wv(mv(base,wv(g.slice(3,6))));g=[...d,...b,g[6],g[7],g[8]];x=x.map((z,k)=>mix(z,g[k],fw))}
      let cu=q=='l'?GRIP:ac?act.cu:fw>.3?(this.fireT<.16?OPEN:PINCH):D||!this.ground?OPEN:run>.6?[.45,.5,.55,.6,.3,.2]:REST;const kc=1-Math.exp(-dt*(ac||fw>.3?60:14));this.cu[q]=this.cu[q].map((c,k)=>c+(cu[k]-c)*kc);const Q=fr(x.slice(0,3),x.slice(3,6)),U0=this.U&&this.U[q]||Q,an_=angOf(mm(tr(U0),Q)),cap=(ac||fw>0?2100:1300)*dt,Un=an_>cap?slerp(U0,Q,cap/an_):Q;(this.U=this.U||{})[q]=Un;arm[q]={d:[Un[0],Un[3],Un[6]],bow:[Un[1],Un[4],Un[7]],fl:x[6],pr:x[7],wr:x[8],cu:this.cu[q],sh:(q=='r'&&(ac||fw>.2)?5:0)+(1-mv_)*br*.8}}
    const leg={};for(const q of'lr'){const f=F[q];leg[q]={ball:[f.p[0],f.p[1],f.p[2]],gz:this.gz(f.p[0],f.p[1],p[2]),pit:f.pit,yaw:f.yaw,kn:this.pelYaw+cl(wrap(f.yaw-this.pelYaw)*.7,-35,35)+(q=='l'?4:-4)}}
    this.pose={pel,Rp,Rc,Rh,arm,leg};this.B.dt=dt;this.B.solve(this.pose);this.info={sp,ta,sl,run,D:!!D,duty}}
  update(i,dt){dt=Math.min(dt,.05);for(const k of['toss','flick','duel'])if(i[k])this.cast(k);const n=Math.max(1,Math.ceil(dt/.009));for(let k=0;k<n;k++)this.move(k?Object.assign({},i,{jump:false,dash:false}):i,dt/n);this.animate(i,dt)}
  pinch(q='r'){const B=this.B,t=(a,b,k)=>add(B.P[a],mv(B.R[a],mul(nz(sub(B.h(a),B.h(b))),k)));return mul(add(t('index_03_'+q,'index_02_'+q,1.4),t('thumb_03_'+q,'thumb_02_'+q,1.6)),.5)}
}
// ---- skin: bones bend the surface. Arm turns are spread along the arm in 32 slices
class Skin{
  constructor(K){const dec=(s,A)=>{const b=typeof atob=='function'?Uint8Array.from(atob(s),c=>c.charCodeAt(0)):new Uint8Array(Buffer.from(s,'base64'));return new A(b.buffer,b.byteOffset,b.byteLength/A.BYTES_PER_ELEMENT)};this.K=K;const n=this.n=K.n,V=dec(K.V,Int16Array);this.V=Float32Array.from(V,x=>x/100);this.T=dec(K.T,Uint16Array);this.C=dec(K.C,Uint8Array);const bi=dec(K.bi,Uint8Array),bw=dec(K.bw,Uint8Array);this.bic=Float32Array.from(dec(K.bic,Int16Array),x=>x/1000);this.sp=['upperarm_l','lowerarm_l','upperarm_r','lowerarm_r'];const sg=this.sp.map(p=>dec(K.seg[p],Uint8Array)),ix=this.sp.map(p=>K.names.indexOf(p)),nb=this.nb=K.names.length;this.M=new Float32Array((nb+128)*12);
    const st=new Uint32Array(n+1),mi=[],w=[];for(let i=0;i<n;i++){let s=0;for(let k=0;k<4;k++)s+=bw[i*4+k];for(let k=0;k<4;k++){if(!bw[i*4+k])continue;const b=bi[i*4+k],j=ix.indexOf(b);mi.push(j<0?b:nb+j*32+Math.min(31,Math.round(sg[j][i]/255*31)));w.push(bw[i*4+k]/s)}st[i+1]=mi.length}this.st=st;this.mi=Uint16Array.from(mi);this.w=Float32Array.from(w);
    const N=this.N=new Float32Array(n*3),v=this.V,T=this.T;for(let t=0;t<T.length;t+=3){const a=T[t]*3,b=T[t+1]*3,c=T[t+2]*3,x1=v[b]-v[a],y1=v[b+1]-v[a+1],z1=v[b+2]-v[a+2],x2=v[c]-v[a],y2=v[c+1]-v[a+1],z2=v[c+2]-v[a+2],nx=y1*z2-z1*y2,ny=z1*x2-x1*z2,nz_=x1*y2-y1*x2;for(const q of[a,b,c]){N[q]+=nx;N[q+1]+=ny;N[q+2]+=nz_}}for(let i=0;i<n*3;i+=3){const l=Math.hypot(N[i],N[i+1],N[i+2])||1;N[i]/=l;N[i+1]/=l;N[i+2]/=l}this.pos=new Float32Array(n*3);this.nor=new Float32Array(n*3)}
  set(j,m,h,p){const M=this.M,o=j*12;for(let r=0;r<3;r++){M[o+r*4]=m[r*3];M[o+r*4+1]=m[r*3+1];M[o+r*4+2]=m[r*3+2];M[o+r*4+3]=p[r]-(m[r*3]*h[0]+m[r*3+1]*h[1]+m[r*3+2]*h[2])}}
  run(B){const K=this.K;K.names.forEach((b,i)=>this.set(i,B.R[b],K.H[i],B.P[b]));this.sp.forEach((b,j)=>{const q=b[b.length-1],a=B.A[q],[Gm,E,tw]=B.TW[q],h=B.h(b),p=B.P[b];if(b[0]=='u'){const ch=B.R['clavicle_'+q],S=mm(swing(mv(ch,a.u),mv(Gm,a.u)),ch),Q=mm(tr(S),Gm),an=Math.atan2(((Q[7]-Q[5])*a.u[0]+(Q[2]-Q[6])*a.u[1]+(Q[3]-Q[1])*a.u[2])/2,(Q[0]+Q[4]+Q[8]-1)/2)/D2;for(let k=0;k<32;k++)this.set(this.nb+j*32+k,mm(S,rot(a.u,an*cl(k/31*1.15,0,1))),h,p)}else for(let k=0;k<32;k++)this.set(this.nb+j*32+k,mm(E,rot(a.f,tw*cl((k/31-.12)/.88,0,1))),h,p)});
    const kl=.38*cl((angv(mv(B.TW.l[0],B.A.l.u),mv(B.TW.l[1],B.A.l.f))-30)/90,0,1),kr=.38*cl((angv(mv(B.TW.r[0],B.A.r.u),mv(B.TW.r[1],B.A.r.f))-30)/90,0,1),{V,N,M,st,mi,w,pos,nor,bic,nb}=this;
    for(let i=0,j=0;i<this.n;i++,j+=3){const vx=V[j],vy=V[j+1],vz=V[j+2],nx=N[j],ny=N[j+1],nz_=N[j+2];let x=0,y=0,z=0,a=0,b=0,c=0;for(let k=st[i];k<st[i+1];k++){const m=mi[k],o=m*12,g=w[k];let X=vx,Y=vy,Z=vz;if(m>=nb){const s=(m-nb)>>5;if(s==0||s==2){const f=s?kr:kl;X+=bic[j]*f;Y+=bic[j+1]*f;Z+=bic[j+2]*f}}x+=g*(M[o]*X+M[o+1]*Y+M[o+2]*Z+M[o+3]);y+=g*(M[o+4]*X+M[o+5]*Y+M[o+6]*Z+M[o+7]);z+=g*(M[o+8]*X+M[o+9]*Y+M[o+10]*Z+M[o+11]);a+=g*(M[o]*nx+M[o+1]*ny+M[o+2]*nz_);b+=g*(M[o+4]*nx+M[o+5]*ny+M[o+6]*nz_);c+=g*(M[o+8]*nx+M[o+9]*ny+M[o+10]*nz_)}pos[j]=x;pos[j+1]=y;pos[j+2]=z;nor[j]=a;nor[j+1]=b;nor[j+2]=c}}
}
G.KID_SL=A5([-.1374,.9553,.2619],[1,0,-.5],3,8,0);G.KID_SR=A5([-.9461,-.1342,.2946],[-1,-.5,.12],140,70,0);
Object.assign(G,{KidPlayer:Player,KidSkin:Skin,KidTune:TUNE,KidMath:{add,sub,mul,mv,mm,tr,nz,len,cross,rot,mix,sm,cl,wrap,D2,U,dot}});
})(typeof window!='undefined'?window:globalThis);
