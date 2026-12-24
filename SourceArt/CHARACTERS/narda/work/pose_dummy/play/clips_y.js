// looser normal jumps, stricter jump rules
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)},Y=(t,a,d,g)=>g*sm((t-a)/d),C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
const W=(l,w,yaw)=>{const a=(w-yaw)/57.2958;return{mx:-l*Math.sin(a),my:l*Math.cos(a),yaw}},H=(a,b)=>t=>({jump:J(t,a),hop:t>=a&&t<b});
const h1=H(.9,4.6),h2=H(.9,3.4),h3=H(.9,4.4);
add('Idle jump',3.8,t=>({jump:J(t,.5)||J(t,2.0)}));
add('Walking jump',5.0,t=>({my:.75*B(t,.2,4.6),jump:J(t,1.0)||J(t,2.8)}));
add('Backward jump',3.4,t=>({my:-.75*B(t,.2,3.0),jump:J(t,1.1)}));
add('Bunny hop chain',6.2,t=>({my:.75*B(t,.2,5.8),...h1(t)}));
add('Bunny hop to the side',4.8,t=>({mx:.75*B(t,.2,4.4),...h2(t)}),{inset:'air'});
add('Look to another side: chain stops',5.4,t=>({...W(.75*B(t,.2,5.0),0,Y(t,2.75,.6,90)),...h3(t)}));
add('Stick to another side: chain stops',5.4,t=>({my:.75*B(t,.2,3.0),mx:.75*B(t,3.0,5.0),...h3(t)}));
add('Running jump: next one only after running again',5.6,t=>({my:B(t,.2,5.2),jump:J(t,1.2)||J(t,1.6)||J(t,2.04)||J(t,3.3)}));
add('Knee slide into running jump',4.2,t=>({my:B(t,.2,3.8),act:J(t,1),jump:J(t,1.6)}));
module.exports=C;
