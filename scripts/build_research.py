#!/usr/bin/env python3
"""Build registered history and attach reproducible stage facts to existing Pages URLs."""
import argparse
from html import escape as esc
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote,urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/research-workflow/scripts'))
from model import load,source_url,validate
from render import build

START='<!-- research-stage-facts:start -->'
END='<!-- research-stage-facts:end -->'
BLOCK=re.compile(re.escape(START)+r'.*?'+re.escape(END),re.S)


def relative(target,page):
    if Path(page).as_posix()=='404.html':
        return '/autonomous-crawler-docs/'+str(target)
    return Path(os.path.relpath(ROOT/target,(ROOT/page).parent)).as_posix()


def panel(path,ids,registry):
    nodes={n['id']:n for n in registry['nodes']}
    graph=relative('history/graph.html',path)
    index=relative('history/index.html',path)
    out=[START,'<section class="research-stage-facts" aria-label="Registered research stage facts">',
         f'<p><a href="{graph}">Directed research history</a> · <a href="{index}">Stage notebooks and next experiments</a></p>',
         '<details><summary>Research stage facts, tool versions and evidence</summary>']
    for ident in ids:
        node=nodes[ident]
        notebook=relative('history/stages/'+ident+'.html',path)
        out += [f'<h2><a href="{notebook}">{esc(node["title"])}</a></h2>',
                f'<p><strong>{esc(node["stage"])} · {esc(node["status"])}</strong> · Evidence: {esc(node["evidence_kind"])} · ID <code>{ident}</code></p>',
                f'<p>First recorded: <time>{esc(node["created_at"])}</time>. Record updated: <time>{esc(node["updated_at"])}</time>.</p>',
                '<h3>Software and versions at this stage</h3><ul>']
        for tool in node['software']:
            out.append(f'<li>{esc(tool["name"])} <strong>{esc(str(tool.get("version") or "Unknown"))}</strong> — {esc(tool["role"])}. Evidence: {esc(tool["evidence"])}</li>')
        if not node['software']:
            out.append('<li>No executed toolchain version recorded; historical authoring gaps and draft applicability are stated in the stage note.</li>')
        out.append('</ul><h3>Parts and manuals</h3><ul>')
        for part in node['parts']:
            out.append(f'<li>{esc(part["name"])} — {esc(part["revision"])}. <a href="{esc(part["product_url"],quote=True)}">Product reference</a> · <a href="{esc(part["manual_url"],quote=True)}">Manual or datasheet</a></li>')
        if not node['parts']:
            out.append('<li>No stage-specific hardware inventory; see the applicability and evidence note below.</li>')
        out += ['</ul><p>'+esc(node['metadata_notes'])+'</p>',
                '<p>'+esc(node['outcome'])+'</p>','<p>Sources:']
        out.append(' · '.join(f'<a href="{esc(source_url(s),quote=True)}">{esc(s["path"])} at {s["commit"][:12]}</a>' for s in node['sources']))
        out.append(f'. <a href="{notebook}">Notebook and {len(node["artifacts"])} registered artifacts</a>.</p>')
        links=[]
        for edge in registry['edges']:
            if ident in (edge['from'],edge['to']):
                earlier=edge['to']==ident
                other=edge['from'] if earlier else edge['to']
                url=relative('history/stages/'+other+'.html',path)
                links.append(f'<a href="{url}">{"Earlier" if earlier else "Later"}: {esc(nodes[other]["title"])}</a>')
        out.append('<p>'+' · '.join(links)+'</p>')
    out += ['</details></section>',END]
    return '\n'.join(out)


def attach(text,block):
    if BLOCK.search(text):
        return BLOCK.sub(lambda _:block,text,count=1)
    main=re.search(r'<main\b[^>]*>',text)
    if not main:
        raise ValueError('Page has no main element for registered stage navigation')
    return text[:main.end()]+'\n'+block+'\n'+text[main.end():]


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.ids=set()

    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if key in ('href','src') and value:
                self.links.append(value)
            if key=='id': self.ids.add(value)


