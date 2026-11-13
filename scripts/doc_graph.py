#!/usr/bin/env python3
"""Build and query the small, explicit Point of Taste documentation graph."""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs/catalog.json"
CODE_MAP = ROOT / "docs/code-map.json"
CLAIMS = ROOT / "docs/knowledge/claims.json"
INDEX = ROOT / "docs/generated/doc-graph.json"
SPEC_INDEX = ROOT / "docs/generated/spec-index.json"
LINK = re.compile(r"\]\(([^)]+)\)")
SPEC_REF = re.compile(r"\b(?:UC|EX|TERM|REL)-\d{2}\b|\b[A-Z]-\d{2}\b")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> tuple[dict, list[str]]:
    errors: list[str] = []
    catalog = read_json(CATALOG)
    code_map = read_json(CODE_MAP)
    claims = read_json(CLAIMS)
    spec = read_json(SPEC_INDEX)
    entries = catalog["documents"]
    paths = [x["path"] for x in entries]
    ids = [x["id"] for x in entries]
    if len(paths) != len(set(paths)) or len(ids) != len(set(ids)):
        errors.append("duplicate document path or ID")
    for entry in entries:
        if not re.fullmatch(r"DOC-\d{4}", entry["id"]):
            errors.append(f"unstable document ID format: {entry['id']}")
        if not entry.get("content_review_state"):
            errors.append(f"missing content review state: {entry['path']}")
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT / "docs").rglob("*") if p.is_file() and p.name not in {"catalog.json", "doc-graph.json"}}
    missing = set(paths) - actual
    unlisted = actual - set(paths)
    errors += [f"catalog missing file: {p}" for p in sorted(missing)]
    errors += [f"uncataloged file: {p}" for p in sorted(unlisted)]
    current = defaultdict(list)
    for entry in entries:
        if entry["state"] == "current" and entry.get("canonical_key"):
            current[entry["canonical_key"]].append(entry["id"])
    errors += [f"multiple current documents for {key}: {values}" for key, values in current.items() if len(values) > 1]
    path_to_id = {x["path"]: x["id"] for x in entries}
    id_to_entry = {x["id"]: x for x in entries}
    nodes = {x["id"]: {**x, "sha256": digest(ROOT / x["path"])} for x in entries if (ROOT / x["path"]).is_file()}
    spec_ids = set(spec["units"])
    for sid in spec_ids:
        nodes[sid] = {"kind": "spec_unit", "path": "docs/service-requirements.md"}
    edges: set[tuple[str, str, str]] = set()
    for edge in spec["edges"]:
        edges.add((edge["from"], edge["type"], edge["to"]))
    for entry in entries:
        path = ROOT / entry["path"]
        if not path.is_file() or path.suffix != ".md" or entry["state"] == "archived":
            continue
        content = path.read_text(encoding="utf-8")
        for raw in LINK.findall(content):
            if raw.startswith(("http:", "https:", "mailto:", "#", "data:")):
                continue
            target = unquote(raw.split("#", 1)[0].split(" ", 1)[0])
            if not target:
                continue
            dest = (path.parent / target).resolve()
            if not dest.exists():
                errors.append(f"broken link: {entry['path']} -> {raw}")
                continue
            if dest.is_file():
                dest_key = dest.relative_to(ROOT).as_posix() if dest.is_relative_to(ROOT) else ""
                if dest_key in path_to_id and dest_key != entry["path"]:
                    edges.add((entry["id"], "links_to", path_to_id[dest_key]))
        if entry["path"] != "docs/service-requirements.md":
            for ref in SPEC_REF.findall(content):
                if ref in spec_ids:
                    edges.add((entry["id"], "references", ref))
    for claim in claims["claims"]:
        cid = claim["id"]
        if cid in nodes:
            errors.append(f"duplicate node ID: {cid}")
        nodes[cid] = dict(claim)
        for path in claim.get("documents", []):
            if path not in path_to_id:
                errors.append(f"unknown claim document: {cid} -> {path}")
            else:
                edges.add((path_to_id[path], "contains_claim", cid))
        for ref in claim.get("spec_refs", []):
            if ref not in spec_ids:
                errors.append(f"unknown claim spec ID: {cid} -> {ref}")
            else:
                edges.add((cid, "affects", ref))
    for mapping in code_map["mappings"]:
        for doc in mapping["documents"]:
            if doc not in path_to_id:
                errors.append(f"unknown code-map document: {doc}")
    graph = {"schema_version": 1, "nodes": dict(sorted(nodes.items())), "edges": [list(e) for e in sorted(edges)]}
    return graph, errors


