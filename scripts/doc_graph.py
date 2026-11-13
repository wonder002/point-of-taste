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
import unicodedata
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
SPEC_REF = re.compile(r"\b(?:UC|EX|TERM)-\d{2}\b|\bREL-\d{3}\b|\b[A-Z]-\d{2}\b")
DESIGN_HEADING = re.compile(r"^## (DES-[A-Z]+-\d{2})\s+.+$")
DESIGN_ID = re.compile(r"DES-[A-Z]+-\d{2}")
ADR_ID = re.compile(r"ADR-\d{4}")
OPEN_ID = re.compile(r"(?:RP|PG)-\d{2}|TP-D\d{2}")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def design_sections(content: str) -> dict[str, str]:
    """Return exact level-two design sections with stable IDs."""
    sections: dict[str, str] = {}
    current: str | None = None
    lines: list[str] = []
    for line in content.replace("\r\n", "\n").replace("\r", "\n").splitlines(keepends=True):
        if line.startswith("# ") or line.startswith("## "):
            if current is not None:
                if current in sections:
                    raise ValueError(f"duplicate design unit: {current}")
                sections[current] = unicodedata.normalize("NFC", "".join(lines))
            match = DESIGN_HEADING.match(line.rstrip("\n"))
            current = match.group(1) if match else None
            lines = []
        if current is not None:
            lines.append(line)
    if current is not None:
        if current in sections:
            raise ValueError(f"duplicate design unit: {current}")
        sections[current] = unicodedata.normalize("NFC", "".join(lines))
    return sections


def validate_catalog(catalog: dict) -> list[str]:
    errors: list[str] = []
    if catalog.get("schema_version") != 2:
        return ["catalog schema_version must be 2"]
    entries = catalog["documents"]
    paths = [entry["path"] for entry in entries]
    ids = [entry["id"] for entry in entries]
    if len(paths) != len(set(paths)) or len(ids) != len(set(ids)):
        errors.append("duplicate document path or ID")
    active_keys: dict[str, list[str]] = defaultdict(list)
    for entry in entries:
        if not re.fullmatch(r"DOC-\d{4}", entry["id"]):
            errors.append(f"unstable document ID format: {entry['id']}")
        for field in ("kind", "lifecycle", "decision_status", "source_review_state", "owner_role"):
            if not entry.get(field):
                errors.append(f"missing {field}: {entry['path']}")
        if entry.get("lifecycle") not in {"active", "retired"}:
            errors.append(f"invalid lifecycle: {entry['path']}")
        if entry.get("decision_status") not in {"accepted", "proposed", "open", "not_applicable"}:
            errors.append(f"invalid decision_status: {entry['path']}")
        if entry.get("source_review_state") not in {"reviewed", "needs_review", "unresolved", "not_applicable"}:
            errors.append(f"invalid source_review_state: {entry['path']}")
        if entry.get("lifecycle") == "active" and entry.get("kind") in {"product_spec", "design", "contract_map"} and not entry.get("canonical_key"):
            errors.append(f"missing active canonical_key: {entry['path']}")
        if entry.get("lifecycle") == "active" and entry.get("canonical_key"):
            active_keys[entry["canonical_key"]].append(entry["id"])
        if entry.get("lifecycle") == "retired" and not entry.get("retired_source_ref"):
            errors.append(f"retired document lacks Git source ref: {entry['path']}")
        if entry.get("lifecycle") == "retired" and entry.get("retired_source_ref"):
            result = subprocess.run(["git", "cat-file", "-e", f"{entry['retired_source_ref']}:{entry['path']}"], cwd=ROOT, capture_output=True)
            if result.returncode:
                errors.append(f"retired document not recoverable from Git: {entry['path']}")
        if entry.get("generated_from"):
            source = next((x for x in entries if x["path"] == entry["generated_from"]), None)
            if entry["kind"] != "generated" or source is None or source["lifecycle"] != "active":
                errors.append(f"generated file has invalid source: {entry['path']}")
    errors += [f"multiple active documents for {key}: {values}" for key, values in active_keys.items() if len(values) > 1]
    return errors


