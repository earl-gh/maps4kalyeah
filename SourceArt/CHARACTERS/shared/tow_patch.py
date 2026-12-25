p='__WORK__/bp/bk/jumong_rel0.js';s=open(p).read()
a=s.index("    this.float(W,dt);this.live1(W,");b=s.index("this.put(W);",a);s=s[:a]+"    this.cape(W,dt);"+s[b:]
a=s.index("  // the towel floats like her hair");b=s.index("  // hair and the ends of the headband",a)
s=s[:a]+r"""  // the towel is real cloth. Every point has its own weight and speed; air presses on it where it faces the wind; threads do not stretch, the weave shears and bends easily. Only the tucked end is held. Small time steps, so it stays soft and calm
  cape(W,dt){const D=this.D,X=this.ix,o=D.tow.o,w=D.tow.w,rows=Math.round(W.n/w),N=W.n,C=this.CL,T=C.tank,Z=TC,t=W.t;let c=W.cp;
    if(!c){const id=(r,k)=>W.loc.get(o+r*w+k),L=[],add_=(a,b,s,m)=>{const A=a*3,B=b*3;L.push([a,b,Math.hypot(W.p0[A]-W.p0[B],W.p0[A+1]-W.p0[B+1],W.p0[A+2]-W.p0[B+2]),s,m])};
      // m: 0 thread, 1 across the weave, 2 bend
      for(let r=0;r<rows;r++)for(let k=0;k<w;k++){const i=id(r,k);if(r+1<rows)add_(i,id(r+1,k),Z.st,0);if(k+1<w)add_(i,id(r,k+1),Z.st,0);if(r+1<rows&&k+1<w){add_(i,id(r+1,k+1),Z.sh,1);add_(id(r,k+1),id(r+1,k),Z.sh,1)}if(r+2<rows)add_(i,id(r+2,k),Z.bd,2);if(k+2<w)add_(i,id(r,k+2),Z.bd,2)}
      const F=n=>new Float64Array(n);c=W.cp={A:Int32Array.from(L,l=>l[0]*3),B:Int32Array.from(L,l=>l[1]*3),l0:Float64Array.from(L,l=>l[2]),s:Float64Array.from(L,l=>l[3]),m:Uint8Array.from(L,l=>l[4]),x:F(N*3),v:F(N*3),q:F(N*3),n:F(N*3),t0:F(N*3),hold:F(N),k:F(N),r:F(N),cp:F(N*3),cn:F(N*3),cu:F(N*3),ok:new Uint8Array(N),tm:0,new_:1,
        b:[...Array(T.n).keys()].filter(i=>T.p0[i*3+1]>-1&&T.p0[i*3+2]>62),pb:null};
      for(let r=0;r<rows;r++)for(let k=0;k<w;k++){const i=id(r,k);c.hold[i]=1-sm(cl((r-Z.r0)/Z.r1,0,1));c.k[i]=k;c.r[i]=r}}
    const x=c.x,v=c.v,q=c.q,P=[this.P[X.head],this.P[X.upperarm_l],this.P[X.lowerarm_l],this.P[X.upperarm_r],this.P[X.lowerarm_r],this.P[X.hand_l],this.P[X.hand_r],this.P[X.neck_01]].map(a=>a.slice());
    // his back: the live shirt under every point, now and one frame before
    const S=T.x,SN=T.NN,nb=c.b;if(!c.pb||c.new_||Math.hypot(t[0]-c.t0[0],t[1]-c.t0[1],t[2]-c.t0[2])>60){x.set(t);v.fill(0);c.t0.set(t);c.pb=Float64Array.from(S);c.pj=P;c.vb=[0,0,0];c.new_=0}
    const vb=[0,1,2].map(e=>{let s=0;for(let i=0;i<N;i+=9)s+=t[i*3+e]-c.t0[i*3+e];return s/Math.ceil(N/9)/dt});c.tm+=dt;const sp=Math.hypot(vb[0],vb[1],vb[2])*Z.wd,ov=c.vb;c.vb=vb;{const e=[0,1,2].map(g=>(vb[g]-ov[g])*Z.ina);for(let i=0;i<N;i++)for(let g=0;g<3;g++)v[i*3+g]+=e[g]}
    for(let i=0;i<N;i++){const j=i*3,px=x[j]+vb[0]*dt,py=x[j+1]+vb[1]*dt,pz=x[j+2]+vb[2]*dt;let b=1e9,bi=-1;for(const u of nb){const e=u*3,dx=px-S[e],dy=py-S[e+1],dz=pz-S[e+2],d=dx*dx+dy*dy+dz*dz;if(d<b){b=d;bi=u}}let W_=0,a=[0,0,0],n=[0,0,0],m=[0,0,0];for(const u of nb){const e=u*3,dx=S[bi*3]-S[e],dy=S[bi*3+1]-S[e+1],dz=S[bi*3+2]-S[e+2];if(dx*dx+dy*dy+dz*dz>9)continue;const ex=px-S[e],ey=py-S[e+1],ez=pz-S[e+2],g=Math.exp(-(ex*ex+ey*ey+ez*ez-b)*.35),l=Math.hypot(SN[e],SN[e+1],SN[e+2])||1;W_+=g;for(let f=0;f<3;f++){a[f]+=g*S[e+f];n[f]+=g*SN[e+f]/l;m[f]+=g*(S[e+f]-c.pb[e+f])}}const l=Math.hypot(...n)||1;c.ok[i]=b<150?1:0;for(let f=0;f<3;f++){c.cp[j+f]=a[f]/W_;c.cn[j+f]=n[f]/l;c.cu[j+f]=m[f]/W_}}
    const W1=1-Z.wd,NS=Z.n,h=dt/NS,tri=W.tri,ne=c.A.length,Rb=this.R[X.spine_03],bk=mv(Rb,[0,1,0]),sd=mv(Rb,[1,0,0]),up=nz(add(mv(Rb,[0,0,1]),[0,0,1])),tp=(()=>{const i=W.loc.get(o+Z.r0*w+(w>>1))*3;return[t[i],t[i+1],t[i+2]]})();
    for(let s=1;s<=NS;s++){const f=s/NS,n=c.n;n.fill(0);for(let e=0;e<tri.length;e+=3){const a=tri[e]*3,b=tri[e+1]*3,d=tri[e+2]*3,ux=x[b]-x[a],uy=x[b+1]-x[a+1],uz=x[b+2]-x[a+2],wx=x[d]-x[a],wy=x[d+1]-x[a+1],wz=x[d+2]-x[a+2],p=uy*wz-uz*wy,r=uz*wx-ux*wz,g=ux*wy-uy*wx;for(const y of[a,b,d]){n[y]+=p;n[y+1]+=r;n[y+2]+=g}}
      const tt=c.tm-dt*(1-f),gust=1+.16*Math.sin(tt*2.3)+.10*Math.sin(tt*5.1+1);
      for(let i=0;i<N;i++){const j=i*3;q[j]=x[j];q[j+1]=x[j+1];q[j+2]=x[j+2];if(c.hold[i]>=1)continue;const l=Math.hypot(n[j],n[j+1],n[j+2])||1,a=n[j]/l,b=n[j+1]/l,g=n[j+2]/l;
        // air rolls off his back in slow whirls that travel down the cloth and are not the same left and right
        const d=c.r[i]/(rows-1),y=c.k[i]/(w-1)*2-1,wh=(Z.w0+sp*Z.w1*d)*(Math.sin(tt*(4+sp*.009)-d*5.5+y*1.3)+.6*Math.sin(tt*(6.3+sp*.012)-d*8+y*2.9+2)),wa=sp*Z.w2*Math.sin(tt*3.1-d*3+1);
        const rx=bk[0]*wh+sd[0]*wa-(v[j]-vb[0]*W1)*gust,ry=bk[1]*wh+sd[1]*wa-(v[j+1]-vb[1]*W1)*gust,rz=bk[2]*wh+sd[2]*wa-(v[j+2]-vb[2]*(vb[2]<0?Z.dn:W1))*gust,vn=rx*a+ry*b+rz*g,k=Math.min(Z.an*Math.abs(vn)+Z.al,.35/h)*vn*h,kt=Z.at*h;
        v[j]+=a*k+rx*kt;v[j+1]+=b*k+ry*kt;v[j+2]+=g*k+rz*kt-Z.g*h;x[j]+=v[j]*h;x[j+1]+=v[j+1]*h;x[j+2]+=v[j+2]*h}
      const pin=()=>{for(let i=0;i<N;i++){const y=c.hold[i];if(!y)continue;const j=i*3,z=y>=1?1:y*y*.5;for(let e=0;e<3;e++){const g=c.t0[j+e]+(t[j+e]-c.t0[j+e])*f;x[j+e]+=(g-x[j+e])*z}}};pin();
      for(let it=0;it<Z.it;it++)for(let u=0;u<ne;u++){const e=(s+it)&1?ne-1-u:u,A=c.A[e],B=c.B[e],wa=c.hold[A/3]>=1?0:1,wb=c.hold[B/3]>=1?0:1;if(!(wa+wb))continue;const dx=x[B]-x[A],dy=x[B+1]-x[A+1],dz=x[B+2]-x[A+2],l=Math.sqrt(dx*dx+dy*dy+dz*dz)||1e-6,l0=c.l0[e];let g=(l-l0)/l*c.s[e];if(c.m[e]!=0&&l>l0)g=c.m[e]==1?(l-l0)/l*c.s[e]:(l-l0)/l*.02;g/=wa+wb;x[A]+=dx*g*wa;x[A+1]+=dy*g*wa;x[A+2]+=dz*g*wa;x[B]-=dx*g*wb;x[B+1]-=dy*g*wb;x[B+2]-=dz*g*wb}
      // his back, arms, neck and head are solid
      const cap=P.map((p,e)=>[0,1,2].map(g=>c.pj[e][g]+(p[g]-c.pj[e][g])*f)),CP=[[cap[1],cap[2],Z.ra],[cap[3],cap[4],Z.ra],[cap[2],cap[5],Z.rf],[cap[4],cap[6],Z.rf]].map(([a,b,r])=>{const d=sub(b,a);return[a,d,dot(d,d),r]});
      for(let i=0;i<N;i++){if(c.hold[i]>=1)continue;const j=i*3;if(c.ok[i]){const g=1-f,px=c.cp[j]-c.cu[j]*g,py=c.cp[j+1]-c.cu[j+1]*g,pz=c.cp[j+2]-c.cu[j+2]*g,a=c.cn[j],b=c.cn[j+1],e=c.cn[j+2],u=(x[j]-px)*a+(x[j+1]-py)*b+(x[j+2]-pz)*e;if(u<Z.gap){const m=Z.gap-u;x[j]+=a*m;x[j+1]+=b*m;x[j+2]+=e*m;/* rub */const mx=c.cu[j]/NS,my=c.cu[j+1]/NS,mz=c.cu[j+2]/NS;let sx=x[j]-q[j]-mx,sy=x[j+1]-q[j+1]-my,sz=x[j+2]-q[j+2]-mz;const sn=sx*a+sy*b+sz*e,k=Z.fr;x[j]-=(sx-sn*a)*k;x[j+1]-=(sy-sn*b)*k;x[j+2]-=(sz-sn*e)*k}}
        for(const[a,d,dd,r]of CP){const ex=x[j]-a[0],ey=x[j+1]-a[1],ez=x[j+2]-a[2],u=cl((ex*d[0]+ey*d[1]+ez*d[2])/dd,0,1),gx=ex-d[0]*u,gy=ey-d[1]*u,gz=ez-d[2]*u,l2=gx*gx+gy*gy+gz*gz;if(l2<r*r){const l=Math.sqrt(l2)||1e-3,m=(r-l)/l;x[j]+=gx*m;x[j+1]+=gy*m;x[j+2]+=gz*m}}
        {const p=cap[0],gx=x[j]-p[0],gy=x[j+1]-p[1],gz=x[j+2]-p[2]-7,l=Math.hypot(gx,gy,gz);if(l<Z.rh){const m=(Z.rh-l)/(l||1);x[j]+=gx*m;x[j+1]+=gy*m;x[j+2]+=gz*m}}
        {/* it may stream level, not stand up over the shoulders */const e=(x[j]-tp[0])*up[0]+(x[j+1]-tp[1])*up[1]+(x[j+2]-tp[2])*up[2],y=e-Z.top;if(y>0){const m=y*.12;x[j]-=up[0]*m;x[j+1]-=up[1]*m;x[j+2]-=up[2]*m}}
        const fl=this.fl+.5;if(x[j+2]<fl)x[j+2]=fl}
      pin();const dm=Math.exp(-Z.dm*h);for(let i=0;i<N*3;i++){v[i]=(x[i]-q[i])/h*dm;if(v[i]>2500)v[i]=2500;else if(v[i]<-2500)v[i]=-2500}}
    c.t0.set(t);c.pb.set(S);c.pj=P;W.x.set(x)}
"""+s[b:]
s=s.replace("\nconst JT={","\n// towel: rows held, thread, shear and bend, air on the flat and along, own weight, whirls, body sizes, steps\nconst TC={wd:.47,ina:.85,r0:6,r1:4,st:.95,sh:.22,bd:.22,an:.011,al:.9,at:1.5,dn:.72,top:3.5,g:850,w0:4,w1:.055,w2:.05,ra:4.4,rf:3.6,rh:14.5,gap:.6,fr:.12,dm:1.4,n:8,it:5};\nconst JT={",1)
s=s.replace("JumongSet:JT}","JumongSet:JT,TowelSet:TC}")
open('__WORK__/jum/site/jumong.js','w').write(s)
