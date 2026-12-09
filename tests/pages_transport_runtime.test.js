// Browser-independent semantic tests use native Request/Response and minimal DOM surfaces.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import {webcrypto} from 'node:crypto';
const source = fs.readFileSync(process.argv[2], 'utf8');
async function run(prefix, compact=false) {
  const root = 'https://example.test' + prefix;
  const calls = [];
  class Element { setAttribute(name, value) { this.attributes ??= {}; this.attributes[name] = String(value); } getAttribute(name) {return this.attributes?.[name] ?? null;} }
  class ImageElement extends Element {}
  Object.defineProperty(ImageElement.prototype, 'src', {configurable:true, get(){return this.value;}, set(value){this.value=String(value);}});
  class Anchor extends Element {}
  Object.defineProperty(Anchor.prototype,'href',{configurable:true,get(){return this.value;},set(value){this.value=String(value);}});
  class XHR {open(...args){this.args=args;}}
  const bytes = new Uint8Array([0,255,13,10,10]);
  const context = vm.createContext({URL,Request,Response,Headers,Uint8Array,crypto:webcrypto,
    document:{baseURI:root+'showcase/archive/edition/page.html',currentScript:{src:root+'assets/pages-transport.js'}},
    location:{href:root+'showcase/archive/edition/page.html'},HTMLElement:Element,HTMLImageElement:ImageElement,HTMLAnchorElement:Anchor,XMLHttpRequest:XHR,
    fetch:async (...args)=>{calls.push(args);return new Response(bytes);}});
  context.window=context;
  let config={aliases:{'assets/original.bin':'assets/preserved/abc.bin','assets/next.bin':'assets/preserved/def.bin'}};
  for(const ext of ['stp','zip','fzz'])config.aliases['assets/native.'+ext]='assets/preserved/native.'+ext;
  if(compact){const keys=Object.keys(config.aliases).sort();const targets=keys.map(k=>config.aliases[k]);config={targets,groups:[['assets/',keys.map((k,i)=>[k.slice(7),i])]]};}
  vm.runInContext(source.replace('/*__PAGES_TRANSPORT_CONFIG__*/ null',JSON.stringify(config)),context);
  const original=root+'assets/original.bin?cache=7#frame';const pooled=root+'assets/preserved/abc.bin?cache=7#frame';
  const response=await context.fetch('../../../assets/original.bin?cache=7#frame');
  assert.equal(String(calls.at(-1)[0]),pooled);
  assert.deepEqual(new Uint8Array(await response.arrayBuffer()),bytes,'payload bytes must remain exact');
  const req=new Request(original,{method:'HEAD',headers:{'x-trace':'retained'},credentials:'include',cache:'no-store'});
  await context.fetch(req);const rewritten=calls.at(-1)[0];assert.ok(rewritten instanceof Request);assert.equal(rewritten.url,pooled);assert.equal(rewritten.method,'HEAD');assert.equal(rewritten.headers.get('x-trace'),'retained');assert.equal(rewritten.credentials,'include');assert.equal(rewritten.cache,'no-store');
  await context.fetch(req,{method:'POST'});assert.equal(calls.at(-1)[0],req,'init method overrides Request method');
  await context.fetch('https://external.test/assets/original.bin');assert.equal(calls.at(-1)[0],'https://external.test/assets/original.bin');
  await context.fetch(root+'unknown.bin');assert.equal(calls.at(-1)[0],root+'unknown.bin');
  const xhr=new context.XMLHttpRequest();xhr.open('HEAD',original,false,'user','pass');assert.equal(xhr.args[1],pooled);assert.deepEqual(xhr.args.slice(2),[false,'user','pass']);xhr.open('POST',original);assert.equal(xhr.args[1],original);
  const image=new context.HTMLImageElement();image.src=original;assert.equal(image.src,pooled);image.setAttribute('src',original);assert.equal(image.attributes.src,pooled);image.setAttribute('alt','unchanged');assert.equal(image.attributes.alt,'unchanged');
  const anchor=new context.HTMLAnchorElement();anchor.setAttribute('download','');anchor.href=original;assert.equal(anchor.href,pooled);assert.equal(anchor.getAttribute('download'),'original.bin');anchor.setAttribute('href',original);assert.equal(anchor.attributes.href,pooled);anchor.href=root+'assets/next.bin';assert.equal(anchor.getAttribute('download'),'next.bin');
  for(const ext of ['stp','zip','fzz']){const a=new context.HTMLAnchorElement();a.href=root+'assets/native.'+ext;assert.equal(a.getAttribute('download'),'native.'+ext);a.setAttribute('href',root+'assets/native.'+ext);assert.equal(a.getAttribute('download'),'native.'+ext);}
  const link=new context.HTMLElement();link.setAttribute('src',original);assert.equal(link.attributes.src,original);
}
(async()=>{await run('/project/');await run('/');await run('/project/',true);await run('/',true);console.log('Runtime GET/HEAD, Request, XHR, image and exact-byte invariants passed.');})().catch(error=>{console.error(error);process.exitCode=1;});
