const nf=require('../nrd/clips_nf.js'),sh=require('../nrd/clips_shot.js');const C=[nf[1],nf[5],nf[9],sh[0],sh[1]].map((c,i)=>Object.assign({},c,{i}));
C.push(Object.assign({},sh[2],{i:5,T:3.2}));module.exports=C;
