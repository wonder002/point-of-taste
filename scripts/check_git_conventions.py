#!/usr/bin/env python3
"""Deterministic Git branch, commit, PR, and staged-secret convention checker."""

from __future__ import annotations

import argparse
from enum import StrEnum
from pathlib import Path
import re
import subprocess
import sys


class TaskType(StrEnum):
    FEAT = "feat"
    REFACTOR = "refactor"
    FIX = "fix"
    PERF = "perf"
    DOCS = "docs"
    CHORE = "chore"
    BUILD = "build"
    CI = "ci"
    TEST = "test"


PROTECTED_BRANCHES = frozenset({"main", "master"})
VALID_TYPES_PATTERN = "|".join(t.value for t in TaskType)
BRANCH_RE = re.compile(
    rf"^(?P<type>{VALID_TYPES_PATTERN})/([0-9]+-)?[a-z0-9][a-z0-9-]*$"
)
HEADER_RE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[a-z0-9][a-z0-9._/-]*)\))?(?P<breaking>!)?:\s(?P<subject>.+)$"
)
SPEC_REF_RE = re.compile(
    r"\b(?:POT-SPEC|UC-\d{2}|EX-\d{2}|DES-[A-Z]+-\d{2}|ADR-\d{4}|CR-\d{8}-\d{2}|DCR-\d{8}-\d{2})\b"
)
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.M)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
COMMAND_OR_CODE_RE = re.compile(r"(```[\s\S]+?```|`[^`\n]+`)")

VAGUE_SUBJECTS = frozenset(
    {
        "clean up",
        "cleanup",
        "update",
        "update code",
        "fix",
        "fix bug",
        "refactor",
        "refactor code",
        "wip",
        "misc",
        "changes",
        "수정",
        "코드 정리",
        "버그 수정",
        "리팩토링",
    }
)

VAGUE_VERIFICATION_PHRASES = frozenset(
    {
        "로컬 테스트 완료",
        "로컬에서 테스트 완료",
        "정상 동작 확인",
        "테스트 완료",
        "tested locally",
        "works on my machine",
        "lgtm",
        "done",
        "ok",
    }
)

REQUIRED_PR_SECTIONS: dict[TaskType, tuple[str, ...]] = {
    TaskType.FEAT: (
        "Why",
        "Scope",
        "What changed",
        "Blast Radius",
        "Verification",
    ),
    TaskType.REFACTOR: (
        "Target & Responsibility",
        "Unit & Scope",
        "Why",
        "What changed & Improvement",
        "Blast Radius",
        "Behavior Pin & Verification",
    ),
    TaskType.FIX: (
        "Symptom & Impact",
        "Root Cause",
        "Reproduction",
        "Minimal Fix",
        "Verification",
    ),
    TaskType.PERF: (
        "Workload & Metric",
        "Baseline vs Post-Fix",
        "What changed & Tradeoffs",
        "Verification",
    ),
    TaskType.DOCS: (
        "Decision / Spec Delta",
        "Verification",
    ),
    TaskType.CHORE: ("Why", "Scope", "Verification"),
    TaskType.BUILD: ("Why", "Scope", "Verification"),
    TaskType.CI: ("Why", "Scope", "Verification"),
    TaskType.TEST: ("Why", "Scope", "Verification"),
}

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (
        "GitHub Token",
        re.compile(r"\b(?:ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,})\b"),
    ),
    ("Slack Token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    (
        "Private Key Header",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    ),
    ("API Secret Key", re.compile(r"\bsk-(?:live|proj|ant)-[A-Za-z0-9_-]{20,}\b")),
)


def parse_task_type(raw: str) -> TaskType | None:
    try:
        return TaskType(raw)
    except ValueError:
        return None


