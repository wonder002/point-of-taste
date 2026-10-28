# Point of Taste 작업 지침

## 근거와 설명

- 논리적 인과관계에 집중하고 문제를 분해해 근본 원인을 설명한다.
- 주장마다 근거의 출처·신뢰도·시점을 확인한다. 논문만 우대하지 말고 공식문서, 해당 플랫폼 운영자, 신뢰할 만한 기술·산업 자료를 목적에 맞게 평가한다.
- 자료가 충돌하면 판본·기간·대상·정의 차이를 확인하고 각각 따로 기록한다. 확인되지 않은 결론을 확정 사실로 쓰지 않는다.

## 제품 명세 하네스

- **현재 제품 정본:** [docs/service-requirements.md](docs/service-requirements.md) (`POT-SPEC`). 제품 기능·유즈케이스·수용 기준·권한·데이터 정책을 설계하거나 구현하기 전에 이 파일의 기준판과 관련 ID를 읽는다.
- **변경 이유와 이전 상태:** [docs/history/CHANGELOG.md](docs/history/CHANGELOG.md). 이전 초안은 `docs/history/2026-10-28-precanonical/`에 있으며 구현 기준이 아니다. 나머지 `docs/` 파일은 조사 근거나 구현 검토 자료로 읽는다.
- **단위·용어·관계:** 정본 10절의 ID가 해시 단위다. [운영 설명서](docs/spec-harness-and-wiki.md)는 검색·영향 분석·CR 작성 절차를 설명한다. `docs/generated/spec-index.json`은 생성물이며 직접 고치지 않는다.
- 제품 명세를 바꿀 때 [제품 명세 관리 스킬](.codex/skills/product-spec-governance/SKILL.md)을 따른다. 요구사항 의미가 변하면 먼저 CR ID로 이전·새 상태, 근거, 영향 ID, 결정 이유를 남긴다. 새 세부 정책은 사용자 의도나 검증 근거 없이 `확정`으로 승격하지 않는다.
- 개발 작업에는 현재 기준판과 관련 요구사항 ID·UC-ID를 남긴다. `python3 scripts/spec_graph.py show <ID>`로 정의와 연결 단위를 읽고 `python3 scripts/check_product_spec.py`를 실행해 오래된 명세 참조, 로컬 링크, 단위·관계 해시, 변경 노트를 확인한다. 검사가 통과해도 사실관계나 정책 합의가 자동으로 검증된 것은 아니다.
- 구판을 고치거나 현재 제품 규칙을 연구 문서에만 추가하지 않는다. 정본 내용과 조사 결과가 충돌하면 조사 결과를 근거로 변경안을 만들고 CR 처리 후 정본에 반영한다.
