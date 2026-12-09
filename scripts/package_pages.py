"""Build a bounded GitHub Pages transport bundle from one immutable Git commit.

Original repository/archive bytes stay intact. Only generated HTML/CSS receive
transport URL changes; eligible large leaf payloads are pooled without changing
one byte. No service worker, remote service or source working-tree read is used.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import subprocess
from urllib.parse import unquote, urlsplit, urlunsplit
from xml.etree import ElementTree

EXCLUDED={'.github','tests','tools','scripts','_sources','node_modules','.git'}
LEAVES={'.json','.gz','.txt','.step','.stl','.glb','.png','.jpg','.jpeg','.webp','.gif','.csv','.tif','.gpkg','.npz','.pdf','.bin','.svg','.stp','.zip','.fzz'}
# Preserve existing canonical URL eligibility; new savings apply to archives only.
THRESHOLD=16*1024
ARCHIVE_THRESHOLD=4*1024
NATIVE_DOWNLOADS={'.stp','.zip','.fzz'}
ARCHIVE_SOURCE_LEAVES={'.md','.log','.py','.geojson','.gpx','.qgz'}
DOWNLOADS={'.tif','.gpkg','.npz','.step','.stl','.glb','.gz','.bin','.pdf','.csv','.stp','.zip','.fzz','.py','.geojson','.gpx','.qgz'}
LIMIT=900_000_000
MARKER='.pages-package-owned.json'
RUNTIME='assets/pages-transport.js'
MANIFEST='assets/pages-transport-manifest.json'
ATTRIBUTE=re.compile(r'''(?P<prefix>(?<![\w:-])(?:src|href|poster|data)\s*=\s*)(?:(?P<q>["'])(?P<value>.*?)(?P=q)|(?P<bare>[^\s>]+))''',re.I|re.S)
CSS_URL=re.compile(r'''url\(\s*(?:(?P<q>["'])(?P<quoted>.*?)(?P=q)|(?P<bare>[^\s)'";]+))\s*\)''',re.I|re.S)

def sha(raw):return hashlib.sha256(raw).hexdigest()

def compact_alias_config(aliases):
    """Lossless directory/target sharing; public manifest retains the full map."""
    targets=sorted(set(aliases.values()));indices={p:i for i,p in enumerate(targets)};groups={}
    for original,target in sorted(aliases.items()):
        directory,_,name=original.rpartition('/');prefix=directory+'/' if directory else ''
        groups.setdefault(prefix,[]).append([name,indices[target]])
    return {'targets':targets,'groups':[[p,items] for p,items in sorted(groups.items())]}

def compatibility_bootstrap(runtime_path):
    name=PurePosixPath(runtime_path).name
    if not re.fullmatch(r'pages-transport-[a-f0-9]{40}\.js',name):raise ValueError('Unpinned compatibility bootstrap')
    return '(function(){const src=new URL('+json.dumps(name)+',document.currentScript.src).href;document.write(\'<script src="\'+src.replace(/&/g,"&amp;").replace(/"/g,"&quot;")+\'"><\\/script>\');}());\n'


# Only relocate the static drawing vocabulary used in our exported figures.
# Keep unfamiliar extensions, documents and styles at their original URLs.
SVG='{http://www.w3.org/2000/svg}'
RDF='{http://www.w3.org/1999/02/22-rdf-syntax-ns#}'
HREF='{http://www.w3.org/1999/xlink}href'
STATIC_ELEMENTS={SVG+e for e in (
    'svg g title desc defs metadata style path rect circle ellipse line polyline polygon '
    'text tspan clipPath use symbol mask marker linearGradient radialGradient stop').split()}
STATIC_ELEMENTS.add(RDF+'RDF')
STATIC_ELEMENTS.update('{http://creativecommons.org/ns#}'+e for e in ('Work','Agent'))
STATIC_ELEMENTS.update('{http://purl.org/dc/elements/1.1/}'+e for e in
                       ('type','date','description','format','creator','title'))
STATIC_ATTRS=set(('width height version viewBox preserveAspectRatio id class role aria-label type '
    'x y dx dy d cx cy r rx ry points x1 y1 x2 y2 transform style fill fill-opacity fill-rule '
    'stroke stroke-width stroke-linejoin stroke-linecap stroke-opacity opacity clip-path '
    'font-size font-family textLength lengthAdjust text-anchor offset stop-color').split())
SVG_DTD=re.compile(r'<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1\.1//EN"\s+'
                   r'"http://www\.w3\.org/Graphics/SVG/1\.1/DTD/svg11\.dtd"\s*>')
FRAGMENT=re.compile(r'#[\w.:-]+',re.ASCII)
FRAGMENT_URL=re.compile(r"""\burl\(\s*(['"]?)#[\w.:-]+\1\s*\)""",re.I|re.ASCII)
GEOMETRY_FUNCTIONS={'rgb','rgba','translate','scale','rotate','matrix','skewX','skewY'}


def local_style(text):
    if any(token in text for token in ('@','\\','/*')):
        return False
    residual=FRAGMENT_URL.sub('',text)
    return all(fn in GEOMETRY_FUNCTIONS for fn in re.findall(r'([\w-]+)\s*\(',residual))


def portable_svg(raw):
    try:
        text=raw.decode('utf-8-sig')
        if '\x00' in text or re.search(r'<\?(?!xml\s)',text):
            return False
        if '<!DOCTYPE' in SVG_DTD.sub('',text) or '<!ENTITY' in text:
            return False
        root=ElementTree.fromstring(text)
    except (ValueError,ElementTree.ParseError):
        return False
    if root.tag!=SVG+'svg':
        return False
    for el in root.iter():
        if el.tag not in STATIC_ELEMENTS:
            return False
        if el.tag==SVG+'style' and (len(el) or not local_style(el.text or '')):
            return False
        for key,value in el.attrib.items():
            if key in ('href',HREF):
                if not FRAGMENT.fullmatch(value):
                    return False
            elif key==RDF+'resource' and el.tag=='{http://purl.org/dc/elements/1.1/}type':
                if value!='http://purl.org/dc/dcmitype/StillImage':
                    return False
            elif key not in STATIC_ATTRS or not local_style(value):
                return False
    return True

def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args])

def entries(root,commit):
    result={}
    for row in git(root,'ls-tree','-rlz',commit).split(b'\0'):
        if not row:continue
        header,path=row.split(b'\t',1);mode,kind,oid,size=header.split()
        name=path.decode('utf-8')
        if name.startswith('/') or '..' in PurePosixPath(name).parts:raise ValueError('Escaping Git path')
        if kind!=b'blob':continue
        result[name]={'oid':oid.decode(),'bytes':int(size),'mode':mode.decode()}
    return result

class GitBlobs:
    """One cat-file process; callers stream large blobs and cache only metadata."""
    def __init__(self,root):
        self.process=subprocess.Popen(['git','-C',str(root),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def read(self,oid,target=None):
        self.process.stdin.write(oid.encode()+b'\n');self.process.stdin.flush()
        header=self.process.stdout.readline().split()
        if len(header)!=3 or header[1]!=b'blob':raise ValueError('Missing Git blob '+oid)
        remaining=int(header[2]);digest=hashlib.sha256();chunks=[]
        while remaining:
            chunk=self.process.stdout.read(min(1024*1024,remaining))
            if not chunk:raise ValueError('Truncated Git blob')
            remaining-=len(chunk);digest.update(chunk)
            if target is None:chunks.append(chunk)
            else:target.write(chunk)
        if self.process.stdout.read(1)!=b'\n':raise ValueError('Invalid Git blob terminator')
        return b''.join(chunks) if target is None else digest.hexdigest()
    def close(self):
        self.process.stdin.close();self.process.stdout.close();self.process.wait()

def safe_output(root,output):
    output=Path(output)
    if '..' in output.parts:raise ValueError('Output traversal is forbidden')
    absolute=Path(os.path.abspath(output))
    for path in [absolute,*absolute.parents]:
        if path.is_symlink():raise ValueError('Symlink output or parent is forbidden')
    resolved=absolute.resolve()
    if resolved==root or root.is_relative_to(resolved) or '.git' in resolved.parts:raise ValueError('Output escapes safe deployment destination')
    if resolved.exists():
        if not resolved.is_dir():raise ValueError('Output must be a directory')
        marker=resolved/MARKER
        if not marker.is_file() or marker.is_symlink():raise ValueError('Refusing cleanup of unowned output')
        try:owner=json.loads(marker.read_text())
        except (ValueError,OSError):raise ValueError('Invalid output ownership marker')
        if owner!={'kind':'crawler-pages-package-v1','source_root':str(root)}:raise ValueError('Output belongs to another owner')
        if any(path.is_symlink() for path in resolved.rglob('*')):raise ValueError('Symlink inside owned output')
        shutil.rmtree(resolved)
    resolved.mkdir(parents=True)
    (resolved/MARKER).write_text(json.dumps({'kind':'crawler-pages-package-v1','source_root':str(root)})+'\n')
    return resolved

def rewrite_url(value,page,aliases):
    parts=urlsplit(html.unescape(value))
    if parts.scheme or parts.netloc or not parts.path:return value
    path=unquote(parts.path)
    original=posixpath.normpath(path.lstrip('/') if path.startswith('/') else posixpath.join(posixpath.dirname(page),path))
    if original not in aliases:return value
    target=posixpath.relpath(aliases[original],posixpath.dirname(page) or '.')
    return urlunsplit(('', '',target,parts.query,parts.fragment))

def rewrite_css(text,page,aliases):
    def replace(match):
        value=match.group('quoted') if match.group('q') else match.group('bare');target=rewrite_url(value,page,aliases)
        if target==value:return match.group()
        quote=match.group('q')or''
        return 'url('+quote+target+quote+')'
    return CSS_URL.sub(replace,text)

class HTMLTransport(HTMLParser):
    def __init__(self,text,page,aliases,runtime_path=RUNTIME):
        super().__init__(convert_charrefs=False);self.text=text;self.page=page;self.aliases=aliases;self.runtime_path=runtime_path;self.changes=[];self.head=None
        self.in_style=False
        self.lines=[0]
        self.lines.extend(m.end() for m in re.finditer('\n',text))
    def handle_starttag(self,tag,attrs):
        token=self.get_starttag_text();line,col=self.getpos();start=self.lines[line-1]+col
        def replace(match):
            value=match.group('value') if match.group('q') else match.group('bare');target=rewrite_url(value,self.page,self.aliases)
            if target==value:return match.group()
            q=match.group('q')or'"'
            return match.group('prefix')+q+html.escape(target,quote=True)+q
        rewritten=ATTRIBUTE.sub(replace,token)
        def style_attribute(match):
            value=html.unescape(match.group('value'));target=rewrite_css(value,self.page,self.aliases)
            if target==value:return match.group()
            q=match.group('q');escaped=html.escape(target,quote=False).replace(q,'&quot;'if q=='"'else'&#x27;')
            return match.group('prefix')+q+escaped+q
        rewritten=re.sub(r"""(?P<prefix>(?<![\w:-])style\s*=\s*)(?P<q>["'])(?P<value>.*?)(?P=q)""",style_attribute,rewritten,flags=re.I|re.S)
        if tag=='style':self.in_style=True
        if tag=='a':
            values=dict(attrs);original=values.get('href')or''
            if rewrite_url(original,self.page,self.aliases)!=original and (PurePosixPath(urlsplit(original).path).suffix.lower()in DOWNLOADS or 'download'in values):
                if not values.get('download'):
                    name=html.escape(posixpath.basename(unquote(urlsplit(original).path)),quote=True)
                    if 'download'in values:
                        rewritten=re.sub(r'(?<![\w:-])download(?:\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+))?', 'download="'+name+'"',rewritten,count=1,flags=re.I)
                    else:rewritten=rewritten[:-1]+' download="'+name+'">'
        # Script bodies are deliberately untouched.
        if tag=='head' and self.head is None:self.head=start+len(token)
        if token!=rewritten:self.changes.append((start,start+len(token),rewritten))
    handle_startendtag=handle_starttag
    def handle_endtag(self,tag):
        if tag=='style':self.in_style=False
    def handle_data(self,data):
        if not self.in_style:return
        public=rewrite_css(data,self.page,self.aliases)
        if public!=data:
            line,col=self.getpos();start=self.lines[line-1]+col
            self.changes.append((start,start+len(data),public))
    def render(self):
        self.feed(self.text)
        runtime=posixpath.relpath(self.runtime_path,posixpath.dirname(self.page)or'.')
        injection='<script src="'+runtime+'"></script>'
        where=self.head if self.head is not None else 0
        self.changes.append((where,where,injection))
        result=self.text
        for start,end,value in sorted(self.changes,reverse=True):result=result[:start]+value+result[end:]
        return result

def build(root,output,source='HEAD',max_bytes=LIMIT):
    root=Path(root).resolve();commit=git(root,'rev-parse','--verify',str(source)+'^{commit}').decode().strip();tree=entries(root,commit)
    runtime_path='assets/pages-transport-'+commit+'.js'
    selected={p:m for p,m in tree.items() if PurePosixPath(p).parts[0]not in EXCLUDED}
    for path,meta in selected.items():
        if meta['mode']not in {'100644','100755'}:raise ValueError('Tracked symlink or unsupported file mode: '+path)
    if 'scripts/pages_transport_runtime.js'not in tree:raise ValueError('Commit the deployment runtime before packaging a pinned source')
    if any(p in selected for p in [RUNTIME,runtime_path,MANIFEST,MARKER]):raise ValueError('Reserved generated deployment path exists in source')
    output=safe_output(root,output);pool=output/'assets/preserved';pool.mkdir(parents=True,exist_ok=True)
    aliases={};assets=[];transformed=[];oid_pool={};hash_pool={};copied={};blob=GitBlobs(root)
    try:
        archive_drawings={p:m['oid'] for p,m in selected.items() if p.startswith('showcase/archive/')
                          and p.lower().endswith('.svg') and m['bytes']>=ARCHIVE_THRESHOLD}
        svg_counts=Counter(archive_drawings.values())
        portable={oid for oid,count in svg_counts.items() if count>1 and portable_svg(blob.read(oid))}
        archive_counts=Counter(m['oid'] for p,m in selected.items() if p.startswith('showcase/archive/')
                               and PurePosixPath(p).suffix.lower()in (LEAVES|ARCHIVE_SOURCE_LEAVES) and m['bytes']>=ARCHIVE_THRESHOLD)
        for path,meta in sorted(selected.items()):
            suffix=PurePosixPath(path).suffix.lower()
            legacy=meta['bytes']>=THRESHOLD and suffix in LEAVES-NATIVE_DOWNLOADS
            repeated_archive=(path.startswith('showcase/archive/') and meta['bytes']>=ARCHIVE_THRESHOLD
                              and suffix in (LEAVES|ARCHIVE_SOURCE_LEAVES) and archive_counts[meta['oid']]>1)
            if not (legacy or repeated_archive):continue
            oid=meta['oid']
            drawing=suffix=='.svg'
            if drawing and archive_drawings.get(path) not in portable:continue
            identity=(oid,drawing)
            if identity not in oid_pool:
                temporary=pool/('.'+oid)
                with temporary.open('wb')as stream:digest=blob.read(oid,stream)
                key=(digest,drawing)
                public=hash_pool.get(key,'assets/preserved/'+digest+suffix)
                if key in hash_pool:temporary.unlink()
                else:temporary.rename(output/public);hash_pool[key]=public
                oid_pool[identity]=(digest,public)
            digest,public=oid_pool[identity];aliases[path]=public
            assets.append({'path':path,'pool_path':public,'bytes':meta['bytes'],'original_sha256':digest,'pool_sha256':digest,'git_blob':oid})
        for path,meta in sorted(selected.items()):
            if path in aliases:continue
            target=output/path;target.parent.mkdir(parents=True,exist_ok=True);suffix=PurePosixPath(path).suffix.lower();oid=meta['oid']
            if suffix in {'.html','.css'}:
                raw=blob.read(oid);text=raw.decode('utf-8')
                public=(HTMLTransport(text,path,aliases,runtime_path).render() if suffix=='.html'else rewrite_css(text,path,aliases)).encode('utf-8')
                target.write_bytes(public)
                if raw!=public:transformed.append({'path':path,'bytes_original':len(raw),'bytes_public':len(public),'original_sha256':sha(raw),'public_sha256':sha(public)})
            elif oid in copied:shutil.copyfile(copied[oid],target)
            else:
                with target.open('wb')as stream:blob.read(oid,stream)
                copied[oid]=target
        runtime=blob.read(tree['scripts/pages_transport_runtime.js']['oid']).decode('utf-8')
        marker='/*__PAGES_TRANSPORT_CONFIG__*/ null'
        if runtime.count(marker)!=1:raise ValueError('Invalid pinned runtime config marker')
        wire=compact_alias_config(aliases)
        expanded={prefix+name:wire['targets'][index] for prefix,items in wire['groups'] for name,index in items}
        if expanded!=aliases:raise ValueError('Compact alias encoding changed a mapping')
        runtime=runtime.replace(marker,json.dumps(wire,separators=(',',':'),ensure_ascii=True))
        (output/runtime_path).write_text(runtime,encoding='utf-8')
        # Compatibility for HTML cached before versioned bootstrap URLs.
        (output/RUNTIME).write_text(compatibility_bootstrap(runtime_path),encoding='utf-8')
    finally:blob.close()
    counts={'source_files':len(selected),'source_bytes':sum(m['bytes']for m in selected.values()),'pooled_original_paths':len(aliases),'unique_pool_files':len(hash_pool),'transformed_files':len(transformed),'bundle_bytes':0}
    manifest={'schema_version':1,'source_commit':commit,'source_kind':'Tracked Git blobs only; no working or untracked bytes','aliases':aliases,'assets':assets,'transformed':transformed,'counts':counts,
              'transport_policy':{'runtime_path':runtime_path,'legacy_runtime_path':RUNTIME,'threshold_bytes':THRESHOLD,'repeated_archive_threshold_bytes':ARCHIVE_THRESHOLD,'native_archive_extensions':sorted(NATIVE_DOWNLOADS),'extensions':sorted(LEAVES),'archive_source_extensions':sorted(ARCHIVE_SOURCE_LEAVES),'excluded_root_directories':sorted(EXCLUDED),'queries':'Preserved with fragments; aliases match normalized same-origin site-relative path only','payloads':'Byte-identical; no recompression, JSON rewriting or image conversion','archives':'Repository archive bytes remain unchanged. Deployment HTML/CSS are declared transport variants; source Git blobs retain scientific evidence. All HTML URLs remain stable.','runtime':'Synchronous classic bootstrap before page scripts, same-origin known GET/HEAD fetch/Request/XHR aliases and dynamic image src aliases; no external CDN/service worker/service.'}}
    manifest['transport_policy']['svg']='Only identical static drawings repeated under showcase/archive/ with self-contained rendering references'
    # Include the manifest itself in the recorded budget, converging its digit count.
    for _ in range(4):
        (output/MANIFEST).write_text(json.dumps(manifest,separators=(',',':'),ensure_ascii=True)+'\n')
        size=sum(p.stat().st_size for p in output.rglob('*')if p.is_file());counts['bundle_bytes']=size
    (output/MANIFEST).write_text(json.dumps(manifest,separators=(',',':'),ensure_ascii=True)+'\n')
    if counts['bundle_bytes']>min(int(max_bytes),LIMIT):raise ValueError(f'Deployment bundle exceeds byte budget: {counts["bundle_bytes"]} > {min(int(max_bytes),LIMIT)}')
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--source',default='HEAD');parser.add_argument('--max-bytes',type=int,default=LIMIT)
    args=parser.parse_args();result=build(args.root,args.output,args.source,args.max_bytes);print(json.dumps({'source_commit':result['source_commit'],**result['counts']},indent=2))