def related(graph: dict, code_map: dict, target: str, depth: int | None = None) -> list[dict]:
    path = Path(target)
    if path.is_absolute():
        try:
            target = path.relative_to(ROOT).as_posix()
        except ValueError:
            return []
    if depth is None:
        depth = 0 if not target.startswith("docs/") and target not in graph["nodes"] else 1
    seeds = {target} if target in graph["nodes"] else {nid for nid, n in graph["nodes"].items() if n.get("path") == target and n.get("kind") != "spec_unit"}
    for mapping in code_map["mappings"]:
        if fnmatch.fnmatch(target, mapping["glob"]):
            seeds.update(nid for nid, n in graph["nodes"].items() if n.get("path") in mapping["documents"] and n.get("kind") != "spec_unit")
    file = ROOT / target
    if file.is_file() and target.startswith(("scripts/", "app/", "backend/", "frontend/")):
        text = file.read_text(encoding="utf-8", errors="replace")
        seeds.update(ref for ref in SPEC_REF.findall(text) if ref in graph["nodes"])
    adjacency = defaultdict(set)
    for left, relation, right in graph["edges"]:
        adjacency[left].add((right, relation))
        adjacency[right].add((left, relation))
    found: dict[str, int] = {}
    queue = deque((seed, 0) for seed in seeds)
    while queue:
        node, distance = queue.popleft()
        if node in found or node not in graph["nodes"]:
            continue
        found[node] = distance
        if distance < depth:
            queue.extend((neighbor, distance + 1) for neighbor, _ in adjacency[node])
    return [{"id": nid, "distance": distance, "path": graph["nodes"][nid].get("path"), "state": graph["nodes"][nid].get("state"), **({"text": graph["nodes"][nid]["text"]} if "text" in graph["nodes"][nid] else {})} for nid, distance in sorted(found.items(), key=lambda x: (x[1], x[0]))]


def changed_paths() -> list[str]:
    tracked = subprocess.run(["git", "diff", "--name-only", "--diff-filter=ACMRT", "HEAD", "--"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    return sorted(set(tracked + untracked))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "check", "related", "changed", "search"])
    parser.add_argument("target", nargs="?")
    parser.add_argument("--depth", type=int)
    args = parser.parse_args()
    graph, errors = build()
    serialized = json.dumps(graph, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if args.command == "build":
        INDEX.parent.mkdir(parents=True, exist_ok=True)
        INDEX.write_text(serialized, encoding="utf-8")
    if args.command == "check" and (not INDEX.is_file() or INDEX.read_text(encoding="utf-8") != serialized):
        errors.append("generated document graph is stale; run python3 scripts/doc_graph.py build")
    if errors:
        print("FAIL: documentation graph")
        for error in sorted(set(errors)):
            print("-", error)
        return 1
    if args.command in {"related", "changed", "search"}:
        if args.command == "related":
            if not args.target:
                parser.error("related requires an ID or path")
            result = related(graph, read_json(CODE_MAP), args.target, args.depth)
        elif args.command == "changed":
            result = {path: related(graph, read_json(CODE_MAP), path, args.depth) for path in changed_paths() if path.startswith(("docs/", "scripts/", "app/", "backend/", "frontend/"))}
        else:
            if not args.target:
                parser.error("search requires text")
            term = args.target.casefold()
            result = [{"id": nid, "path": n.get("path"), "state": n.get("state"), **({"text": n["text"]} if "text" in n else {})} for nid, n in graph["nodes"].items() if term in (nid + " " + str(n.get("path", "")) + " " + str(n.get("domain", "")) + " " + str(n.get("text", ""))).casefold()]
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"PASS: {len(graph['nodes'])} nodes, {len(graph['edges'])} relations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
