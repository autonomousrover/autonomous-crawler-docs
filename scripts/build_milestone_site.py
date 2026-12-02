"""Integrate the milestone overlay with this site's stable public routes."""
from html import escape as e
import os
from pathlib import Path
import re
import textwrap

NAV=re.compile(r'<nav\b[^>]*aria-label="(?:Main navigation|Gallery navigation|Notebook navigation|Controller navigation|Research navigation|Research sections|Milestone navigation)"[^>]*>.*?</nav>',re.S)
CONTEXT_START='<!-- system-context:start -->'
CONTEXT_END='<!-- system-context:end -->'
CONTEXT=re.compile(re.escape(CONTEXT_START)+'.*?'+re.escape(CONTEXT_END),re.S)
OVERVIEW_START='<!-- milestone-overview:start -->'
OVERVIEW_END='<!-- milestone-overview:end -->'
OVERVIEW=re.compile(re.escape(OVERVIEW_START)+'.*?'+re.escape(OVERVIEW_END)+r'\s*',re.S)


def relative(target,path):
    if str(path)=='404.html':return '/autonomous-crawler-docs/'+target
    return Path(os.path.relpath(target,Path(path).parent)).as_posix()


def primary_navigation(text,path):
    links=[('Project','index.html'),('Systems','systems/index.html'),('Evidence','systems/evidence.html'),('History','history/graph.html')]
    nav='<nav aria-label="Main navigation">'+''.join(f'<a href="{e(relative(target,path),quote=True)}">{label}</a>' for label,target in links)+'</nav>'
    if path.startswith('systems/'):
        text=text.replace('<body>','<body class="milestone-page">',1).replace('<a href="#main">Skip to content</a>','<a class="skip" href="#main">Skip to content</a>',1)
        text=text.replace('<main id="main">','<main class="wrap report" id="main">',1)
        text=text.replace('</head>','<link rel="stylesheet" href="../assets/site.css"></head>',1)
        if '<header' not in text:
            nav='<header class="site-header wrap"><a class="brand" href="../index.html"><img src="../assets/logo.png" width="42" height="42" alt="">Autonomous Crawler</a>'+nav+'</header>'
    if NAV.search(text):return NAV.sub(lambda _:nav,text,count=1)
    if '</header>' in text:return text.replace('</header>',nav+'</header>',1)
    return re.sub(r'(<body\b[^>]*>)',lambda match:match[1]+nav,text,count=1)


def context(text,path,owners,hierarchy):
    text=CONTEXT.sub('',text)
    if path=='index.html' or path.startswith('systems/'):return text
    milestones={m['id']:m for m in hierarchy['milestones']};targets=[]
    for ident in owners:
        for target in hierarchy['classifications'][ident]['milestones']:
            if target not in targets:targets.append(target)
    # Show system/subsystem scope; the root remains reachable through Project.
    relevant=[m for m in targets if milestones[m]['level']!='product'] or targets
    links=' · '.join(f'<a href="{e(relative("systems/"+ident+".html",path),quote=True)}">{e(milestones[ident]["title"])}</a>' for ident in relevant)
    block=CONTEXT_START+'<p class="system-context">Contributes to: '+links+'. <a href="'+relative('systems/graph.html',path)+'">Milestone graph</a></p>'+CONTEXT_END
    return re.sub(r'(<main\b[^>]*>)',lambda match:match[1]+block,text,count=1)


