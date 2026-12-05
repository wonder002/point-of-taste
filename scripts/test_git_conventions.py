#!/usr/bin/env python3
"""Unit and negative-gate tests for scripts/check_git_conventions.py."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_git_conventions as conv


class GitConventionsTests(unittest.TestCase):
    def test_protected_and_invalid_branches_fail(self) -> None:
        self.assertTrue(conv.validate_branch("main"))
        self.assertTrue(conv.validate_branch("master"))
        self.assertTrue(conv.validate_branch("HEAD"))
        self.assertTrue(conv.validate_branch("feature/add-review"))
        self.assertTrue(conv.validate_branch("feat/UpperCase"))

    def test_valid_branches_pass(self) -> None:
        self.assertEqual(conv.validate_branch("feat/12-review-submit"), [])
        self.assertEqual(conv.validate_branch("refactor/review-preview"), [])
        self.assertEqual(conv.validate_branch("ci/1-git-conventions-engine"), [])

    def test_commit_messages_positive_and_negative(self) -> None:
        self.assertEqual(
            conv.validate_commit_message(
                "feat(review): implement SubmitReviewUseCase"
            ),
            [],
        )
        self.assertEqual(
            conv.validate_commit_message("wip: checkpoint before rebase", allow_wip=True),
            [],
        )
        self.assertEqual(
            conv.validate_commit_message(
                "fixup! feat(review): implement SubmitReviewUseCase", allow_wip=True
            ),
            [],
        )
        self.assertTrue(
            conv.validate_commit_message("wip: checkpoint", allow_wip=False)
        )
        self.assertTrue(conv.validate_commit_message("update stuff"))
        self.assertTrue(
            conv.validate_commit_message("feat(review): trailing period.")
        )
        self.assertTrue(
            conv.validate_commit_message("hotfix(review): unsupported task type")
        )

    def test_feat_pr_requires_spec_ref_and_runnable_verification(self) -> None:
        good_body = """
## Why
Implement UC-10 review submission per POT-SPEC 0.3.0.

## Scope
`SubmitReviewUseCase` in `:core`.

## What changed
Added `Review` aggregate and `SubmitReviewUseCase`.

## Blast Radius
`:core` only, no schema change.

## Verification
`./gradlew :core:test --tests "*SubmitReviewUseCaseTest"` -> 5 passed.
"""
        self.assertEqual(
            conv.validate_pr(
                "feat(review): implement SubmitReviewUseCase",
                good_body,
                branch="feat/10-submit-review",
            ),
            [],
        )

        missing_spec = good_body.replace("UC-10", "submission").replace("POT-SPEC", "spec")
        self.assertTrue(
            any(
                "spec/design ID" in err
                for err in conv.validate_pr(
                    "feat(review): implement SubmitReviewUseCase",
                    missing_spec,
                    branch="feat/10-submit-review",
                )
            )
        )

        vague_verif = good_body.replace(
            '`./gradlew :core:test --tests "*SubmitReviewUseCaseTest"` -> 5 passed.',
            "로컬 테스트 완료",
        )
        self.assertTrue(
            any(
                "Verification" in err
                for err in conv.validate_pr(
                    "feat(review): implement SubmitReviewUseCase",
                    vague_verif,
                    branch="feat/10-submit-review",
                )
            )
        )

    def test_refactor_pr_enforces_behavior_pin_and_no_behavior_change(self) -> None:
        good_body = """
## Target & Responsibility
`ListPlaceReviewsUseCase` handles UC-05 and UC-14 review reads.

## Unit & Scope
Extract `ReviewPreviewSelectionService` inside `:core`.

## Why
Preview ranking rules changed access-control tests because both lived in one method.

## What changed & Improvement
Split ranking into `ReviewPreviewSelectionService`; branch depth dropped from 4 to 2.

## Blast Radius
`:core` review package only. Behavior change: none.

