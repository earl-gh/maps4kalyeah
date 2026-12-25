const S='__WORK__/',{N,C}=require('./shl.js'),{sub,mv,add,len}=KidMath,tr=m=>[m[0],m[3],m[6],m[1],m[4],m[7],m[2],m[5],m[8]];
const P=new KidPlayer(N.K,[]),st=i=>P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},i),1/60);for(let f=0;f<60;f++)st({});st({reload:true});for(let f=0;f<48;f++)st({});
const B=P.B,T=tr(B.R.spine_03),F=v=>v.map(x=>x.toFixed(1)).join(' '),L=p=>mv(T,sub(p,B.P.spine_03));console.log('state',P.sh.s,P.sh.t);
for(const b of['pelvis','spine_01','spine_03','neck_01','clavicle_r','upperarm_r','lowerarm_r','hand_r','middle_01_r','upperarm_l','lowerarm_l','hand_l'])console.log(b.padEnd(12),F(B.P[b]),'| chest',F(L(B.P[b])));
console.log('chest up',F(mv(B.R.spine_03,[0,0,1])),'front',F(mv(B.R.spine_03,[0,-1,0])),'pelvis front',F(mv(B.R.pelvis,[0,-1,0])),'up',F(mv(B.R.pelvis,[0,0,1])));const pou=add(B.P.pelvis,mv(B.R.pelvis,sub(N.K.sl.pou,B.h('pelvis'))));console.log('pouch mouth',F(pou),'pin',N.K.sl.pin,'L',B.A.r.L1,B.A.r.L2,JSON.stringify(B.A.r));
