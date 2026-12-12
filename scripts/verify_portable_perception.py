"""Run inside the signed Gaphor 3.4.0 application with `gaphor exec SCRIPT`."""
import hashlib
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET

from gaphor.application import Session
from gaphor.storage import storage

source = Path(os.environ['PERCEPTION_MODEL'])
out = Path(os.environ['PERCEPTION_RESULT'])
ns = {'m': 'https://gaphor.org/model'}

def xml_snapshot(path):
    model = ET.parse(path).getroot().find('m:model', ns)
    return {e.attrib['id']: (e.tag.split('}')[-1], e.findtext('m:name/m:val', '', ns)) for e in model}

def snapshot(factory):
    return {e.id: (type(e).__name__, getattr(e, 'name', '') or '') for e in factory.select()}

expected = xml_snapshot(source)
session = Session(services=['event_manager', 'component_registry', 'element_factory', 'element_dispatcher', 'modeling_language'])
factory = session.get_service('element_factory')
language = session.get_service('modeling_language')
with source.open(encoding='utf-8') as f:
    storage.load(f, factory, language)
loaded = snapshot(factory)
assert all(loaded.get(k) == v for k, v in expected.items()), 'Native load changed or lost an input element'
projects = {}
requirements = []
dependencies = []
views = []
for e in factory.select():
    note = getattr(e, 'note', '')
    if note:
        meta = json.loads(note)
        if 'kind' in meta and 'id' in meta:
            projects[meta['id']] = e.id
    if type(e).__name__ == 'Requirement':
        requirements.append({'id': e.id, 'external_id': str(e.externalId), 'text': str(e.text)})
    if type(e).__name__ == 'Dependency':
        dependencies.append({'id': e.id, 'clients': sorted(x.id for x in e.client), 'suppliers': sorted(x.id for x in e.supplier)})
    if type(e).__name__ == 'BlockDefinitionDiagram':
        views.append({'id': e.id, 'name': e.name})
assert len(projects) == 56, f'Expected 56 project identities, got {len(projects)}'
assert len(requirements) == 8 and all(r['text'] for r in requirements), 'Requirement loss'
assert len(dependencies) == 83 and all(r['clients'] and r['suppliers'] for r in dependencies), 'Relationship loss'
assert len(views) == 7, 'View loss'
pi = factory.lookup(projects['PER-COMP-PI'])
pi_views = sorted({p.diagram.id for p in pi.presentation})
assert len(pi_views) >= 3, 'Pi is not shared across three views'
with (out/'roundtrip.gaphor').open('w', encoding='utf-8') as f:
    storage.save(f, factory)
reopened = Session(services=['event_manager', 'component_registry', 'element_factory', 'element_dispatcher', 'modeling_language'])
other = reopened.get_service('element_factory')
with (out/'roundtrip.gaphor').open(encoding='utf-8') as f:
    storage.load(f, other, reopened.get_service('modeling_language'))
assert snapshot(other) == loaded, 'Roundtrip element identity/name/type mismatch'
for item in requirements:
    e = other.lookup(item['id'])
    assert str(e.text) == item['text'] and str(e.externalId) == item['external_id'], 'Roundtrip requirement mismatch'
for item in dependencies:
    e = other.lookup(item['id'])
    assert sorted(x.id for x in e.client) == item['clients'] and sorted(x.id for x in e.supplier) == item['suppliers'], 'Roundtrip relationship mismatch'
result = {'status': 'pass', 'scope': 'Native load/save/reopen information integrity; no CAD or physical qualification', 'input_sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'project_ids': projects, 'requirements': requirements, 'dependencies': dependencies, 'views': views, 'pi_view_ids': pi_views, 'native_elements': len(loaded)}
(out/'native-result.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({'status': 'pass', 'elements': len(loaded), 'project_ids': len(projects), 'requirements': len(requirements), 'dependencies': len(dependencies), 'views': len(views), 'pi_views': len(pi_views)}))
