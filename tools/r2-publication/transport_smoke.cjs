// Actual Chromium parser-order check; synthetic transport fixture, not research evidence.
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process');
exports.create=function(root,scratch){
 const dir=path.join(scratch,'transport-smoke');fs.mkdirSync(path.join(dir,'assets/preserved'),{recursive:true});
 const script=`import sys,json\nfrom pathlib import Path\nsys.path.insert(0,str(Path(sys.argv[1])/'scripts'))\nimport package_pages as p\na={'raw.json':'assets/preserved/fixture.json'}\nprint(json.dumps({'wire':p.compact_alias_config(a),'compat':p.compatibility_bootstrap('assets/pages-transport-'+('f'*40)+'.js')}))`;
 const data=JSON.parse(cp.execFileSync('python3',['-B','-c',script,root],{cwd:root,maxBuffer:131072,env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}}));
 const raw='{"controlled_transport_fixture":true,"bytes":"exact"}';fs.writeFileSync(path.join(dir,'assets/preserved/fixture.json'),raw);
 const runtime=fs.readFileSync(path.join(root,'scripts/pages_transport_runtime.js'),'utf8');const marker='/*__PAGES_TRANSPORT_CONFIG__*/ null';if(runtime.split(marker).length!==2)throw Error('Runtime marker mismatch');
 fs.writeFileSync(path.join(dir,'assets/pages-transport-'+'f'.repeat(40)+'.js'),runtime.replace(marker,JSON.stringify(data.wire)));fs.writeFileSync(path.join(dir,'assets/pages-transport.js'),data.compat);
 fs.writeFileSync(path.join(dir,'index.html'),'<html><head><script src="assets/pages-transport.js"></script></head><body><script>fetch("raw.json?control=1#kept").then(r=>{if(!r.ok)throw Error("alias unavailable");return r.text()}).then(t=>window.transportFixture=t).catch(e=>window.transportFailure=String(e))</script></body></html>');
 return {dir,raw};
};
