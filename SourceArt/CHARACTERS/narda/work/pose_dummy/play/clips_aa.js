// no bunny hop. The walking jump is a running jump with less power
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)},C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
const W=(l,w,yaw)=>{const a=(w-yaw)/57.2958;return{mx:-l*Math.sin(a),my:l*Math.cos(a),yaw}};
add('Walking jump',5.2,t=>({my:.75*B(t,.2,4.8),jump:J(t,1.0)||J(t,2.9)}));
add('Running jump',5.0,t=>({my:B(t,.2,4.6),jump:J(t,1.1)||J(t,3.0)}));
add('Walking jump to the side',3.6,t=>({mx:.75*B(t,.2,3.2),jump:J(t,1.2)}),{inset:'air'});
add('Walking jump: full turn',3.6,t=>({...W(.75*B(t,.2,3.2),0,360*sm((t-1.15)/.9)),jump:J(t,1.1)}));
add('Jump pressed again at landing: no bunny hop',4.2,t=>({my:.75*B(t,.2,3.8),jump:t>=1.0&&t<2.05&&(t*10%1)<.2}));
add('Walking jump, then run, running jump',4.8,t=>({my:t<2.1?.75*B(t,.2,9):B(t,0,4.4),jump:J(t,1.0)||J(t,2.9)}));
add('Idle jump',2.4,t=>({jump:J(t,.5)}));
add('Backward jump',3.2,t=>({my:-.75*B(t,.2,2.8),jump:J(t,1.1)}));
module.exports=C;
