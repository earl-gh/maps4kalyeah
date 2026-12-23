// The gray kid: movement in the style of Deadlock, and a body that reacts to it. No recorded motion is played.
// Lengths are cm, z is up, forward at yaw 0 is -y. U turns Deadlock units into cm for a 136 cm kid.
(function(G){
const U=136/72,D2=Math.PI/180;
const TUNE={crouch:.5,run:268*U,sprint:63*U,accel:10,minAccel:400*U,friction:4,stopSpeed:100*U,gravity:800*U,jump:300*U,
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
const logv=m=>{const a=angOf(m)*D2,v=[m[7]-m[5],m[2]-m[6],m[3]-m[1]],l=len(v);return l<1e-9?[0,0,0]:mul(v,a/l)};
// both springs know how fast the target moves, so a body part keeps the beat and does not trail behind it. A jump of the target is not speed
const fspring=(s,T,w,z,dt)=>{const n=3,h=dt/n,o=s.T||T,vt=T.map((x,i)=>{const d=(x-o[i])/dt;return Math.abs(d)>1100?0:d});s.T=T.slice();for(let k=0;k<n;k++)for(let i=0;i<T.length;i++){s.v[i]+=(w*w*(T[i]-s.x[i])+2*z*w*(vt[i]-s.v[i]))*h;s.x[i]+=s.v[i]*h}return s.x};
const rspring=(q,T,w,z,dt,ff)=>{const n=3,h=dt/n;let wt=[0,0,0];if(ff){if(q.T){wt=mul(logv(mm(T,tr(q.T))),1/dt);if(len(wt)>45)wt=[0,0,0]}q.T=T}for(let k=0;k<n;k++){const e=logv(mm(T,tr(q.R)));for(let i=0;i<3;i++)q.w[i]+=(w*w*e[i]+2*z*w*(wt[i]-q.w[i]))*h;const a=len(q.w)*h;if(a>1e-7)q.R=mm(rot(q.w,a/D2),q.R)}return q.R};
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
    const x=(l1*l1-l2*l2+D*D)/(2*D),y=Math.sqrt(Math.max(l1*l1-x*x,0)),u=nz(v),k=this.pole(q,u,nz(cross(u,[Math.cos(g.kn*D2),Math.sin(g.kn*D2),0]))),kp=add(add(hp,mul(u,x)),mul(k,y)),fw=[0,-1,0],sd=cross(k,u),td=sub(kp,hp),cd=sub(an,kp);this.kid('thigh_'+q,mm(fr(td,cross(td,sd)),tr(fr(sub(hc,ht),fw))));this.kid('calf_'+q,mm(fr(cd,cross(cd,sd)),tr(fr(sub(hf,hc),fw))));this.kid('foot_'+q,Rf);this.kid('ball_'+q,mm(Rz,RX(mix(Math.max(g.pit-50,0),g.pit*.7,sm((g.ball[2]-g.gz)/9)))))}
}
// ---- the player
const GD_=(d,b,...a)=>{const n=v=>{const l=Math.hypot(...v);return v.map(x=>x/l)};return[...n(d),...n(b),...a]},GD={l:GD_([.26,.62,-.80],[.75,-.45,-.65],96,8,0),r:GD_([-.44,.12,-.95],[-.75,-.8,-.25],104,14,4)};
const REST=[.22,.28,.36,.42,.15,.4],GRIP=[.62,.66,.7,.74,.75,0],PINCH=[.5,.55,.85,.92,.62,0],OPEN=[.02,.05,.1,.15,.05,.9],FLK=[.12,.86,.35,.42,.72,.2],FLK2=[.1,.02,.25,.35,.15,.4],FIST=[1,1,1,1,.95,0];
const A5=(d,bow,fl,pr,wr)=>[...nz(d),...nz(bow),fl,pr,wr];
class Player{
  constructor(K,world){this.T=TUNE;this.B=new Body(K);this.world=world||[];this.events=[];this.reset()}
  reset(){this.p=[0,0,0];this.v=[0,0,0];this.ground=true;this.stam=TUNE.stamina;this.dash=null;this.airJ=1;this.airD=1;this.tAir=0;this.tMove=0;this.tCalm=9;this.jbuf=0;this.dbuf=0;this.t=0;this.pelYaw=-10;this.pelV=0;this.back=false;this.ph=0;this.gait=0;this.lean=spr([0,0]);this.hipY=spr([-14]);this.acc=[0,0];this.drop=spr([0]);this.pz=spr([70]);this.twist=spr([0,0,0]);this.act=null;this.w=0;this.fireT=9;this.fireW=0;this.pe=0;this.cad=1.5;this.hit=0;this.rg=0;this.actE=0;this.soon=0;this.lat=0;this.hop=null;this.yaw0=null;this.ldir=[0,-1];this.pv=null;this.airE=spr([0]);this.mvE=spr([0]);this.dE=spr([0]);this.cE=spr([0]);this.ce=0;this.cro=false;this.ds=0;this.brk=0;this.pose=null;this.idleYaw=-10;this.lead='l';this.off=0;
    const I_=GD;this.arm={};for(const q of'lr'){const a=I_[q];this.arm[q]={R:fr(a.slice(0,3),a.slice(3,6)),w:[0,0,0],s:spr(a.slice(6))}}this.cu={l:GRIP.slice(),r:REST.slice()};
    this.foot={l:{p:[13,-12,0],pit:spr([0]),yaw:spr([2])},r:{p:[-13,13,0],pit:spr([5]),yaw:spr([-46])}};for(const q of'lr')Object.assign(this.foot[q],{v:[0,0,0],mode:'plant',tg:null})}
  emit(k,o){this.events.push(Object.assign({k},o||{}))}
  gz(x,y,z){let g=0;for(const b of this.world)if(x>b[0]&&x<b[1]&&y>b[2]&&y<b[3]&&b[4]<=z+TUNE.step)g=Math.max(g,b[4]);return g}
  // input: mx (right), my (forward), yaw, pitch, jump, dash, toss, flick, duel (true on the press), fire (held)
  move(i,dt){const T=TUNE,v=this.v,p=this.p;if(this.yaw0!=null&&this.ground&&!this.dash){const q=(i.yaw-this.yaw0)*D2,c=Math.cos(q),s_=Math.sin(q),x=v[0];v[0]=c*x-s_*v[1];v[1]=s_*x+c*v[1]}this.yaw0=i.yaw;if(this.hop){const h=this.hop;h.t+=dt;const k=cl(h.t/h.T,0,1),e=sm(k);for(const j of[0,1])p[j]=mix(h.a[j],h.b[j],e);p[2]=mix(h.a[2],h.b[2],e)+Math.sin(Math.PI*k)*h.up;this.ground=false;this.tAir+=dt;v[2]=-200*(k>.5?1:-1);if(k>=1){this.hop=null;v[2]=-120;p[2]=h.b[2]+.5}return}
    const y=i.yaw*D2,f=[Math.sin(y),-Math.cos(y)],r=[-Math.cos(y),-Math.sin(y)];let ix=i.mx,iy=i.my;if(Math.abs(ix)>Math.abs(iy))iy=0;else ix=0;let wx=f[0]*iy+r[0]*ix,wy=f[1]*iy+r[1]*ix,wl=Math.hypot(wx,wy);if(wl>1){wx/=wl;wy/=wl;wl=1}
    this.cro=!!i.crouch&&this.ground&&!this.dash;this.jbuf=i.jump?T.buffer:this.jbuf-dt;this.dbuf=i.dash?T.buffer:this.dbuf-dt;this.tCalm=(this.act||i.fire)?0:this.tCalm+dt;this.tMove=wl>.6&&this.ground?this.tMove+dt:(this.ground?0:this.tMove);this.stam=Math.min(T.stamina,this.stam+dt/T.regen);if(!this.ground)this.tAir+=dt;
    if(this.ground&&(i.crouch||this.ce>.3))this.dbuf=0;
    if(this.dbuf>0&&!this.dash&&this.stam>=1&&(this.ground||this.airD>0)){let d=wl>.1?[wx/wl,wy/wl]:f.slice();this.dash={t:0,d,air:!this.ground};if(!this.ground)this.airD--;this.stam--;this.dbuf=0;this.emit('dash');this.startDash()}
    const D=this.dash;
    if(D){D.t+=dt;const L=D.air?T.airDashTime:T.dashTime,n_=D.t/L,s=(D.air?T.airDashSpeed*1.02*sm(n_/.07):T.dashSpeed*1.043*(1.26*sm(n_/.09)-.68*sm((n_-.28)/.72)));v[0]=D.d[0]*s;v[1]=D.d[1]*s;if(D.air)v[2]=0;
      if(!D.air&&D.t>=T.djOpen&&D.t<=T.djClose&&this.jbuf>0&&this.stam>=1){this.stam--;v[0]=D.d[0]*T.djSpeed;v[1]=D.d[1]*T.djSpeed;v[2]=T.djUp;this.dash=null;this.jbuf=0;this.leave('dashjump')}
      else if(!D.air&&D.t<T.djOpen&&this.jbuf>0)this.jbuf=T.buffer;         // an early press waits for the window
      else if(D.t>=L){this.dash=null;const e=D.air?T.run*1.25:T.run*1.32;v[0]=D.d[0]*e;v[1]=D.d[1]*e;if(this.ground)this.regait(.10)}}
    else{const calm=this.tCalm>1.5?sm((this.tMove-.8)/1.2):0,want=(this.cro?T.run*T.crouch:T.run+T.sprint*calm)*wl;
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
  leave(k){this.ground=false;this.tAir=0;this.emit(k);const F=this.foot;this.lead=F.l.plant&&!F.r.plant?'r':!F.l.plant?'l':(this.lead=='l'?'r':'l');this.jk=k}
  land(vz){this.emit('land',{v:vz});this.hit=cl(vz*.036,6,21);this.regait(.05)}
  // the leading foot comes down in a moment, the other one follows
  regait(d){const l=this.lead=='l'?0:.5,old=this.ph;this.ph=((1-d*this.cad)+(l?.5:0))%1;this.pe+=wrap((old-this.ph)*360)/360;this.pe=wrap(this.pe*360)/360;for(const q of'lr'){const f=this.foot[q];f.mode='free'}this.gait=0;this.soon=d}
  startDash(){const F=this.foot,d=this.dash.d,a=dot([...d,0],F.l.p),b=dot([...d,0],F.r.p);this.dA=a>b?'l':'r';for(const q of'lr')F[q].mode='free'}
  cast(k){if(this.act&&this.act.t<.22&&this.act.k!=k){this.cbuf=[k,.25];return}if(this.act&&this.act.k==k&&this.act.t<.3)return;this.act={k,t:0,done:false}}
  get plantL(){return this.foot.l.mode=='plant'}
  home(q){const y=this.hipY.x[0]*D2,f=[Math.sin(y),-Math.cos(y)],l=[Math.cos(y),Math.sin(y)],e=this.actE,c=this.ce||0,a=q=='l'?[mix(17,20,c)+17*sm(e*1.6),mix(13,15,c),14]:[mix(-17,-20,c),mix(-13,-15,c),-34];return{x:this.p[0]+f[0]*a[0]+l[0]*a[1],y:this.p[1]+f[1]*a[0]+l[1]*a[1],yaw:this.hipY.x[0]+a[2]}}
  // every foot move starts with the place and the speed the foot already has
  begin(q,mode,o){const f=this.foot[q],v=this.vv;f.mode=mode;f.r0=sub(f.p,this.q0);f.m0=sub(f.v,this.rv);f.w0=f.p.slice();f.wv=f.v.slice();Object.assign(f,{t:this.dt,tg:null},o||{})}
  animate(i,dt){const T=TUNE,p=this.p,F=this.foot,D=this.dash,H=(k,a,ma,b,mb)=>{const k2=k*k,k3=k2*k;return(2*k3-3*k2+1)*a+(k3-2*k2+k)*ma+(3*k2-2*k3)*b+(k3-k2)*mb};this.t+=dt;
    let v=this.hop?[(this.hop.b[0]-this.hop.a[0])/this.hop.T,(this.hop.b[1]-this.hop.a[1])/this.hop.T,0]:this.v.slice();{const s=Math.hypot(v[0],v[1]);if(s>1250){v[0]*=1250/s;v[1]*=1250/s}}this.vv=v;const p0=this.pp||p.slice(),rv=[(p[0]-p0[0])/dt,(p[1]-p0[1])/dt,(p[2]-p0[2])/dt];this.pp=p.slice();this.q0=p0;this.rv=rv;this.dt=dt;
    const sp=Math.hypot(v[0],v[1]);if(sp>12)this.ldir=[v[0]/sp,v[1]/sp];const dir=this.ldir,wl=this.wish?this.wish[2]:0,aim=i.yaw,pit=i.pitch,run=sm((sp-150)/330);
    const mvE=spring(this.mvE,[sm(sp/130)],16,1,dt)[0],air=spring(this.airE,[this.ground?0:1],20,1,dt)[0],dE=spring(this.dE,[D?1:0],D?30:13,1,dt)[0];const ce=this.ce=cl(spring(this.cE,[this.cro?1:0],19,.9,dt)[0],0,1.05);this.rg+=(run*(1-ce*.75)-this.rg)*(1-Math.exp(-dt*11));const rg=this.rg;
    const ta=wrap(Math.atan2(dir[0],-dir[1])/D2-aim);if(sp>60)this.back=Math.abs(ta)>(this.back?92:112);const ct=Math.cos(ta*D2),st=Math.sin(ta*D2),hipOff=(this.back?wrap(ta-180)*.6:cl(ta,-80,80)*.80)*sm(sp/110);
    if(this.cbuf){this.cbuf[1]-=dt;if(this.cbuf[1]<=0)this.cbuf=null;else if(!this.act||this.act.t>=.22){const k=this.cbuf[0];this.cbuf=null;this.cast(k)}}
    if(this.act)this.act.t+=dt;const ac=this.act,LEN={toss:.50,flick:.46,duel:.60};this.fireW=cl(this.fireW+(i.fire&&!ac?dt/.10:-dt/.20),0,1);this.fireT+=dt;const fw=sm(this.fireW);if(i.fire&&!ac&&this.fireW>=1&&this.fireT>.5){this.fireT=0;this.emit('shoot')}
    this.actE+=((ac&&ac.t<LEN[ac.k]*.7?1:0)-this.actE)*(1-Math.exp(-dt*(ac?20:9)));const still=(1-mvE)*(1-air),en=this.actE*still;
    // hips: turn to the travel, wait while the kid stands
    let yT;if(sp>60||!this.ground)yT=aim+hipOff-fw*24*(1-dE);else{const df=wrap(aim-30-fw*8-this.idleYaw);if(Math.abs(df)>40||((ac||fw>.5)&&Math.abs(df)>16))this.idleYaw=aim-30-fw*8;yT=this.idleYaw}if(sp>60||!this.ground)this.idleYaw=aim-30;
    this.hipY.x[0]=aim+wrap(this.hipY.x[0]-aim);spring(this.hipY,[aim+wrap(yT-aim)],D?20:14,.9,dt);const hy=this.hipY.x[0];this.pelYaw=hy;
    // slant: held by speed, thrown by speeding up and braking
    const pv=this.pv||v;for(const k of[0,1])this.acc[k]+=(cl((v[k]-pv[k])/dt,-5200,5200)-this.acc[k])*(1-Math.exp(-dt/.05));this.pv=v;const n=D?D.t/(D.air?T.airDashTime:T.dashTime):0;const brk=this.brk=(this.brk||0)+((this.ground&&!D&&wl<.1?sm((sp-60)/260):0)-(this.brk||0))*(1-Math.exp(-dt*(wl<.1&&sp>60?18:7)));let base=7*sm(sp/200)+19*run+4*sm((sp-T.run)/T.sprint);if(D)base=mix(38,25,sm((n-.45)/.5))*(this.back?.42:1-.22*Math.abs(st));else if(this.back)base*=.22;if(!this.ground&&!D)base*=.8;const ka=this.ground&&!D?.0050:0;let ax=this.acc[0]*ka,ay=this.acc[1]*ka;
    const L=spring(this.lean,[dir[0]*base+ax,dir[1]*base+ay],D?17:11,.80,dt),sl=Math.hypot(L[0],L[1]),ld=sl>.01?[L[0]/sl,L[1]/sl]:[0,-1],axis=[-ld[1],ld[0],0],Sl=k=>sl>.01?rot(axis,sl*k):I;
    // ---- feet
    const y=hy*D2,pf=[Math.sin(y),-Math.cos(y)],pl=[Math.cos(y),Math.sin(y)],duty=mix(mix(.60,.30,rg),.50,ce),cad=mix(mix(1.05+sp/330*.5,2.40,rg)*(this.back?1+.22*rg:1),1.25+sp/330*.95,ce);this.cad=cad;const Tsw=(1-duty)/cad,trav=Math.min(sp*duty/cad,74),moving=this.ground&&!D&&!this.hop&&(wl>.1?(this.gait||sp>35):sp>170);
    this.pe*=Math.exp(-dt*11);let foot;const gz=f=>this.gz(f.p[0],f.p[1],p[2]),wd=mix(8,4,rg);
    if(moving){if(!this.gait){this.gait=1;if(!this.soon){const a=dot([...dir,0],sub(F.l.p,p)),b=dot([...dir,0],sub(F.r.p,p)),old=this.ph;this.ph=a<b?duty+.01:(duty+.51)%1;this.pe=wrap((this.pe+old-this.ph)*360)/360}this.soon=0;this.g0=1}
      this.ph=(this.ph+dt*cad)%1;this.flow=1}else{if(this.gait){this.gait=0;for(const q of'lr')if(F[q].mode!='plant')F[q].mode='free'}}
    for(const q of'lr'){const f=F[q],s=q=='l'?1:-1,old=f.p.slice();let pT=0,yaT=hy+s*mix(8,3,rg);f.t=(f.t||0)+dt;
      if(moving){const ds=dt*cad/(1-duty),ph=(this.ph+(q=='l'?0:.5))%1,far=Math.hypot(f.p[0]-p[0],f.p[1]-p[1])>53;if(ph>=duty)f.early=false;
        if(f.mode=='plant'&&(ph>=duty||far)){this.begin(q,'swing');f.u0=ph>=duty?(ph-duty)/(1-duty)-ds:0;f.early=ph<duty}else if(f.mode!='plant'&&f.mode!='swing'){this.begin(q,'swing');f.u0=ph>=duty?Math.min((ph-duty)/(1-duty),.9)-ds:0;f.early=ph<duty}
        if(f.mode=='swing'){const u=ph<duty?(f.early?0:1):(ph-duty)/(1-duty),k=cl((u-f.u0)/(1-f.u0),0,1),Tr=Tsw*(1-f.u0),fr_=mix(.50,.44,rg)*trav,tT=[dir[0]*fr_+pl[0]*s*wd+pf[0]*5,dir[1]*fr_+pl[1]*s*wd+pf[1]*5];f.tg=f.tg||spr(tT);const tg=spring(f.tg,tT,30,1,dt);
          if(f.early){const e=1-Math.exp(-f.t*9);for(const j of[0,1])f.p[j]=p[j]+f.r0[j]*(1-.35*e)+f.m0[j]*f.t*Math.exp(-f.t*16);f.p[2]=p[2]+f.r0[2]*(1-e)+8*sm(f.t/.12);if(ph>=duty){f.v=mul(sub(f.p,old),1/dt);this.begin(q,'swing');f.r0=sub(f.p,p);f.u0=(ph-duty)/(1-duty);f.early=false}}
          else{for(const j of[0,1])f.p[j]=p[j]+H(k,f.r0[j],cl(f.m0[j]*Tr,-120,120),tg[j],-v[j]*Tr*.55);const Hh=mix(9,D?12:50,rg)*(1-.45*ce)*(this.back?.5:1)*(1-.35*Math.abs(st))*sm(Tr/.2),b=Math.sin(Math.PI*Math.pow(k,.78));f.p[2]=p[2]+H(k,f.r0[2],cl(f.m0[2]*Tr,-60,60),0,0)+Hh*b*b;{const cap=(this.pose?this.pose.pel[2]-p[2]:66)-31,o=f.p[2]-p[2]-cap;f.p[2]=p[2]+cap+(o-Math.sqrt(o*o+30))/2}pT=mix(mix(35,this.back?30:66,rg)*(1-sm((k-.12)/.62)),-9,sm((k-.45)/.4));
            if(u>=1||ph<duty){f.mode='plant';f.p[2]=gz(f);this.lead=q=='l'?'r':'l';this.emit('step',{v:sp,q})}}}
        if(f.mode=='plant'){const u=ph/duty;pT=sm((u-.38)/.62)*mix(36,54,rg);yaT=f.yaw.x[0]+(yaT-f.yaw.x[0])*.25}}
      else if(D||!this.ground||this.hop){// free feet: a dash is one long low step, a jump drives a knee and then opens to land
        if(f.mode!='free'||!f.fr){f.mode='free';f.fr=1}const g=this.gz(p[0],p[1],p[2]);let a,z,w=8,k=D?24:19;
        if(D&&!D.air){const A=q==this.dA,sw=sm((n-.34)/.54),bk=this.back?.62:1;a=(A?mix(34,-40,sw):mix(-54,31,sw))*bk;z=A?mix(7,12,sw):mix(15,6,sw);pT=(A?mix(-4,60,sw):mix(66,-4,sw))*bk;if(n>.5)this.lead=A?(q=='l'?'r':'l'):q}
        else{const vz=v[2]||this.v[2],hh=Math.max(p[2]-g,0),tl=(vz+Math.sqrt(Math.max(vz*vz+2*T.gravity*hh,0)))/T.gravity,ld_=this.hop?0:sm((.26-tl)/.22)*(vz<0?1:0),A=q==this.lead,big=(D?1.3:this.jk=='dashjump'?1.15:1)*mix(.45,1,run)*(this.back?-.6:1),go=D||this.hop?0:sm((this.tAir-.12)/.5);a=mix(A?mix(33,22,go)*big:mix(-44,-6,go)*big,A?17*run+3:-9,ld_);const hipz=this.pz.x[0];z=mix(A?hipz-mix(mix(48,33,run),mix(54,44,run),go):hipz-mix(mix(60,52,run),mix(52,38,run),go),1,ld_);z=Math.max(z,g-p[2]+1);pT=mix(A?14:mix(64,40,go),A?-6:14,ld_)}
        const tT=[dir[0]*a+pl[0]*s*w+pf[0]*4,dir[1]*a+pl[1]*s*w+pf[1]*4,z],rel=sub(old,p0),rel_v=sub(f.v,rv);for(let j=0;j<3;j++){for(let m=0;m<3;m++){rel_v[j]+=(k*k*(tT[j]-rel[j])-1.7*k*rel_v[j])*dt/3;rel[j]+=rel_v[j]*dt/3}f.p[j]=p[j]+rel[j]}const gg=gz(f);if(f.p[2]<gg)f.p[2]=gg}
      else{// standing: a foot steps only when it is out of place
        const h=this.home(q),o=F[q=='l'?'r':'l'],d=Math.hypot(h.x-f.p[0],h.y-f.p[1])+Math.abs(wrap(h.yaw-f.yaw.x[0]))*.28;pT=q=='r'?5:0;yaT=h.yaw;
        if(f.mode=='free'||f.mode=='swing'){this.begin(q,'step');f.dur=q==this.lead?.11:.21;f.h=5}else if(f.mode=='plant'&&o.mode=='plant'&&d>(this.actE>.3?7:9)&&(d>=(this.od||0)-.01||this.actE>.3)){this.begin(q,'step');f.dur=this.actE>.3?.13:.19;f.h=4+Math.min(d*.12,5)}this.od=d;
        if(f.mode=='step'){const k=cl(f.t/f.dur,0,1),hx=[h.x+v[0]*.13,h.y+v[1]*.13];f.tg=f.tg||spr(hx);const tg=spring(f.tg,hx,30,1,dt),b=Math.sin(Math.PI*k),g=this.gz(h.x,h.y,p[2]);for(const j of[0,1])f.p[j]=H(k,f.w0[j],cl(f.wv[j]*f.dur,-70,70),tg[j],0);f.p[2]=H(k,f.w0[2],cl(f.wv[2]*f.dur,-40,40),g,0)+f.h*b*b;pT+=b*b*18;if(k>=1){f.mode='plant';this.emit('step',{v:80,q})}}else yaT=f.yaw.x[0]}
      if(this.ground||f.mode!='free')f.fr=0;f.plant=f.mode=='plant';spring(f.pit,[pT],42,1,dt);f.yaw.x[0]=hy+wrap(f.yaw.x[0]-hy);if(!(f.mode=='plant'&&!moving))spring(f.yaw,[hy+wrap(yaT-hy)],f.mode=='plant'?3:26,1,dt);else f.yaw.v[0]=0;const nv=mul(sub(f.p,old),1/dt);f.v=f.plant?[0,0,0]:nv}
    // ---- the body rides on the step
    const ps=this.ph+this.pe,c2=Math.cos(2*Math.PI*(ps+.04)),s2=Math.sin(2*Math.PI*(ps+.04)),ga=mvE*(1-air)*(1-dE),str=mvE*(1-dE*.85)*(1-air*.8),sg=this.back?-1:1,beat=-Math.cos(4*Math.PI*(ps-duty/2)),bob=beat*mix(mix(1.5,5.4,rg),1.4,ce)*ga;const ls=this.lead=='l'?1:-1,rise=air*(1-dE)*(1-sm((this.tAir-.10)/.22)),coil=air*(1-dE)*sm((this.tAir-.10)/.22)*(this.v[2]>-330?1:1-sm((-this.v[2]-330)/300)),ds=D&&D.air?ls:D?(this.dA=='l'?1:-1)*mix(1,-1,sm((n-.34)/.54)):(this.ds||0),dF=dE*(1-Math.abs(st)*.8)*(this.back?.5:1);this.ds=ds;
    const W1=Math.sin(this.t*1.15),W2=Math.sin(this.t*1.15-.7),W3=Math.sin(this.t*.53+1),idl=still*(1-Math.min(this.actE+fw,1)),br=Math.sin(this.t*2.3);
    this.hit*=Math.exp(-dt*8.5);spring(this.drop,[-this.hit*(1-.5*ce)],20,.72,dt);const cr=D?(D.air?4:mix(this.back?13:20,9,sm((n-.4)/.6))):!this.ground?mix(-1,3,coil):mix(mix(18.5,mix(11,9.5,rg),mvE)+brk*11,mix(37,31,mvE),ce);spring(this.pz,[74.5-cr],D?19:15,.95,dt);this.off*=Math.exp(-dt*14);
    const lat=s2*mix(2.4,1.4,rg)*ga,pel=[p[0]+ld[0]*Math.sin(sl*D2)*25+pl[0]*(lat+idl*1.6*W1)+en*Math.sin(aim*D2)*12,p[1]+ld[1]*Math.sin(sl*D2)*25+pl[1]*(lat+idl*1.6*W1)-en*Math.cos(aim*D2)*12,p[2]+this.off+this.pz.x[0]+bob+this.drop.x[0]+idl*(br*.5-Math.abs(W1)*.9)-en*6];
    // skills: wind up, hit, back. Each key is an arm pose on the aim, or null for the moving arm
    let tw=[0,0,0],SK=null,ka_=null;const kf=(t,K)=>{let i=0;while(i<K.length-1&&t>K[i+1][0])i++;const a=K[i],b=K[Math.min(i+1,K.length-1)];return[a[1],b[1],b===a?0:sm((t-a[0])/(b[0]-a[0]))]};
    if(ac){const t=ac.t,A0=null;SK={toss:{rel:.17,arm:[[0,A0],[.075,A5([-.42,-.9,-.6],[-.4,.1,-1],14,-45,14)],[.115,A5([-.36,0,-1],[-.35,-1,-.1],12,-55,14)],[.16,A5([-.20,1,.12],[-.5,0,-1],10,-60,-18)],[.27,A5([-.16,1,.32],[-.5,0,-1],22,-45,-10)],[.36,A5([-.16,1,.30],[-.5,0,-1],24,-40,-8)],[.361,0]],tw:[[0,[0,0,0]],[.075,[5,-4,-32]],[.16,[14,3,26]],[.28,[10,1,18]],[.50,[0,0,0]]],cu:t<.165?PINCH:t<.34?OPEN:REST},
        flick:{rel:.15,arm:[[0,A0],[.085,A5([-.95,.25,-.05],[-.3,-.5,-1],124,35,-26)],[.14,A5([-.46,1,.10],[-.5,-.1,-1],16,50,30)],[.26,A5([-.46,1,.14],[-.5,-.1,-1],24,50,22)],[.32,A5([-.46,1,.12],[-.5,-.1,-1],26,50,18)],[.321,0]],tw:[[0,[0,0,0]],[.085,[0,-4,-30]],[.15,[13,-3,24]],[.27,[9,-2,16]],[.46,[0,0,0]]],cu:t<.145?FLK:t<.32?FLK2:REST},
        duel:{rel:.17,arm:[[0,A0],[.09,A5([-.85,-.55,-.35],[-.4,-.6,-.6],122,40,0)],[.155,A5([-.26,1,-.02],[-.7,0,-.7],5,75,0)],[.34,A5([-.26,1,.0],[-.7,0,-.7],9,75,0)],[.38,A5([-.26,1,.0],[-.7,0,-.7],10,75,0)],[.381,0]],tw:[[0,[0,0,0]],[.09,[0,-5,-38]],[.16,[15,0,34]],[.34,[12,0,28]],[.60,[0,0,0]]],cu:t<.46?FIST:REST}}[ac.k];ka_=kf(t,SK.arm);const b=kf(t,SK.tw);tw=mixv(b[0],b[1],b[2]);if(!ac.done&&t>=SK.rel){ac.done=true;this.emit(ac.k)}if(t>=LEN[ac.k])this.act=null}
    const free=(1-fw)*(ac?.3:1),chY=hipOff*.40*free*(1+dE*.15)+str*c2*sg*mix(8,25,rg)*(1-.45*ce)*free+(ls*24*(rise+.6*coil)*sm(sp/250)+ds*26*dF)*free+tw[2]-fw*56+idl*(W2*2.2+W3*1.5+12),chL=mix(9,10,rg)+still*7*(1-ce)*(1-air*.6)-beat*4.5*rg*ga-rise*13+coil*13+brk*5+ce*(23-7*mvE)+dE*(this.back?16:9)+tw[0]+idl*br*1.3-pit*.45+(this.back?6*mvE:0)+this.hit*1.15,TS=fspring(this.twist,[chY,chL,tw[1]-idl*W2*1.6-dE*st*7-str*s2*sg*5*rg],ac?36:fw>0?26:22,.82,dt);
    const Rp=mm(Sl(.60),eul(5+still*5+dE*6+mvE*3+this.hit*.6+ce*9-rise*5+coil*8,str*s2*sg*mix(4,6.5,rg)+idl*W1*1.4,hy-str*c2*sg*mix(6,15,rg)*(1-.4*ce)-ls*13*(rise+.5*coil)*sm(sp/250)-ds*15*dF)),Rc=mm(Sl(.95),eul(TS[1],TS[2],aim+TS[0])),Rh=eul(-pit*.92+2+idl*br*.6,idl*W3*1.5,aim+wrap(hipOff*.05)+idl*W3*4),Raim=mm(RZ(aim),RX(-pit)),toCh=mm(tr(Rc),Raim),toHd=mm(tr(Rc),RZ(aim+wrap(hipOff)*.5*(1-still)-14*still));
    // ---- arms: springs on turning, so elbow and hand trail and settle by themselves
    const arm={},mat=a=>({R:fr(a.slice(0,3),a.slice(3,6)),s:a.slice(6)}),mx3=(A,B,k)=>k<=0?A:k>=1?B:{R:slerp(A.R,B.R,k),s:A.s.map((x,j)=>mix(x,B.s[j],k))},onAim=(P,M)=>{const d=wv(mv(M,wv(P.slice(0,3)))),b=wv(mv(M,wv(P.slice(3,6))));return mat([...d,...b,P[6],P[7],P[8]])};
    const SG=(s,an,out,inn,fl,pr=8,wr=0)=>onAim(A5([s*out,Math.sin(an*D2),-Math.cos(an*D2)],[s*inn,-Math.cos(an*D2),-Math.sin(an*D2)],fl,pr,wr),toHd);
    for(const q of'lr'){const s=q=='l'?1:-1,sw=-s*c2*sg,fz=this.back?.6:1,an=mix(-1,-12,rg)+mix(23,43,rg)*sw*fz,idle=q=='l'?GD.l:GD.r,go=SG(s,an,mix(.16,.17,rg)-.05*sw*rg,mix(.28,.24,rg)+.16*Math.max(sw,0),mix(44,96,rg)+mix(13,9,rg)*sw-6*rg*(1-sw*sw)+(q=='l'?mix(8,0,rg):0));let t=mx3(mat(idle),go,mvE*(1-.78*ce));
      // jump: the arm across from the driving knee punches up, both close in the coil, then open low for the landing
      if(air>.01){const f_=sm((-this.v[2]-60)/420)*(this.hop?0:1),fwd=q!=this.lead,up=fwd?SG(s,66,.18,.35,98):SG(s,-50,.24,.2,70),co=fwd?SG(s,38,.24,.45,100):SG(s,-12,.30,.4,88),op=fwd?SG(s,24,.46,.5,62):SG(s,-14,.50,.4,56),k1=sm((this.tAir-.12)/.24);t=mx3(t,mx3(mx3(up,co,k1),op,f_),air*.95)}
      // landing: the arms drop with the hips and come back up into the guard
      if(this.hit>.3&&this.ground)t=mx3(t,SG(s,-10,.42,.4,58),cl(this.hit/22,0,1)*.6*(1-rg*.6));
      // dash: arms trade places on the same beat as the legs
      if(dE>.01){const fW=(1-s*ds)/2,F_=mx3(SG(s,-56,.24,.15,46),SG(s,40,.20,.40,100),fW);t=mx3(t,this.back?mx3(mat(idle),F_,.35):F_,dE)}
      if(ka_&&q=='r')t=ka_[1]?(ka_[0]?mx3(onAim(ka_[0],toCh),onAim(ka_[1],toCh),ka_[2]):onAim(ka_[1],toCh)):t;
      if(fw>0){const SLp=G.KID_SL,SR=G.KID_SR,base=mm(toCh,RZ(-56));let g;if(q=='l')g=onAim(SLp,base);else{const u=this.fireT,back=onAim(SR,base),pop=onAim(A5([SR[0]-.22,SR[1]-.25,SR[2]],SR.slice(3,6),SR[6]-10,SR[7],SR[8]),base),nock=onAim(A5([-.15,1,-.02],[-1,-.1,-.7],88,60,0),base);g=u<.06?mx3(back,pop,u/.06):u<.13?pop:u<.28?mx3(pop,nock,sm((u-.13)/.15)):u<.46?mx3(nock,back,sm((u-.28)/.18)):back}t=mx3(t,g,fw)}
      const A=this.arm[q],W_=ac&&q=='r'?(ka_[1]?mix(24,46,sm(ac.t/.05)):20):fw>.2?34:26,R_=rspring(A,t.R,W_,.85,dt,1),S3=fspring(A.s,t.s,W_,.85,dt),o=S3.slice();o[0]=cl(o[0],4,138);
      const cu=q=='l'?GRIP:ac?SK.cu:fw>.3?(this.fireT<.16?OPEN:PINCH):rg>.6||D?[.5,.55,.6,.65,.35,.15]:REST,kc=1-Math.exp(-dt*(ac&&ac.t<.34||fw>.3?55:12));this.cu[q]=this.cu[q].map((c,k)=>c+(cu[k]-c)*kc);arm[q]={d:[R_[0],R_[3],R_[6]],bow:[R_[1],R_[4],R_[7]],fl:o[0],pr:o[1],wr:o[2],cu:this.cu[q],sh:(q=='r'?this.actE*5+fw*4:fw*3)+idl*br*1.6+rise*7+this.hit*.25+rg*ga*(1+beat)*2.2+ce*3}}
    const leg={};for(const q of'lr'){const f=F[q];leg[q]={ball:f.p.slice(),gz:gz(f),pit:f.pit.x[0],yaw:f.yaw.x[0],kn:hy+cl(wrap(f.yaw.x[0]-hy)*.7,-35,35)+(q=='l'?5:-5)}}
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
