# Point of Taste 작업 지침

## 근거와 설명

- 논리적 인과관계에 집중하고 문제를 분해해 근본 원인을 설명한다.
- 주장마다 근거의 출처·신뢰도·시점을 확인한다. 논문만 우대하지 말고 공식문서, 해당 플랫폼 운영자, 신뢰할 만한 기술·산업 자료를 목적에 맞게 평가한다.
- 자료가 충돌하면 판본·기간·대상·정의 차이를 확인하고 각각 따로 기록한다. 확인되지 않은 결론을 확정 사실로 쓰지 않는다.

## 의도 명확화 (리버스 프롬프팅)

- 오타 수정, 단순 조회, 지시가 명확한 작업은 질문 없이 바로 수행한다.
- 요청에 상위 목표(Why), 대상(Who), 완료 기준(Success), 제약 조건(Constraint) 중 하나라도 빠져 있어서 방향이 달라질 수 있다면, 계획·설계·코드 작성 전에 반드시 [interview-me](.agents/skills/interview-me/SKILL.md) 스킬을 먼저 실행한다.
- 인터뷰로 의도가 확정되면 목표(Why)와 하지 않을 것(Out of scope)을 포함한 의도 요약서를 `.local/intent/<topic>.md`에 저장하고(Git 추적 및 `doc_graph.py`의 `docs/` 목록 검사와 충돌을 피하기 위해 `docs/` 밖에 둔다), 새 세션에서 깔끔하게 구현할 수 있도록 그 자리에서 턴을 멈춘다. 제품 요구사항 의미 변경이 필요한 경우에는 이후 세션에서 `product-spec-governance` 절차(CR)로 정본에 반영한다.

## 제품 명세 하네스

- **현재 제품 정본:** [docs/service-requirements.md](docs/service-requirements.md) (`POT-SPEC`). 제품 기능·유즈케이스·수용 기준·권한·데이터 정책을 설계하거나 구현하기 전에 이 파일의 기준판과 관련 ID를 읽는다.
- **변경 이유와 이전 상태:** [docs/history/CHANGELOG.md](docs/history/CHANGELOG.md). 이전 초안은 `docs/history/2026-10-28-precanonical/`에 있으며 구현 기준이 아니다. 나머지 `docs/` 파일은 조사 근거나 구현 검토 자료로 읽는다.
- **단위·용어·관계:** 정본 10절의 ID가 해시 단위다. [운영 설명서](docs/governance/spec-harness-and-wiki.md)는 검색·영향 분석·CR 작성 절차를 설명한다. `docs/generated/spec-index.json`은 생성물이며 직접 고치지 않는다.
- 제품 명세를 바꿀 때 [제품 명세 관리 스킬](.codex/skills/product-spec-governance/SKILL.md)을 따른다. 요구사항 의미가 변하면 먼저 CR ID로 이전·새 상태, 근거, 영향 ID, 결정 이유를 남긴다. 새 세부 정책은 사용자 의도나 검증 근거 없이 `확정`으로 승격하지 않는다.
- 개발 작업에는 현재 기준판과 관련 요구사항 ID·UC-ID를 남긴다. `python3 scripts/spec_graph.py show <ID>`로 정의와 연결 단위를 읽고 `python3 scripts/check_product_spec.py`를 실행해 오래된 명세 참조, 로컬 링크, 단위·관계 해시, 변경 노트를 확인한다. 검사가 통과해도 사실관계나 정책 합의가 자동으로 검증된 것은 아니다.
- 구판을 고치거나 현재 제품 규칙을 연구 문서에만 추가하지 않는다. 정본 내용과 조사 결과가 충돌하면 조사 결과를 근거로 변경안을 만들고 CR 처리 후 정본에 반영한다.

## 기술 설계와 문제 학습

