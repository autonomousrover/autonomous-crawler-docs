"""Integrate the installed showcase contract with the crawler's existing site."""
from html import escape as e
import json
from pathlib import Path
import re
import sys

PLUGIN=Path(__file__).resolve().parents[1]/'tools/engineering-story/scripts'
sys.path.insert(0,str(PLUGIN))
from showcase import context,local,source,artifact,executed

START='<!-- project-showcase:start -->'
END='<!-- project-showcase:end -->'
BLOCK=re.compile(re.escape(START)+'.*?'+re.escape(END)+r'\s*',re.S)
HSTART='<!-- showcase-history:start -->'
HEND='<!-- showcase-history:end -->'
HBLOCK=re.compile(re.escape(HSTART)+'.*?'+re.escape(HEND)+r'\s*',re.S)


def presentation(root):
    root,registry,catalog,config,editions,usage=context(root)
    # The generic overlay counts execution evidence. This site's index also
    # covers produced CAD/layout and visualization stages, without labeling them
    # as new simulation runs. Require exact producing versions and artifacts.
    aliases={alias:tool['id'] for tool in catalog['tools'] for alias in tool['matches']}
    for node in registry['nodes']:
        if node['status'] not in {'completed','failed','superseded'} or not node['sources'] or not node['artifacts']:continue
        for tool in node['software']:
            if tool['name'] in aliases and tool.get('version') and tool.get('evidence'):
                key=aliases[tool['name']]
                usage[key]=sorted(set(usage[key])|{node['id']})
    selection=json.loads((root/'research/showcase-selection.json').read_text())
    nodes={n['id']:n for n in registry['nodes']}
    cards=selection['cards']
    if len(cards)!=4 or len({c['node_id'] for c in cards})!=4:raise ValueError('Homepage requires four distinct selected experiments')
    for card in cards:
        node=nodes[card['node_id']]
        if not executed(node):
            raise ValueError('Selected experiment lacks executed evidence')
        artifact(root,card['preview'])
        if not any(a['path']==card['preview']['path'] and a['sha256']==card['preview']['sha256'] for a in node['artifacts']):raise ValueError('Preview must match registered evidence')
        for key in ['experiment_page','results_page']:local(root,card[key])
        local(root,card['interactive']['path']);source(card['interactive']['source'])
    return dict(registry=registry,catalog=catalog,editions=editions,usage=usage,selection=selection)


def frozen_pages(root):
    config=json.loads((root/'research/showcase.json').read_text())
    paths=set()
    for ref in config['editions']:
        edition=json.loads((root/ref['path']).read_text())
        paths.update(a['path'] for a in [edition['homepage_snapshot']]+edition['assets'] if a['path'].endswith('.html'))
    publication=root/'engineering/assets/publication-manifest.json'
    if publication.exists():paths.update(r['public_path']for r in json.loads(publication.read_text())['copied_files']if r['public_path'].endswith('.html'))
    return paths


def software_table(data):
    rows=[]
    for tool in data['catalog']['tools']:
        ids=data['usage'][tool['id']]
        links=', '.join(f'<a href="history/stages/{ident}.html">{e(ident)}</a>' for ident in ids)
        uses=(f'<details><summary>{len(ids)} stage'+('s' if len(ids)!=1 else '')+'</summary><div class="software-usage">'+links+'</div></details>') if ids else '<span class="unused">N/A</span>'
        rows.append(f'<tr data-software="{e(tool["id"])}"><th scope="row">{e(tool["name"])}</th><td>{e(tool["overview"])}</td><td><a href="{e(tool["repository_url"],quote=True)}">Repository</a><span aria-hidden="true"> · </span><a href="{e(tool["documentation_url"],quote=True)}">Docs</a></td><td>{uses}</td></tr>')
    return '<section class="section wrap software-index" id="simulation-software" aria-labelledby="software-title"><h2 id="software-title">The open source toolbox.</h2><p>Follow each tool into its recorded experiments, CAD or visualization stages. Candidates with no recorded use show N/A.</p><div class="toolbox-table" tabindex="0" role="region" aria-label="Software catalog; scroll to explore all tools"><table><thead><tr><th scope="col">Software</th><th scope="col">Overview</th><th scope="col">Repository / documentation</th><th scope="col">Used in experiments / stages</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div><p class="section-link"><a href="software/">Platform roles and reference notes</a> · <a href="research/software.json">Catalog and source links</a></p></section>'


