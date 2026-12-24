const B=(t,a,b)=>t>=a&&t<b?1:0,C=[],add=(n,T,fn,o)=>{const c=Object.assign({n,T,fn},o);c.i=C.length;c.t0=c.i*2.7;C.push(c)};
add('crouch',4,t=>({act:t>.5,my:t>1.5?.75:0}));add('run stop',4,t=>({my:B(t,.2,1.8)}));add('walk stop',4,t=>({my:.75*B(t,.2,1.6)}));add('box idle',4,t=>({}),{hold:'box'});
module.exports=C;
