// free look in a bunny hop: the camera turns alone, the kid keeps its way, the camera comes back when it is let go
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)},Y=(t,a,d,g)=>g*sm((t-a)/d),C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
const H=(a,b)=>t=>({jump:J(t,a),hop:t>=a&&t<b}),h=H(.9,5.6),g=H(.9,3.4);
add('Bunny hop: look left, let go, camera returns',6.8,t=>({my:.75*B(t,.2,6.4),...h(t),yaw:Y(t,1.6,.7,90),look:t>1.6&&t<3.1}));
add('Bunny hop: look behind, let go, camera returns',6.8,t=>({my:.75*B(t,.2,6.4),...h(t),yaw:Y(t,1.6,.8,-165),look:t>1.6&&t<3.3}));
add('Bunny hop: camera all the way around',6.8,t=>({my:.75*B(t,.2,6.4),...h(t),yaw:Y(t,1.6,2.6,360)}));
add('Bunny hop to the side: camera moves alone',5.4,t=>({mx:.75*B(t,.2,5.0),...H(.9,4.2)(t),yaw:Y(t,1.6,.6,-80),look:t>1.6&&t<2.7}));
add('Stick to another direction: chain stops',5.2,t=>({my:.75*B(t,.2,3.0),mx:.75*B(t,3.0,4.8),...H(.9,4.4)(t)}));
module.exports=C;
