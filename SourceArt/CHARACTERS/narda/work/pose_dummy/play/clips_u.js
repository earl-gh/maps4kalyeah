// bunny hop: only from a walking jump, a change of direction ends it
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)},Y=(t,a,d,g)=>g*sm((t-a)/d),C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
const W=(l,w,yaw)=>{const a=(w-yaw)/57.2958;return{mx:-l*Math.sin(a),my:l*Math.cos(a),yaw}},H=(a,b)=>t=>({jump:J(t,a),hop:t>=a&&t<b});
const h1=H(.9,4.6),h2=H(.9,3.4),h3=H(.9,4.4),h4=H(.9,4.2);
add('Walk, bunny hop chain',6.2,t=>({my:.75*B(t,.2,5.8),...h1(t)}));
add('Bunny hop to the side',4.8,t=>({mx:.75*B(t,.2,4.4),...h2(t)}),{inset:'air'});
add('Bunny hop backward',4.8,t=>({my:-.75*B(t,.2,4.4),...h2(t)}));
add('Look around, same direction: chain goes on',5.6,t=>({...W(.75*B(t,.2,5.2),0,Y(t,1.7,1.8,360)),...h4(t)}));
add('Change direction: chain stops',6.0,t=>({my:.75*B(t,.2,3.0),mx:.75*B(t,3.0,5.6),...h3(t)}));
add('Running jump, jump again: no bunny hop',4.6,t=>({my:B(t,.2,4.2),jump:J(t,1.2)||J(t,2.05),hop:t>=1.2&&t<3.4}));
module.exports=C;
