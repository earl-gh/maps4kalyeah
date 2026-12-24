const J=(t,a)=>t>=a&&t<a+.016,g=(n,a,l,j)=>({n,T:3,fn:t=>({mx:l*Math.sin(a/57.3),my:l*Math.cos(a/57.3),jump:J(t,j)})});
module.exports=[90,-90,45,-45].flatMap(a=>[g('walk '+a,a,.75,1.2),g('walk '+a+' b',a,.75,1.5),g('run '+a,a,1,1.2),g('run '+a+' b',a,1,1.4)]);
