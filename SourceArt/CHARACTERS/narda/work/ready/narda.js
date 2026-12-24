// Narda on the motion code: all 114 bones from the body, a live skirt, and her skin. Lengths in the cm of the motion code
(function(G){
const {RX,RY,RZ,swing,slerp,fr,spring,spr,wrap,angv,I,add,sub,mul,mv,mm,tr,nz,len,cross,rot,mix,sm,cl,D2,dot}=G.KidMath;
const dec=(s,A)=>{const b=typeof atob=='function'?Uint8Array.from(atob(s),c=>c.charCodeAt(0)):new Uint8Array(Buffer.from(s,'base64'));return new A(b.buffer,b.byteOffset,b.byteLength/A.BYTES_PER_ELEMENT)};
const C8=['f','fl','l','bl','b','br','r','fr'];
// ---- skirt: 8 panels of 4 bones. A panel hangs down, legs and floor lift it as far as they need and no further, then it falls back with weight
const SKT={gap:3,lead:2,hard:.7,hardB:1,kick:.35,foot:-4,up:34,arm:18,flare:.6,mid:1,cone:.35,flat:.5,cap:98,tent:24,pel:.35,wind:.012,acc:.0035,w:15,z:.9,rate:900,sway:.010,look:.9,vq:1};
const PR=[1,1,.3,1,1,1,.3,1];
class Skirt{
  constructor(N){this.N=N;const r=this.r=N.skrest,id=b=>N.H[N.names.indexOf(b)];this.L=r.map(c=>[0,1,2,3].map(j=>len(sub(c[j+1],c[j]))));this.pel=id('pelvis');this.co=N.col.map(c=>{const o=sub([c[1],c[2],c[3]],id(c[0])),q=c[0].slice(-1);return/^(foot|ball)/.test(c[0])?mv(RZ(q=='l'?-N.FC.l:-N.FC.r),o):o});this.o=r.map(c=>nz([c[4][0]-c[0][0],c[4][1]-c[0][1],0]));this.f0=r.map((c,i)=>[0,1,2,3].map(j=>{const d=sub(c[j+1],c[j]);return Math.atan2(dot(d,this.o[i]),-d[2])/D2}));const R0=this.frames(r,I);this.off=R0.map(c=>c.map(m=>tr(m)));this.reset()}
  frames(P,Rp){const o=[],m=P.map(c=>[0,1,2,3].map(j=>mixv3(c[j],c[j+1],.5))),r0=this.m0=this.m0||this.r.map(c=>[0,1,2,3].map(j=>mixv3(c[j],c[j+1],.5)));for(let i=0;i<8;i++){const c=[];for(let j=0;j<4;j++){const d=nz(sub(P[i][j+1],P[i][j])),t0=sub(m[(i+1)%8][j],m[(i+7)%8][j]),t1=mv(Rp,sub(r0[(i+1)%8][j],r0[(i+7)%8][j]));let t=add(t0,mul(t1,.6));t=nz(sub(t,mul(d,dot(t,d))));const n=cross(t,d);c.push([t[0],d[0],n[0],t[1],d[1],n[1],t[2],d[2],n[2]])}o.push(c)}return o}
  reset(){this.a=null}
  step(B,dt,gz){const T=SKT,Rp=B.R.pelvis,pp=B.P.pelvis,yaw=Math.atan2(Rp[3],Rp[0]),gr=gz?gz(pp[0],pp[1],pp[2]):0,Z=[Math.cos(yaw),-Math.sin(yaw),0,Math.sin(yaw),Math.cos(yaw),0,0,0,1],Q=this.N.col.map((c,i)=>{const p=add(B.P[c[0]],mv(B.R[c[0]],this.co[i]));return[p[0],p[1],p[2],c[4]+T.gap-(c[0][0]=='f'||c[0][0]=='b'?T.foot*sm((p[2]-10-gr)/14):0)]});
    if(!this.a){this.a=this.r.map((c,i)=>this.f0[i].slice());this.v=this.r.map(()=>[0,0,0,0]);this.s=this.r.map(()=>[0,0]);this.pv=[0,0,0];this.pp=pp.slice();this.yw=yaw;this.sv=[0,0,0];this.ya=0}
    const vv=mul(sub(pp,this.pp),1/dt);this.pp=pp.slice();const k1=1-Math.exp(-dt*18);this.pv=add(this.pv,mul(sub(vv,this.pv),k1));const ac=mul(sub(this.pv,this.sv),6);this.sv=add(this.sv,mul(sub(this.pv,this.sv),1-Math.exp(-dt*6)));let dy=yaw-this.yw;dy-=2*Math.PI*Math.round(dy/2/Math.PI);this.yw=yaw;this.ya+=(dy/dt/D2-this.ya)*k1;
    const P=[],O=[],W=[],req=[];for(let i=0;i<8;i++){const o=mv(Z,this.o[i]);O.push(o);W.push([-o[1],o[0],0]);P.push([add(pp,mv(Rp,sub(this.r[i][0],this.pel)))])}
    const CP=(o,j)=>T.cap+(j<3?T.up*sm(cl(fwd(o)*1.4,0,1)):0),fwd=o=>o[0]*Math.sin(yaw)-o[1]*Math.cos(yaw),lift=(o,w,p,L,h,cap)=>{let n=-40;for(const q of Q){const x=q[0]-p[0],y=q[1]-p[1],dz=p[2]-q[2],a=x*o[0]+y*o[1],b=Math.abs(x*w[0]+y*w[1]),R=q[3];let e=b<T.flat*R?Math.sqrt(R*R-b*b):R*Math.sqrt(1-T.flat*T.flat)-(b-T.flat*R)*T.cone;const d=Math.hypot(a,dz)||.01,l=Math.sqrt(Math.max(d*d-e*Math.abs(e),0));const far=l/L;if(far>1+T.look)continue;const g=(Math.atan2(a,dz)+Math.asin(cl(e/d,-1,1)))/D2;if(g>170)continue;const k=1-sm((far-1)/T.look),u=h+(Math.min(g,cap)-h)*k;if(u>n)n=u}return n};
    // one bone level after the other, so that neighbours can hold each other up like a tent
    for(let j=0;j<4;j++){const need=[],hang=[];
      for(let i=0;i<8;i++){const o=O[i],w=W[i],p=P[i][j],L=this.L[i][j],pd=mv(Rp,sub(this.r[i][j+1],this.r[i][j])),pa=Math.atan2(dot(pd,o),-pd[2])/D2,vo=dot(this.pv,o),ao=dot(ac,o);
        let h=this.f0[i][j]*T.flare+(pa-this.f0[i][j])*T.pel*[1,.7,.4,.2][j]-(vo*T.wind+ao*T.acc)*[.5,.9,1.1,1.2][j]+cl(this.pv[2]<0?-this.pv[2]*.05:0,0,22)*[.3,.6,1,1][j]+Math.min(Math.abs(this.ya)*.03,14);h=cl(h,j?-14:-4,52);let n=lift(o,w,p,L,h,CP(o,j));

        if(gz){const fl=gz(p[0]+o[0]*L*.7,p[1]+o[1]*L*.7,p[2]+30)+1.2;n=Math.max(n,Math.acos(cl((p[2]-fl)/L,-.15,1))/D2)}
        need.push(n);hang.push(h)}
      const H2=need.map((n,i)=>Math.max(n,hang[i])),add2=need.map(()=>0);
      for(let i=0;i<8;i++){const k=(i+1)%8,o=nz(add(O[i],O[k])),p=mixv3(P[i][j],P[k][j],.5),L=(this.L[i][j]+this.L[k][j])/2,mh=(hang[i]+hang[k])/2,v=lift(o,[-o[1],o[0],0],p,L,mh,CP(o,j)),d=v-(H2[i]+H2[k])/2;if(d>0){const a=PR[i]/(PR[i]+PR[k])*2;add2[i]=Math.max(add2[i],d*T.mid*a);add2[k]=Math.max(add2[k],d*T.mid*(2-a))}}
      for(let i=0;i<8;i++)if(add2[i]>0)need[i]=Math.min(H2[i]+add2[i],CP(O[i],j));
      const t0=need.map((n,i)=>Math.max(n,(Math.max(need[(i+1)%8],hang[(i+1)%8])+Math.max(need[(i+7)%8],hang[(i+7)%8]))/2-T.tent)),ten=t0.map((n,i)=>Math.max(n,(t0[(i+1)%8]+t0[(i+7)%8])/2-T.tent));
      for(let i=0;i<8;i++){let A=this.a[i][j],V=this.v[i][j];const w=T.w*[1.1,1,.9,.85][j],n=ten[i],m=2,h=dt/m;for(let q=0;q<m;q++){V+=(w*w*(Math.max(hang[i],n+T.lead)-A)-2*T.z*w*V)*h;V=cl(V,-T.rate,T.rate);A+=V*h}
        const lo=need[i];if(A<lo){const q=(lo-A)*(i>2&&i<6?T.hardB:T.hard);V=Math.max(V,Math.min(q/dt*T.kick,400));A+=q}const cp=CP(O[i],j);if(A>cp){A=cp;V=Math.min(V,0)}this.a[i][j]=A;this.v[i][j]=V;
        const S=this.s[i],tg=cl(-(dot(this.pv,W[i])*T.sway)*(.5+.25*j)-this.ya*.02*(.4+.3*j),-24,24);if(!S[j*2+1]&&S[j*2]===undefined){S[j*2]=0;S[j*2+1]=0}S[j*2+1]+=(140*(tg-S[j*2])-16*S[j*2+1])*dt;S[j*2]+=S[j*2+1]*dt;
        const ca=Math.cos(A*D2),sa=Math.sin(A*D2),y=S[j*2]*D2,L=this.L[i][j],p=P[i][j],c=Math.cos(y),sy=Math.sin(y)*Math.max(ca,.2);let d=nz([O[i][0]*sa*c+W[i][0]*sy,O[i][1]*sa*c+W[i][1]*sy,-ca*c]);P[i].push(add(p,mul(d,L)))}}
    this.P=P;this.O=O;return this.frames(P,Rp).map((c,i)=>c.map((m,j)=>mm(m,this.off[i][j])))}
}
const mixv3=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t],mixp=(P,w)=>{let o=[0,0,0];for(const[i,j,k]of w)o=add(o,mul(P[i][j],k));return o};
class Hero{
  constructor(N){this.D=N;this.ix={};N.names.forEach((b,i)=>this.ix[b]=i);const n=this.n=N.n;this.V=dec(N.v,Float32Array);this.N0=dec(N.nn,Float32Array);this.uv=dec(N.uv,Float32Array);this.T=dec(N.T,Uint16Array);this.src=dec(N.src,Int32Array);this.wi=dec(N.wi,Uint8Array);this.ww=dec(N.ww,Float32Array);this.pos=new Float32Array(n*3);this.nor=new Float32Array(n*3);this.M=new Float32Array(114*12);this.skirt=new Skirt(N);this.R=[];this.P=[];{const g=N.grp.find(g=>g[2]=='sling'),hd=N.H[this.ix.hand_l],v=[...new Set(this.T.slice(g[0],g[0]+g[1]))].map(i=>sub([this.V[i*3],this.V[i*3+1],this.V[i*3+2]],hd)).sort((a,b)=>len(b)-len(a)),a=v[0],b=v.find(p=>len(sub(p,a))>5)||a;this.sl=[mul(a,.93),mul(b,.93),mul(add(a,b),.36)]}this.ps=spr([0,0])}
  h(b){return this.D.H[this.ix[b]]}
  // bones from the body. Every bone only turns, no bone moves or stretches against its parent
  bones(B,dt,gz){const{names,pa,H,al,FC}=this.D,R=this.R,P=this.P,X=this.ix,set=(b,r)=>{const i=X[b],p=pa[i];R[i]=r;P[i]=p<0?[0,0,0]:add(P[p],mv(R[p],sub(H[i],H[p])))};
    const rf={l:RZ(FC.l?-FC.l:0),r:RZ(-FC.r)};let sk=null;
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
      else if(b=='pouch_swing'){const K=this.skirt,o=nz(add(K.O[7],mul(K.O[0],.6))),g=Math.max(K.a[7][0],K.a[0][0]*.9)-K.f0[7][0];this.pg=(this.pg||0)+(cl(g*.62,-6,52)-(this.pg||0))*(1-Math.exp(-(dt||.016)*22));r=mm(rot(cross([0,0,-1],o),this.pg),B.R.pelvis)}
      else r=B.R[al[b]||b];
      set(b,r)})}
  skin(){const{V,N0,pos,nor,wi,ww,n,M}=this,H=this.D.H;for(let i=0;i<114;i++){const m=this.R[i],p=this.P[i],h=H[i],o=i*12;for(let r=0;r<3;r++){M[o+r*4]=m[r*3];M[o+r*4+1]=m[r*3+1];M[o+r*4+2]=m[r*3+2];M[o+r*4+3]=p[r]-(m[r*3]*h[0]+m[r*3+1]*h[1]+m[r*3+2]*h[2])}}
    for(let i=0,j=0,k=0;i<n;i++,j+=3,k+=4){const vx=V[j],vy=V[j+1],vz=V[j+2],a=N0[j],b=N0[j+1],c=N0[j+2];let x=0,y=0,z=0,s=0,t=0,u=0;for(let e=0;e<4;e++){const g=ww[k+e];if(!g)continue;const o=wi[k+e]*12;x+=g*(M[o]*vx+M[o+1]*vy+M[o+2]*vz+M[o+3]);y+=g*(M[o+4]*vx+M[o+5]*vy+M[o+6]*vz+M[o+7]);z+=g*(M[o+8]*vx+M[o+9]*vy+M[o+10]*vz+M[o+11]);s+=g*(M[o]*a+M[o+1]*b+M[o+2]*c);t+=g*(M[o+4]*a+M[o+5]*b+M[o+6]*c);u+=g*(M[o+8]*a+M[o+9]*b+M[o+10]*c)}pos[j]=x;pos[j+1]=y;pos[j+2]=z;const l=Math.hypot(s,t,u)||1;nor[j]=s/l;nor[j+1]=t/l;nor[j+2]=u/l}}
  // the hands do not sink into the skirt: the whole arm opens from the shoulder, only as far as needed
  arms(dt){const S=this.skirt.P,X=this.ix,P=this.P,R=this.R,N=this.D.names;let c=[0,0,0];for(const p of S)c=add(c,mul(p[0],1/8));const az=S.map(p=>{let a=0,b=0;for(const q of p){a+=q[0]-c[0];b+=q[1]-c[1]}return Math.atan2(b,a)}),rz=(p,z)=>{let r=-1;for(let j=0;j<4;j++){const a=p[j],b=p[j+1],lo=Math.min(a[2],b[2]),hi=Math.max(a[2],b[2]);if(z>hi+.01||z<lo-.01)continue;const t=hi-lo<.1?1:(z-a[2])/(b[2]-a[2]),x=mixv3(a,b,t);r=Math.max(r,Math.hypot(x[0]-c[0],x[1]-c[1]))}return r},ht=(p,d)=>{let r=-1e3;for(let j=0;j<4;j++){const a=p[j],b=p[j+1],u=Math.hypot(a[0]-c[0],a[1]-c[1]),v=Math.hypot(b[0]-c[0],b[1]-c[1]);if(d<Math.min(u,v)-.01||d>Math.max(u,v)+.01)continue;const t=Math.abs(v-u)<.1?0:(d-u)/(v-u);r=Math.max(r,a[2]+(b[2]-a[2])*t)}return r};
    for(const q of'lr'){const A=P[X['upperarm_'+q]],w=P[X['hand_'+q]],e=P[X['lowerarm_'+q]],m=P[X['middle_01_'+q]],m3=P[X['middle_02_'+q]];let g=0,dir=null;
      for(const[p,r]of[[m3,2.6],[m,3.4],[w,3],[mixv3(e,w,.6),3],...(q=='l'?this.sl.map(o=>[add(w,mv(R[X.hand_l],o)),1.6]):[])]){const a=Math.atan2(p[1]-c[1],p[0]-c[0]),d=Math.hypot(p[0]-c[0],p[1]-c[1]);for(let i=0;i<8;i++){const k=(i+1)%8,s=wrap((az[k]-az[i])/D2),t=wrap((a-az[i])/D2)/s;if(!(t>=0&&t<=1)||Math.abs(s)>140)continue;const u=rz(S[i],p[2]-r*.6),v=rz(S[k],p[2]-r*.6);if(u<0&&v<0)continue;const rr=(u<0?v*.8:u)*(1-t)+(v<0?u*.8:v)*t,pen=rr+r-d;if(pen>0){const an=pen/len(sub(p,A))/D2;const hu=ht(S[i],d),hv=ht(S[k],d),up=(hu<-900?hv:hu)*(1-t)+(hv<-900?hu:hv)*t+r-p[2],lv=sub(p,A),hd=Math.hypot(lv[0],lv[1]),au=up>-900&&hd>8?up/hd/D2*1.05:99;if(Math.min(an,au)>g){if(au<an){g=au;dir=[Math.cos(a)*.15,Math.sin(a)*.15,1]}else{g=an;dir=[Math.cos(a),Math.sin(a),0]}}}}}
      const o=this.ao=this.ao||{l:[0,0,0],r:[0,0,0]},O=o[q],F=R[X.pelvis],yw=Math.atan2(F[3],F[0]),sd=q=='l'?1:-1;O[2]+=(Math.min(g,SKT.arm)-O[2])*(1-Math.exp(-dt*(g>O[2]?16:.9)));O[1]+=((O[2]-O[0])*140-O[1]*23)*dt;O[0]=cl(O[0]+O[1]*dt,0,SKT.arm);if(O[0]<.05)continue;const sx=sd*.94,sy=-.34;O[3]=[Math.cos(yw)*sx-Math.sin(yw)*sy,Math.sin(yw)*sx+Math.cos(yw)*sy,.25];const ax=nz(cross(sub(w,A),O[3])),Q=rot(ax,O[0]);const A0=A.slice();for(let i=X['upperarm_'+q];i<114;i++){if(!this.sub(i,X['upperarm_'+q]))continue;R[i]=mm(Q,R[i]);P[i]=add(A0,mv(Q,sub(P[i],A0)))}}}
  sub(i,k){while(i>k)i=this.D.pa[i];return i==k}
  run(B,dt,gz){this.bones(B,dt||1/60,gz);this.arms(dt||1/60);this.skin()}
}
Object.assign(G,{NardaHero:Hero,NardaSkirt:SKT});
})(typeof window!='undefined'?window:globalThis);