def home(text,hierarchy,states):
    text=OVERVIEW.sub('',text)
    root=next(m for m in hierarchy['milestones'] if m['parent'] is None)
    rank={'complete':0,'in-progress':1,'blocked':2,'planned':3}
    systems=sorted([m for m in hierarchy['milestones'] if m['level']=='system'],key=lambda m:(rank[states[m['id']]['status']],m['order'],m['id']))
    complete=sum(states[m['id']]['status']=='complete' for m in systems)
    block=OVERVIEW_START+'<section class="section wrap milestone-overview" data-milestone-overview aria-labelledby="systems-title"><p class="eyebrow">Product → systems → evidence</p><h2 id="systems-title">One rover. Systems and evidence.</h2><p>'+e(root['goal'])+'</p><p>Product acceptance: <strong>'+states[root['id']]['status']+f'</strong>. {complete}/{len(systems)} system milestones complete. A completed simulation supports its stated model; system readiness follows the acceptance gates below.</p><div class="system-cards">'
    for m in systems:
        s=states[m['id']]
        block+=f'<article><p class="eyebrow">System milestone · {e(s["status"])}</p><h3><a href="systems/{m["id"]}.html">{e(m["title"])}</a></h3><p>{e(m["goal"])}</p><p>{s["passed_gates"]}/{s["total_gates"]} system acceptance gates met</p></article>'
    block+='</div><p><a href="systems/">Explore systems and acceptance</a> · <a href="systems/graph.html">View milestone hierarchy</a> · <a href="systems/evidence.html">Inspect supporting evidence</a></p></section>'+OVERVIEW_END
    anchor='<section class="section wrap project"'
    if anchor not in text:raise ValueError('Homepage insertion point missing')
    text=text.replace(anchor,block+'\n    '+anchor,1)
    text=text.replace('<a class="button" href="https://github.com/pwdel/autonomous-crawler-docs/blob/main/docs/engineering-handoff.md">Read the brief</a>','<a class="button" href="systems/">Explore the systems</a>')
    links=[('systems/','Systems and acceptance','Product, system and subsystem outcomes with their acceptance gates'),('systems/evidence.html','Evidence by system','Recorded experiments, integration studies, references and breadcrumbs'),('history/graph.html','Historical research process','The original directed chronology and notebook history'),('review/','Visual evidence review','Trace plots, design references and dated browser screenshots')]
    documents='<div class="documents">'+''.join(f'<a href="{url}"><strong>{title}</strong><span>{description}</span></a>' for url,title,description in links)+'</div>'
    text=re.sub(r'<div class="documents">.*?</div>',lambda _:documents,text,count=1,flags=re.S)
    return text


def evidence_graphs(text,registry,hierarchy,states):
    text=re.sub(r'(<svg\b[^>]*\bwidth="([\d.]+)"\s+height="([\d.]+)")',lambda m:m[1]+f' viewBox="0 0 {m[2]} {m[3]}"',text,count=1)
    nodes={n['id']:n for n in registry['nodes']}
    for m in hierarchy['milestones']:
        ident=m['id'];records=states[ident]['supporting_records']
        if not records:continue
        height=max(220,80*len(records)+40);center=height/2
        svg=f'<div class="graph support-graph"><svg xmlns="http://www.w3.org/2000/svg" width="1100" height="{height}" viewBox="0 0 1100 {height}" role="img" aria-label="Research records supporting {e(m["title"],quote=True)}"><defs><marker id="support-{ident}" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0L0,6L8,3Z" fill="#47634f"/></marker></defs>'
        for i,n in enumerate(records):
            y=20+i*80;c=hierarchy['classifications'][n];dash=' stroke-dasharray="5 4"' if c['kind'] in {'reference','breadcrumb'} else ''
            svg+=f'<path data-support-edge="{n}:{ident}" d="M530,{y+30} C630,{y+30} 650,{center} 750,{center}" fill="none" stroke="#47634f"{dash} marker-end="url(#support-{ident})"/><a href="../history/stages/{n}.html"><title>{e(nodes[n]["title"])}</title><rect x="10" y="{y}" width="520" height="66" fill="#f3f5ed" stroke="#47634f" rx="4"/>'
            for j,line in enumerate(textwrap.wrap(nodes[n]['title'],61)[:2]):svg+=f'<text x="22" y="{y+18+j*16}" font-size="13">{e(line)}</text>'
            svg+=f'<text x="22" y="{y+55}" font-size="12">{e(c["kind"])} · {e(nodes[n]["status"])} · {e(nodes[n]["evidence_kind"])}</text></a>'
        svg+=f'<a href="{ident}.html"><rect x="750" y="{center-45}" width="330" height="90" fill="#e9eee1" stroke="#47634f" rx="5"/>'
        for j,line in enumerate(textwrap.wrap(m['title'],35)[:2]):svg+=f'<text x="765" y="{center-20+j*18}" font-size="14">{e(line)}</text>'
        svg+=f'<text x="765" y="{center+28}" font-size="12">{e(m["level"])} · {states[ident]["status"]}</text></a></svg></div><p>Arrows show support associations, not passed acceptance. Dashed arrows identify references or breadcrumbs. Every node opens its original notebook.</p>'
        opening=f'<details><summary>{e(m["title"])} · {len(records)} associated records</summary>'
        text=text.replace(opening,opening+svg,1)
    return text
