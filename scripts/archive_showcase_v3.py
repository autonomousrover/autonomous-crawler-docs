#!/usr/bin/env python3
"""Freeze committed viewers with explicit commit-pinned external result requests."""
import argparse
import hashlib
from html import escape,unescape
from html.parser import HTMLParser
import json
from pathlib import Path,PurePosixPath
import posixpath
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urljoin,urlsplit,unquote

from check_research import GitBatch

BASE='https://pwdel.github.io/autonomous-crawler-docs/'
REPOSITORY='https://github.com/pwdel/autonomous-crawler-docs'
def prior_archive(path):return path=='showcase/archive' or path.startswith('showcase/archive/')


ASSET_EXTENSIONS={'.gz','.js','.mjs','.json','.css','.svg','.png','.jpg','.jpeg','.webp','.gif','.ico','.woff','.woff2','.ttf','.glb','.gltf','.stl','.obj','.mtl','.csv','.bin','.wasm','.txt','.mp4','.webm'}


def relative(path,value):
    value=unescape(value).strip();url=urlsplit(value)
    if not value or value.startswith('#') or url.scheme or url.netloc:return None
    decoded=unquote(url.path)
    if not decoded:return None
    target=posixpath.normpath(decoded.lstrip('/') if decoded.startswith('/') else posixpath.join(posixpath.dirname(path),decoded))
    if target=='..' or target.startswith('../') or '\\' in target or '\n' in target or '\r' in target:raise ValueError('Unsafe dependency path: '+value)
    return target


class References(HTMLParser):
    def __init__(self):super().__init__();self.values=[];self.styles=[];self.navigation=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if attrs.get('style'):self.styles.append(attrs['style'])
        for key in ['src','poster','data-demo-src']:
            if attrs.get(key):self.values.append(attrs[key])
        if attrs.get('srcset'):
            self.values.extend(item.strip().split()[0] for item in attrs['srcset'].split(',') if item.strip())
        if attrs.get('href'):
            value=attrs['href'];u=urlsplit(unescape(value))
            if tag=='a' and (u.path.endswith(('.html','/')) or not u.path):self.navigation.append(value)
            else:self.values.append(value)
        if tag=='object' and attrs.get('data'):self.values.append(attrs['data'])


VERIFIED_EXTERNAL_MODULES={'engineering/mechanical-r2/app.js':'9ba3b323b96402c48ceb9fa74e27452794fd4498bac52fc52abdacd7b3cc47e6'}

def pinned_external_runtime(text):
    """Prove this module's url()/get() helper targets one immutable Git result base.

    This never exempts imports, direct relative fetches or mutable HTTP sources.
    """
    text=re.sub(r'/\*.*?\*/','',text,flags=re.S)
    text=re.sub(r'(?m)^\s*//[^\n]*','',text)
    bases=re.findall(r"const\s+base\s*=\s*new\s+URL\(\s*['\"](https://raw\.githubusercontent\.com/[^/'\"]+/[^/'\"]+/[a-f0-9]{40}/[^'\"]+/)['\"]\s*\)",text)
    if len(bases)!=1 or not re.search(r'\burl\s*=\s*name\s*=>\s*new\s+URL\(name,\s*base\)\.href',text) or not re.search(r'fetch\(url\(name\)\)',text):
        return None
    names=set(re.findall(r"\b(?:get|url)\(\s*['\"]([^'\"]+)['\"]",text))
    downloads=re.search(r'const\s+downloads\s*=\s*\{(.*?)\};',text,re.S)
    if downloads:names.update(re.findall(r":\s*['\"]([^'\"]+)['\"]",downloads[1]))
    names=sorted(n for n in names if not urlsplit(n).scheme and not n.startswith('/') and '..' not in PurePosixPath(n).parts)
    return {'base':bases[0],'declared_helper_inputs':names}


