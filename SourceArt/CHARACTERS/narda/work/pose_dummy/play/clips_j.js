// combat jog on stairs and bumps, roll on bumps
const B=(t,a,b)=>t>=a&&t<b?1:0,C=[];const add=(n,sub,T,fn,o)=>C.push(Object.assign({n,sub,T,fn},o));let q=false;
add('Combat jog on stairs','15 cm steps, two at a time',6.4,t=>({my:.75*B(t,.2,5.6)}),{terr:'stair',inset:'feet'});
add('Quick step back on stairs','',3.2,t=>({my:t<.2?0:t<1.5?1:t<2.1&&t>=1.6?-1:0,act:t>=1.6&&t<1.7}),{terr:'stair',inset:'feet'});
add('Roll right on bumps','Bumps up to 13 cm',3.2,t=>({my:B(t,.2,1.0),mx:B(t,1.0,2.6),act:t>=1.3&&t<1.4}),{terr:'rough',inset:'body'});
add('Long jump on a hill','',3.2,t=>({my:B(t,.2,2.6),jump:t>=1.0&&t<1.016}),{terr:'hill',inset:'feet'});
C.forEach((c,i)=>{c.i=i;c.t0=i*2.7});module.exports=C;
