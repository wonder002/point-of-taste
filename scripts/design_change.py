#!/usr/bin/env python3
"""Record and check design-unit and explicit-relation changes against Git."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from doc_graph import ROOT, build, read_json

NOTES = ROOT / 'docs/history/design-changes'
CATALOG = ROOT / 'docs/catalog.json'


def git_json(ref: str, path: str) -> dict:
    result = subprocess.run(['git', 'show', f'{ref}:{path}'], cwd=ROOT, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def design_nodes(graph: dict) -> dict:
    return {k: {field: value for field, value in node.items() if field in {'sha256', 'decision_status', 'path', 'spec_refs', 'depends_on', 'claim_refs', 'adr_refs', 'open_refs'}} for k, node in graph['nodes'].items() if node.get('kind') == 'design_unit'}


def design_edges(graph: dict) -> set[tuple[str, str, str]]:
    ids = set(design_nodes(graph))
    return {tuple(edge) for edge in graph['edges'] if edge[0] in ids or edge[2] in ids}


def diff(base_graph: dict, current_graph: dict, base_catalog: dict, current_catalog: dict) -> dict:
    before, after = design_nodes(base_graph), design_nodes(current_graph)
    old_paths = {x['path']: x for x in base_catalog['documents']}
    new_paths = {x['path']: x for x in current_catalog['documents']}
    old_fingerprints = {node['path']: node['sha256'] for node in base_graph['nodes'].values() if node.get('path') and node.get('sha256')}
    def replacement(path: str) -> str:
        if path.startswith('docs/features/place/'): return 'docs/features/place/place-design.md'
        if path.startswith('docs/features/review/'): return 'docs/features/review/review-design.md'
        if path.startswith('docs/features/discovery/') or path.endswith('agentic-conversation-runtime.md'): return 'docs/features/discovery/discovery-design.md'
        return 'docs/platform/system-design.md'
    retired = {path: {'before_sha256': old_fingerprints[path], 'replacement_entrypoint': replacement(path)}
               for path, old in sorted(old_paths.items()) if old.get('kind') == 'design' and old.get('lifecycle', 'active') == 'active' and (path not in new_paths or new_paths[path].get('lifecycle') == 'retired')}
    added_docs = sorted(path for path, new in new_paths.items() if new.get('kind') == 'design' and new.get('lifecycle') == 'active' and path not in old_paths)
    return {
        'added': {k: after[k] for k in sorted(after.keys() - before.keys())},
        'removed': {k: before[k] for k in sorted(before.keys() - after.keys())},
        'changed': {k: {'before': before[k], 'after': after[k]} for k in sorted(before.keys() & after.keys()) if before[k] != after[k]},
        'relations_added': [list(x) for x in sorted(design_edges(current_graph) - design_edges(base_graph))],
        'relations_removed': [list(x) for x in sorted(design_edges(base_graph) - design_edges(current_graph))],
        'retired_design_documents': retired,
        'new_design_documents': added_docs,
    }


def affected_ids(patch: dict) -> list[str]:
    return sorted(set(patch['added']) | set(patch['removed']) | set(patch['changed']))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['make', 'check'])
    parser.add_argument('--base')
    parser.add_argument('--id')
    parser.add_argument('--reason')
    args = parser.parse_args()
    graph, errors = build()
    if errors:
        print('FAIL: document graph must be valid before design change verification')
        for error in errors: print('-', error)
        return 1
    try:
        if args.command == 'make':
            if not args.base or not args.id or not args.reason or not re.fullmatch(r'DCR-\d{8}-\d{2}', args.id):
                parser.error('make requires --base, --id DCR-YYYYMMDD-NN, and --reason')
            base_ref = subprocess.run(['git', 'rev-parse', args.base], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
            patch = diff(git_json(base_ref, 'docs/generated/doc-graph.json'), graph, git_json(base_ref, 'docs/catalog.json'), read_json(CATALOG))
            note = {'change_id': args.id, 'base_ref': base_ref, 'reason': args.reason, 'impact_ids': affected_ids(patch), 'adr_refs': ['ADR-0001'], 'diff': patch}
            NOTES.mkdir(parents=True, exist_ok=True)
            path = NOTES / f'{args.id}.json'
            if path.exists(): raise ValueError(f'existing change record cannot be overwritten: {path}')
            path.write_text(json.dumps(note, ensure_ascii=False, sort_keys=True, indent=2) + '\n', encoding='utf-8')
            print(f'WROTE: {path.relative_to(ROOT)}; {len(note["impact_ids"])} design units')
            return 0
        paths = sorted(NOTES.glob('DCR-*.json'))
        if not paths: raise ValueError('missing technical design change record')
        note = read_json(paths[-1])
        if note.get('change_id') != paths[-1].stem or not note.get('reason'):
            raise ValueError('DCR ID or reason is missing')
        base_ref = note['base_ref']
        patch = diff(git_json(base_ref, 'docs/generated/doc-graph.json'), graph, git_json(base_ref, 'docs/catalog.json'), read_json(CATALOG))
        if note.get('diff') != patch: errors.append('DCR unit/relation diff is stale')
        if note.get('impact_ids') != affected_ids(patch): errors.append('DCR impact IDs differ from affected units')
        if any(ref not in graph['nodes'] or graph['nodes'][ref].get('kind') != 'adr' for ref in note.get('adr_refs', [])):
            errors.append('DCR references unknown ADR')
        if not patch['added'] and not patch['removed'] and not patch['changed'] and not patch['retired_design_documents']:
            errors.append('DCR records no design change')
        note_path = str(paths[-1].relative_to(ROOT))
        note_commit = subprocess.run(['git', 'log', '-1', '--format=%H', '--', note_path], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
        committed_note = subprocess.run(['git', 'show', f'{note_commit}:{note_path}'], cwd=ROOT, capture_output=True, text=True) if note_commit else None
        # A committed DCR compares to the parent of the commit that introduced it.
        # An edited or new DCR compares to the current HEAD before its own commit.
        base_expression = f'{note_commit}^' if committed_note and committed_note.returncode == 0 and json.loads(committed_note.stdout) == note else 'HEAD'
        expected = subprocess.run(['git', 'rev-parse', base_expression], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
        if expected != base_ref: errors.append(f'DCR base_ref must be {expected}, got {base_ref}')
    except (ValueError, KeyError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        errors.append(f'DCR verification error: {exc}')
    if errors:
        print('FAIL: design change record')
        for error in sorted(set(errors)): print('-', error)
        return 1
    print(f'PASS: {paths[-1].name}; {len(note["impact_ids"])} design units, {len(patch["retired_design_documents"])} retired design documents')
    return 0

if __name__ == '__main__':
    sys.exit(main())