def dependencies(path,content,committed_paths=None,runtime_paths=None,navigation=None):
    if PurePosixPath(path).suffix.lower() not in {'.html','.css','.js','.mjs','.svg'}:return []
    try:text=content.decode('utf-8')
    except UnicodeDecodeError:return []
    reviewed=VERIFIED_EXTERNAL_MODULES.get(path)==hashlib.sha256(content).hexdigest()
    external=pinned_external_runtime(text) if reviewed else None
    values=[]
    if path.endswith('.html'):
        parser=References();parser.feed(text);values.extend(parser.values)
        if navigation is not None:navigation.extend((path,v) for v in parser.navigation)
        inline_css='\n'.join(re.findall(r'<style\b[^>]*>(.*?)</style>',text,re.S|re.I)+parser.styles)
        values.extend(re.findall(r'url\(\s*[\"\']?([^\"\')\s]+)',inline_css))
        # Import maps and inline modules contain ordinary quoted references too.
        scripts='\n'.join(re.findall(r'<script\b[^>]*>(.*?)</script>',text,re.S|re.I))
        text=scripts
    if path.endswith(('.html','.js','.mjs')):
        # Block documentation often contains example import paths. Removing it
        # for reference discovery does not change archived JavaScript bytes.
        text=re.sub(r'/\*.*?\*/','',text,flags=re.S)
        text=re.sub(r'(?m)^\s*//[^\n]*','',text)
    if path.endswith('.css'):
        values.extend(re.findall(r'url\(\s*[\"\']?([^\"\')\s]+)',text))
        values.extend(re.findall(r'@import\s+[\"\']([^\"\']+)',text))
    # Static imports, fetch(), new URL(), manifest paths and base directories.
    # Dynamic path construction also needs the owning viewer tree or --extra-path.
    for match in re.finditer(r'[\"\']([^\"\'\n]+)[\"\']',text):
        value=match[1]
        if value=='/' and re.search(r'\.(?:split|lastIndexOf|join)\s*\(\s*$',text[:match.start()]):continue
        if reviewed and value.endswith('/') and re.search(r'\.id\.startsWith\(\s*$',text[:match.start()]):continue
        if '\\' in value:continue
        if text[max(0,match.start()-80):match.start()].rstrip().endswith('+'):continue
        if value.startswith(('./','../','/')) or ('/' in value and (value.endswith('/') or PurePosixPath(urlsplit(value).path).suffix.lower() in ASSET_EXTENSIONS)):
            if not any(char in value for char in '${}<> '):values.append(value)
        elif PurePosixPath(urlsplit(value).path).suffix.lower() in ASSET_EXTENSIONS and not any(char in value for char in '${}<> '):
            values.append(value)
    result=[]
    for value in values:
        value=unescape(value).strip()
        if value.startswith('/') and not urlsplit(value).netloc and (path.endswith(('.html','.css','.svg')) or len(value)>1):
            raise ValueError('Root-relative runtime/navigation URL cannot replay inside an immutable archive: '+value)
        # Only source-proven external helper arguments are remote references.
        # A local import with the same spelling must remain strict.
        is_import=bool(re.search(r'(?:from\s*|import\s*\(?\s*)[\"\']'+re.escape(value)+r'[\"\']',text))
        is_fetch=bool(re.search(r'\bfetch\s*\(\s*[\"\']'+re.escape(value)+r'[\"\']',text))
        local_url_bases=re.findall(r'\bURL\s*\(\s*[\"\']'+re.escape(value)+r'[\"\']\s*,\s*([^)]*)\)',text)
        is_local_url=any(base.strip() in {'import.meta.url','document.baseURI','location.href','window.location.href'} for base in local_url_bases)
        if external and value in external['declared_helper_inputs'] and not is_import and not is_fetch and not is_local_url:continue
        target=relative(path,value)
        if target is None:continue
        # fetch() and base-path literals in browser modules resolve against the
        # owning HTML document; static imports resolve against the module. A
        # conservative archive includes the owning viewer tree and resolves an
        # otherwise missing data/base reference at an ancestor document root.
        if committed_paths is not None and path.endswith(('.js','.mjs')):
            exists=lambda item:item in committed_paths or any(p.startswith(item.rstrip('/')+'/') for p in committed_paths)
            imported=bool(re.search(r'(?:from\s*|import\s*\(?\s*)[\"\']'+re.escape(value)+r'[\"\']',text))
            if not exists(target) and not imported:
                parent=posixpath.dirname(path)
                while parent:
                    parent=posixpath.dirname(parent)
                    if any(posixpath.dirname(p)==parent and p.endswith('.html') for p in committed_paths):
                        candidate=relative(posixpath.join(parent,'index.html'),value)
                        if candidate is not None and exists(candidate):target=candidate;break
            # A basename used in manifest lookup/replacement is not a URL
            # relative to this module. Bind it only to real frozen runtime
            # assets (including lossless gzip copies), never to old archives.
            direct_fetch=bool(re.search(r'\bfetch\s*\(\s*[\"\']'+re.escape(value)+r'[\"\']\s*[,)]',text))
            url_bases=re.findall(r'\bURL\s*\(\s*[\"\']'+re.escape(value)+r'[\"\']\s*,\s*([^)]*)\)',text)
            module_url=any(base.strip() in {'import.meta.url','document.baseURI','location.href','window.location.href'} for base in url_bases)
            literal_request=imported or direct_fetch or module_url
            basename=urlsplit(value).path
            if not exists(target) and not literal_request and not basename.startswith(('./','../','/')):
                if basename.endswith('/'):
                    # A constructed URL such as new URL('traces/'+name,base)
                    # is rooted at the frozen result directory, not the module.
                    matches=sorted(p for p in (runtime_paths or ()) if not prior_archive(p) and '/'+basename in '/'+p)
                else:
                    # Helper arguments may retain a nested result-relative path.
                    # Match only already selected runtime assets; imports stay strict.
                    matches=sorted(p for p in (runtime_paths or ()) if not prior_archive(p) and (any(p.endswith('/'+candidate) for candidate in {basename,basename+'.gz'}) or (basename.startswith(('-', '.')) and p.endswith(basename))))
                if matches:result.extend(matches);continue
        result.append(target)
    return result