def validate_branch(branch: str) -> list[str]:
    name = branch.strip()
    if not name or name == "HEAD":
        return ["detached HEAD is not allowed for feature commits"]
    if name in PROTECTED_BRANCHES:
        return [f"direct commits on protected branch '{name}' are forbidden"]
    if not BRANCH_RE.fullmatch(name):
        allowed = ", ".join(t.value for t in TaskType)
        return [
            f"branch '{name}' must match '<type>/[<issue>-]<slug>' with type in [{allowed}]"
        ]
    return []


def validate_header(
    header: str, *, allow_wip: bool = False, require_strict_subject: bool = False
) -> tuple[TaskType | None, list[str]]:
    line = header.strip()
    if not line:
        return None, ["header must not be empty"]
    if line.startswith(("Merge ", "Revert ")):
        return None, []
    if allow_wip and (line.startswith(("wip:", "fixup! ", "squash! "))):
        return None, []
    if len(line) > 72:
        return None, [f"header length {len(line)} exceeds 72 characters"]
    match = HEADER_RE.fullmatch(line)
    if not match:
        return None, [
            "header must follow Conventional Commits: '<type>(<scope>): <subject>' or '<type>: <subject>'"
        ]
    raw_type = match.group("type")
    task_type = parse_task_type(raw_type)
    if task_type is None:
        allowed = ", ".join(t.value for t in TaskType)
        return None, [f"unsupported type '{raw_type}'; allowed types: {allowed}"]
    subject = match.group("subject").strip()
    if subject.endswith("."):
        return task_type, ["header subject must not end with a period"]
    if require_strict_subject and subject.lower() in VAGUE_SUBJECTS:
        return task_type, [
            f"header subject '{subject}' is too vague; name the concrete symbol or behavior"
        ]
    return task_type, []


def validate_commit_message(message: str, *, allow_wip: bool = True) -> list[str]:
    lines = [
        line
        for line in message.splitlines()
        if not line.lstrip().startswith("#")
    ]
    if not lines:
        return ["commit message is empty"]
    _, errors = validate_header(
        lines[0], allow_wip=allow_wip, require_strict_subject=False
    )
    return errors


def extract_sections(body: str) -> dict[str, str]:
    cleaned = HTML_COMMENT_RE.sub("", body.replace("\r\n", "\n"))
    matches = list(HEADING_RE.finditer(cleaned))
    sections: dict[str, str] = {}
    for index, match in enumerate(matches):
        heading = match.group(1).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(cleaned)
        sections[heading] = cleaned[start:end].strip()
    return sections


def _has_real_verification(text: str) -> bool:
    stripped = re.sub(r"^[-*]\s*", "", text.strip(), flags=re.M).strip()
    if not stripped:
        return False
    if stripped.lower() in VAGUE_VERIFICATION_PHRASES:
        return False
    return bool(COMMAND_OR_CODE_RE.search(stripped))