def check_links(paths):
    cache={}
    def parse(path):
        if path not in cache:
            parser=PageParser(); parser.feed(path.read_text()); cache[path]=parser
        return cache[path]
    broken=[]
    for path in paths:
        for href in parse(path).links:
            url=urlsplit(href)
            if url.scheme or url.netloc: continue
            raw=unquote(url.path)
            if raw.startswith('/autonomous-crawler-docs/'):
                target=ROOT/raw.removeprefix('/autonomous-crawler-docs/')
            elif raw.startswith('/'):
                target=ROOT/raw.lstrip('/')
            else:
                target=(path.parent/raw) if raw else path
            target=target.resolve()
            if target.is_dir(): target=target/'index.html'
            if not target.is_relative_to(ROOT) or not target.is_file():
                broken.append(str(path.relative_to(ROOT))+': '+href)
            elif url.fragment and target.suffix=='.html' and unquote(url.fragment) not in parse(target).ids:
                broken.append(str(path.relative_to(ROOT))+': missing fragment '+href)
    return broken


def publish_history(output,expected,tracked,check=False,marker='.research-generated'):
    """Manage generated/tracked paths while preserving unrelated local sync copies."""
    managed=set(expected)|set(tracked)
    actual={p:(output/p).read_bytes() for p in managed if (output/p).is_file()}
    if check:
        if actual!=expected: raise ValueError('Research output is stale: history/ generated files')
        return
    if output.exists() and not (output/marker).is_file():
        raise ValueError('Refusing to replace unowned history directory')
    for path in set(tracked)-set(expected):
        (output/path).unlink(missing_ok=True)
    for path,content in expected.items():
        target=output/path;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)


