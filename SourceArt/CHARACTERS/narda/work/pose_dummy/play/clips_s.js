// walk or run, normal jumps, one slide
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)},A={inset:'air'};
add('Idle',3.0,t=>({}),{inset:'body'});
add('Walk',5.2,t=>({my:.75*B(t,.3,4.5)}),A);
add('Walk to the side',3.6,t=>({mx:.75*(B(t,.3,1.7)-B(t,1.7,3.1))}),A);
add('Backward walk',3.4,t=>({my:-.75*B(t,.3,2.9)}),A);
add('Idle jump',2.2,t=>({jump:J(t,.5)}),A);
add('Walking jump',3.0,t=>({my:.75*B(t,.2,2.6),jump:J(t,1.1)}),A);
add('Backward jump',3.0,t=>({my:-.75*B(t,.2,2.6),jump:J(t,1.1)}),A);
add('Run',4.0,t=>({my:B(t,.3,3.3)}),A);
add('Run, running jump',3.6,t=>({my:B(t,.2,3.1),jump:J(t,1.4)}),A);
add('Walk + button: crouch',3.6,t=>({my:.75*B(t,.2,3.2),act:t>1.1&&t<2.5}),A);
add('Run + button: knee slide',3.6,t=>({my:B(t,.2,3.2),act:t>1.1&&t<2.3}),A);
add('Run to the side + button: knee slide',3.6,t=>({mx:-B(t,.2,3.2),act:t>1.1&&t<2.3}),A);
add('Backward walk + button: quick step back',3.4,t=>({my:-.75*B(t,.2,3.0),act:J(t,1.4)}),A);
module.exports=C;
