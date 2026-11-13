#!/usr/bin/env python3
"""Negative gates for document authority, explicit relations, and withdrawn requirements."""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_product_spec
import design_change
import doc_graph


class GovernanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = doc_graph.read_json(doc_graph.CATALOG)
        cls.spec = doc_graph.read_json(doc_graph.SPEC_INDEX)
        cls.read_json = staticmethod(doc_graph.read_json)

    def graph_with_catalog(self, catalog):
        with patch.object(doc_graph, 'read_json', side_effect=lambda path: catalog if path == doc_graph.CATALOG else self.read_json(path)):
            return doc_graph.build()[1]

    def test_duplicate_active_canonical_key_fails(self):
        catalog = copy.deepcopy(self.catalog)
        entries = [e for e in catalog['documents'] if e.get('canonical_key') and e['lifecycle'] == 'active']
        entries[1]['canonical_key'] = entries[0]['canonical_key']
        self.assertTrue(any('multiple active documents' in e for e in self.graph_with_catalog(catalog)))

    def test_missing_design_heading_fails(self):
        catalog = copy.deepcopy(self.catalog)
        place = next(e for e in catalog['documents'] if e.get('canonical_key') == 'place-design')
        place['units'][0]['id'] = 'DES-PLACE-99'
        self.assertTrue(any('missing design heading DES-PLACE-99' in e for e in self.graph_with_catalog(catalog)))

    def test_unknown_explicit_relation_fails(self):
        catalog = copy.deepcopy(self.catalog)
        place = next(e for e in catalog['documents'] if e.get('canonical_key') == 'place-design')
        place['units'][0]['depends_on'].append('DES-UNKNOWN-99')
        self.assertTrue(any('unknown depends_on target' in e for e in self.graph_with_catalog(catalog)))

    def test_withdrawn_and_unlinked_requirement_fail(self):
        graph = copy.deepcopy(self.spec)
        graph['units']['P-01']['cells'][1] = '철회'
        graph['units']['F-01']['cells'][1] = '확정'
        graph['edges'] = [e for e in graph['edges'] if not (e['type'] == 'implements' and e['to'] == 'F-01')]
        errors = check_product_spec.requirement_reference_errors(graph, {'UC-99'})
        self.assertTrue(any('withdrawn requirement' in e and 'P-01' in e for e in errors))
        self.assertTrue(any('confirmed requirement has no UC link: F-01' in e for e in errors))
        self.assertIn('new UC lacks BDD example link: UC-99', errors)

    def test_new_change_does_not_retire_already_retired_documents_again(self):
        graph, errors = doc_graph.build()
        self.assertEqual(errors, [])
        patch = design_change.diff(graph, graph, self.catalog, self.catalog)
        self.assertEqual(patch['retired_design_documents'], {})


if __name__ == '__main__':
    unittest.main()
