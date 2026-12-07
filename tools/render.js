const fs=require('fs');const {chromium}=require('playwright');
(async()=>{const [req,out]=process.argv.slice(2);fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch();
for(const line of fs.readFileSync(req,'utf8').split('\n')){const [name,url]=line.trim().split(/\s+/);if(!url)continue;
 const p=await b.newPage();const net=[];
 p.on('response',async r=>{const u=r.url();const t=r.request().resourceType();if(['xhr','fetch','document','subdocument'].includes(t)){net.push(t+' '+r.status()+' '+u);
   if(['xhr','fetch'].includes(t)){try{const body=await r.text();fs.writeFileSync(out+'/'+name+'.xhr'+net.length+'.txt',u+'\n\n'+body.slice(0,3000000))}catch(e){}}}});
 try{await p.goto(url,{waitUntil:'networkidle',timeout:60000});await p.waitForTimeout(3000);
 fs.writeFileSync(out+'/'+name+'.html',await p.content());
 for(const f of p.frames()) if(f!==p.mainFrame()){try{fs.writeFileSync(out+'/'+name+'.frame-'+encodeURIComponent(f.url()).slice(0,80)+'.html',await f.content())}catch(e){}}
 }catch(e){net.push('ERROR '+e.message)}
 fs.writeFileSync(out+'/'+name+'.net.txt',net.join('\n'));await p.close();}
await b.close();})();