def afton_series(root,data):
    path=root/'research/afton-series.json'
    if not path.exists():return ''
    series=json.loads(path.read_text());nodes={n['id']:n for n in data['registry']['nodes']};items=[]
    for index,phase in enumerate(series['phases'],1):
        node=nodes[phase['node_id']];artifact(root,phase['preview']);local(root,phase['page'])
        if node['status'] not in {'completed','failed','superseded'}:raise ValueError('Unfinished Afton phase cannot be presented as completed')
        if not any(a['path']==phase['preview']['path'] and a['sha256']==phase['preview']['sha256'] for a in node['artifacts']):raise ValueError('Phase preview must match registered evidence')
        items.append(f'<li data-afton-phase="{e(node["id"])}"><a href="{e(phase["page"],quote=True)}"><img src="{e(phase["preview"]["path"],quote=True)}" alt="{e(phase["caption"],quote=True)}" loading="lazy"><span>Phase {index}</span><h3>{e(phase["title"])}</h3></a><p>{e(phase["caption"])}</p><a href="history/stages/{e(node["id"])}.html">Experiment notebook</a></li>')
    return '<section class="section wrap afton-series" id="afton-mission"><h2>A real trail, in five experiments.</h2><p>Follow the photographed Afton route from source images through measured terrain, a partial reconstruction, camera presets and an ideal rover replay. Each phase keeps its evidence and limits.</p><ol>'+''.join(items)+'</ol><p>Images: allen / Mapillary / CC BY-SA 4.0. <a href="https://www.mapillary.com/developer/api-documentation/">Mapillary API</a> is an imagery service; QGIS, GDAL and COLMAP are processing tools. Terrain and trail references: Minnesota DNR and MnGeo. <a href="engineering/afton/route.html">Start with the source route</a>.</p></section>'


def homepage(text,root,registry):
    data=presentation(root)
    text=BLOCK.sub('',text)
    parts=[]
    for i,card in enumerate(data['selection']['cards']):
        main=i==0
        parts.append(f'<article class="demo-card'+(' demo-feature' if main else '')+('\" id=\"mechanical-r2' if card['node_id']=='mechanical-r2-publication-v1' else '')+f'" data-featured-experiment="{card["node_id"]}">')
        parts.append(f'<a class="demo-preview" href="{e(card["results_page"],quote=True)}" aria-label="Open experiment: {e(card["title"],quote=True)}"><img src="{card["preview"]["path"]}" alt="{e(card["caption"],quote=True)}" width="1280" height="720"'+(' fetchpriority="high"' if main else ' loading="lazy"')+'></a>')
        parts.append('<div class="demo-copy"><p class="demo-scope">'+e(card['scope_label'])+'</p><h3><a href="'+card['results_page']+'">'+e(card['title'])+'</a></h3><p>'+e(card['caption'])+'</p>')
        if main and card['node_id']=='mechanical-r2-publication-v1' and card['interactive']['path']=='engineering/mechanical-r2/index.html':
            parts.append('<button class="button demo-launch" type="button" data-open-cad aria-expanded="false" aria-controls="homepage-r2">Load interactive CAD</button> <a class="demo-action" href="'+card['interactive']['path']+'">Open full-size viewer <span aria-hidden="true">↗</span></a>')
        elif main and card['interactive']['path']=='engineering/solar-cad.html':
            parts.append('<button class="button demo-launch" type="button" data-open-cad aria-expanded="false" aria-controls="homepage-cad">Load interactive CAD</button><div id="homepage-cad" class="homepage-cad" hidden data-demo-src="showcase/demos/cad.html"></div>')
        else:parts.append('<a class="demo-action" href="'+card['interactive']['path']+'">Open demonstration <span aria-hidden="true">↗</span></a>')
        if card['node_id']=='mechanical-r2-publication-v1':parts.append('<p class="demo-evidence"><a href="'+card['results_page']+'">Why the AI task paused</a></p>')
        parts.append('<p class="demo-evidence"><a href="'+card['experiment_page']+'">Experiment notebook</a> · <a href="history/graph.html">Research history</a></p></div></article>')
    block=START+'<section class="section wrap demonstrations" id="demonstrations" aria-labelledby="demo-title"><div class="showcase-heading"><h2 id="demo-title">See the rover take shape.</h2><p>Explore the designs, replay the models, and follow each finding back to its experiment.</p></div><div class="demo-grid">'+''.join(parts)+'</div>'+('<div id="homepage-r2" class="homepage-cad" hidden data-demo-src="engineering/mechanical-r2/index.html#viewport"></div>' if data['selection']['cards'][0]['node_id']=='mechanical-r2-publication-v1' and data['selection']['cards'][0]['interactive']['path']=='engineering/mechanical-r2/index.html' else '')+'<p class="showcase-boundary">These are engineering models and recorded experiments. Physical system acceptance remains open.</p></section>'+afton_series(root,data)+software_table(data)+'<section class="section wrap" id="earlier-workbench"><h2>Earlier on the workbench.</h2><p>Trace the controller breadboard guide, planned GNSS wiring and integrated logical breadboard into the current design. Diagrams and simulations retain their original evidence scope.</p><p><a class="button" href="engineering/breadboards.html">Explore breadboard research</a></p></section>'+END
    anchor='<!-- milestone-overview:start -->'
    if anchor not in text:raise ValueError('Missing system hierarchy insertion point')
    text=text.replace(anchor,block+'\n'+anchor,1)
    text=text.replace('<a class="button" href="systems/">Explore the systems</a>','<a class="button" href="#demonstrations">Explore the demonstrations</a>',1)
    if 'assets/showcase.js' not in text:text=text.replace('</body>','<script src="assets/showcase.js" defer></script></body>')
    return text


