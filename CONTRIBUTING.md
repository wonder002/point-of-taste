# Point of Taste Git & Contribution Guide

이 문서는 사람과 코딩 에이전트가 같은 규칙으로 브랜치, 커밋, PR, 로컬 훅, CI를 운용하는 기준이다. 제품 정본과 기술 설계 거버넌스는 [AGENTS.md](AGENTS.md)를 따른다.

## 1. 브랜치, Worktree, 머지 전략

- **Short-lived GitHub Flow.** `main`은 항상 배포 가능한 상태를 유지한다. `main` 직접 커밋, `git commit --no-verify`, `git push --force`를 금지한다.
- **브랜치 네이밍.** `<type>/[<issue>-]<slug>` 형식을 사용한다. 허용 `<type>`은 아래 `TaskType` Enum 9종뿐이다.
  - 예: `feat/10-submit-review`, `refactor/14-preview-service`, `fix/21-helpful-vote-race`, `ci/1-git-conventions-engine`.
- **병렬 작업은 Git Worktree로 격리한다.** 한 디렉터리에서 `git stash`와 브랜치 전환을 반복하지 않는다.
- **작은 Stacked PR.** 큰 기능은 200~400줄 이내의 논리 단위(`:core` → `:infra-persistence` → `:app-api`)로 나눈다.
- **머지 전략.** `main`은 **Squash Merge**로 `1 PR = 1 Clean Conventional Commit` 선형 히스토리를 유지한다.

## 2. 개인 브랜치 리베이스와 커밋 큐레이션

로컬 작업 중에는 `wip:` 체크포인트 커밋을 자유롭게 쌓아 빠른 롤백 안전망으로 쓴다. PR을 리뷰 가능한 상태(Ready for Review)로 올리기 전에는 개인 브랜치에서 커밋을 논리적 서사로 정리해 리뷰어가 커밋 단위로 검증할 수 있게 한다.

1. **리베이스 황금률.** `main`이나 타인과 공유 중인 브랜치는 절대 리베이스하지 않는다. 오직 개인 브랜치에서만 히스토리를 정리한다.
2. **자동 합병 (`fixup` + `autosquash`).** 중간 수정은 `git commit --fixup <SHA>`로 대상 커밋에 연결하고, PR 전 `git rebase -i --autosquash origin/main`으로 합친다.
3. **스택 브랜치 갱신.** 스택 PR을 리베이스할 때는 `git rebase -i --autosquash --update-refs origin/main`을 사용한다.
4. **안전한 푸시와 충돌 재사용.** 이미 푸시한 개인 브랜치를 리베이스 뒤 갱신할 때는 `--force` 대신 `git push --force-with-lease`를 사용한다. 반복 충돌을 줄이기 위해 `git config --local rerere.enabled true`를 유지한다.
5. **리뷰 중 리베이스 에티켓.** 리뷰어가 코멘트를 달기 시작한 뒤에는 커밋 해시를 갈아엎지 않는다. 리뷰 반영은 `fixup!` 커밋으로 추가해 변경분만 검토받게 하고, 최종 승인 뒤 Squash Merge로 정리한다.
6. **Bisect-Safety.** PR의 각 논리 커밋은 독립적으로 빌드되고 테스트를 통과해야 한다.

## 3. `TaskType` Enum별 작업 프로세스와 PR 필수 섹션

`scripts/check_git_conventions.py`가 브랜치, 커밋, PR 제목, PR 본문 필수 섹션을 결정론적으로 검사한다.

| `TaskType` | 목적 | 브랜치 내 권장 커밋 순서 | PR 필수 섹션 (`##`) |
| --- | --- | --- | --- |
| `feat` | 새 기능·초기 개발 | 수직 단위 순차 커밋(`:core` → `:infra` → `:app-api`) | `Why`(`POT-SPEC`/`UC`/`EX`/`DES`/`ADR` ID 필수), `Scope`, `What changed`, `Blast Radius`, `Verification` |
| `refactor` | 구조만 변경, 행동 불변 | `행동 고정 핀 → 삭제(Subtraction) → 구조 변경(Reshape) → 정리` | `Target & Responsibility`, `Unit & Scope`, `Why`, `What changed & Improvement`, `Blast Radius`(`Behavior change: none` 필수), `Behavior Pin & Verification` |
| `fix` | 깨진 행동 수정 | `실패 재현 테스트(Failing Repro) → 최소 근본 원인 수정` | `Symptom & Impact`, `Root Cause`(`Fixes:` 권장), `Reproduction`, `Minimal Fix`, `Verification` |
| `perf` | 측정 기반 성능 개선 | `측정 하네스 고정 → 단일 가설 최적화` | `Workload & Metric`, `Baseline vs Post-Fix`(수치 필수), `What changed & Tradeoffs`, `Verification` |
| `docs` | 명세·설계·ADR·가이드 | `CR`/`DCR`/`ADR` 단위 원자 커밋 | `Decision / Spec Delta`, `Verification` |
| `chore`, `build`, `ci`, `test` | 인프라·빌드·훅·테스트 보강 | 검증 가능한 설정 단위 커밋 | `Why`, `Scope`, `Verification` |

