// walk, run, jumps after the reference clips, slide
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)},A={inset:'air'};
add('Walk',3.6,t=>({my:.75*B(t,.2,3.1)}),A);
add('Run',4.0,t=>({my:B(t,.2,3.5)}),A);
add('Walk into run',4.2,t=>({my:.75*B(t,.2,1.7)+B(t,1.7,3.7)}),A);
add('Walk, button = crouch',3.0,t=>({my:.75*B(t,.2,2.6),act:B(t,1.1,2.1)}),A);
add('Running jump',3.4,t=>({my:B(t,.2,3.0),jump:J(t,1.6)}),A);
add('Running jump, twice in a row',4.6,t=>({my:B(t,.2,4.2),jump:J(t,1.6)||J(t,2.75)}),A);
add('Cliff edge running jump',4.4,t=>({my:B(t,.2,4.1),jump:J(t,2.43)}),{inset:'air',wall:[-300,300,-1240,300,300]});
add('Running jump down a slope',4.4,t=>({my:B(t,.2,4.0),jump:J(t,2.35)}),{terr:'down',inset:'air'});
add('Running jump to the side',2.1,t=>({mx:B(t,.2,2.1),jump:J(t,.85)}),A);
add('Run, two-knee slide, jump',3.4,t=>({my:B(t,.2,3.1),act:B(t,1.1,1.65),jump:J(t,1.65)}),A);
add('Walking jump',2.8,t=>({my:.75*B(t,.2,2.4),jump:J(t,1.0)}),A);
add('Walk backward, jump, quick step back',4.0,t=>({my:-.75*B(t,.2,3.5),jump:J(t,1.3),act:J(t,2.7)}),A);
add('Idle jump',2.0,t=>({jump:J(t,.4)}),A);
module.exports=C;
