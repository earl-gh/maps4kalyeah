// Opens a hero's own film page and hands back the page. Used by every step that reads the finished heroes.
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const ROOT=process.env.HEROES||'/home/user/earl-gh/characters4kalyeah/characters';
exports.DIR={narda:'C01_Narda',jumong:'C02_Jumong',inggo:'C03_Inggo',jopay:'C04_Jopay',oriang:'C05_Oriang'};
exports.open=async(h,w=900,hh=900)=>{
  const srv=http.createServer((q,r)=>{const f=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.statusCode=404;return r.end()}r.setHeader('content-type',{'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png'}[path.extname(f)]||'application/octet-stream');r.end(d)})});
  await new Promise(r=>srv.listen(0,r));
  const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const p=await b.newPage({viewport:{width:w,height:hh}});p.on('pageerror',e=>console.log('ERR',e.message.slice(0,300)));p.on('console',m=>m.type()=='error'&&!/ERR_|404/.test(m.text())&&console.log('CON',m.text().slice(0,300)));
  await p.addInitScript(()=>{window.film=1});await p.route(/googleapis|gstatic/,r=>r.abort());
  await p.goto(`http://localhost:${srv.address().port}/${exports.DIR[h]}/polish/film.html`);
  await p.waitForFunction(()=>window.Sk&&window.P&&window.ready,null,{timeout:120000});await p.waitForLoadState('networkidle');
  return{p,b,done:async()=>{await b.close();srv.close()}}};
