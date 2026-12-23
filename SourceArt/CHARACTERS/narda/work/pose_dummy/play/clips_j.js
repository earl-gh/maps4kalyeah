// combat jog on stairs and bumps
const B=(t,a,b)=>t>=a&&t<b?1:0,C=[];const add=(n,sub,T,fn,o)=>C.push(Object.assign({n,sub,T,fn},o));
add('Combat jog on stairs','15 cm steps, two at a time',6.4,t=>({my:.75*B(t,.2,5.6)}),{terr:'stair',inset:'feet'});
add('Combat jog on bumps','Bumps up to 13 cm',3.8,t=>({my:.75*B(t,.2,3)}),{terr:'rough',inset:'feet'});
C.forEach((c,i)=>{c.i=i;c.t0=i*2.7});module.exports=C;
