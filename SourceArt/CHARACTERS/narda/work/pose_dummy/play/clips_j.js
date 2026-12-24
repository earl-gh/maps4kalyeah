// combat jog on stairs and bumps, roll on bumps
const B=(t,a,b)=>t>=a&&t<b?1:0,C=[];const add=(n,sub,T,fn,o)=>C.push(Object.assign({n,sub,T,fn},o));let q=false;
add('Combat jog on stairs','15 cm steps, two at a time',6.4,t=>({my:.75*B(t,.2,5.6)}),{terr:'stair',inset:'feet'});
add('Quick step back on stairs','',3.2,t=>({my:t<.2?0:t<1.5?1:t<2.1&&t>=1.6?-1:0,act:t>=1.6&&t<1.7}),{terr:'stair',inset:'feet'});
add('Roll right on bumps','Bumps up to 13 cm',3.2,t=>({my:B(t,.2,1.0),mx:B(t,1.0,2.6),act:t>=1.3&&t<1.4}),{terr:'rough',inset:'body'});
add('Jump on a hill','',3.2,t=>({my:B(t,.2,2.6),jump:t>=1.0&&t<1.016}),{terr:'hill',inset:'air'});
C.forEach((c,i)=>{c.i=i;c.t0=i*2.7});module.exports=C;
const add2=(n,sub,T,fn,o)=>{const c=Object.assign({n,sub,T,fn},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)},J=(t,a)=>t>=a&&t<a+.016;
add2('Jump, on the spot','',2.0,t=>({jump:J(t,.4)}),{inset:'air'});
add2('Run, jump, stop on landing','',2.8,t=>({my:B(t,.2,1.72),jump:J(t,1.0)}),{inset:'air'});
add2('Combat jog, jump, stop on landing','',2.8,t=>({my:.75*B(t,.2,1.72),jump:J(t,1.0)}),{inset:'air'});
add2('Run, jump off a high ledge','2.4 m drop',3.2,t=>({my:B(t,.2,2.9),jump:J(t,1.0)}),{inset:'air',wall:[-260,260,-400,300,240]});
add2('Jump off a high ledge, stop','2.4 m drop',3.2,t=>({my:.75*B(t,.2,1.7),jump:J(t,1.0)}),{inset:'air',wall:[-260,260,-300,300,240]});

// speed makes the jump
add2('Idle jump','',1.9,t=>({jump:J(t,.4)}),{inset:'air'});
add2('Jog jump','',2.7,t=>({my:.75*B(t,.2,2.2),jump:J(t,1.0)}),{inset:'air'});
add2('Running jump','',3.9,t=>({my:B(t,.2,3.4),jump:J(t,2.1)}),{inset:'air'});
add2('Cliff edge running jump','3 m drop, run up from afar',4.6,t=>({my:B(t,.2,4.1),jump:J(t,2.43)}),{inset:'air',wall:[-300,300,-1240,300,300]});
add2('Running jump down a slope','20 degree slope',4.4,t=>({my:B(t,.2,3.9),jump:J(t,2.35)}),{terr:'down',inset:'air'});
add2('Backward jog jump','',2.7,t=>({my:-.75*B(t,.2,2.2),jump:J(t,1.0)}),{inset:'air'});
