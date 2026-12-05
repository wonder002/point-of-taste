# Point of Taste 문서 진입점

제품 행동·권한·수용 기준의 정본은 [POT-SPEC](service-requirements.md) 하나다. 아래 기술 설계는 현재 읽을 경로이지만 각 `DES-*` 절의 상태가 `proposed`이면 구현 승인 상태가 아니다. 문서의 종류·활성 여부·결정 상태·근거 재검토 상태는 [목록](catalog.json)에 따로 기록한다.

| 과업·책임 | 현재 설계 | 미결 결정 |
| --- | --- | --- |
| 지점 식별·검색·등록·저장·지도 | [장소 설계](features/place/place-design.md) | 문서의 TP-D01~07, 공급자 권리 |
| 리뷰 접수·공개·콜드 분석·조회·정정 | [리뷰 설계](features/review/review-design.md) | [RP-01~14](features/review/review-cold-pipeline-decisions.md) |
| 대화·음식 발견·개인화 | [대화·발견 설계](features/discovery/discovery-design.md) | 문서의 PG-01~14 |
| 앱 서버·Python·DB·비동기 실행 경계 | [시스템 설계](platform/system-design.md) | 각 기능의 제품·운영 선택 |

[기능·여정 지도](planning/feature-map-and-journeys.md)와 [개발 순서](planning/feature-development-order.md)는 제품/구현 계획 제안이다. [방문 동선 제안](chain-aware-itinerary-planning.md)과 [식당 주인 조사](research/owner/owner-assistant-and-channel-publishing-2026.md)는 별도 설계 정본이 아니다.

공급자 기능 매핑은 [API 브리지](integrations/place-provider-bridge.md), 저장·표시·AI 이용권의 검토는 [데이터 경계](integrations/place-provider-data-boundaries.md)와 [주장 목록](knowledge/claims.json)에서 확인한다. [그림의 JSON 원본](architecture/point-of-taste.architecture.json)과 HTML은 아직 현행 설계와 재대조가 필요한 제안·생성물이다. HTML을 구현 기준으로 삼지 않는다.

문서를 바꾸는 절차는 [변경 관리](governance/document-lifecycle.md), 제품 ID·관계 운용은 [명세 하네스](governance/spec-harness-and-wiki.md), 반복 결함은 [문제 학습](governance/engineering-harness-learning.md)을 따른다. 이전 원문은 Git에서 복원하며 [제품 CR](history/CHANGELOG.md), [기술 DCR](history/design-changes/DCR-20261113-01.json), [ADR-0001](decisions/ADR-0001-git-design-snapshots.md)·[ADR-0002](decisions/ADR-0002-spring-boot-server-architecture.md)·[ADR-0003](decisions/ADR-0003-persistence-and-selective-dual-key.md), [설계 판본 목록](history/design-snapshots/POT-DESIGN-0001.json)이 변경 이유와 구성을 연결한다. [연구 자료](research/)는 시점·범위·원천을 검토한 뒤 사용한다.

```text
python3 scripts/doc_graph.py related UC-01 --depth 2
python3 scripts/doc_graph.py related DES-PLACE-03 --depth 2
python3 scripts/doc_graph.py changed
python3 scripts/doc_graph.py check
python3 scripts/check_product_spec.py
```

구조 검사는 자료의 진실성이나 공급자 권리 승인을 대신하지 않는다.
