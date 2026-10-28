#!/usr/bin/env python3
"""Build and inspect a deterministic unit graph from the sole product spec."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs" / "service-requirements.md"
INDEX = ROOT / "docs" / "generated" / "spec-index.json"
UNIT_RE = re.compile(r"^(?:[A-Z]-\d{2}|UC-\d{2}|EX-\d{2}|TERM-\d{2}|REL-\d{3})$")
SECTION_RE = re.compile(r"^## (\d+)\. (.+)$")
REQ_REF = re.compile(r"\b([A-Z])-([0-9]{2})(?:~([0-9]{2}))?\b")
UC_REF = re.compile(r"\bUC-\d{2}\b")
VERSION_RE = re.compile(r"기준판:\s*`(\d+\.\d+\.\d+)`")


def norm(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).split())


def digest(value: object) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def expand_reqs(value: str) -> list[str]:
    refs: list[str] = []
    for match in REQ_REF.finditer(value):
        prefix, first, last = match.groups()
        if prefix not in "FRJCDMUATPGO":
            continue
        start, end = int(first), int(last or first)
        if end < start or end - start > 99:
            raise ValueError(f"invalid requirement range: {match.group()}")
        refs.extend(f"{prefix}-{number:02d}" for number in range(start, end + 1))
    return sorted(set(refs))


def unit_kind(identifier: str) -> str:
    if identifier.startswith("UC-"):
        return "use_case"
    if identifier.startswith("EX-"):
        return "example"
    if identifier.startswith("TERM-"):
        return "term"
    if identifier.startswith("REL-"):
        return "relation"
    if identifier.startswith("SEC-"):
        return "section"
    if identifier.startswith("O-"):
        return "open_policy"
    return "requirement"


def parse_spec(source: str) -> dict:
    match = VERSION_RE.search(source)
    if not match:
        raise ValueError("POT-SPEC baseline version is missing")
    version = match.group(1)
    units: dict[str, dict] = {}
    rows: dict[str, list[str]] = {}
    for line_no, line in enumerate(source.splitlines(), 1):
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [norm(cell) for cell in line[1:-1].split("|")]
        identifier = cells[0].split(" ", 1)[0]
        if not UNIT_RE.fullmatch(identifier):
            continue
        if identifier in units:
            raise ValueError(f"duplicate {identifier} at line {line_no}")
        kind = unit_kind(identifier)
        expected = {"requirement": 3, "open_policy": 3, "use_case": 5, "example": 4, "term": 4, "relation": 5}[kind]
        if len(cells) != expected:
            raise ValueError(f"{identifier} has {len(cells)} columns, expected {expected} at line {line_no}")
        payload = {"schema": 1, "id": identifier, "kind": kind, "cells": cells}
        units[identifier] = {"kind": kind, "sha256": digest(payload), "cells": cells}
        rows[identifier] = cells

    sections: dict[str, tuple[str, list[str]]] = {"SEC-00": ("문서 메타·서문", [])}
    current_section = "SEC-00"
    for line in source.splitlines():
        heading = SECTION_RE.match(line)
        if heading:
            current_section = f"SEC-{int(heading.group(1)):02d}"
            if current_section in sections:
                raise ValueError(f"duplicate section {current_section}")
            sections[current_section] = (heading.group(2), [])
            continue
        if line.startswith("|") and line.endswith("|"):
            first_cell = norm(line[1:-1].split("|", 1)[0]).split(" ", 1)[0]
            if UNIT_RE.fullmatch(first_cell):
                continue
        sections[current_section][1].append(line)
    for identifier, (heading, lines) in sections.items():
        cells = [identifier, norm(heading), norm(" ".join(lines))]
        payload = {"schema": 1, "id": identifier, "kind": "section", "cells": cells}
        units[identifier] = {"kind": "section", "sha256": digest(payload), "cells": cells}

    edges: list[dict] = []
    for identifier, cells in rows.items():
        kind = units[identifier]["kind"]
        if kind == "use_case":
            edges.extend({"from": identifier, "type": "implements", "to": ref} for ref in expand_reqs(cells[-1]))
        elif kind == "example":
            edges.extend({"from": identifier, "type": "tests", "to": ref} for ref in UC_REF.findall(cells[-1]))
            edges.extend({"from": identifier, "type": "asserts", "to": ref} for ref in expand_reqs(cells[-1]))
        elif kind == "relation":
            edges.append({"id": identifier, "from": cells[1], "type": cells[2], "to": cells[3]})
    for edge in edges:
        if edge["from"] not in units or edge["to"] not in units:
            raise ValueError(f"dangling relation: {edge}")
    edges = sorted({json.dumps(edge, sort_keys=True, ensure_ascii=False): edge for edge in edges}.values(), key=lambda e: (e["from"], e["type"], e["to"], e.get("id", "")))
    root_input = {"schema": 1, "version": version, "unit_hashes": {key: units[key]["sha256"] for key in sorted(units)}, "edges": edges}
    return {"schema": 1, "source": "docs/service-requirements.md", "version": version, "release_sha256": digest(root_input), "units": dict(sorted(units.items())), "edges": edges}


def serialize(index: dict) -> str:
    return json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def diff_index(before: dict, after: dict) -> dict:
    old_units, new_units = before["units"], after["units"]
    changed = [
        {"id": key, "before": old_units.get(key, {}).get("sha256"), "after": new_units.get(key, {}).get("sha256")}
        for key in sorted(set(old_units) | set(new_units))
        if old_units.get(key, {}).get("sha256") != new_units.get(key, {}).get("sha256")
    ]
    old_edges = {json.dumps(edge, sort_keys=True, ensure_ascii=False): edge for edge in before["edges"]}
    new_edges = {json.dumps(edge, sort_keys=True, ensure_ascii=False): edge for edge in after["edges"]}
    review_targets: dict[str, dict[str, list[str]]] = {}
    for item in changed:
        key = item["id"]
        old_layers = neighborhood(before, key, 2) if key in old_units else [[], []]
        new_layers = neighborhood(after, key, 2) if key in new_units else [[], []]
        direct = set(old_layers[0]) | set(new_layers[0])
        second = (set(old_layers[1]) | set(new_layers[1])) - direct - {key}
        if direct or second:
            review_targets[key] = {"direct": sorted(direct), "second_order": sorted(second)}
    return {
        "before_version": before["version"], "after_version": after["version"],
        "before_release_sha256": before["release_sha256"], "after_release_sha256": after["release_sha256"],
        "units": changed,
        "relations_added": [new_edges[key] for key in sorted(new_edges.keys() - old_edges.keys())],
        "relations_removed": [old_edges[key] for key in sorted(old_edges.keys() - new_edges.keys())],
        "review_targets": review_targets,
    }


def neighborhood(index: dict, identifier: str, depth: int) -> list[list[str]]:
    if identifier not in index["units"]:
        raise ValueError(f"unknown unit: {identifier}")
    visited = {identifier}
    layers: list[list[str]] = []
    frontier = {identifier}
    for _ in range(depth):
        nearby = set()
        for edge in index["edges"]:
            if edge["from"] in frontier:
                nearby.add(edge["to"])
            if edge["to"] in frontier:
                nearby.add(edge["from"])
            if edge.get("id") in frontier:
                nearby.update((edge["from"], edge["to"]))
        nearby -= visited
        layers.append(sorted(nearby))
        visited |= nearby
        frontier = nearby
    return layers


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    sub.add_parser("check")
    diff_cmd = sub.add_parser("diff")
    diff_cmd.add_argument("--base", required=True, help="Git commit/ref containing the earlier canonical spec")
    impact_cmd = sub.add_parser("impact")
    impact_cmd.add_argument("id")
    impact_cmd.add_argument("--depth", type=int, default=1)
    show_cmd = sub.add_parser("show")
    show_cmd.add_argument("id")
    search_cmd = sub.add_parser("search")
    search_cmd.add_argument("text")
    args = parser.parse_args()
    try:
        index = parse_spec(SPEC.read_text(encoding="utf-8"))
        if args.command == "build":
            INDEX.parent.mkdir(parents=True, exist_ok=True)
            INDEX.write_text(serialize(index), encoding="utf-8")
            print(f"built {INDEX.relative_to(ROOT)}: {len(index['units'])} units, {len(index['edges'])} relations, {index['release_sha256']}")
        elif args.command == "check":
            if not INDEX.exists() or INDEX.read_text(encoding="utf-8") != serialize(index):
                print("FAIL: generated spec index is missing or stale; run python3 scripts/spec_graph.py build")
                return 1
            print(f"PASS: POT-SPEC {index['version']} graph {index['release_sha256']}")
        elif args.command == "diff":
            old_source = subprocess.run(["git", "-C", str(ROOT), "show", f"{args.base}:docs/service-requirements.md"], check=True, capture_output=True, text=True).stdout
            print(json.dumps(diff_index(parse_spec(old_source), index), ensure_ascii=False, indent=2))
        elif args.command == "impact":
            print(json.dumps({"id": args.id, "unit": index["units"][args.id], "neighbors": neighborhood(index, args.id, args.depth)}, ensure_ascii=False, indent=2))
        elif args.command == "show":
            print(json.dumps({"id": args.id, "unit": index["units"][args.id], "neighbors": neighborhood(index, args.id, 1)[0]}, ensure_ascii=False, indent=2))
        elif args.command == "search":
            matches = [key for key, unit in index["units"].items() if args.text.casefold() in " ".join(unit["cells"]).casefold()]
            print(json.dumps({"query": args.text, "matches": matches}, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