리팩토링 중 버그나 새 기능을 발견하면 같은 PR에 섞지 않고 별도 이슈와 PR로 분리한다(Two Hats 원칙).

## 4. 항목별 텍스트 작성 컨벤션

- **제목.** `<type>(<scope>): <imperative subject>` 형식으로 72자 이하, 끝 마침표를 쓰지 않는다. `clean up`, `update code` 같은 모호한 표현을 금지하고 실제 심볼·기능명을 쓴다.
- **이유 (`Why`).** "더 깔끔하게", "유지보수성 향상" 같은 추상 형용사를 쓰지 않고 구체적 결함, 결합 증상, 준비 리팩토링 근거를 적는다.
- **개선 효과 (`Improvement`).** 호출 깊이, 분기 수, 쿼리 수, 의존 방향처럼 관측 가능한 변화로 적는다.
- **검증 (`Verification`).** "로컬 테스트 완료"를 금지한다. 복사해 재실행할 수 있는 명령어와 핵심 출력 결과를 코드 형식으로 적는다.
- **분량과 빈 섹션.** PR 본문은 40줄 이내 1분 브리핑으로 유지한다. 해당 없는 조건부 섹션은 `N/A`로 남기지 않고 삭제한다.

## 5. 증거 및 스크린샷 기준

시각적 진실이 필요한 경우에만 이미지·영상을 첨부하고, 복사·검색 가능한 텍스트 출력은 스크린샷으로 대체하지 않는다.

| 변경 성격 | 필수 증거 | 기준 |
| --- | --- | --- |
| UI 레이아웃·스타일 (웹·모바일) | Before / After 스크린샷 표 (압축 PNG/WebP) | 데스크톱·모바일 뷰포트와 Empty·Loading·Error·다국어 긴 문자열 상태 포함 |
| 다단계 UX·상태 전환 | 10~20초 짧은 영상 (`.mp4`/`.webm`/GIF) | 정적 캡처로 흐름을 증명할 수 없는 인터랙션 |
| 백엔드 API·도메인·DB | 재현 명령어 + 원문 출력 / `ProblemDetail` JSON / OpenAPI diff | 터미널 텍스트 출력 캡처 금지 |
| 성능 개선 (`perf`) | 전후 수치 표 + `EXPLAIN ANALYZE` | 플레임그래프 등 시각 분포가 핵심일 때만 이미지 병기 |
| 아키텍처·모듈·상태 머신 | 텍스트 기반 Mermaid 다이어그램 | PR 본문에서 직접 렌더링 |

## 6. 4계층 가드레일과 로컬 훅 실행

1. **Layer 1 (에이전트 훅):** `.codex/hooks.json`과 [AGENTS.md](AGENTS.md)가 편집 후 문서 영향 후보와 금지 행위를 안내한다.
2. **Layer 2 (로컬 Git 훅, 5초 이내):** `lefthook.yml`이 `pre-commit`(브랜치 보호, 시크릿 스캔, `docs/**`·`scripts/**` 변경 시 문서 거버넌스 5종), `commit-msg`(Conventional Commits), `pre-push`(단위 테스트)를 실행한다.
3. **Layer 3 (GitHub Actions CI):** `.github/workflows/ci.yml`이 로컬 `--no-verify` 우회 여부와 무관하게 문서 거버넌스 5종과 PR 제목·유형별 본문 규칙을 강제한다.
4. **Layer 4 (GitHub Rulesets):** `main` 직접 푸시·강제 푸시·삭제를 차단하고 선형 히스토리와 필수 CI 통과를 강제한다.

```bash
# 로컬 훅 설치 및 수동 검증
lefthook install
python3 -m unittest discover -s scripts -p "test_*.py" -v
```