def archive(root,commit,ident,interactive=False,extra_paths=()):
    root=Path(root).resolve()
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,79}',ident):raise ValueError('Invalid edition ID')
    if not re.fullmatch(r'[a-f0-9]{40}',commit):raise ValueError('Archive requires full source commit')
    destination=root/'showcase/archive'/ident
    if destination.exists() or destination.is_symlink():raise ValueError('Archive already exists; preserve old editions')
    if not destination.parent.resolve().is_relative_to(root):raise ValueError('Archive destination escapes project')
    paths=set(subprocess.check_output(['git','ls-tree','-rz','--name-only',commit],cwd=root).decode().rstrip('\0').split('\0'))
    selected=set();cache={}
    with GitBatch(root) as reader:
        def add(path):
            if prior_archive(path):return
            if path=='.':path='index.html'
            if path in paths:selected.add(path);return
            if path.rstrip('/')+'/index.html' in paths:selected.add(path.rstrip('/')+'/index.html');return
            children={p for p in paths if p.startswith(path.rstrip('/')+'/') and '/tests/' not in p and not prior_archive(p)}
            if children:selected.update(children);return
            raise ValueError('Committed archive dependency missing: '+path)
        def add_tree(path):
            children={p for p in paths if p.startswith(path.rstrip('/')+'/')and '/tests/'not in p and not prior_archive(p)}
            if not children:raise ValueError('Committed viewer tree missing: '+path)
            selected.update(children)
        add('index.html')
        if any(p.startswith('assets/') for p in paths):add('assets')
        if interactive:
            selection=json.loads(reader.read(commit,'research/showcase-selection.json'))
            viewers=[]
            for card in selection['cards']:
                preview=card['preview']['path']
                if relative('index.html',preview)!=preview:raise ValueError('Unsafe preview path')
                add(preview)
                if card.get('interactive'):
                    viewer=card['interactive']['path']
                    if relative('index.html',viewer)!=viewer:raise ValueError('Unsafe viewer path')
                    add(viewer);viewers.append(viewer)
                    parent=posixpath.dirname(viewer)
                    if parent:add_tree(parent)
                if card.get('results_page'):add(card['results_page'])
            # Compatibility for old incomplete selection metadata; complete cards
            # derive roots entirely from their own viewer paths.
            if not viewers:
                for prefix in ['engineering','controller','showcase/demos']:
                    if any(p.startswith(prefix+'/') for p in paths):add(prefix)
        for path in extra_paths:
            if relative('index.html',path)!=path:raise ValueError('Unsafe explicit dependency path')
            add(path)
        problems=[];navigation=[]
        while set(cache)!=selected:
            for path in sorted(selected-set(cache)):
                content=reader.read(commit,path);cache[path]=content
                try:references=dependencies(path,content,paths,selected,navigation)
                except ValueError as error:problems.append(f'{path}: {error}');references=[]
                for dependency in references:
                    try:add(dependency)
                    except ValueError as error:problems.append(f'{path}: {error}')
                if len(problems)>100:raise ValueError('Archive closure diagnostics exceeded100 failures')
        if problems:raise ValueError('Archive closure failed; no output written:\n'+'\n'.join(sorted(set(problems))))
    # Validate the entire closure before creating a destination. Working-tree
    # content never supplies bytes, even if committed paths were edited locally.
    destination.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix='.'+ident+'-',dir=destination.parent))
    assets=[];sources=[];bridges=[]
    def write(path,content):
        target=staging/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
        record={'path':(destination/path).relative_to(root).as_posix(),'sha256':hashlib.sha256(content).hexdigest()}
        assets.append(record);return record
    try:
        for path,original in sorted(cache.items()):
            content=original
            source_record=None
            if path.endswith('.html'):
                source_record=write('source-bytes/'+path+'.txt',original)
                def rebase(match):
                    value=unescape(match[2]);target=relative(path,value)
                    if target is None:return match[0]
                    if not prior_archive(target) and (path!='index.html' or target in selected):return match[0]
                    return match[1]+escape(urljoin(BASE+path,value),quote=True)+match[3]
                content=re.sub(r'((?:href|src|poster|data-demo-src)=[\"\'])(.*?)([\"\'])',rebase,content.decode()).encode()
            record=write(path,content)
            sources.append({'source_path':path,'source_sha256':hashlib.sha256(original).hexdigest(),'archive':record,
                            **({'original':source_record} if source_record else {})})
        # Non-runtime navigation keeps current canonical destinations through
        # small explicit bridges. Viewer HTML remains byte-identical, so its
        # frozen fingerprint never depends on rewriting its menu links.
        nav_targets={}
        for owner,value in navigation:
            if urlsplit(unescape(value)).scheme or value.startswith(('#','/')):continue
            target=relative(owner,value)
            if target is None or prior_archive(target):continue
            if target=='.':target='index.html'
            if target not in paths and target.rstrip('/')+'/index.html' in paths:target=target.rstrip('/')+'/index.html'
            if target in selected or target in nav_targets:continue
            if target not in paths:raise ValueError('Missing committed navigation destination: '+target)
            nav_targets[target]=BASE+target
        for target,url in sorted(nav_targets.items()):
            original=subprocess.check_output(['git','show',commit+':'+target],cwd=root)
            js=json.dumps(url).replace('<','\\u003c')
            content=('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Continue to the project reference</title><meta http-equiv="refresh" content="0;url='+escape(url,quote=True)+'"><script>location.replace('+js+'+location.search+location.hash)</script></head><body><p><a href="'+escape(url,quote=True)+'">Continue to the current project reference</a></p><p><a href="'+REPOSITORY+'/blob/'+commit+'/'+target+'">Read the source at this edition’s revision</a></p></body></html>\n').encode()
            record=write(target,content);bridges.append({'archive':record,'canonical_destination':url,'source':{'repository':REPOSITORY,'commit':commit,'path':target,'sha256':hashlib.sha256(original).hexdigest()},'scope':'Navigation only; recorded viewer code, data and runtime dependencies remain frozen.'})
        write('original-homepage.html.txt',cache['index.html'])
        write('archive-manifest.json',(json.dumps({'repository':REPOSITORY,'commit':commit,
            'method':'Freeze committed viewer/runtime closure and original source bytes. Homepage navigation links use canonical destinations; unchanged viewer menu URLs resolve through explicit navigation-only bridges. Prior archives are never recursively copied.',
            'files':sources,
            'navigation_bridges':bridges,
            'external_runtime_references':[{'source_path':p,'source_sha256':hashlib.sha256(raw).hexdigest(),**ref} for p,raw in sorted(cache.items()) if VERIFIED_EXTERNAL_MODULES.get(p)==hashlib.sha256(raw).hexdigest() and (ref:=pinned_external_runtime(raw.decode('utf-8')))]},indent=2)+'\n').encode())
        if destination.exists() or destination.is_symlink():raise ValueError('Archive appeared during preparation')
        staging.rename(destination)
    except Exception:
        shutil.rmtree(staging,ignore_errors=True);raise
    homepage=next(a for a in assets if a['path']==(destination/'index.html').relative_to(root).as_posix())
    return {'homepage_snapshot':homepage,'assets':[a for a in assets if a!=homepage]}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path('.'));p.add_argument('--commit',required=True);p.add_argument('--id',required=True);p.add_argument('--interactive',action='store_true');p.add_argument('--extra-path',action='append',default=[])
    a=p.parse_args();print(json.dumps(archive(a.root,a.commit,a.id,a.interactive,a.extra_path)))
