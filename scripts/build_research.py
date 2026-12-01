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


def publish_history(output,expected,tracked,check=False):
    """Manage generated/tracked paths while preserving unrelated local sync copies."""
    managed=set(expected)|set(tracked)
    actual={p:(output/p).read_bytes() for p in managed if (output/p).is_file()}
    if check:
        if actual!=expected: raise ValueError('Research output is stale: history/ generated files')
        return
    if output.exists() and not (output/'.research-generated').is_file():
        raise ValueError('Refusing to replace unowned history directory')
    for path in set(tracked)-set(expected):
        (output/path).unlink(missing_ok=True)
    for path,content in expected.items():
        target=output/path;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)


def main(check=False):
    project,registry=load(ROOT)
    nodes=validate(ROOT,project,registry)
    pages=json.loads((ROOT/'research/pages.json').read_text())['pages']
    ids={n['id'] for n in nodes}
    from build_controller_study import generated_pages
    page_overrides=generated_pages(ROOT,registry)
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
            nav=f'<a href="{relative("index.html",logical)}">Project home</a><a href="{relative("experiments/index.html",logical)}">Original reports</a>'
            text=path.read_text().replace('<nav aria-label="Research navigation">','<nav aria-label="Research navigation">'+nav)
            if logical.as_posix() in pages:
                text=attach(text,panel(logical,pages[logical.as_posix()],registry))
            path.write_text(text)
        expected={p.relative_to(generated):p.read_bytes() for p in generated.rglob('*') if p.is_file()}
        output=ROOT/'history'
        tracked_history={Path(p).relative_to('history') for p in subprocess.check_output(['git','ls-files','history'],cwd=ROOT,text=True).splitlines()}
        publish_history(output,expected,tracked_history,check)
        generated_paths=set(expected)
    for path,owners in pages.items():
        file=ROOT/path
        current=file.read_text() if file.exists() else ''
        expected=attach(page_overrides.get(path,current),panel(path,owners,registry))
        if check and current!=expected: stale.append(path+' stage facts')
        elif not check:
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_text(expected)
    if stale: raise ValueError('Research output is stale: '+', '.join(stale))
    files=sorted({ROOT/p for p in pages}|{ROOT/'history'/p for p in generated_paths if p.suffix=='.html'})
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