- 현재 기술 설계 진입점은 `docs/platform/system-design.md`, `docs/features/place/place-design.md`, `docs/features/review/review-design.md`, `docs/features/discovery/discovery-design.md` 네 문서다. 각 `DES-*` 절의 `decision_status`와 연결된 RP·TP·PG 미결 결정을 먼저 확인한다. 퇴역 경로는 Git 복원 자료이며 구현 기준이 아니다.
- 설계 의미가 달라지면 [문서 변경 절차](docs/governance/document-lifecycle.md)에 따라 DCR에 단위·관계 전후 지문과 이유를 기록한다. 지속적인 기술 선택은 ADR에 남기고, 설계 판본은 `POT-DESIGN-*` 목록과 주석 Git 태그로 복원한다. 첫 판본은 미결 선택지가 있는 `working_snapshot`이다.
- 기능별·플랫폼별 현재 탐색 경로는 [문서 진입점](docs/README.md)을 따른다. `docs/catalog.json`의 종류·상태와 문서 상단의 제안/미결 표시를 확인한다. 기술 제안·연구는 제품 정본을 대체하지 않으며 공급자 계약·배포 지역·모델 선택을 확정하지 않는다.
- 작업 시작 시 `python3 scripts/doc_graph.py related <코드 경로 또는 UC-ID>`로 관련 문서와 명세 단위를 찾는다. 문서·코드 변경 뒤 `python3 scripts/doc_graph.py build`, `python3 scripts/doc_graph.py check`, `python3 scripts/check_product_spec.py`를 실행한다. `docs/generated/`의 인덱스는 직접 수정하지 않는다. 새 문서를 만들면 목록에 등록하고 기존 문서와 중복되는 현재본을 퇴역시킨다.
- 기술 설계가 바뀌었으면 `python3 scripts/design_change.py check`도 실행한다. 설계 스냅샷 태그가 있으면 `python3 scripts/design_snapshot.py verify-known`으로 원문·지문·관계를 재검증한다.
- 외부 정책·API·연구 주장은 파일 수정일로 최신성을 판단하지 않는다. [핵심 주장 목록](docs/knowledge/claims.json)의 적용 범위·원천·확인일·검토 상태를 확인하고, 연결 주장의 검토 결과를 남긴다. 그래프 결과는 영향 검토 후보이며 사실·권리의 자동 승인 결과가 아니다.
- 반복 결함과 하네스 오탐·누락은 [문제 기록·규칙 학습 절차](docs/governance/engineering-harness-learning.md)에 따라 원인과 검출 지점을 남긴다. 제품 의미는 CR, 기술 구조는 ADR, 코드 형태는 언어별 정적 검사, 동작은 테스트에 반영한다.
- 현재 저장소에는 제품 앱 코드가 없다. 언어별 린터는 해당 코드가 생긴 뒤 도입한다. 문서 변경의 관계 후보 알림은 `.codex/hooks.json`, 로컬 Git 훅과 구조 검사는 `lefthook.yml`에서 관리한다.

## 기술 선택 기록 (로컬 전용)

- `.local/tech-decisions/`(진입점 `.local/tech-decisions/README.md`, 호환 인덱스 `.local/tech-decision-log.md`)는 Git 추적에서 제외된 로컬 기술 의사결정 지식베이스다. `docs/` 밖에 두어 `doc_graph.py` 문서 목록 검사와 충돌하지 않게 유지한다.
- 날짜별 작업 일지(`.local/tech-decisions/journal/YYYY-MM-DD.md`, append-only)와 주제별 정본(`.local/tech-decisions/topics/*.md`, 상호 링크) 2계층으로 관리한다.
- 매 작업마다 언어·버전·라이브러리·인프라·아키텍처·패턴을 선택하거나 변경할 때 오늘자 `journal/`과 해당 `topics/` 문서를 함께 갱신한다.
- 각 주제 항목은 기술 면접에서 설명할 수 있는 수준으로 **비교군, 선택 이유와 근거(출처·확인 시점), 기각 사유, 예상 꼬리 질문과 대응, 재검토 조건**을 포함한다.
- 지속적인 팀·저장소 수준의 기술 결정은 기존 규칙대로 `docs/decisions/ADR-*.md`에도 별도 기록한다.

## Git 워크플로와 에이전트 가드레일

- 브랜치, 리베이스, 작업 유형(`TaskType` Enum)별 커밋·PR 규약은 [CONTRIBUTING.md](CONTRIBUTING.md)를 따른다.
- `main` 직접 커밋, `git commit --no-verify`, `git push --force`를 금지한다. 이미 푸시한 개인 브랜치를 리베이스 뒤 갱신할 때는 `--force-with-lease`만 사용한다.
- 코드 변경 작업은 반드시 유형에 맞는 브랜치(`<type>/[<issue>-]<slug>`)에서 수행하고, PR을 열기 전에 `python3 scripts/check_git_conventions.py`와 저장소 단위 테스트를 통과시킨다.