def history(text,root):
    data=presentation(root);editions=data['editions']
    text=HBLOCK.sub('',text)
    labels={'first-planning':'The first planning page','systems-overview':'Systems and evidence','interactive-engineering-2026-12':'Interactive engineering','pre-solar-f2b6349':'Before the solar revision','solar-integration-20261202':'Solar, power and an elevated camera','pre-curated-r2-20261208':'Before the curated R2 feature','mechanical-r2-curated-20261208':'Unfinished assembly and AI task review'}
    width=max(720,len(editions)*300)
    graph=f'<div class="showcase-progression"><svg width="{width}" height="110" style="width:{width}px;max-width:none" viewBox="0 0 {width} 110" role="img" aria-label="Homepage showcase progression, earlier to later"><defs><marker id="showcase-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#47634f"/></marker></defs>'
    for i,edition in enumerate(editions):
        x=i*300+10
        if i:
            graph+=f'<path data-showcase-edge="{editions[i-1]["id"]}:{edition["id"]}" d="M{x-30} 50 H{x-5}" stroke="#47634f" stroke-width="2" marker-end="url(#showcase-arrow)"/>'
        graph+=f'<a href="#showcase-{edition["id"]}"><rect x="{x}" y="20" width="265" height="65" rx="5" fill="#eef2eb" stroke="#b7c9bd"/><text x="{x+15}" y="47" fill="#073b25" font-size="17">{e(labels.get(edition["id"],edition["id"]))}</text><text x="{x+15}" y="69" fill="#47634f" font-size="12">'+('Current showcase' if i==len(editions)-1 else 'Preserved homepage')+'</text></a>'
    graph+='</svg></div>'
    body=[]
    for edition in editions:
        ident=edition['id'];snapshot=edition['homepage_snapshot']['path']
        body.append(f'<article class="showcase-edition" id="showcase-{ident}"><h3>{e(labels.get(ident,ident))}</h3><p>{e(edition["change_summary"])}</p>')
        if edition['cards']:
            body.append('<div class="edition-images">'+''.join(f'<a href="{snapshot}" aria-label="Preserved showcase: {e(c["title"],quote=True)}"><img src="../{c["preview"]["path"]}" alt="{e(c["title"],quote=True)}" loading="lazy" width="1280" height="720"></a>' for c in edition['cards'])+'</div>')
        else:
            logo=str(Path(snapshot).parent/'assets/logo.png')
            body.append(f'<a class="edition-original" href="../{snapshot}"><img src="../{logo}" alt="Original homepage rover illustration, preserved from this source revision" width="512" height="512" loading="lazy"><span>View this preserved homepage</span></a>')
        # All history links are relative to history/graph.html.
        body.append(f'<p><a href="../{snapshot}">Open preserved homepage</a> · <a href="https://github.com/pwdel/autonomous-crawler-docs/tree/{edition["source"]["commit"]}">Source revision</a></p><details><summary>Date and archival context</summary><p>{e(edition["date_evidence"])}</p>'+('<p>'+e(edition['legacy_import'])+'</p>' if 'legacy_import' in edition else '')+'</details></article>')
    # SVG links above are same-document anchors; edition snapshot paths need root rebasing.
    block=HSTART+'<section id="showcase-history" class="showcase-history"><h1>How the project progressed.</h1><p>Follow the homepage highlights as our research develops. Each edition keeps its original images and source context.</p>'+graph+'<div class="showcase-editions">'+''.join(body)+'</div></section>'+HEND
    block=re.sub(r'href="(showcase/archive/)',r'href="../\1',block)
    text=re.sub(r'<h1>(.*?)</h1>',r'<h2 id="research-history-graph">\1</h2>',text,count=1,flags=re.S)
    text=re.sub(r'(<main\b[^>]*>)',lambda m:m[1]+block,text,count=1)
    if 'assets/site.css' not in text:text=text.replace('</head>','<link rel="stylesheet" href="../assets/site.css"></head>')
    return text


