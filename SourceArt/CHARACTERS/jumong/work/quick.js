// one second of idle: stops at once when the code is broken
require('./site/core.js');require('./site/narda.js');require('./site/jumong.js');const N=require('./site/jumong.json'),P=new KidPlayer(N.K,[]),H=new JumongHero(N);for(let f=0;f<20;f++){P.update({mx:0,my:0,yaw:0,pitch:-7},1/60);H.run(P.B,1/60,(x,y,z)=>P.gz(x,y,z))}
if(H.pos.some(v=>v!==v))throw 'nan';
