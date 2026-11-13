#!/usr/bin/env python3
"""Create design composition manifests and replay them from immutable Git tags."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from doc_graph import ROOT, build, design_sections, read_json
from spec_graph import parse_spec

SNAPSHOTS = ROOT / 'docs/history/design-snapshots'


def git_bytes(ref: str, path: str) -> bytes:
    return subprocess.run(['git', 'show', f'{ref}:{path}'], cwd=ROOT, check=True, capture_output=True).stdout


def unit_manifest(graph: dict) -> dict:
    return {uid: {k: node[k] for k in ('path', 'sha256', 'decision_status', 'spec_refs', 'depends_on', 'claim_refs', 'adr_refs', 'open_refs')}
            for uid, node in graph['nodes'].items() if node.get('kind') == 'design_unit'}


def relationship_manifest(graph: dict) -> list[list[str]]:
    ids = set(unit_manifest(graph))
    return [edge for edge in graph['edges'] if edge[0] in ids]


def open_manifest(graph: dict) -> list[str]:
    return sorted(uid for uid, node in graph['nodes'].items() if node.get('kind') == 'open_decision')


def adr_manifest(graph: dict, read_file) -> dict:
    return {uid: {'path': node['path'], 'decision_status': node['decision_status'], 'sha256': hashlib.sha256(read_file(node['path'])).hexdigest()}
            for uid, node in graph['nodes'].items() if node.get('kind') == 'adr'}


def make_manifest(snapshot_id: str, graph: dict) -> dict:
    number = snapshot_id.rsplit('-', 1)[1]
    spec = read_json(ROOT / 'docs/generated/spec-index.json')
    opens = open_manifest(graph)
    units = unit_manifest(graph)
    return {
        'snapshot_id': snapshot_id,
        'tag': f'design/snapshot-{number}',
        'status': 'working_snapshot' if opens or any(x['decision_status'] != 'accepted' for x in units.values()) else 'approved_baseline',
        'product_spec': {'version': spec['version'], 'release_sha256': spec['release_sha256']},
        'design_units': units,
        'relations': relationship_manifest(graph),
        'adr_records': adr_manifest(graph, lambda p: (ROOT / p).read_bytes()),
        'open_decisions': opens,
        'review_note': '구조와 지문을 고정한 작업 스냅샷. 제품 의미와 외부 저장·표시·AI 권리의 인간 검토는 별개다.',
    }


def verify_tag(tag: str) -> list[str]:
    errors: list[str] = []
    snapshot_id = 'POT-DESIGN-' + tag.rsplit('-', 1)[-1]
    manifest_path = f'docs/history/design-snapshots/{snapshot_id}.json'
    try:
        manifest = json.loads(git_bytes(tag, manifest_path))
        if manifest.get('snapshot_id') != snapshot_id or manifest.get('tag') != tag:
            errors.append('snapshot ID/tag mismatch')
        graph = json.loads(git_bytes(tag, 'docs/generated/doc-graph.json'))
        spec = parse_spec(git_bytes(tag, 'docs/service-requirements.md').decode('utf-8'))
        if manifest.get('product_spec') != {'version': spec['version'], 'release_sha256': spec['release_sha256']}:
            errors.append('product spec version/fingerprint mismatch')
        if manifest.get('relations') != relationship_manifest(graph): errors.append('design relations mismatch')
        if manifest.get('open_decisions') != open_manifest(graph): errors.append('open decision list mismatch')
        expected = unit_manifest(graph)
        if manifest.get('design_units') != expected: errors.append('design graph unit metadata mismatch')
        for uid, meta in manifest.get('design_units', {}).items():
            sections = design_sections(git_bytes(tag, meta['path']).decode('utf-8'))
            if uid not in sections or hashlib.sha256(sections[uid].encode('utf-8')).hexdigest() != meta['sha256']:
                errors.append(f'design source fingerprint mismatch: {uid}')
        if manifest.get('adr_records') != adr_manifest(graph, lambda p: git_bytes(tag, p)):
            errors.append('ADR source fingerprint mismatch')
        if manifest.get('status') == 'approved_baseline' and (open_manifest(graph) or any(x['decision_status'] != 'accepted' for x in expected.values())):
            errors.append('snapshot with unresolved design cannot be approved')
        kind = subprocess.run(['git', 'cat-file', '-t', f'refs/tags/{tag}'], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
        if kind != 'tag': errors.append('snapshot Git tag must be annotated')
    except (ValueError, KeyError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        errors.append(f'cannot replay snapshot {tag}: {exc}')
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['make', 'verify', 'verify-known'])
    parser.add_argument('target', nargs='?')
    args = parser.parse_args()
    if args.command == 'make':
        if not args.target or not args.target.startswith('POT-DESIGN-') or not args.target[-4:].isdigit():
            parser.error('make requires POT-DESIGN-NNNN')
        graph, errors = build()
        if errors:
            for e in errors: print('-', e)
            return 1
        path = SNAPSHOTS / f'{args.target}.json'
        if path.exists():
            print(f'FAIL: existing snapshot cannot be overwritten: {path}')
            return 1
        SNAPSHOTS.mkdir(parents=True, exist_ok=True)
        manifest = make_manifest(args.target, graph)
        path.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + '\n', encoding='utf-8')
        print(f'WROTE: {path.relative_to(ROOT)}; {manifest["status"]}; {len(manifest["design_units"])} units')
        return 0
    if args.command == 'verify' and not args.target: parser.error('verify requires a tag')
    if args.command == 'verify-known':
        tags = subprocess.run(['git', 'tag', '--list', 'design/snapshot-*'], cwd=ROOT, check=True, capture_output=True, text=True).stdout.splitlines()
    else: tags = [args.target]
    errors = [err for tag in tags for err in verify_tag(tag)]
    if errors:
        print('FAIL: design snapshot replay')
        for error in errors: print('-', error)
        return 1
    print(f'PASS: replayed {len(tags)} design snapshot tag(s)')
    return 0

if __name__ == '__main__':
    sys.exit(main())
