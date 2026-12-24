// idle, walk, walking jump, backward jump
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)},A={inset:'air'};
add('Idle',7.0,t=>({}),{inset:'body'});
add('Walk',5.0,t=>({my:.75*B(t,.3,4.3)}),A);
add('Walk to the side and back',5.2,t=>({mx:.75*(B(t,.3,1.7)-B(t,1.7,3.1)),my:-.75*B(t,3.1,4.6)}),A);
add('Walking jump',2.9,t=>({my:.75*B(t,.2,2.5),jump:J(t,1.0)}),A);
add('Walking jump, twice in a row',4.0,t=>({my:.75*B(t,.2,3.6),jump:J(t,1.0)||J(t,2.05)}),A);
add('Walking jump to the side',2.9,t=>({mx:.75*B(t,.2,2.5),jump:J(t,1.0)}),A);
add('Backward jump',2.9,t=>({my:-.75*B(t,.2,2.5),jump:J(t,1.0)}),A);
add('Backward jump, quick step back',3.6,t=>({my:-.75*B(t,.2,3.1),jump:J(t,1.0),act:J(t,2.2)}),A);
add('Idle jump',2.0,t=>({jump:J(t,.4)}),A);
add('Walk, run, running jump',4.6,t=>({my:.75*B(t,.2,1.5)+B(t,1.5,4.2),jump:J(t,2.6)}),A);
module.exports=C;
