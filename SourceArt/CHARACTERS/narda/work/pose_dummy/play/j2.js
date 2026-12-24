const {rep,run,v}=require('./judge.js');const C=require('./clips.js');
rep('walk',C[1].fn,3.2,2.4);const R=rep('run',C[4].fn,4.6,3.3);rep('strafe run',C[6].fn,1.4);rep('run back',C[7].fn,2.6,1.9);rep('crouch walk',C[9].fn,2.8,2.2);
const M=(n,i,T)=>{const L=run(C[i].fn,T||C[i].T);let mx=0,a=0,b=0,r=0;for(let k=1;k<L.length;k++){const w=v(L,k);if(w>mx){mx=w;a=L[k].t}if(L[k].p[2]>1){b++;r=Math.max(r,L[k].p[2])}}
 // when does the body first visibly react (head, chest or hand moves over 2 cm against rest)
 const e={13:.4,14:.4,16:.4,18:.4,8:.5}[i];let re='';if(e){const o=L[59+Math.round(e*60)];for(let k=60+Math.round(e*60);k<L.length;k++){const d=Math.max(...['h','s','pe'].map(q=>Math.hypot(...L[k][q].map((x,j)=>x-o[q][j]))));if(d>4){re=((L[k].t-e)*1000).toFixed(0);break}}}
 let lo=1e9,hi=0;L.slice(60).forEach(l=>{lo=Math.min(lo,l.h[2]-l.p[2]);hi=Math.max(hi,l.h[2]-l.p[2])});
 console.log(n.padEnd(14),'peak',mx.toFixed(0),'@',a.toFixed(2),'dist',Math.hypot(L.at(-1).p[0]-L[60].p[0],L.at(-1).p[1]-L[60].p[1]).toFixed(0),'air s',(b/60).toFixed(2),'height',r.toFixed(0),'visible react ms',re,'head low/high',lo.toFixed(0),hi.toFixed(0))};
M('dash f',13);M('dash r',14);M('dash b',16);M('run dash',17);M('jump',18);M('run jump',19);M('side jump',20);M('dash jump',21);M('crouch',8);
// ranges in a steady run
const s=R.filter(l=>l.t>1.5&&l.t<3);const rg=f=>{const a=s.map(f);return (Math.max(...a)-Math.min(...a)).toFixed(1)};console.log('run steady: head bob',rg(l=>l.h[2]),'pelvis bob',rg(l=>l.pe[2]),'hand fore-aft',rg(l=>l.hr[1]-l.p[1]),'hand up',rg(l=>l.hr[2]),'hand side',rg(l=>l.hr[0]-l.p[0]));
let st=0;for(let k=1;k<s.length;k++)if((s[k-1].fl[1]-s[k-1].p[1]>0)!=(s[k].fl[1]-s[k].p[1]>0))st++;console.log('steps per s',(st/1.5).toFixed(1));
const id=run(C[0].fn,6).filter(l=>l.t>0);const ir=(k,x)=>{const a=id.map(l=>l[k][x]);return (Math.max(...a)-Math.min(...a)).toFixed(1)};console.log('idle range cm head',ir('h',0),ir('h',2),'hand',ir('hr',0),ir('hr',2));
