// the shots: when, which move, how far the fingers are from the pouch, reach, jumps of the hands, eyes on the line, hands in the head or the skirt
require('./site/core.js');require('./site/narda.js');require('./site/jumong.js');const N=require('./site/jumong.json'),C=require(process.env.CL||'../nrd/clips_shot.js'),{sub,add,mv,len,dot,nz}=KidMath;
const SEL=process.argv[2];for(const c of C.filter(c=>SEL===undefined||c.i==SEL)){const P=new KidPlayer(N.K,[]),H=new JumongHero(N),g=(x,y,z)=>P.gz(x,y,z),st=i=>{P.update(Object.assign({mx:0,my:0,yaw:0,pitch:-7},i),1/60);H.run(P.B,1/60,g)};for(let f=0;f<150;f++)st({});P.events=[];let ps=0,o={},mj={l:[0],r:[0],h:[0]},gp=0,ov=0,rt=0,ln='';
for(let f=0;f<c.T*60;f++){const t=f/60+1e-7;st(c.fn(t));const S=P.sh,ev=P.events.filter(e=>e.k=='shoot').length;P.events=[];const hd=H.ix.head,q0=H.P[H.ix.spine_05],hR=H.R[hd];
if(S.s==5){rt+=1/60}
if(S.s==2||S.s==3){gp=Math.max(gp,H.gapPin);if(S.s==3)ov=Math.max(ov,P.B.arv.l,P.B.arv.r)}
if(ev){const eye=add(H.P[hd],mv(hR,sub(N.K.sl.eye,N.H[hd]))),d=nz(sub(H.shotTip,eye)),a=P.cy*Math.PI/180,A=[Math.sin(a),-Math.cos(a),0];console.log(t.toFixed(2),'shot',c.lab?c.lab(t):'','| left',S.n,'| air',!P.ground,'| stone from aim',(Math.acos(dot(H.shotDir,A))*57.3).toFixed(1),'| fork from the eye line',(Math.acos(dot(d,A))*57.3).toFixed(1),'| draw',H.pullK.toFixed(2))}
for(const[k,b]of[['l','hand_l'],['r','hand_r'],['h','head']]){const p=sub(H.P[H.ix[b]],q0),L=o[k]=o[k]||[];L.push(p);const n=L.length;if(n>3){const j=len([0,1,2].map(i=>L[n-1][i]-3*L[n-2][i]+3*L[n-3][i]-L[n-4][i]));if(j>mj[k][0])mj[k]=[j,f,S.s,+S.t.toFixed(2)]}}ps=S.s}
console.log('take',c.i,'finger to pouch gap',gp.toFixed(2),'reach missing',ov.toFixed(1),'reload s',rt.toFixed(2),'hand jumps',JSON.stringify(mj))}
