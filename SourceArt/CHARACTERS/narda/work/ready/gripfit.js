// finger angles that close round the slingshot handle, and the small move of the handle into the palm
require('../pose_dummy/play/core.js');const N=require('./narda.json'),{sub,add,mul,mv,mm,tr,len,nz,dot,rot}=KidMath;const {w}=JSON.parse(require('fs').readFileSync('grip.json'));const A=N.K.A.l,H=b=>N.H[N.names.indexOf(b+'_l')],h0=H('hand');
const E=[A.g,A.k,A.pn],to=p=>[dot(p,A.g),dot(p,A.k),dot(p,A.pn)];// frame is close to square
// handle axis from slices
const sl=[];for(let z=-6;z<=1.5;z+=.75){const s=w.filter(p=>Math.abs(p[1]-z)<.7&&p[2]>-6.2);if(s.length<6)continue;const c=[0,2].map(i=>(Math.min(...s.map(p=>p[i]))+Math.max(...s.map(p=>p[i])))/2),r=[0,2].map(i=>(Math.max(...s.map(p=>p[i]))-Math.min(...s.map(p=>p[i])))/2);sl.push([c[0],z,c[1],(r[0]+r[1])/2])}
const R=sl.map(s=>s[3]).sort((a,b)=>a-b)[sl.length>>1],a0=sl[0].slice(0,3),a1=sl[sl.length-1].slice(0,3),ad=nz(sub(a1,a0));console.log('handle radius',R.toFixed(2),'axis',a0.map(x=>+x.toFixed(1)),a1.map(x=>+x.toFixed(1)));
const mid_=[7.1,-1.5,-3.2];let AD=ad;const turn=b=>{const t=b*Math.PI/180;AD=nz([ad[0]*Math.cos(t)+ad[1]*Math.sin(t),-ad[0]*Math.sin(t)+ad[1]*Math.cos(t),ad[2]])};const dax=(p,o)=>{const q=sub(p,add(mid_,o));return len(sub(q,mul(AD,dot(q,AD))))};
const RR=R*(+process.env.THIN||1);const S=1;let best=null;const FN=['index','middle','ring','pinky'],RF={index:.66,middle:.68,ring:.64,pinky:.56};
const chain=(f,an)=>{const J=[1,2,3].map(i=>H(f+'_0'+i)),tip=add(J[2],mul(sub(J[2],J[1]),1.05)),L=[sub(J[1],J[0]),sub(J[2],J[1]),sub(tip,J[2])];let M=[1,0,0,0,1,0,0,0,1],p=sub(J[0],h0),o=[to(p)];an.forEach((a,i)=>{M=mm(M,rot(A.k,-S*a));p=add(p,mv(M,L[i]));o.push(to(p))});return o};
const cost=(f,an,o)=>{const P=chain(f,an),r=RF[f];let c=0;for(let i=0;i<3;i++)for(const t of[.25,.5,.75,1]){const q=add(P[i],mul(sub(P[i+1],P[i]),t)),g=dax(q,o)-RR-r;c+=g<0?g*g*14:g*g*(t==.5?1:.35)}return c};
for(const be of[0,8,16,24]){turn(be);for(let sx=-3.5;sx<=-.5;sx+=.5)for(let sz=-.4;sz<=1.21;sz+=.4){const o=[sx,0,sz];let tot=0,An=[];for(const f of FN){let b=1e9,ba;for(let m=20;m<=95;m+=5)for(let p=20;p<=110;p+=5)for(const k of[.4,.6,.8]){const c=cost(f,[m,p,p*k],o)+ (m<30?1:0);if(c<b){b=c;ba=[m,p,p*k]}}tot+=b;An.push(ba)}
  // the palm must not press into the wood: flesh under the bones is 1.25 cm at the middle of the palm
  let pal=0;for(const f of FN){const j=to(sub(H(f+'_01'),h0));for(const t of[.45,.7,.95]){const q=mul(j,t);const g=dax(q,o)-RR-(t>.9?.85:1.15);pal+=g<0?g*g*4:g*g*.25}}
  const tb=[1,2].map(i=>to(sub(H('thumb_0'+i),h0)));let th=0;for(const q of tb){const g=dax(q,o)-RR-.8;if(g<0)th+=g*g*3}
  let bend=0;for(const a of An)bend+=Math.pow((190-Math.min(190,a[0]+a[1]+a[2]))/60,2)*.5;const c=tot+pal+th+bend;if(!best||c<best.c)best={c,o,An,tot,pal,th,be}}}
console.log(JSON.stringify(best));const ow=add(add(mul(A.g,best.o[0]),mul(A.k,best.o[1])),mul(A.pn,best.o[2]));console.log('move of the prop in the hand, cm',ow.map(x=>+x.toFixed(2)));require('fs').writeFileSync('gripfit.json',JSON.stringify({an:best.An,off:ow,be:best.be,mid:mid_,a0,a1,th:+process.env.THIN||1}))
