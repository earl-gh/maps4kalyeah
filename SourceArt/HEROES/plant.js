// The pose of planting, taken from workshop/splitter/pose.js: kneel, lean into it, right hand on the straight handle.
// PLANT(P, lift): lift in cm of how far the point is out of the ground. The handle stands where the wrist is easiest; that place is searched once.
(()=>{const M=KidMath,{add,sub,mul,mv,mm,tr,nz,cross,dot,len}=M,cols=(x,y,z)=>[x[0],y[0],z[0],x[1],y[1],z[1],x[2],y[2],z[2]],GZ=25.8,V=[51,37,37,3,65,37,39,0,60,45,30,0,49,39,30,0,55,18,-13,-10,3,6,13];let K0=null;
window.PLANT=(P,lift)=>{const B=P.B,N=B.K,A=N.sl.A,ps=P.pose,z0=nz([-.071,.008,.997]),x0=nz(cross([0,1,0],z0)),mr=v=>[-v[0],v[1],v[2]],zl=mr(mv(A,z0)),xl=mr(mv(A,x0)),L=cols(xl,cross(zl,xl),zl),pl=mr(add(sub(add(mv(A,[-.06,-.09,1.11]),N.sl.t),B.h('hand_l')),add(mul(B.A.l.pn,-.85),mul(B.A.l.g,.3))));
 ps.Rc=mm(M.RX(24-lift*1.1),ps.Rc);const o=P.p,pole=[-.8,.3,-.6];
 const go=(w,n)=>{const z=nz([Math.tan(w.side/57.3),-Math.tan(w.fwd/57.3),1]),G=add(o,[w.x,w.y,GZ*z[2]+lift]),h=nz(cross(z,[1,0,0])),k=cross(z,h),x=add(mul(h,Math.cos(w.a)),mul(k,Math.sin(w.a))),Fr=cols(x,cross(z,x),z),R=mm(Fr,tr(L)),q=sub(G,mv(R,pl));const kp=B.kp&&JSON.parse(JSON.stringify(B.kp));let q1=q;
  for(let j=0;j<n;j++){if(kp)B.kp=JSON.parse(JSON.stringify(kp));ps.arm.r.ik={p:q1,R,pole};B.solve(ps);q1=add(q1,sub(q,B.P.hand_r))}if(kp)B.kp=kp;
  const f=nz(sub(B.P.hand_r,B.P.lowerarm_r)),m=nz(sub(B.P.middle_01_r,B.P.hand_r)),e=len(sub(B.P.hand_r,q)),b=Math.acos(M.cl(dot(f,m),-1,1))*57.3;return{c:e*20+b+(Math.abs(w.fwd)+Math.abs(w.side))*.4,e,b,w,Fr,G,z}};
 if(!K0){const u=(P.K.size||1)/(P.K.size?1:1);let best=null;for(const x of[-20,-14,-8])for(const y of[-56,-50,-44,-38])for(const fwd of[0,10,20])for(const side of[-12,0])for(let i=0;i<24;i++){const r=go({x:x*u,y:y*u,fwd,side,a:i*Math.PI/12},2);if(!best||r.c<best.c)best=r}K0=best.w;window.PLANTINFO={miss:best.e,wrist:best.b,w:best.w}}
 const r=go(K0,10);B.hand('r',V);window.PLANTAT={p:sub(sub(r.G,mul(r.z,GZ)),o),R:r.Fr,miss:r.e}}})();
