#!/usr/bin/env python3
"""Check product-spec pointers, local links, and use-case requirement references."""

from __future__ import annotations

import re
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

from spec_graph import INDEX, diff_index, parse_spec, serialize

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SPEC = DOCS / "service-requirements.md"
LEDGER = DOCS / "history" / "CHANGELOG.md"
OLD_NAMES = {"product-overview-2026.md", "product-decision-tree.md"}
ID_RE = re.compile(r"\b([A-Z])-([0-9]{2})(?:~([0-9]{2}))?\b")
UC_RE = re.compile(r"\bUC-([0-9]{2})\b")
EX_RE = re.compile(r"\bEX-([0-9]{2})\b")
LINK_RE = re.compile(r"\]\(([^)]+)\)")


def main() -> int:
    errors: list[str] = []
    if not SPEC.is_file() or not LEDGER.is_file():
        print("FAIL: product spec or decision ledger is missing")
        return 1
    spec = SPEC.read_text(encoding="utf-8")
    ledger = LEDGER.read_text(encoding="utf-8")
    if not re.search(r"기준판:\s*`\d+\.\d+\.\d+`", spec):
        errors.append("spec needs a semantic baseline version")
    if "CR-20261028-01" not in ledger:
        errors.append("baseline decision is missing from ledger")
    try:
        graph = parse_spec(spec)
        if not INDEX.is_file() or INDEX.read_text(encoding="utf-8") != serialize(graph):
            errors.append("generated graph is missing or stale; run python3 scripts/spec_graph.py build")
        notes = sorted((DOCS / "history" / "changes").glob("CR-*.json"))
        if notes:
            note = json.loads(notes[-1].read_text(encoding="utf-8"))
            change_id = note.get("change_id", "")
            if change_id not in ledger:
                errors.append(f"latest change {change_id} lacks a rationale in CHANGELOG")
            base_ref = note.get("base_ref", "")
            latest_spec_commit = subprocess.run(
                ["git", "-C", str(ROOT), "log", "-1", "--format=%H", "--", "docs/service-requirements.md"],
                check=True, capture_output=True, text=True,
            ).stdout.strip()
            committed_spec = subprocess.run(
                ["git", "-C", str(ROOT), "show", f"{latest_spec_commit}:docs/service-requirements.md"],
                check=True, capture_output=True, text=True,
            ).stdout
            expected_base = latest_spec_commit
            if committed_spec == spec:
                expected_base = subprocess.run(
                    ["git", "-C", str(ROOT), "rev-parse", f"{latest_spec_commit}^"],
                    check=True, capture_output=True, text=True,
                ).stdout.strip()
            actual_base = subprocess.run(
                ["git", "-C", str(ROOT), "rev-parse", base_ref],
                check=True, capture_output=True, text=True,
            ).stdout.strip()
            if actual_base != expected_base:
                errors.append(f"latest change {change_id} must compare against the immediately previous spec commit")
            old_source = subprocess.run(
                ["git", "-C", str(ROOT), "show", f"{base_ref}:docs/service-requirements.md"],
                check=True, capture_output=True, text=True,
            ).stdout
            actual = diff_index(parse_spec(old_source), graph)
            if note.get("diff") != actual:
                errors.append(f"latest change {change_id} unit/relation patch note is stale")
    except (ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        errors.append(f"graph or patch note verification failed: {exc}")

    defined_ids = {f"{m.group(1)}-{m.group(2)}" for m in re.finditer(r"^\| ([A-Z])-([0-9]{2}) \|", spec, re.M)}
    defined_uc = {m.group(1) for m in re.finditer(r"^\| UC-([0-9]{2}) ", spec, re.M)}
    defined_ex = {m.group(1) for m in re.finditer(r"^\| EX-([0-9]{2}) ", spec, re.M)}
    if not defined_ids or not defined_uc or not defined_ex:
        errors.append("requirement, use-case, or BDD example table is empty")

    for line_no, line in enumerate(spec.splitlines(), 1):
        if not (line.startswith("| UC-") or line.startswith("| EX-")):
            continue
        for match in ID_RE.finditer(line):
            prefix, first, last = match.groups()
            for value in range(int(first), int(last or first) + 1):
                identifier = f"{prefix}-{value:02d}"
                if identifier not in defined_ids:
                    errors.append(f"spec:{line_no}: undefined requirement {identifier}")
        if line.startswith("| EX-"):
            for uc in UC_RE.findall(line):
                if uc not in defined_uc:
                    errors.append(f"spec:{line_no}: undefined UC-{uc}")

    active_files = [ROOT / "AGENTS.md", *DOCS.rglob("*.md")]
    for path in active_files:
        if "history" in path.relative_to(ROOT).parts:
            continue
        content = path.read_text(encoding="utf-8")
        for target in LINK_RE.findall(content):
            if target.startswith(("http:", "https:", "mailto:", "#")):
                continue
            local = unquote(target.split("#", 1)[0].split(" ", 1)[0])
            if not local:
                continue
            dest = (path.parent / local).resolve()
            if not dest.exists():
                errors.append(f"{path.relative_to(ROOT)}: broken link {target}")
            if Path(local).name in OLD_NAMES and "history" not in Path(local).parts:
                errors.append(f"{path.relative_to(ROOT)}: stale product document link {target}")
        if path != SPEC and re.search(r"^# .*제품 (?:명세|요구사항) 정본\s*$", content, re.M):
            errors.append(f"{path.relative_to(ROOT)}: possible second current spec")

    if errors:
        print("FAIL: product-spec checks")
        for error in sorted(set(errors)):
            print(f"- {error}")
        return 1
    print(f"PASS: POT-SPEC; {len(defined_ids)} requirement/policy IDs, {len(defined_uc)} UCs, {len(defined_ex)} examples; links checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
