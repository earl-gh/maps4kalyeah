// goggles: solid clear lenses. Each one is a real body of glass: back face, side wall, ground bevel and a domed front plate. It hangs on the head bone and throws no shadow
(G=>{const SET={back:-.75,rim:.02,bev:[[.12,.20],[.30,.38],[.54,.46]],dome:.26,n:96,rings:10};
const FS=`varying vec3 n,p;varying vec2 u;varying float k;uniform vec3 hx,hy,hz;
float box(vec3 r,vec3 d,vec3 x,vec3 y,float a,float b,float s){float c=dot(r,d);if(c<.02)return 0.;vec2 q=abs(vec2(dot(r,x),dot(r,y))/c)/vec2(a,b);return (1.-smoothstep(1.-s,1.,q.x))*(1.-smoothstep(1.-s,1.,q.y));}
void main(){vec3 v=normalize(cameraPosition-p),m=normalize(n);if(dot(m,v)<0.)m=-m;float c=dot(m,v),f=.05+.95*pow(1.-c,4.);vec3 r=reflect(-v,m);
 float up=clamp(r.z*.5+.5,0.,1.);vec3 d1=normalize(vec3(-.55,-.62,.62)),x1=normalize(cross(vec3(0.,0.,1.),d1)),y1=cross(d1,x1);vec3 d2=normalize(vec3(.75,-.5,.35)),x2=normalize(cross(vec3(0.,0.,1.),d2)),y2=cross(d2,x2);
 float L=box(r,d1,x1,y1,.42,.34,.12)+.55*box(r,d2,x2,y2,.16,.5,.2)+.9*box(r,vec3(0.,0.,1.),vec3(1.,0.,0.),vec3(0.,1.,0.),.8,.8,.3);
 vec3 h=vec3(dot(m,hx),dot(m,hy),dot(m,hz));float s=(u.x*.75+u.y*.28)+dot(m.xy,vec2(.9,.6))+m.z*.8,q=fract(s*1.05);float w=smoothstep(.10,.12,q)*(1.-smoothstep(.27,.29,q))+.55*smoothstep(.345,.355,q)*(1.-smoothstep(.40,.41,q));
 vec3 col;float a;
 if(k<.5){col=vec3(.86,.88,.87);a=.04+.07*w+.35*f+.14*L;}                                  // back face: the same lights once more, deeper and fainter
 else if(k<1.5){float e=smoothstep(.25,.8,up);col=mix(vec3(.10,.11,.11),vec3(.93,.95,.94),e);a=.42+.25*e;}   // side wall, seen through the front
 else if(k<2.5){float e=smoothstep(.30,.92,up);col=mix(vec3(.05,.055,.055),vec3(1.),max(e*.85,L));a=clamp(.38+.42*abs(e-.45)+.6*L+f*.5,0.,.95);}      // the ground edge catches light above and goes dark below
 else{col=mix(vec3(.90,.92,.92),vec3(1.),clamp(w+L,0.,1.));a=clamp(.035+f*.9+w*(.20+.20*u.y)+L*.40,0.,.85);}
 gl_FragColor=vec4(col,a);}`;
const VS=`attribute float kind;attribute vec2 lu;varying vec3 n,p;varying vec2 u;varying float k;void main(){u=lu;k=kind;n=normalize(mat3(modelMatrix)*normal);vec4 w=modelMatrix*vec4(position,1.);p=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;
G.goggleGlass=(T3,N,Sk,I)=>{const V=Sk.V0||Sk.V,key=i=>[0,1,2].map(c=>V[i*3+c].toFixed(3)).join(),E=new Map,at=new Map,grp=new T3.Group();
 for(let t=0;t<I.length;t+=3)for(let j=0;j<3;j++){const a=key(I[t+j]),b=key(I[t+(j+1)%3]);at.set(a,I[t+j]);if(E.has(b+'|'+a))E.delete(b+'|'+a);else E.set(a+'|'+b,[a,b])}
 const next=new Map([...E.values()]),done=new Set,sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],nz=a=>{const l=Math.hypot(...a)||1;return a.map(x=>x/l)};
 for(const s0 of next.keys()){if(done.has(s0))continue;let l=[],q=s0;while(!done.has(q)&&q!==undefined){done.add(q);const i=at.get(q);l.push([V[i*3],V[i*3+1],V[i*3+2]]);q=next.get(q)}if(l.length<12)continue;
  const c=[0,1,2].map(k=>l.reduce((s,p)=>s+p[k],0)/l.length);let nn=[0,0,0];l.forEach((p,i)=>{const e=cross(sub(p,c),sub(l[(i+1)%l.length],c));nn=nn.map((x,k)=>x+e[k])});nn=nz(nn);if(nn[1]>0){nn=nn.map(x=>-x);l.reverse()}
  const tx=nz(cross([0,0,1],nn)),ty=cross(nn,tx);let P=l.map(p=>{const d=sub(p,c);return[dot(d,tx),dot(d,ty),dot(d,nn)]});
  // an even, round outline
  const m=P.length,cr=(a,b,c,d,t)=>.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t*t*t),n=SET.n;P=Array.from({length:n},(_,i)=>{const x=i*m/n,j=x|0,t=x-j;return[0,1,2].map(k=>cr(P[(j+m-1)%m][k],P[j][k],P[(j+1)%m][k],P[(j+2)%m][k],t))});for(let r=0;r<6;r++)P=P.map((p,i)=>p.map((x,k)=>x*.5+(P[(i+1)%n][k]+P[(i+n-1)%n][k])*.25));
  const rad=P.map(p=>Math.hypot(p[0],p[1])),mx=[0,1].map(k=>Math.max(...P.map(p=>Math.abs(p[k])))),pos=[],kind=[],lu=[],idx=[];
  const ring=(s,h,k)=>{const o=pos.length/3;P.forEach((p,i)=>{const g=s<=1&&s>=0?s:0,x=p[0]*g,y=p[1]*g,z=p[2]*g+h;pos.push(...[0,1,2].map(e=>c[e]+tx[e]*x+ty[e]*y+nn[e]*z));kind.push(k);const sd=c[0]>0?1:-1;lu.push(.5+.5*sd*(dot(tx,[1,0,0])>0?1:-1)*x/mx[0],.5+.5*y/mx[1])});return o};
  const ringi=(ins,h,k)=>{const o=pos.length/3;P.forEach((p,i)=>{const g=1-ins/rad[i],x=p[0]*g,y=p[1]*g,z=p[2]*g+h;pos.push(...[0,1,2].map(e=>c[e]+tx[e]*x+ty[e]*y+nn[e]*z));kind.push(k);const sd=c[0]>0?1:-1;lu.push(.5+.5*sd*(dot(tx,[1,0,0])>0?1:-1)*x/mx[0],.5+.5*y/mx[1])});return o},tie=(a,b)=>{for(let i=0;i<n;i++){const j=(i+1)%n;idx.push(a+i,a+j,b+j,a+i,b+j,b+i)}};
  // back face, side wall, bevel, front plate; drawn in this order, so the depth of the glass shows through the front
  let o=ring(0,SET.back,0);for(const s of[.5,1]){const q=ring(s,SET.back,0);tie(q,o);o=q}
  tie(ringi(0,SET.back,1),ringi(0,SET.rim,1));o=ringi(0,SET.rim,2);for(const[s,h]of SET.bev){const q=ringi(s,h,2);tie(o,q);o=q}
  const[bi,bh]=SET.bev[SET.bev.length-1];o=ringi(bi,bh,3);for(let r=1;r<=SET.rings;r++){const g=1-r/SET.rings,q0=pos.length/3;P.forEach((p,i)=>{const e=(1-bi/rad[i])*g,x=p[0]*e,y=p[1]*e,z=p[2]*e+bh+SET.dome*(1-g*g);pos.push(...[0,1,2].map(e=>c[e]+tx[e]*x+ty[e]*y+nn[e]*z));kind.push(3);const sd=c[0]>0?1:-1;lu.push(.5+.5*sd*(dot(tx,[1,0,0])>0?1:-1)*x/mx[0],.5+.5*y/mx[1])});tie(o,q0);o=q0}
  const g=new T3.BufferGeometry();g.setAttribute('position',new T3.Float32BufferAttribute(pos,3));g.setAttribute('kind',new T3.Float32BufferAttribute(kind,1));g.setAttribute('lu',new T3.Float32BufferAttribute(lu,2));g.setIndex(idx);g.computeVertexNormals();
  const me=new T3.Mesh(g,new T3.ShaderMaterial({transparent:true,depthWrite:false,side:T3.DoubleSide,vertexShader:VS,fragmentShader:FS,uniforms:{hx:{value:new T3.Vector3(1,0,0)},hy:{value:new T3.Vector3(0,1,0)},hz:{value:new T3.Vector3(0,0,1)}}}));me.frustumCulled=false;me.castShadow=me.receiveShadow=false;me.renderOrder=3;grp.add(me)}
 grp.matrixAutoUpdate=false;const hi=Sk.ix.head;return{group:grp,update(){const r=Sk.R[hi],p=Sk.P[hi],h=N.H[hi],t=[0,1,2].map(i=>p[i]-(r[i*3]*h[0]+r[i*3+1]*h[1]+r[i*3+2]*h[2]));grp.matrix.set(r[0],r[1],r[2],t[0],r[3],r[4],r[5],t[1],r[6],r[7],r[8],t[2],0,0,0,1);grp.matrixWorldNeedsUpdate=true}}};
})(typeof window!='undefined'?window:globalThis);
