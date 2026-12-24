// Narda on the motion code: all 114 bones from the body, a live skirt, and her skin. Lengths in the cm of the motion code
(function(G){
const {RX,RY,RZ,swing,slerp,fr,spring,spr,wrap,angv,I,add,sub,mul,mv,mm,tr,nz,len,cross,rot,mix,sm,cl,D2,dot}=G.KidMath;
const dec=(s,A)=>{const b=typeof atob=='function'?Uint8Array.from(atob(s),c=>c.charCodeAt(0)):new Uint8Array(Buffer.from(s,'base64'));return new A(b.buffer,b.byteOffset,b.byteLength/A.BYTES_PER_ELEMENT)};
const C8=['f','fl','l','bl','b','br','r','fr'];
// ---- skirt: 8 panels of 4 bones. A panel hangs down, legs and floor lift it as far as they need and no further, then it falls back with weight
const SKT={gap:3,lead:2,hard:.7,hardB:1,hardF:1,kick:.35,foot:-4,up:25,pad:5.5,arm:35,flex:48,fw:.6,pw:12,bend:112,fast:40,aw:28,slow:.5,torso:8,head:19,base:18,slowF:5,flare:.6,mid:1,cone:.6,flat:.7,cap:110,tent:12,pel:.35,wind:.012,acc:.0035,w:24,z:.9,rate:900,sway:.010,look:.3,reach:1,full:.5,near:.8,vq:1,hw:12,hz:.5,hwind:.003,hacc:.004,hlag:.5,hmax:7,hback:.7,lvl:1,floor:5.5,vol:.8,volK:.65,knee:1,lap:.6};
// the lower of two neighbours rises first, both rise only when that is not enough
const lvl2=(a,b,v,pa,pb)=>{const s=2*v-a-b,hi=Math.abs(a-b);if(s<=hi)return a<b?[s,0]:[0,s];const r=s-hi,k=pa/(pa+pb);return a<b?[hi+r*k,r*(1-k)]:[r*k,hi+r*(1-k)]};
const PR=[1,1,.3,1,1,1,.3,1];
class Skirt{
  constructor(N){this.N=N;const r=this.r=N.skrest,id=b=>N.H[N.names.indexOf(b)];this.L=r.map(c=>[0,1,2,3].map(j=>len(sub(c[j+1],c[j]))));this.pel=id('pelvis');this.co=N.col.map(c=>{const o=sub([c[1],c[2],c[3]],id(c[0])),q=c[0].slice(-1);return/^(foot|ball)/.test(c[0])?mv(RZ(q=='l'?-N.FC.l:-N.FC.r),o):o});this.o=r.map(c=>nz([c[4][0]-c[0][0],c[4][1]-c[0][1],0]));this.f0=r.map((c,i)=>[0,1,2,3].map(j=>{const d=sub(c[j+1],c[j]);return Math.atan2(dot(d,this.o[i]),-d[2])/D2}));const R0=this.frames(r,I);this.off=R0.map(c=>c.map(m=>tr(m)));this.reset()}
  frames(P,Rp){const o=[],m=P.map(c=>[0,1,2,3].map(j=>mixv3(c[j],c[j+1],.5))),r0=this.m0=this.m0||this.r.map(c=>[0,1,2,3].map(j=>mixv3(c[j],c[j+1],.5)));for(let i=0;i<8;i++){const c=[];for(let j=0;j<4;j++){const d=nz(sub(P[i][j+1],P[i][j])),t0=sub(m[(i+1)%8][j],m[(i+7)%8][j]),t1=mv(Rp,sub(r0[(i+1)%8][j],r0[(i+7)%8][j]));let t=add(t0,mul(t1,.6));t=nz(sub(t,mul(d,dot(t,d))));const n=cross(t,d);c.push([t[0],d[0],n[0],t[1],d[1],n[1],t[2],d[2],n[2]])}o.push(c)}return o}
  reset(){this.a=null}
  step(B,dt,gz){const T=SKT,Rp=B.R.pelvis,pp=B.P.pelvis,yaw=Math.atan2(Rp[3],Rp[0]),gr=gz?gz(pp[0],pp[1],pp[2]):0,Z=[Math.cos(yaw),-Math.sin(yaw),0,Math.sin(yaw),Math.cos(yaw),0,0,0,1],Q=this.N.col.map((c,i)=>{const p=add(B.P[c[0]],mv(B.R[c[0]],this.co[i]));return[p[0],p[1],p[2],c[4]+T.gap+(c[3]>34&&c[3]<53?T.knee:0)-(c[0][0]=='f'||c[0][0]=='b'?T.foot*sm((p[2]-10-gr)/14):0)]});
    if(!this.a){this.a=this.r.map((c,i)=>this.f0[i].slice());this.v=this.r.map(()=>[0,0,0,0]);this.s=this.r.map(()=>[0,0]);this.pv=[0,0,0];this.pp=pp.slice();this.yw=yaw;this.sv=[0,0,0];this.ya=0}
    const vv=mul(sub(pp,this.pp),1/dt);this.pp=pp.slice();const k1=1-Math.exp(-dt*18);this.pv=add(this.pv,mul(sub(vv,this.pv),k1));const ac=mul(sub(this.pv,this.sv),6);this.sv=add(this.sv,mul(sub(this.pv,this.sv),1-Math.exp(-dt*6)));let dy=yaw-this.yw;dy-=2*Math.PI*Math.round(dy/2/Math.PI);this.yw=yaw;this.ya+=(dy/dt/D2-this.ya)*k1;
    const P=[],O=[],W=[],req=[];for(let i=0;i<8;i++){const o=mv(Z,this.o[i]);O.push(o);W.push([-o[1],o[0],0]);P.push([add(pp,mv(Rp,sub(this.r[i][0],this.pel)))])}
    const CP=(o,j)=>T.cap+(j<3?T.up*sm(cl(fwd(o)*1.4,0,1)):0),fwd=o=>o[0]*Math.sin(yaw)-o[1]*Math.cos(yaw),lift=(o,w,p,L,h,cap,rem)=>{let n=-40;for(const q of Q){const x=q[0]-p[0],y=q[1]-p[1],dz=p[2]-q[2],a=x*o[0]+y*o[1],b=Math.abs(x*w[0]+y*w[1]),R=q[3];let e=b<T.flat*R?Math.sqrt(R*R-b*b):R*Math.sqrt(1-T.flat*T.flat)-(b-T.flat*R)*T.cone;const d=Math.hypot(a,dz)||.01;if(e>d*T.near)e=d*T.near;const l=Math.sqrt(Math.max(d*d-e*Math.abs(e),0));const far=l/L,lk=Math.max(rem/L-1,.01)*T.reach+T.look;if(far>1+lk)continue;const g=(Math.atan2(a,dz)+Math.asin(cl(e/d,-1,1)))/D2;if(g>170)continue;const k=1-sm((far-1-lk*T.full)/(lk*(1-T.full))),u=h+(Math.min(g,cap)-h)*k;if(u>n)n=u}return n};
    // one bone level after the other, so that neighbours can hold each other up like a tent
    for(let j=0;j<4;j++){const need=[],hang=[];
      for(let i=0;i<8;i++){const o=O[i],w=W[i],p=P[i][j],L=this.L[i][j],pd=mv(Rp,sub(this.r[i][j+1],this.r[i][j])),pa=Math.atan2(dot(pd,o),-pd[2])/D2,vo=dot(this.pv,o),ao=dot(ac,o);
        let h=this.f0[i][j]*T.flare+(pa-this.f0[i][j])*T.pel*[1,.7,.4,.2][j]-(vo*T.wind+ao*T.acc)*[.5,.9,1.1,1.2][j]+cl(this.pv[2]<0?-this.pv[2]*.05:0,0,22)*[.3,.6,1,1][j]+Math.min(Math.abs(this.ya)*.03,14);h=cl(h,j?-14:-4,52);let n=lift(o,w,p,L,h,CP(o,j),this.L[i].slice(j).reduce((x,y)=>x+y,0));

        if(gz){const fl=gz(p[0]+o[0]*L*.7,p[1]+o[1]*L*.7,p[2]+30)+T.floor;n=Math.max(n,Math.acos(cl((p[2]-fl)/L,-.15,1))/D2)}
        need.push(n);hang.push(h)}
      const H2=need.map((n,i)=>Math.max(n,hang[i])),add2=need.map(()=>0);
      for(let i=0;i<8;i++){const k=(i+1)%8,o=nz(add(O[i],O[k])),p=mixv3(P[i][j],P[k][j],.5),L=(this.L[i][j]+this.L[k][j])/2,mh=(hang[i]+hang[k])/2,v=lift(o,[-o[1],o[0],0],p,L,mh,CP(o,j),this.L[i].slice(j).reduce((x,y)=>x+y,0)),d=v-(H2[i]+H2[k])/2;if(d>0){if(T.lvl){const g=lvl2(H2[i],H2[k],v,PR[i],PR[k]);add2[i]=Math.max(add2[i],g[0]);add2[k]=Math.max(add2[k],g[1])}else{const a=PR[i]/(PR[i]+PR[k])*2;add2[i]=Math.max(add2[i],d*T.mid*a);add2[k]=Math.max(add2[k],d*T.mid*(2-a))}}}
      for(let i=0;i<8;i++)if(add2[i]>0)need[i]=Math.min(H2[i]+add2[i],CP(O[i],j));
      const t0=need.map((n,i)=>Math.max(n,(Math.max(need[(i+1)%8],hang[(i+1)%8])+Math.max(need[(i+7)%8],hang[(i+7)%8]))/2-T.tent)),ten=t0.map((n,i)=>Math.max(n,(t0[(i+1)%8]+t0[(i+7)%8])/2-T.tent));
      for(let i=0;i<8;i++){let A=this.a[i][j],V=this.v[i][j];const w=T.w*[1.1,1,.9,.85][j],n=ten[i],m=2,h=dt/m;for(let q=0;q<m;q++){V+=(w*w*(Math.max(hang[i],n+T.lead)-A)-2*T.z*w*V)*h;V=cl(V,-T.rate,T.rate);A+=V*h}
        const lo=need[i];if(A<lo){const q=(lo-A)*(i>2&&i<6?T.hardB:(i==2||i==6?T.hard:T.hardF));V=Math.max(V,Math.min(q/dt*T.kick,400));A+=q}const cp=CP(O[i],j);if(A>cp){A=cp;V=Math.min(V,0)}this.a[i][j]=A;this.v[i][j]=V;
        const S=this.s[i],tg=cl(-(dot(this.pv,W[i])*T.sway)*(.5+.25*j)-this.ya*.02*(.4+.3*j),-24,24);if(!S[j*2+1]&&S[j*2]===undefined){S[j*2]=0;S[j*2+1]=0}S[j*2+1]+=(140*(tg-S[j*2])-16*S[j*2+1])*dt;S[j*2]+=S[j*2+1]*dt;
        const ca=Math.cos(A*D2),sa=Math.sin(A*D2),y=S[j*2]*D2,L=this.L[i][j],p=P[i][j],c=Math.cos(y),sy=Math.sin(y)*Math.max(ca,.2);let d=nz([O[i][0]*sa*c+W[i][0]*sy,O[i][1]*sa*c+W[i][1]*sy,-ca*c]);P[i].push(add(p,mul(d,L)))}}
    this.P=P;this.O=O;return this.frames(P,Rp).map((c,i)=>c.map((m,j)=>mm(m,this.off[i][j])))}
}
// nearest point on a triangle
const ptri=(p,a,b,c)=>{const ab=sub(b,a),ac=sub(c,a),ap=sub(p,a),d1=dot(ab,ap),d2=dot(ac,ap);if(d1<=0&&d2<=0)return a;const bp=sub(p,b),d3=dot(ab,bp),d4=dot(ac,bp);if(d3>=0&&d4<=d3)return b;const vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0)return add(a,mul(ab,d1/(d1-d3)));const cp=sub(p,c),d5=dot(ab,cp),d6=dot(ac,cp);if(d6>=0&&d5<=d6)return c;const vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0)return add(a,mul(ac,d2/(d2-d6)));const va=d3*d6-d5*d4;if(va<=0&&d4-d3>=0&&d5-d6>=0)return add(b,mul(sub(c,b),(d4-d3)/(d4-d3+d5-d6)));const k=1/(va+vb+vc);return add(a,add(mul(ab,vb*k),mul(ac,vc*k)))};
// ---- hair: three locks of two bones. They rest where head, neck and chest put them, lag a little, swing once and settle
class Hair{
  constructor(N){this.N=N;this.B=['head','neck_02','neck_01','spine_05'];this.reset()}
  reset(){this.s=null}
  step(R,P,X,B,dt){const T=SKT,N=this.N,H=N.H,at=(b,p)=>add(P[X[b]],mv(R[X[b]],sub(p,H[X[b]]))),pp=P[X.pelvis],out={},ch=R[X.spine_05],back=[ch[1],ch[4],ch[7]];
    if(!this.s){this.s={};for(const c in N.hair)this.s[c]=[1,2].map(()=>({o:[0,0,0],v:[0,0,0]}));this.pp=pp.slice();this.pv=[0,0,0];this.sv=[0,0,0];this.t={}}
    const vv=mul(sub(pp,this.pp),1/dt);this.pp=pp.slice();this.pv=add(this.pv,mul(sub(vv,this.pv),1-Math.exp(-dt*18)));const ac=mul(sub(this.pv,this.sv),9);this.sv=add(this.sv,mul(sub(this.pv,this.sv),1-Math.exp(-dt*9)));
    for(const c in N.hair){const Q=N.hair[c],n=[at('head',Q[0].p)],tg=Q.map(q=>{let o=[0,0,0];q.w.forEach((w,i)=>{if(w)o=add(o,mul(at(this.B[i],q.p),w))});return o});let prev=n[0];
      for(let k=1;k<3;k++){const S=this.s[c][k-1],w=T.hw/(k==1?.75:1),key=c+k,rel=sub(tg[k],pp),lv=this.t[key]?mul(sub(rel,this.t[key]),1/dt):[0,0,0];this.t[key]=rel;
        // o is how far the joint is away from its place. Turning of the head, speed and pushes move it, the spring brings it back
        const pl=(this.t[key+'v']=add(this.t[key+'v']||lv,mul(sub(lv,this.t[key+'v']||lv),1-Math.exp(-dt*20)))),wd=mul([this.pv[0],this.pv[1],cl(this.pv[2],-500,500)],-T.hwind*k),A=add(add(mul(sub(wd,S.o),w*w),mul(S.v,-2*T.hz*w)),mul(ac,-T.hacc*k));
        S.v=add(S.v,mul(A,dt));S.o=add(S.o,add(mul(S.v,dt),mul(pl,-dt*T.hlag)));const mx=k==1?T.hmax*.5:T.hmax,l=len(S.o);if(l>mx){S.o=mul(S.o,mx/l);S.v=mul(S.v,.8)}
        const into=dot(S.o,back);if(into<T.hback){S.o=add(S.o,mul(back,T.hback-into));const vi=dot(S.v,back);if(vi<0)S.v=sub(S.v,mul(back,vi))}
        const L=len(sub(Q[k].p,Q[k-1].p)),d=nz(sub(add(tg[k],S.o),prev)),p=add(prev,mul(d,L)),d0=nz(sub(Q[k].p,Q[k-1].p)),Rf=slerp(R[X.head],R[X.spine_05],k==1?.35:.7);out['hair_'+c+'_0'+k]=mm(swing(mv(Rf,d0),d),Rf);prev=p}}
    return out}
}
const mixv3=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t],mixp=(P,w)=>{let o=[0,0,0];for(const[i,j,k]of w)o=add(o,mul(P[i][j],k));return o};
class Hero{
  constructor(N){this.D=N;this.ix={};N.names.forEach((b,i)=>this.ix[b]=i);const n=this.n=N.n;this.V=dec(N.v,Float32Array);this.N0=dec(N.nn,Float32Array);this.uv=dec(N.uv,Float32Array);this.T=dec(N.T,Uint16Array);this.src=dec(N.src,Int32Array);this.wi=dec(N.wi,Uint8Array);this.ww=dec(N.ww,Float32Array);this.pos=new Float32Array(n*3);this.nor=new Float32Array(n*3);this.M=new Float32Array(N.names.length*12);this.skirt=new Skirt(N);this.hair=N.hair?new Hair(N):null;this.R=[];this.P=[];{// touch points spread over the real hands, forearms and slingshot
    const at=i=>[this.V[i*3],this.V[i*3+1],this.V[i*3+2]],far=(v,n)=>{const c=v.reduce((a,p)=>add(a,mul(p,1/v.length)),[0,0,0]);let o=[v.slice().sort((a,b)=>len(sub(b,c))-len(sub(a,c)))[0]];while(o.length<n){let b=-1,q=null;for(const p of v){const d=Math.min(...o.map(k=>len(sub(p,k))));if(d>b){b=d;q=p}}o.push(q)}return o};
    this.tp={};for(const q of'lr'){const hi=this.ix['hand_'+q],lo=this.ix['lowerarm_'+q],h=[],f=[];for(let i=0;i<n;i++){let hw=0,fw=0;for(let e=0;e<4;e++){const b=this.wi[i*4+e],w=this.ww[i*4+e];if(this.sub(b,hi))hw+=w;else if(this.sub(b,lo))fw+=w}if(this.src[i]<0)continue;if(hw>.7)h.push(at(i));else if(fw>.7)f.push(at(i))}
      this.tp[q]=[...far(h,12).map(p=>['hand_'+q,sub(p,N.H[hi])]),...far(f,8).map(p=>['lowerarm_'+q,sub(p,N.H[lo])])];if(q=='l'){const g=N.grp.find(g=>g[2]=='sling'),v=[...new Set(this.T.slice(g[0],g[0]+g[1]))].map(at);this.tp.l.push(...far(v,14).map(p=>['hand_l',sub(p,N.H[hi])]))}}}this.ps=spr([0,0])}
  h(b){return this.D.H[this.ix[b]]}
  // bones from the body. Every bone only turns, no bone moves or stretches against its parent
  bones(B,dt,gz){this.tb=(this.tb||0)+(dt||1/60);const{names,pa,H,al,FC}=this.D,R=this.R,P=this.P,X=this.ix,set=(b,r)=>{const i=X[b],p=pa[i];R[i]=r;P[i]=p<0?[0,0,0]:add(P[p],mv(R[p],sub(H[i],H[p])))};
    const rf={l:RZ(FC.l?-FC.l:0),r:RZ(-FC.r)};let sk=null,ha=null;
    names.forEach((b,i)=>{const q=b[b.length-1];let r;
      if(b=='root'){R[i]=I;P[i]=[0,0,0];return}
      if(b=='pelvis'){R[i]=B.R.pelvis;P[i]=B.P.pelvis.slice();return}
      if(/^(foot|ball)_/.test(b))r=mm(B.R[b],rf[q]);
      else if(b.startsWith('lowerarm_')&&b.length==10)r=B.TW[q][1];
      else if(b.startsWith('lowerarm_twist'))r=mm(B.TW[q][1],rot(B.A[q].f,B.TW[q][2]*(b.includes('02')?.42:.86)));
      else if(b.startsWith('upperarm_twist')){const a=B.A[q],ch=B.R['clavicle_'+q],Gm=B.TW[q][0],S=mm(swing(mv(ch,a.u),mv(Gm,a.u)),ch),Q=mm(tr(S),Gm),an=Math.atan2(((Q[7]-Q[5])*a.u[0]+(Q[2]-Q[6])*a.u[1]+(Q[3]-Q[1])*a.u[2])/2,(Q[0]+Q[4]+Q[8]-1)/2)/D2;r=mm(S,rot(a.u,an*(b.includes('01')?.18:.6)))}
      else if(b.startsWith('thigh_twist')){const u=nz(sub(this.h('calf_'+q),this.h('thigh_'+q))),S=mm(swing(mv(B.R.pelvis,u),mv(B.R['thigh_'+q],u)),B.R.pelvis);r=slerp(S,B.R['thigh_'+q],b.includes('01')?.35:.7)}
      else if(b.startsWith('calf_twist')){const u=nz(sub(this.h('foot_'+q),this.h('calf_'+q))),Rf=mm(B.R['foot_'+q],rf[q]),C=B.R['calf_'+q],S=mm(swing(mv(Rf,u),mv(C,u)),Rf);r=slerp(C,S,b.includes('01')?.5:.25)}
      else if(b.includes('metacarpal'))r=B.R['hand_'+q];
      else if(b=='skirt_root')r=B.R.pelvis;
      else if(b.startsWith('skirt_')){sk=sk||this.skirt.step(B,dt,gz);const m=b.match(/skirt_(\w+)_0(\d)/);r=sk[C8.indexOf(m[1])][+m[2]-1]}
      else if(b=='pouch_swing'){const K=this.skirt,o=nz(add(K.O[5],mul(K.O[6],.8))),g=Math.max(K.a[5][0],K.a[6][0]*.9)-K.f0[5][0];this.pg=(this.pg||0)+(cl(g*.62,-6,52)-(this.pg||0))*(1-Math.exp(-(dt||.016)*22));r=mm(rot(cross([0,0,-1],o),this.pg),B.R.pelvis)}
      else if(b.startsWith('hair_')){ha=ha||this.hair.step(R,P,X,B,dt||1/60);r=ha[b]}
      else r=B.R[al[b]||b];
      set(b,r)})}
  // knees and elbows keep their volume: four small shapes that grow with the bend
  shapes(){const D=this.D,X=this.ix;if(!this.SH){this.V0=this.V;this.V=this.V.slice();this.SH=D.shape?['knee_l','knee_r','elbow_l','elbow_r','hip_l','hip_r'].filter(k=>D.shape[k]).map(k=>{const d=D.shape[k],by={};d.i.forEach((s,j)=>by[s]=j);const v=[];for(let i=0;i<this.n;i++){const j=by[this.src[i]];if(j!==undefined&&this.src[i]>=0)v.push([i,d.d[j*3],d.d[j*3+1],d.d[j*3+2]])}const q=k.slice(-1),[a,b,c,T]=k[0]=='h'?['pelvis','thigh_','calf_',100]:k[0]=='k'?['thigh_','calf_','foot_',120]:['upperarm_','lowerarm_','hand_',110];const id=[a,b,c].map(x=>X[x=='pelvis'?x:x+q]);return{k,v,id,T,r:angv(sub(D.H[id[1]],D.H[id[0]]),sub(D.H[id[2]],D.H[id[1]])),last:0}}):[]}
    this.sw=this.SH.map(s=>{const[a,b,c]=s.id.map(i=>this.P[i]);const G=this.R[s.id[0]],t=s.k[0]=='h'?angv([-G[2],-G[5],-G[8]],sub(c,b)):Math.max(angv(sub(b,a),sub(c,b))-s.r,0);return Math.min((1-Math.cos(t*D2))/(1-Math.cos(s.T*D2)),s.k[0]=='h'?1:1.3)*(s.k[0]=='h'?SKT.lap:SKT[s.k[0]=='k'?'volK':'vol'])});
    this.SH.forEach(s=>{for(const[i]of s.v)for(let c=0;c<3;c++)this.V[i*3+c]=this.V0[i*3+c]});this.SH.forEach((s,q)=>{const w=this.sw[q];if(w>.001)for(const[i,x,y,z]of s.v){this.V[i*3]+=x*w;this.V[i*3+1]+=y*w;this.V[i*3+2]+=z*w}})}
  // blink: closed in four pictures, open again in seven. Every 2.6 to 4.4 seconds
  blink(){const D=this.D;if(!D.blink)return;if(!this.BK){const by={},v=[];D.blink.i.forEach((s,j)=>by[s]=j);for(let i=0;i<this.n;i++){const j=by[this.src[i]];if(j!==undefined&&this.src[i]>=0)v.push([i,D.blink.d[j*3],D.blink.d[j*3+1],D.blink.d[j*3+2]])}this.BK=v}
    const t=(this.tb||0)%7,k=t<2.6?t:t-2.6,u=(t<2.6?2.6:4.4)-k,w=this.lid!==undefined?this.lid:u>.19?0:u>.12?(.19-u)/.07:u/.12;for(const[i,x,y,z]of this.BK)for(let c=0;c<3;c++)this.V[i*3+c]=this.V0[i*3+c]+w*[x,y,z][c]}
  skin(){this.shapes();this.blink();const{V,N0,pos,nor,wi,ww,n,M}=this,H=this.D.H;for(let i=0;i<this.R.length;i++){const m=this.R[i],p=this.P[i],h=H[i],o=i*12;for(let r=0;r<3;r++){M[o+r*4]=m[r*3];M[o+r*4+1]=m[r*3+1];M[o+r*4+2]=m[r*3+2];M[o+r*4+3]=p[r]-(m[r*3]*h[0]+m[r*3+1]*h[1]+m[r*3+2]*h[2])}}
    for(let i=0,j=0,k=0;i<n;i++,j+=3,k+=4){const vx=V[j],vy=V[j+1],vz=V[j+2],a=N0[j],b=N0[j+1],c=N0[j+2];let x=0,y=0,z=0,s=0,t=0,u=0;for(let e=0;e<4;e++){const g=ww[k+e];if(!g)continue;const o=wi[k+e]*12;x+=g*(M[o]*vx+M[o+1]*vy+M[o+2]*vz+M[o+3]);y+=g*(M[o+4]*vx+M[o+5]*vy+M[o+6]*vz+M[o+7]);z+=g*(M[o+8]*vx+M[o+9]*vy+M[o+10]*vz+M[o+11]);s+=g*(M[o]*a+M[o+1]*b+M[o+2]*c);t+=g*(M[o+4]*a+M[o+5]*b+M[o+6]*c);u+=g*(M[o+8]*a+M[o+9]*b+M[o+10]*c)}pos[j]=x;pos[j+1]=y;pos[j+2]=z;const l=Math.hypot(s,t,u)||1;nor[j]=s/l;nor[j+1]=t/l;nor[j+2]=u/l}}
  // the hands and the slingshot stay out of the skirt: the smallest turn of shoulder and elbow that clears the real cloth and the body
  arms(dt){const S=this.skirt.P,X=this.ix,P=this.P,R=this.R,T=SKT,F=R[X.pelvis],yw=Math.atan2(F[3],F[0]),pc=P[X.pelvis],tri=[];
    for(let i=0;i<8;i++){const a=S[i],b=S[(i+1)%8];for(let j=0;j<4;j++)for(const t of[[a[j],b[j],b[j+1]],[a[j],b[j+1],a[j+1]]]){const n=cross(sub(t[1],t[0]),sub(t[2],t[0])),l=len(n)||1,c=mul(add(add(t[0],t[1]),t[2]),1/3);tri.push([t[0],t[1],t[2],mul(n,-1/l),c,Math.max(len(sub(t[0],c)),len(sub(t[1],c)),len(sub(t[2],c)))])}}
    if(!this.sg){let s=0;for(const t of tri)s+=(t[4][0]-pc[0])*t[3][0]+(t[4][1]-pc[1])*t[3][1];this.sg=s>0?1:-1}
    // signed distance to the cloth: plus is outside
    const sd=(p,r)=>{let b=1e9,sg=1;for(const t of tri){const dx=p[0]-t[4][0],dy=p[1]-t[4][1],dz=p[2]-t[4][2];if(Math.sqrt(dx*dx+dy*dy+dz*dz)-t[5]>Math.min(b,16))continue;const q=ptri(p,t[0],t[1],t[2]),d=len(sub(p,q)),n=t[3],e=((p[0]-q[0])*n[0]+(p[1]-q[1])*n[1]+(p[2]-q[2])*n[2])*this.sg;if(d<b-.05||(d<b+.05&&Math.abs(e)>Math.abs(this.le))){b=d;this.le=e;sg=e<0?-1:1}}return b>900?99:b*sg};
    const c0=P[X.spine_01],c1=P[X.spine_05],cu=sub(c1,c0),cl2=dot(cu,cu),hc=add(P[X.head],mv(R[X.head],[0,-2,8])),body=p=>{const t=cl(dot(sub(p,c0),cu)/cl2,0,1);return Math.min(len(sub(p,add(c0,mul(cu,t))))-T.torso,len(sub(p,hc))-T.head)};
    this.st=this.st||{l:[0,0,0,0,0,0],r:[0,0,0,0,0,0]};
    for(const q of'lr'){const A=P[X['upperarm_'+q]].slice(),e=P[X['lowerarm_'+q]].slice(),w=P[X['hand_'+q]],s1=q=='l'?1:-1,Z=this.st[q];
      const pt=this.tp[q].map(([b,o])=>[add(P[X[b]],mv(R[X[b]],o)),.3]);
      const u=sub(e,A);let av=cross(u,sub(w,e));av=len(av)>1?nz(av):nz(mv(R[X['upperarm_'+q]],this.D.K.A[q].ax));const bd=Math.acos(cl(dot(nz(u),nz(sub(w,e))),-1,1))/D2,mxF=Math.min(T.flex,Math.max(T.bend-bd,0));
      const sx=s1*.94,sy=-.34,out=[Math.cos(yw)*sx-Math.sin(yw)*sy,Math.sin(yw)*sx+Math.cos(yw)*sy,.25],cx=cross(nz(sub(w,A)),out),ax=nz(cx),fr_=sm(cl(len(cx)/.75,0,1));
      const b0=pt.map(([p,r])=>Math.min(body(p)-r,0));const pen=(o,f)=>{const Qo=rot(ax,o*fr_),Qf=rot(av,f);let mx=0;pt.forEach(([p,r],k)=>{const x=add(A,mv(Qo,sub(add(e,mv(Qf,sub(p,e))),A)));mx=Math.max(mx,r+T.pad-sd(x,r),b0[k]-(body(x)-r))});return mx};
      let bo=0,bf=0,p0=pen(0,0);if(p0>.2){let bc=p0*T.pw;for(let o=0;o<=T.arm+.1;o+=T.arm/5||99)for(let f=0;f<=mxF+.1;f+=mxF/5||99){const c=o+f*T.fw+(o||f?pen(o,f)*T.pw:p0*T.pw);if(c<bc){bc=c;bo=o;bf=f}}}
      const go=(k,g)=>{Z[k+2]+=(g-Z[k+2])*(1-Math.exp(-dt*(g>Z[k+2]?T.fast:k?T.slowF:T.slow)));Z[k+1]+=((Z[k+2]-Z[k])*T.aw*T.aw-Z[k+1]*2*T.aw)*dt;Z[k]=Math.max(Z[k]+Z[k+1]*dt,0);return Z[k]};
      bo=Math.max(bo,T.base*sm(cl(Math.hypot(this.skirt.pv[0],this.skirt.pv[1])/120,0,1)));const o=go(0,bo),f=Math.min(go(3,bf),mxF);this.ao=this.ao||{l:[0],r:[0]};this.ao[q][0]=o;this.ao[q][1]=f;
      const turn=(k0,c,Q)=>{for(let i=k0;i<P.length;i++){if(!this.sub(i,k0))continue;R[i]=mm(Q,R[i]);P[i]=add(c,mv(Q,sub(P[i],c)))}};
      if(f>.05)turn(X['lowerarm_'+q],e,rot(av,f));if(o*fr_>.05)turn(X['upperarm_'+q],A,rot(ax,o*fr_))}}
  sub(i,k){while(i>k)i=this.D.pa[i];return i==k}
  // how much of every crease set shows, 0 to 1: belly, back, twist to both sides, pull of the left and the right arm, skirt gathers, pull of the knees
  folds(dt){const R=this.R,X=this.ix,m=mm(tr(R[X.pelvis]),R[X.spine_05]),bend=Math.atan2(-(-m[5]),m[8])/D2*-1,tw=Math.atan2(m[3],m[0])/D2,sd=Math.atan2(m[2],m[8])/D2,ang=(b,c)=>{const r=nz(sub(this.h(c),this.h(b))),q=mv(mm(tr(R[X.spine_05]),R[X[b]]),r);return Math.acos(cl(-q[2],-1,1))/D2},lift=q=>{const r=nz(sub(this.h('calf_'+q),this.h('thigh_'+q))),v=mv(mm(tr(R[X.pelvis]),R[X['thigh_'+q]]),r);return Math.atan2(-v[1],-v[2])/D2},lt=Math.max(lift('l'),lift('r')),K=this.skirt;
    let sw=0;for(let i=0;i<8;i++)sw+=Math.abs(K.a[i][1]-K.f0[i][1])+Math.abs(K.a[i][2]-K.a[(i+1)%8][2])*.6;sw/=8;
    const g=[bend/30+Math.max(lt-50,0)/110,-bend/16,tw/24+sd/40,-tw/24-sd/40,(ang('upperarm_l','lowerarm_l')-18)/55,(ang('upperarm_r','lowerarm_r')-18)/55,.25+sw/26,(lt-12)/60].map(x=>sm(cl(x,0,1)));
    this.fw=this.fw||g.slice();const k=1-Math.exp(-(dt||1/60)*16);for(let i=0;i<8;i++)this.fw[i]+=(g[i]-this.fw[i])*k;return this.fw}
  run(B,dt,gz){this.bones(B,dt||1/60,gz);this.arms(dt||1/60);this.folds(dt);this.skin()}
}
Object.assign(G,{NardaHero:Hero,NardaSkirt:SKT});
})(typeof window!='undefined'?window:globalThis);
