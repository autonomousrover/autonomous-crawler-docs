import unittest
from scripts.publication_workflow import interactive_candidates
class WorkflowTests(unittest.TestCase):
 def test_new_interactive_evidence_requires_review_without_promoting_drafts(self):
  nodes=[dict(id='old',status='completed',artifacts=[{'path':'viewer.html'}]),dict(id='new',status='completed',artifacts=[{'path':'web/viewer.html'}]),dict(id='draft',status='planned',artifacts=[{'path':'viewer.html'}]),dict(id='numbers',status='completed',artifacts=[{'path':'raw.csv'}])]
  self.assertEqual(interactive_candidates(nodes,[nodes[0]]),{'new'})
 def test_planned_to_executed_and_first_interactive_version_need_review(self):
  baseline=[dict(id='planned',status='planned',artifacts=[]),dict(id='numeric',status='completed',artifacts=[{'path':'raw.json'}])]
  current=[dict(id=n['id'],status='completed',artifacts=[{'path':'viewer.html'}])for n in baseline]
  self.assertEqual(interactive_candidates(current,baseline),{'planned','numeric'})
 def test_declaration_without_interactive_cannot_satisfy_required_review(self):
  from scripts.publication_workflow import validate_declarations
  with self.assertRaises(ValueError):validate_declarations({'run'},[{'node_id':'run','major':True}])