## Behavior Pin & Verification
`./gradlew :core:test --tests "*ListPlaceReviewsUseCaseTest"` -> 7 passed before and after.
"""
        self.assertEqual(
            conv.validate_pr(
                "refactor(review): extract ReviewPreviewSelectionService",
                good_body,
                branch="refactor/14-preview-service",
            ),
            [],
        )

        missing_no_behavior = good_body.replace("Behavior change: none.", "")
        self.assertTrue(
            any(
                "Behavior change: none" in err
                for err in conv.validate_pr(
                    "refactor(review): extract ReviewPreviewSelectionService",
                    missing_no_behavior,
                    branch="refactor/14-preview-service",
                )
            )
        )

        missing_pin = good_body.split("## Behavior Pin & Verification")[0]
        self.assertTrue(
            any(
                "Behavior Pin & Verification" in err
                for err in conv.validate_pr(
                    "refactor(review): extract ReviewPreviewSelectionService",
                    missing_pin,
                    branch="refactor/14-preview-service",
                )
            )
        )

    def test_fix_pr_enforces_root_cause_and_reproduction(self) -> None:
        good_body = """
## Symptom & Impact
Duplicate helpful votes succeeded under concurrent requests.

## Root Cause
`MarkReviewHelpfulUseCase` checked `exists` without handling DB unique conflict.

## Reproduction
`./gradlew :infra-persistence:integrationTest --tests "*HelpfulVoteConcurrencyTest"`

## Minimal Fix
Catch `DataIntegrityViolationException` on `UNIQUE(review_id, member_id)` and map to domain error.

## Verification
Before: 2 rows inserted. After: `./gradlew :infra-persistence:integrationTest` -> 1 passed.
"""
        self.assertEqual(
            conv.validate_pr(
                "fix(review): handle concurrent helpful vote conflict",
                good_body,
                branch="fix/21-helpful-vote-race",
            ),
            [],
        )
        missing_root = good_body.replace("## Root Cause", "## Notes")
        self.assertTrue(
            any(
                "Root Cause" in err
                for err in conv.validate_pr(
                    "fix(review): handle concurrent helpful vote conflict",
                    missing_root,
                    branch="fix/21-helpful-vote-race",
                )
            )
        )

    def test_perf_pr_enforces_numeric_baseline(self) -> None:
        good_body = """
## Workload & Metric
10,000 reviews on one place; p95 latency and query count.

## Baseline vs Post-Fix
Baseline: 145 ms, 3 queries. Post-Fix: 18 ms, 1 query (-87%).

## What changed & Tradeoffs
Added composite index on `(place_anchor_id, publication_status, published_at DESC)`.

## Verification
`./gradlew :infra-persistence:integrationTest` -> passed.
"""
        self.assertEqual(
            conv.validate_pr(
                "perf(review): add covering index for preview selection",
                good_body,
                branch="perf/30-preview-index",
            ),
            [],
        )
        no_numbers = good_body.replace(
            "Baseline: 145 ms, 3 queries. Post-Fix: 18 ms, 1 query (-87%).",
            "Faster after adding an index.",
        )
        self.assertTrue(
            any(
                "measured numbers" in err
                for err in conv.validate_pr(
                    "perf(review): add covering index for preview selection",
                    no_numbers,
                    branch="perf/30-preview-index",
                )
            )
        )

    def test_branch_type_mismatch_and_vague_pr_title_fail(self) -> None:
        body = """
## Why
Bootstrap repository hooks.

## Scope
`scripts/` only.

## Verification
`python3 -m unittest scripts/test_git_conventions.py` -> OK.
"""
        self.assertTrue(
            any(
                "does not match" in err
                for err in conv.validate_pr(
                    "ci(hooks): add convention validator",
                    body,
                    branch="feat/1-hooks",
                )
            )
        )
        self.assertTrue(
            any(
                "too vague" in err
                for err in conv.validate_pr(
                    "ci(hooks): clean up",
                    body,
                    branch="ci/1-hooks",
                )
            )
        )

    def test_secret_scanner_flags_added_secret_lines(self) -> None:
        fake_key = "AKIA" + "0123456789ABCDEF"
        diff = f"+++ b/apps/server/application.yml\n+aws_key: {fake_key}\n"
        findings = conv.scan_diff_for_secrets(diff)
        self.assertEqual(len(findings), 1)
        self.assertIn("AWS Access Key", findings[0])

        clean_diff = "+++ b/README.md\n+Example placeholder: <YOUR_KEY>\n"
        self.assertEqual(conv.scan_diff_for_secrets(clean_diff), [])


if __name__ == "__main__":
    unittest.main()