def cad_demo(root):
    selection=json.loads((root/'research/showcase-selection.json').read_text())
    if selection['cards'][0]['node_id'] not in {'solar-routed-clearance-028','solar-assembly-017','enclosure-complete-opening-013'}:
        return {}  # Keep the existing CAD URL when the homepage feature is another system.
    if selection['cards'][0]['node_id']=='solar-routed-clearance-028':
        page='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Explore the routed solar assembly</title><style>body{margin:0;background:#eef2eb}iframe{width:100%;height:470px;border:0}p{font:13px system-ui;margin:.6rem}a{color:#245d4b}</style></head><body><main><iframe src="../../engineering/assets/lab/web/solar/revision-cad.html?revision=028&amp;compact=1" title="Executed routed solar CAD; six camera and panel variants"></iframe><p><a href="../../engineering/solar-cad.html" target="_top">Full experiment, component masses and limitations</a></p></main></body></html>'''
        return {'showcase/demos/cad.html':page,'showcase/demos/cad.js':'// Exact native routed CAD is served from pinned lab assets.\n'}
    if selection['cards'][0]['node_id']=='solar-assembly-017':
        page='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Explore the complete solar assembly</title><style>body{margin:0;background:#eef2eb}main{padding:.5rem}iframe{width:100%;height:680px;border:0}h1{font:600 1.2rem system-ui}p{font:14px system-ui}</style></head><body><main><h1>Explore the complete solar assembly</h1><iframe src="../../engineering/assets/lab/web/solar/cad.html" title="Native solar CAD with retained fit failures"></iframe><p><a href="../../engineering/solar-cad.html" target="_top">Full experiment, mass table and limitations</a></p></main></body></html>'''
        return {'showcase/demos/cad.html':page,'showcase/demos/cad.js':'// Native solar viewer is preserved with the pinned lab assets.\n'}
    original=(root/'engineering/packaging.html').read_text()
    select=re.search(r'<select\b[^>]*id="cad-case".*?</select>',original,re.S)[0]
    js=(root/'engineering/assets/cad-viewer.js').read_text().replace("'./vendor/OrbitControls.js'","'../../engineering/assets/vendor/OrbitControls.js'").replace("'assets/lab/'","'../../engineering/assets/lab/'")
    page='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Explore the native enclosure CAD</title><link rel="stylesheet" href="../../assets/site.css"><style>body{margin:0;background:#eef2eb}.compact-demo>nav{display:none}.cad-demo-main{padding:1rem}.cad-controls{display:flex;flex-wrap:wrap;gap:.65rem;align-items:center;font-size:.85rem}#cad-viewer{height:350px;width:100%;touch-action:none}#cad-view-status{font-size:.8rem;line-height:1.4}.cad-demo-main h1{font:600 1.3rem system-ui;letter-spacing:normal;max-width:none}.cad-demo-main input{accent-color:#245f36}</style></head><body class="compact-demo"><main id="main" class="cad-demo-main"><h1>Explore the native enclosure</h1><div class="cad-controls"><label>Design '''+select+'''</label><label><input id="show-lid" type="checkbox">Lid</label><label><input id="show-tray" type="checkbox">Tray</label><label><input id="show-proxies" type="checkbox" checked>Components</label><label><input id="show-keepouts" type="checkbox" checked>Service zones</label><button id="reset-view" type="button">Reset view</button></div><div id="cad-viewer" aria-label="Interactive native CAD; drag to rotate"></div><p id="cad-view-status" role="status">Loading the recorded native CAD mesh.</p><p><a href="../../engineering/packaging.html" target="_top">Full CAD experiment and limitations</a></p></main><script type="importmap">{"imports":{"three":"../../engineering/assets/vendor/three.module.js"}}</script><script type="module" src="cad.js"></script></body></html>'''
    return {'showcase/demos/cad.html':page,'showcase/demos/cad.js':js}