def validate_pr(title: str, body: str, branch: str | None = None) -> list[str]:
    errors: list[str] = []
    task_type, title_errors = validate_header(
        title, allow_wip=False, require_strict_subject=True
    )
    errors.extend(f"PR title: {err}" for err in title_errors)

    if branch:
        branch_errors = validate_branch(branch)
        errors.extend(branch_errors)
        if not branch_errors and task_type is not None:
            branch_type = branch.split("/", 1)[0]
            if branch_type != task_type.value:
                errors.append(
                    f"branch type '{branch_type}' does not match PR title type '{task_type.value}'"
                )

    if task_type is None:
        return errors

    sections = extract_sections(body)
    required = REQUIRED_PR_SECTIONS[task_type]
    for heading in required:
        if heading not in sections:
            errors.append(
                f"PR body for '{task_type.value}' is missing required section '## {heading}'"
            )
        elif not sections[heading]:
            errors.append(f"PR section '## {heading}' must not be empty")

    if task_type == TaskType.FEAT:
        if not SPEC_REF_RE.search(body):
            errors.append(
                "PR body for 'feat' must reference at least one spec/design ID (POT-SPEC, UC-XX, EX-XX, DES-*, ADR-XXXX)"
            )
        if "Verification" in sections and not _has_real_verification(
            sections["Verification"]
        ):
            errors.append(
                "PR section '## Verification' must include a runnable command or verbatim output in code formatting"
            )

    elif task_type == TaskType.REFACTOR:
        blast = sections.get("Blast Radius", "")
        if blast and "behavior change: none" not in blast.lower():
            errors.append(
                "PR section '## Blast Radius' for 'refactor' must explicitly state 'Behavior change: none'"
            )
        pin = sections.get("Behavior Pin & Verification", "")
        if pin and not _has_real_verification(pin):
            errors.append(
                "PR section '## Behavior Pin & Verification' must include the pin test command or verification output in code formatting"
            )

    elif task_type == TaskType.FIX:
        combined = (
            sections.get("Reproduction", "")
            + "\n"
            + sections.get("Verification", "")
        )
        if combined.strip() and not _has_real_verification(combined):
            errors.append(
                "PR for 'fix' must include a runnable repro/verification command or failing-then-passing output in code formatting"
            )

    elif task_type == TaskType.PERF:
        baseline = sections.get("Baseline vs Post-Fix", "")
        if baseline and not NUMBER_RE.search(baseline):
            errors.append(
                "PR section '## Baseline vs Post-Fix' for 'perf' must include measured numbers"
            )
        verif = sections.get("Verification", "")
        if verif and not _has_real_verification(verif):
            errors.append(
                "PR section '## Verification' for 'perf' must include benchmark/regression commands in code formatting"
            )

    elif task_type in {TaskType.CHORE, TaskType.BUILD, TaskType.CI, TaskType.TEST}:
        verif = sections.get("Verification", "")
        if verif and not _has_real_verification(verif):
            errors.append(
                "PR section '## Verification' must include a runnable command or verification output in code formatting"
            )

    return errors


def scan_diff_for_secrets(diff_text: str) -> list[str]:
    findings: list[str] = []
    current_file = "<unknown>"
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        content = line[1:]
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(content):
                findings.append(f"possible {label} staged in {current_file}")
    return findings


def _git_output(*args: str) -> str:
    return subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    branch_cmd = subparsers.add_parser("branch")
    branch_cmd.add_argument("--branch", default=None)

    commit_cmd = subparsers.add_parser("commit-msg")
    commit_cmd.add_argument("path", type=Path)
    commit_cmd.add_argument("--allow-wip", action="store_true")

    pr_cmd = subparsers.add_parser("pr")
    pr_cmd.add_argument("--title", required=True)
    pr_cmd.add_argument("--body-file", type=Path, required=True)
    pr_cmd.add_argument("--branch", default=None)

    secrets_cmd = subparsers.add_parser("staged-secrets")
    secrets_cmd.add_argument("--diff-file", type=Path, default=None)

    args = parser.parse_args(argv)
    errors: list[str] = []

    if args.command == "branch":
        branch = args.branch or _git_output("rev-parse", "--abbrev-ref", "HEAD").strip()
        errors = validate_branch(branch)
        ok_msg = f"PASS: branch '{branch}'"
    elif args.command == "commit-msg":
        message = args.path.read_text(encoding="utf-8")
        errors = validate_commit_message(message, allow_wip=args.allow_wip)
        ok_msg = "PASS: commit message format"
    elif args.command == "pr":
        body = args.body_file.read_text(encoding="utf-8")
        errors = validate_pr(args.title, body, branch=args.branch)
        ok_msg = f"PASS: PR '{args.title}'"
    elif args.command == "staged-secrets":
        diff = (
            args.diff_file.read_text(encoding="utf-8")
            if args.diff_file
            else _git_output("diff", "--cached", "--unified=0", "--no-color")
        )
        errors = scan_diff_for_secrets(diff)
        ok_msg = "PASS: no staged secrets detected"
    else:
        return 2

    if errors:
        print("FAIL:")
        for err in errors:
            print(f"- {err}")
        return 1
    print(ok_msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
