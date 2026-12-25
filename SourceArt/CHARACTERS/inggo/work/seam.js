// distance between the two copies of a seam point, body only
const S='./site/';for(const f of['core','narda','drape','inggo'])require(S+f+'.js');const N=require(S+'inggo.json');
const M={idle:f=>({}),run:f=>({my:1}),shoot:f=>({fire:f>20,aim:f>20}),jump:f=>({my:1,jump:f==40}),strafe:f=>({mx:1})};
for(const n in M){const P=new KidPlayer(N.K,[]),H=new InggoHero(N);let pr=null;let w=[0];
for(let f=0;f<110;f++){P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},M[n](f)),1/60);H.run(P.B,1/60,(x,y,z)=>P.gz(x,y,z));
 if(!pr){pr=[];const V=H.V0||H.V,k=new Map;for(let i=0;i<N.part.length;i++){const p=N.part[i];if(!/chest|arm_|head/.test(p))continue;const q=[0,1,2].map(c=>Math.round(V[i*3+c]*50)).join();if(!k.has(q))k.set(q,[]);k.get(q).push(i)}for(const l of k.values())for(let a=1;a<l.length;a++)if(N.part[l[0]]!=N.part[l[a]])pr.push([l[0],l[a]])}
 for(const[a,b]of pr){const d=Math.hypot(...[0,1,2].map(c=>H.pos[a*3+c]-H.pos[b*3+c]));if(d>w[0])w=[d,f,N.part[a],N.part[b],...[0,1,2].map(c=>+(H.V0||H.V)[a*3+c].toFixed(1))]}}
console.log(n,'pairs',pr.length,'worst',w.join(' '))}
