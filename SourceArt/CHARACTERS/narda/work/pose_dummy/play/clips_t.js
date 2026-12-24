// 360 look on every move, back slide, hop chain. Positive yaw turns to the left
const B=(t,a,b)=>t>=a&&t<b?1:0,J=(t,a)=>t>=a&&t<a+.016,sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)},Y=(t,a,d,g)=>g*sm((t-a)/d),C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,sub:'',T,fn},{inset:'fix'},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
// stick that keeps the way of travel w while the look turns
const W=(l,w,yaw)=>{const a=(w-yaw)/57.2958;return{mx:-l*Math.sin(a),my:l*Math.cos(a),yaw}};
add('Idle: full turn',3.4,t=>({yaw:Y(t,.5,1.8,360)}));
add('Walk: look all around, keep the way',4.2,t=>W(.75*B(t,.3,3.8),0,Y(t,.8,2.4,360)));
add('Run: look all around, keep the way',4.0,t=>W(B(t,.2,3.5),0,Y(t,1.0,1.8,360)));
add('Crouch: full turn',3.4,t=>({act:t>.3,yaw:Y(t,.7,1.9,360)}));
add('Idle jump: full turn',2.4,t=>({jump:J(t,.5),yaw:Y(t,.5,.75,360)}));
add('Running jump: full turn',3.2,t=>({my:B(t,.2,3),jump:J(t,1.2),yaw:Y(t,1.25,.75,360)}));
add('Knee slide: full turn',3.6,t=>({my:B(t,.2,3.2),act:B(t,1.2,2.3),yaw:Y(t,1.3,.85,360)}));
add('Back slide: slide, then turn',3.8,t=>({my:B(t,.2,1.5)-B(t,2.3,3.4),act:B(t,1.2,2.3),yaw:Y(t,1.3,.35,180)}));
add('Back slide: jump, turn, slide',4.2,t=>({my:B(t,.2,1.6),act:B(t,1.7,3.0),jump:J(t,1.2),yaw:Y(t,1.35,.4,180)}));
add('Bunny hop: jump again at each landing',5.0,t=>({my:B(t,.2,4.6),hop:t>1.0&&t<4.0}));
add('Bunny hop: bend the path',5.0,t=>({my:B(t,.2,4.6),hop:t>1.0&&t<4.0,yaw:Y(t,1.3,1.1,55)-Y(t,2.6,1.3,110)}));
add('Slide, hop, slide, hop',5.2,t=>({my:B(t,.2,4.9),act:B(t,1.0,1.4)||B(t,1.75,2.65),jump:J(t,1.40)||J(t,2.75)}));
add('Slide, hop, turn, back slide',4.8,t=>({my:B(t,.2,1.9),act:B(t,1.0,1.4)||B(t,1.9,3.1),jump:J(t,1.40),yaw:Y(t,1.55,.4,180)}));
module.exports=C;
