<!--
40줄 이내 1분 브리핑으로 작성한다. 해당 없는 섹션은 삭제한다.
TaskType별 필수 섹션은 scripts/check_git_conventions.py가 CI에서 검증한다.
- feat: ## Why (POT-SPEC/UC/EX/DES/ADR ID), ## Scope, ## What changed, ## Blast Radius, ## Verification
- refactor: ## Target & Responsibility, ## Unit & Scope, ## Why, ## What changed & Improvement, ## Blast Radius (Behavior change: none), ## Behavior Pin & Verification
- fix: ## Symptom & Impact, ## Root Cause, ## Reproduction, ## Minimal Fix, ## Verification
- perf: ## Workload & Metric, ## Baseline vs Post-Fix, ## What changed & Tradeoffs, ## Verification
- docs: ## Decision / Spec Delta, ## Verification
- chore / build / ci / test: ## Why, ## Scope, ## Verification
-->

## Why
<!-- 해결하는 과업과 근거. feat는 POT-SPEC, UC-XX, EX-XX, DES-*, ADR-XXXX 중 하나 이상 포함 -->

## Scope
<!-- 포함 범위와 의도적 제외 범위(Non-goals) -->

## What changed
<!-- 실제 심볼·파일 기준으로 변경 요약 -->

## Tradeoffs
<!-- 리뷰어가 물을 만한 기각 대안이 있을 때만 기재. 없으면 이 섹션 삭제 -->

## Blast Radius
<!-- 영향 모듈, 마이그레이션 하위 호환성. refactor는 반드시 'Behavior change: none' 명시 -->

## Verification
<!-- 복사·재실행 가능한 명령어와 핵심 출력 결과를 코드 블록으로 기재 -->
```bash
```