def main(check=False):
    project,registry=load(ROOT)
    nodes=validate(ROOT,project,registry)
    from publication_workflow import enforce
    enforce(ROOT,registry,check=check)
    pages=json.loads((ROOT/'research/pages.json').read_text())['pages']
    ids={n['id'] for n in nodes}
    sys.path.insert(0,str(ROOT/'tools/engineering-story/scripts'))
    from milestones import assess
    from milestone_render import render as render_milestones
    from build_milestone_site import primary_navigation,context,home,evidence_graphs
    from build_showcase_site import homepage,history,frozen_pages,cad_demo,graph_exports,review_page
    frozen=frozen_pages(ROOT)
    publication=ROOT/'engineering/assets/publication-manifest.json'
    if publication.exists():frozen.update(r['public_path'] for r in json.loads(publication.read_text())['copied_files'] if r['public_path'].endswith('.html'))
    hierarchy=json.loads((ROOT/'research/hierarchy.json').read_text())
    readiness=assess(registry,hierarchy)
    system_assets=render_milestones(registry,hierarchy,project,readiness)
    system_assets['graph.html']=evidence_graphs(system_assets['graph.html'].decode(),registry,hierarchy,readiness).encode()
    from build_controller_study import generated_pages
    page_overrides=generated_pages(ROOT,registry)
    page_overrides.update({'systems/'+p:content.decode() for p,content in system_assets.items() if p.endswith('.html')})
    page_overrides['index.html']=home((ROOT/'index.html').read_text(),hierarchy,readiness)
    page_overrides['index.html']=homepage(page_overrides['index.html'],ROOT,registry)
    page_overrides['review/index.html']=review_page((ROOT/'review/index.html').read_text(),ROOT)
    for path,content in dict(cad_demo(ROOT),**graph_exports(ROOT)).items():
        if path.endswith('.html'):page_overrides[path]=content
        else:
            file=ROOT/path
            if check and (not file.exists() or file.read_text()!=content):raise ValueError('Showcase demo output is stale: '+path)
            if not check:file.parent.mkdir(parents=True,exist_ok=True);file.write_text(content)
    def prepare(text,path,owners):
        if path in frozen:return text
        if path=='history/graph.html':text=history(text,ROOT)
        if path in pages:
            facts=panel(path,owners,registry)
            if path in {'index.html','history/graph.html','showcase/demos/cad.html'} or path.startswith(('systems/','engineering/interconnect/','engineering/mechanical-r2/')):
                text=re.sub(r'\s*</main>',lambda _:'\n'+facts+'\n</main>',BLOCK.sub('',text),count=1)
            else:text=attach(text,facts)
        if path.startswith('engineering/afton/') and 'assets/afton-integration.css' not in text:
            text=text.replace('</head>','<link rel="stylesheet" href="../../assets/afton-integration.css"></head>',1)
        if path!='showcase/demos/cad.html':text=context(text,path,owners,hierarchy)
        return primary_navigation(text,path)
    tracked=subprocess.check_output(['git','ls-files','*.html'],cwd=ROOT,text=True).splitlines()
    legacy={p for p in tracked if not p.startswith('history/')}
    if legacy-set(pages):
        raise ValueError('Unregistered website pages: '+str(sorted(legacy-set(pages))))
    if any(not owners or set(owners)-ids for owners in pages.values()):
        raise ValueError('Page map has empty or unknown stage IDs')
    stale=[]
    with tempfile.TemporaryDirectory(prefix='.research-check-',dir=ROOT) as temp:
        config=dict(project,output=str(Path(temp).relative_to(ROOT)/'history'))
        generated=build(ROOT,config,registry,nodes)
        for path in generated.rglob('*.html'):
            logical=Path('history')/path.relative_to(generated)
            ident=path.stem if path.parent.name=='stages' else None
            owners=pages.get(logical.as_posix(),[ident] if ident in ids else [])
            text=prepare(path.read_text(),logical.as_posix(),owners)
            path.write_text(text)
        expected={p.relative_to(generated):p.read_bytes() for p in generated.rglob('*') if p.is_file()}
        output=ROOT/'history'
        tracked_history={Path(p).relative_to('history') for p in subprocess.check_output(['git','ls-files','history'],cwd=ROOT,text=True).splitlines()}
        publish_history(output,expected,tracked_history,check)
        generated_paths=set(expected)
    for path,owners in pages.items():
        if path in frozen:continue  # Copied evidence must retain its original bytes and line endings.
        file=ROOT/path
        current=file.read_text() if file.exists() else ''
        expected=prepare(page_overrides.get(path,current),path,owners)
        if check and current!=expected: stale.append(path+' stage facts')
        elif not check:
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_text(expected)
    if stale: raise ValueError('Research output is stale: '+', '.join(stale))
    system_expected={p:(ROOT/'systems'/p).read_bytes() if p.endswith('.html') and not check else (prepare(content.decode(),'systems/'+p,pages['systems/'+p]).encode() if p.endswith('.html') else content) for p,content in system_assets.items()}
    system_expected['.engineering-story-generated']=b'engineering-story generated output\n'
    system_expected['generated-files.json']=(json.dumps(sorted(system_expected),indent=2)+'\n').encode()
    tracked_systems={Path(p).relative_to('systems') for p in subprocess.check_output(['git','ls-files','systems'],cwd=ROOT,text=True).splitlines()}
    publish_history(ROOT/'systems',{Path(p):v for p,v in system_expected.items()},tracked_systems,check,marker='.engineering-story-generated')
    files=sorted({ROOT/p for p in pages}|{ROOT/'history'/p for p in generated_paths if p.suffix=='.html'})
    # Preserve original lab hashes while declaring the site's added stage facts.
    if (ROOT/'engineering/afton/publication-manifest.json').is_file():
        from build_afton_mission import record_site_derivatives
        record_site_derivatives(ROOT,check=check)
    if (ROOT/'engineering/afton72/publication-manifest.json').is_file():
        from build_afton72 import record_site_derivatives as record_mission_derivatives
        record_mission_derivatives(ROOT,check=check)
    if (ROOT/'engineering/pi-wake-battery/publication-manifest.json').is_file():
        from build_pi_wake_battery import record_site_derivatives as record_pi_derivatives
        record_pi_derivatives(ROOT,check=check)
    if (ROOT/'engineering/interconnect/publication-manifest.json').is_file():
        from build_interconnect import record_site_derivatives as record_interconnect_derivatives
        record_interconnect_derivatives(ROOT,check=check)
    if (ROOT/'engineering/mechanical-r2/publication-manifest.json').is_file():
        from build_mechanical_r2 import record_site_derivatives as record_mechanical_derivatives
        record_mechanical_derivatives(ROOT,check=check)
    broken=check_links(files)
    if broken: raise ValueError('Broken local research/site links:\n'+'\n'.join(broken))
    return dict(nodes=len(nodes),edges=len(registry['edges']),registered_pages=len(pages),
                generated_notebooks=len(nodes),checked_html_pages=len(files),broken_links=broken)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Verify deterministic output and page registration without rewriting tracked files')
    args=parser.parse_args()
    try:
        print(json.dumps(main(args.check),sort_keys=True))
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as error:
        print('error: '+str(error),file=sys.stderr); sys.exit(1)
