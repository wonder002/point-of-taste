#!/usr/bin/env python3
"""Advisory Codex hook: show relevant documents after an edit.

The hook never edits source files or claims semantic validity. Git pre-commit
performs the blocking structural check.
"""

from __future__ import annotations

import json
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".codex/cache/doc-hook-fingerprint.json"
sys.path.insert(0, str(ROOT / "scripts"))
from doc_graph import CODE_MAP, INDEX, read_json, related  # noqa: E402


def main() -> None:
    try:
        event = json.load(sys.stdin)
        if event.get("tool_name") not in {"apply_patch", "Edit", "Write", "Bash"}:
            return
        tool_input = event.get("tool_input") or {}
        raw = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
        paths = []
        for candidate in re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", raw, re.M):
            path = Path(candidate)
            if path.is_absolute():
                try:
                    candidate = path.relative_to(ROOT).as_posix()
                except ValueError:
                    continue
            if candidate.startswith(("docs/", "scripts/", "apps/", "app/", "backend/", "frontend/")):
                paths.append(candidate)
        changed = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.splitlines()
        all_paths = [line[3:] for line in changed if len(line) > 3 and line[3:].startswith(("docs/", "scripts/", "apps/", "app/", "backend/", "frontend/")) and not line.startswith(" D")]
        fingerprint_input = []
        for path in all_paths:
            file = ROOT / path
            if file.is_file():
                stat = file.stat()
                fingerprint_input.append(f"{path}:{stat.st_mtime_ns}:{stat.st_size}")
        fingerprint = hashlib.sha256("\n".join(fingerprint_input).encode()).hexdigest()
        previous = json.loads(CACHE.read_text()).get("fingerprint") if CACHE.is_file() else None
        if previous == fingerprint:
            return
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps({"fingerprint": fingerprint}))
        if not paths:
            paths = all_paths[-2:]
        if not paths:
            return
        graph = read_json(INDEX) if INDEX.is_file() else {"nodes": {}, "edges": []}
        code_map = read_json(CODE_MAP)
        affected = []
        for path in paths[-2:]:
            linked = related(graph, code_map, path, depth=1)
            affected.append(f"{path}: {', '.join(x['id'] for x in linked[:3]) or 'new/unmapped'}")
        message = "문서 영향 후보(정합성 판정 아님): " + "; ".join(affected)
        message += ". 편집 후 python3 scripts/doc_graph.py build 및 check, 제품 의미 변경이면 CR 검토."
        print(json.dumps({"systemMessage": message}, ensure_ascii=False))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"systemMessage": f"문서 훅 검사 실패: {exc}. 수동으로 python3 scripts/doc_graph.py check 실행."}, ensure_ascii=False))


if __name__ == "__main__":
    main()