def graph_exports(root):
    editions=presentation(root)['editions']
    edges=[{'from':a['id'],'to':b['id'],'relation':'replaced_by'} for a,b in zip(editions,editions[1:])]
    data={'current':editions[-1]['id'] if editions else None,'nodes':[{'id':v['id'],'published_at':v['published_at'],'source':v['source']} for v in editions],'edges':edges}
    mermaid='graph LR\n'+''.join(f'  {v["id"]}["{v["id"]}"]\n' for v in editions)+''.join(f'  {v["from"]} -->|replaced by| {v["to"]}\n' for v in edges)
    return {'showcase/graph.json':json.dumps(data,indent=2)+'\n','showcase/graph.mmd':mermaid}


def review_page(text,root):
    start='<!-- showcase-captures:start -->';end='<!-- showcase-captures:end -->'
    text=re.sub(re.escape(start)+'.*?'+re.escape(end), '',text,flags=re.S)
    sections=[]
    afton=root/'results/afton/captures/capture-manifest.json'
    if afton.is_file():
        captures=json.loads(afton.read_text())['captures']
        owners={'route':'afton-imagery-route-030','terrain':'afton-terrain-gis-031','reconstruction':'afton-colmap-032','camera':'afton-camera-tunnel-033','mission':'afton-rover-replay-034'}
        shots=[]
        for capture in captures:
            name=Path(capture['path']).name
            if not name.endswith('-desktop.png'):continue
            owner=owners[name.split('-')[0]]
            shots.append('<figure><a href="../'+capture['path']+'"><img src="../'+capture['path']+'" alt="'+e(capture['context'],quote=True)+'" loading="lazy"></a><figcaption>'+e(capture['context'])+' <a href="../history/stages/'+owner+'.html">Experiment notebook</a>.</figcaption></figure>')
        sections.append('<section id="afton-captures"><h2>First virtual mission: Afton trail</h2><p>Actual source-viewer browser captures for all five phases. These show image processing, GIS evidence and recorded ideal replay; they are not physical rover tests.</p><div class="review-shots">'+''.join(shots)+'</div><p><a href="../results/afton/captures/capture-manifest.json">All14 captures, browser versions and control checks</a> · <a href="../engineering/afton/mission.html">Open the rover mission</a></p></section>')
    for folder,title,notebook in [
        ('solar-revision-2026-12-02','Solar revision: live assembly, wiring and motion','solar-showcase-publication-v2'),
        ('showcase-2026-12-02','Homepage demonstrations and presentation history','homepage-showcase-publication-v1')]:
        manifest=root/'review'/folder/'capture-manifest.json'
        if not manifest.is_file():continue
        data=json.loads(manifest.read_text())
        section_id='solar-revision-captures' if folder.startswith('solar-') else 'homepage-showcase'
        block='<section id="'+section_id+'"><h2>'+e(title)+'</h2><p>Actual hosted-page captures. These document publication and working viewers; they are not new hardware tests.</p><div class="review-shots">'
        for capture in data['captures']:
            path=folder+'/'+capture['file']
            block+=f'<figure><a href="{path}"><img src="{path}" alt="{e(capture["context"],quote=True)}" loading="lazy"></a><figcaption>{e(capture["context"])} Captured {e(capture["captured_at"])}. Displayed source: <code>{capture["source"]["commit"][:12]}</code>.</figcaption></figure>'
        block+='</div><p><a href="'+folder+'/capture-manifest.json">Capture provenance</a> · <a href="../history/stages/'+notebook+'.html">Publication notebook</a></p></section>'
        sections.append(block)
    if not sections:return text
    return re.sub(r'(<h1\b[^>]*>.*?</h1>)',lambda m:m[1]+start+''.join(sections)+end,text,count=1,flags=re.S)