def build() -> tuple[dict, list[str]]:
    errors: list[str] = []
    catalog = read_json(CATALOG)
    code_map = read_json(CODE_MAP)
    claims = read_json(CLAIMS)
    spec = read_json(SPEC_INDEX)
    entries = catalog["documents"]
    errors += validate_catalog(catalog)
    paths = [x["path"] for x in entries]
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT / "docs").rglob("*") if p.is_file() and p.name not in {"catalog.json", "doc-graph.json"}}
    missing = {x["path"] for x in entries if x.get("lifecycle") == "active"} - actual
    unlisted = actual - set(paths)
    errors += [f"catalog missing file: {p}" for p in sorted(missing)]
    errors += [f"uncataloged file: {p}" for p in sorted(unlisted)]
    path_to_id = {x["path"]: x["id"] for x in entries}
    nodes = {x["id"]: {**x, **({"sha256": digest(ROOT / x["path"])} if (ROOT / x["path"]).is_file() else {})} for x in entries}
    spec_ids = set(spec["units"])
    withdrawn = {sid for sid, unit in spec["units"].items() if unit["kind"] in {"requirement", "open_policy"} and unit["cells"][1] == "철회"}
    for sid in spec_ids:
        nodes[sid] = {"kind": "spec_unit", "path": "docs/service-requirements.md", "decision_status": "withdrawn" if sid in withdrawn else "not_applicable"}
    edges: set[tuple[str, str, str]] = set()
    for edge in spec["edges"]:
        edges.add((edge["from"], edge["type"], edge["to"]))
    for entry in entries:
        path = ROOT / entry["path"]
        if not path.is_file() or path.suffix != ".md" or entry["lifecycle"] == "retired":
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
                    target_entry = next(x for x in entries if x["path"] == dest_key)
                    if entry["kind"] in {"design", "guide", "plan", "contract_map", "product_spec"} and target_entry["lifecycle"] == "retired" and target_entry["kind"] == "design":
                        errors.append(f"active implementation document links retired source: {entry['path']} -> {dest_key}")
                    edges.add((entry["id"], "links_to", path_to_id[dest_key]))
        if entry["path"] != "docs/service-requirements.md":
            for ref in SPEC_REF.findall(content):
                if ref in spec_ids:
                    edges.add((entry["id"], "references", ref))
    unit_meta: dict[str, tuple[dict, dict]] = {}
    for entry in entries:
        if entry["lifecycle"] != "active" or entry["kind"] != "design":
            continue
        path = ROOT / entry["path"]
        if not path.is_file():
            continue
        try:
            sections = design_sections(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            errors.append(f"{entry['path']}: {exc}")
            continue
        declared = {unit["id"] for unit in entry.get("units", [])}
        if not declared:
            errors.append(f"active design lacks units: {entry['path']}")
        for uid in sorted(declared - sections.keys()):
            errors.append(f"missing design heading {uid}: {entry['path']}")
        for uid in sorted(sections.keys() - declared):
            errors.append(f"uncataloged design unit {uid}: {entry['path']}")
        for unit in entry.get("units", []):
            uid = unit["id"]
            if not DESIGN_ID.fullmatch(uid):
                errors.append(f"invalid design unit ID: {uid}")
            if uid in nodes:
                errors.append(f"duplicate graph node ID: {uid}")
                continue
            if unit.get("decision_status") not in {"accepted", "proposed", "open"}:
                errors.append(f"invalid design decision status: {uid}")
            for field in ("spec_refs", "depends_on", "claim_refs", "adr_refs", "open_refs"):
                if not isinstance(unit.get(field), list):
                    errors.append(f"missing {field} list: {uid}")
            if uid in sections:
                sha = hashlib.sha256(sections[uid].encode("utf-8")).hexdigest()
                nodes[uid] = {**unit, "kind": "design_unit", "path": entry["path"], "sha256": sha}
                unit_meta[uid] = (unit, entry)
                edges.add((entry["id"], "contains", uid))
    for entry in entries:
        rid = entry.get("record_id")
        if rid:
            if not ADR_ID.fullmatch(rid) or rid in nodes:
                errors.append(f"invalid or duplicate ADR ID: {rid}")
            else:
                nodes[rid] = {"kind": "adr", "path": entry["path"], "decision_status": entry["decision_status"]}
                edges.add((entry["id"], "records", rid))
    open_ids = set()
    for item in catalog.get("open_decisions", []):
        oid = item["id"]
        if not OPEN_ID.fullmatch(oid) or oid in nodes:
            errors.append(f"invalid or duplicate open decision: {oid}")
            continue
        if item.get("path") not in path_to_id or not (ROOT / item["path"]).is_file():
            errors.append(f"missing open decision source: {oid}")
            continue
        if oid not in (ROOT / item["path"]).read_text(encoding="utf-8"):
            errors.append(f"open decision ID absent from source: {oid}")
        nodes[oid] = {"kind": "open_decision", "path": item["path"], "decision_status": "open"}
        edges.add((path_to_id[item["path"]], "contains", oid))
        open_ids.add(oid)
    claim_ids = {claim["id"] for claim in claims["claims"]}
    for uid, (unit, _) in unit_meta.items():
        for field, relation, allowed in (("spec_refs", "implements", spec_ids), ("depends_on", "depends_on", unit_meta.keys()), ("claim_refs", "uses_claim", claim_ids), ("adr_refs", "decided_by", {x for x in nodes if ADR_ID.fullmatch(x)}), ("open_refs", "blocked_by", open_ids)):
            for ref in unit.get(field, []):
                if ref not in allowed:
                    errors.append(f"unknown {field} target: {uid} -> {ref}")
                elif field == "spec_refs" and ref in withdrawn:
                    errors.append(f"design unit references withdrawn spec: {uid} -> {ref}")
                else:
                    edges.add((uid, relation, ref))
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
    graph = {"schema_version": 2, "nodes": dict(sorted(nodes.items())), "edges": [list(e) for e in sorted(edges)]}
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
    return [{"id": nid, "distance": distance, "path": graph["nodes"][nid].get("path"), "lifecycle": graph["nodes"][nid].get("lifecycle"), "decision_status": graph["nodes"][nid].get("decision_status"), **({"text": graph["nodes"][nid]["text"]} if "text" in graph["nodes"][nid] else {})} for nid, distance in sorted(found.items(), key=lambda x: (x[1], x[0]))]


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
            result = [{"id": nid, "path": n.get("path"), "decision_status": n.get("decision_status"), **({"text": n["text"]} if "text" in n else {})} for nid, n in graph["nodes"].items() if term in (nid + " " + str(n.get("path", "")) + " " + str(n.get("domain", "")) + " " + str(n.get("text", ""))).casefold()]
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"PASS: {len(graph['nodes'])} nodes, {len(graph['edges'])} relations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
