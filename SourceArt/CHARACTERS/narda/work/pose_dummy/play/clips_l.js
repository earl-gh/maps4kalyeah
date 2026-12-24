// jumps, slides on one and two knees, backward moves, stairs down
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,C=[],add=(n,sub,T,fn,o)=>{const c=Object.assign({n,sub,T,fn},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)},sm=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)},A={inset:'air'};
add('One-knee slide','Flat ground',3.0,t=>({my:B(t,.2,2.7),act:B(t,1.1,2.3)}),A);
add('One-knee slide, aiming','',3.0,t=>({my:B(t,.2,2.7),act:B(t,1.1,2.3),aim:t>1.2&&t<2.1,yaw:30*sm((t-1.3)/.3)-30*sm((t-1.8)/.3)}),A);
add('Two-knee slide','Downhill: starts on one knee, then both',4.4,t=>({my:B(t,.2,4.1),act:B(t,1.75,3.4)}),{terr:'down',inset:'air'});
add('Two-knee slide, aiming','Downhill',4.4,t=>({my:B(t,.2,4.1),act:B(t,1.75,3.4),aim:t>2.2&&t<3.1}),{terr:'down',inset:'air'});
add('High jump into two-knee slide','Hold the button before landing',5.0,t=>({my:B(t,.2,4.7),jump:J(t,2.43),act:B(t,3.3,4.4)}),{inset:'air',wall:[-300,300,-1240,300,300]});
add('Slide down stairs','',4.3,t=>({my:B(t,.2,4.0),act:B(t,1.75,3.2)}),{terr:'stair',inset:'air'});
add('Quick step back down stairs','',2.9,t=>({my:t<.2?0:t<1.35?1:t>1.6&&t<2.1?-1:0,act:t>=1.6&&t<1.7}),{terr:'stair',inset:'air'});
add('Combat jog backward','',2.6,t=>({my:-.75*B(t,.2,2.2)}),A);
add('Quick step back','',1.8,t=>({my:-B(t,.4,.8),act:B(t,.4,.5)}),A);
add('Backward jog jump','',2.8,t=>({my:-.75*B(t,.2,2.4),jump:J(t,1.0)}),A);
add('Idle jump','',2.0,t=>({jump:J(t,.4)}),A);
add('Jog jump','',2.8,t=>({my:.75*B(t,.2,2.4),jump:J(t,1.0)}),A);
add('Running jump','',3.4,t=>({my:B(t,.2,3.0),jump:J(t,1.6)}),A);
add('Running jump down a slope','',4.4,t=>({my:B(t,.2,4.0),jump:J(t,2.35)}),{terr:'down',inset:'air'});
add('Slide into jump','',3.2,t=>({my:B(t,.2,2.9),act:B(t,1.1,1.65),jump:J(t,1.6)}),A);
module.exports=C;
