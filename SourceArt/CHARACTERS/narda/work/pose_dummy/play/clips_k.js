// the jumps and the knee slide
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,C=[],sm=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)},add=(n,sub,T,fn,o)=>{const c=Object.assign({n,sub,T,fn},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('Idle jump','',2.1,t=>({jump:J(t,.4)}),{inset:'air'});
add('Jog jump','',2.9,t=>({my:.75*B(t,.2,2.4),jump:J(t,1.0)}),{inset:'air'});
add('Running jump','',4.0,t=>({my:B(t,.2,3.5),jump:J(t,2.1)}),{inset:'air'});
add('Cliff edge running jump','3 m drop, run up from afar',4.7,t=>({my:B(t,.2,4.2),jump:J(t,2.43)}),{inset:'air',wall:[-300,300,-1240,300,300]});
add('Running jump down a slope','20 degree slope',4.5,t=>({my:B(t,.2,4.0),jump:J(t,2.35)}),{terr:'down',inset:'air'});
add('Backward jog jump','',2.9,t=>({my:-.75*B(t,.2,2.4),jump:J(t,1.0)}),{inset:'air'});
add('Knee slide','Hold the button',3.6,t=>({my:B(t,.2,3.1),act:B(t,1.2,2.6)}),{inset:'air'});
add('Knee slide, aiming','The camera turns, the slide goes on',3.6,t=>({my:B(t,.2,3.0),act:B(t,1.2,2.6),aim:t>1.3&&t<2.5,yaw:34*sm((t-1.5)/.35)-34*sm((t-2.1)/.4)}),{inset:'air'});
add('Knee slide into jump','',3.7,t=>({my:B(t,.2,3.2),act:B(t,1.2,1.85),jump:J(t,1.8)}),{inset:'air'});
add('Knee slide down a slope','20 degree slope',4.6,t=>({my:B(t,.2,4.2),act:B(t,1.75,3.6),aim:t>2.2&&t<3.2}),{terr:'down',inset:'air'});
module.exports=C;
