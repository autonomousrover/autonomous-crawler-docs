"""Reader hierarchy must be complete and independent of research recency."""
import json
from pathlib import Path
import sys
import unittest
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))


class MainMenu(HTMLParser):
    def __init__(self):super().__init__();self.active=False;self.labels=[]
    def handle_starttag(self,tag,attrs):
        if tag=='nav' and dict(attrs).get('aria-label')=='Main navigation':self.active=True
    def handle_endtag(self,tag):
        if tag=='nav':self.active=False
    def handle_data(self,text):
        if self.active and text.strip():self.labels.append(text.strip())


class MilestoneNavigationTests(unittest.TestCase):
    def test_main_menu_is_scope_based_on_every_public_page(self):
        pages=json.loads((ROOT/'research/pages.json').read_text())['pages']
        registry=json.loads((ROOT/'research/registry.json').read_text())
        paths=set(pages)|{'history/stages/'+n['id']+'.html' for n in registry['nodes']}
        from build_showcase_site import frozen_pages
        paths-=frozen_pages(ROOT)
        for path in sorted(paths):
            menu=MainMenu();menu.feed((ROOT/path).read_text())
            self.assertEqual(menu.labels,['Project','Systems','Evidence','History'],path)

    def test_every_record_has_classification_and_physical_systems_stay_unfinished(self):
        sys.path.insert(0,str(ROOT/'tools/engineering-story/scripts'))
        from milestones import assess
        registry=json.loads((ROOT/'research/registry.json').read_text())
        hierarchy=json.loads((ROOT/'research/hierarchy.json').read_text())
        self.assertEqual(set(hierarchy['classifications']),{n['id'] for n in registry['nodes']})
        states=assess(registry,hierarchy)
        self.assertEqual(sum(s['status']=='complete' for s in states.values()),0)
        self.assertEqual(states['capability-controller']['passed_gates'],1)

    def test_home_introduces_system_outcomes_before_detailed_evidence(self):
        text=(ROOT/'index.html').read_text()
        self.assertIn('data-milestone-overview',text)
        self.assertLess(text.index('data-milestone-overview'),text.index('id="research"'))
        self.assertIn('systems/system-navigation-compute.html',text)
        self.assertIn('systems/system-energy.html',text)

    def test_generated_system_routes_are_registered(self):
        pages=json.loads((ROOT/'research/pages.json').read_text())['pages']
        for file in (ROOT/'systems').glob('*.html'):
            self.assertIn(file.relative_to(ROOT).as_posix(),pages)
            self.assertIn('research-stage-facts',file.read_text())

    def test_graph_exposes_directed_evidence_to_milestone_links(self):
        text=(ROOT/'systems/graph.html').read_text()
        self.assertIn('data-support-edge="controller-command-replay-001:capability-controller"',text)
        self.assertIn('controller-command-replay-001.html',text)

    def test_finished_system_precedes_unfinished_peer_despite_project_order(self):
        sys.path.insert(0,str(ROOT/'tools/engineering-story/scripts'))
        from milestones import assess
        from milestone_render import render
        # Synthetic structural fixture, not acceptance evidence for this rover.
        gate=lambda kind,verdict='pending',evidence=[]:{'id':'gate','criterion':'Synthetic acceptance condition.','minimum_evidence':kind,'verdict':verdict,'evidence':evidence,'rationale':'Synthetic fixture only.'}
        target=lambda ident,level,parent,order,acceptance:{'id':ident,'title':ident,'level':level,'parent':parent,'order':order,'goal':'Synthetic target.','acceptance':[acceptance]}
        registry={'nodes':[{'id':'test-bench','title':'Synthetic bench fixture','status':'completed','evidence_kind':'bench'}],'edges':[]}
        hierarchy={'schema_version':1,'output':'systems','milestones':[target('test-product','product',None,0,gate('field')),target('unfinished-system','system','test-product',0,gate('bench')),target('finished-system','system','test-product',100,gate('bench','pass',['test-bench']))],'classifications':{'test-bench':{'kind':'evidence','milestones':['finished-system'],'rationale':'Synthetic association.'}}}
        text=render(registry,hierarchy,{'name':'Synthetic project','output':'history'},assess(registry,hierarchy))['index.html'].decode()
        self.assertLess(text.index('finished-system.html'),text.index('unfinished-system.html'))


if __name__=='__main__':unittest.main()
