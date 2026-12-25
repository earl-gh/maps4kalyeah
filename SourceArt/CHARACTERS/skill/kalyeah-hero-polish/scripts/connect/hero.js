// Any of the 12 heroes on the motion code: the shared body bones follow the kid, twist bones share the roll, all other bones follow their parent.
// No skirt, cape, hair, pouch, blink or slingshot rule lives here. Those belong to one hero: see motion/narda.js for finished examples
(function(G){const{RZ,swing,slerp,I,add,sub,mul,mv,mm,tr,nz,rot,D2}=G.KidMath;
const dec=(s,A)=>{const b=typeof atob=='function'?Uint8Array.from(atob(s),c=>c.charCodeAt(0)):new Uint8Array(Buffer.from(s,'base64'));return new A(b.buffer,b.byteOffset,b.byteLength/A.BYTES_PER_ELEMENT)};
class AnyHero{
  constructor(N){this.D=N;this.ix={};N.names.forEach((b,i)=>this.ix[b]=i);const n=this.n=N.n;this.V=dec(N.v,Float32Array);this.N0=dec(N.nn,Float32Array);this.uv=dec(N.uv,Float32Array);this.T=dec(N.T,Uint16Array);this.src=dec(N.src,Int32Array);this.wi=dec(N.wi,Uint8Array);this.ww=dec(N.ww,Float32Array);this.pos=new Float32Array(n*3);this.nor=new Float32Array(n*3);this.M=new Float32Array(N.names.length*12);this.R=[];this.P=[]}
  h(b){return this.D.H[this.ix[b]]}
  reset(){}
  // a hero adds its own bones here: return a turn for bone b, or undefined to follow the parent
  own(b,B,dt,gz){}
  bones(B,dt,gz){const{names,pa,H,al,FC}=this.D,{R,P}=this,rf={l:RZ(-FC.l),r:RZ(-FC.r)};
    names.forEach((b,i)=>{const q=b[b.length-1],p=pa[i];let r;
      if(p<0){R[i]=I;P[i]=[0,0,0];return}
      if(b=='pelvis'){R[i]=B.R.pelvis;P[i]=B.P.pelvis.slice();return}
      if(/^(foot|ball)_/.test(b))r=mm(B.R[b],rf[q]);
      else if(/^lowerarm_[lr]$/.test(b))r=B.TW[q][1];
      else if(b.startsWith('lowerarm_twist'))r=mm(B.TW[q][1],rot(B.A[q].f,B.TW[q][2]*(b.includes('02')?.42:.86)));
      else if(b.startsWith('upperarm_twist')){const a=B.A[q],ch=B.R['clavicle_'+q],Gm=B.TW[q][0],S=mm(swing(mv(ch,a.u),mv(Gm,a.u)),ch),Q=mm(tr(S),Gm),an=Math.atan2(((Q[7]-Q[5])*a.u[0]+(Q[2]-Q[6])*a.u[1]+(Q[3]-Q[1])*a.u[2])/2,(Q[0]+Q[4]+Q[8]-1)/2)/D2;r=mm(S,rot(a.u,an*(b.includes('01')?.18:.6)))}
      else if(b.startsWith('thigh_twist')){const u=nz(sub(this.h('calf_'+q),this.h('thigh_'+q))),S=mm(swing(mv(B.R.pelvis,u),mv(B.R['thigh_'+q],u)),B.R.pelvis);r=slerp(S,B.R['thigh_'+q],b.includes('01')?.35:.7)}
      else if(b.startsWith('calf_twist')){const u=nz(sub(this.h('foot_'+q),this.h('calf_'+q))),Rf=mm(B.R['foot_'+q],rf[q]),C=B.R['calf_'+q],S=mm(swing(mv(Rf,u),mv(C,u)),Rf);r=slerp(C,S,b.includes('01')?.5:.25)}
      else r=this.own(b,B,dt,gz)||B.R[al[b]]||(b.includes('metacarpal')&&B.R[b])||R[p];
      R[i]=r;P[i]=add(P[p],mv(R[p],sub(H[i],H[p])))})}
  skin(){const{V,N0,pos,nor,wi,ww,n,M}=this,H=this.D.H;for(let i=0;i<this.R.length;i++){const m=this.R[i],p=this.P[i],h=H[i],o=i*12;for(let r=0;r<3;r++){M[o+r*4]=m[r*3];M[o+r*4+1]=m[r*3+1];M[o+r*4+2]=m[r*3+2];M[o+r*4+3]=p[r]-(m[r*3]*h[0]+m[r*3+1]*h[1]+m[r*3+2]*h[2])}}
    for(let i=0,j=0,k=0;i<n;i++,j+=3,k+=4){const vx=V[j],vy=V[j+1],vz=V[j+2],a=N0[j],b=N0[j+1],c=N0[j+2];let x=0,y=0,z=0,s=0,t=0,u=0;for(let e=0;e<4;e++){const g=ww[k+e];if(!g)continue;const o=wi[k+e]*12;x+=g*(M[o]*vx+M[o+1]*vy+M[o+2]*vz+M[o+3]);y+=g*(M[o+4]*vx+M[o+5]*vy+M[o+6]*vz+M[o+7]);z+=g*(M[o+8]*vx+M[o+9]*vy+M[o+10]*vz+M[o+11]);s+=g*(M[o]*a+M[o+1]*b+M[o+2]*c);t+=g*(M[o+4]*a+M[o+5]*b+M[o+6]*c);u+=g*(M[o+8]*a+M[o+9]*b+M[o+10]*c)}pos[j]=x;pos[j+1]=y;pos[j+2]=z;const l=Math.hypot(s,t,u)||1;nor[j]=s/l;nor[j+1]=t/l;nor[j+2]=u/l}}
  run(B,dt,gz){this.bones(B,dt,gz);this.skin()}
}
G.AnyHero=AnyHero;
})(typeof window!='undefined'?window:globalThis);
