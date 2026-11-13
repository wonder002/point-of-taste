# Point of Taste 문서 진입점

이 목록은 **현재 문서를 찾는 경로**다. 제품 규칙의 유일한 정본은 [POT-SPEC](service-requirements.md)이다. 기능별 설계와 연구가 더 최근에 수정되었더라도 정본을 대체하지 않는다. 모든 파일의 종류·상태·소유 역할은 [문서 목록](catalog.json)에 기록하며 [문서 그래프](generated/doc-graph.json)는 재생성한다.

## 세로축: 사용자 기능·여정

| 기능 | 현재 읽을 문서 | 상태 |
| --- | --- | --- |
| 전체 기능과 선행 순서 | [기능·여정 지도](planning/feature-map-and-journeys.md), [개발 순서](planning/feature-development-order.md) | 제안 |
| 장소 찾기·등록 | [기술 유즈케이스](features/place/technical-place-use-cases.md) → [사용자 흐름](features/place/place-search-registration-flows.md) → [애플리케이션 흐름](features/place/place-entry-application-flows.md) | 제안. 선택지·포트·폴백도 같은 폴더에 보존 |
| 리뷰 읽기·쓰기 | [리뷰 경계](features/review/review-pipeline-architecture.md), [콜드 분석 결정 목록](features/review/review-cold-pipeline-decisions.md) | 공개·트리거 미결 |
| 대화·추천·개인화 | [대화 런타임](platform/agentic-conversation-runtime.md), [개인화 결정 목록](features/discovery/personalization-and-graph-decisions.md) | 제안 |
| 여행 동선·방문 | [지점 방문 이유·동선](chain-aware-itinerary-planning.md) | 제안. 정본에서 이 경로를 참조하므로 위치 유지 |
| 식당 주인 | [POT-SPEC UC-11~13](service-requirements.md), [주인 보조 조사](research/owner/owner-assistant-and-channel-publishing-2026.md) | 제품 방향과 조사 분리 |

## 가로축: 공유 경계

| 관점 | 문서 |
| --- | --- |
| 앱 서버·LLM·DB | [기술 아키텍처](platform/technical-architecture-2026.md), [UC 런타임](platform/use-case-runtime-flows.md) |
| 비동기와 리뷰 콜드 분석 | [작업·트리거 설계](platform/async-jobs-and-triggers.md), [RP 결정 목록](features/review/review-cold-pipeline-decisions.md) |
| 외부 장소 공급자·권리 | [API 브리지](integrations/place-provider-bridge.md), [데이터 경계](integrations/place-provider-data-boundaries.md) |
| API 문서화 | [화면·흐름·작업 ID의 관계](platform/api-flow-documentation-method.md) |
| 변경 관리 | [명세 하네스](governance/spec-harness-and-wiki.md), [문제 학습](governance/engineering-harness-learning.md), [제품 변경 이력](history/CHANGELOG.md) |
| 조사 근거 | [research/](research/)의 국가·주제별 자료. 각 주장의 시점과 적용 범위를 확인 |

## 내용 최신성과 문서 변경

파일 수정일은 내용 검증일이 아니다. [핵심 주장 목록](knowledge/claims.json)은 출처·적용 범위·확인일·재검토 조건을 분리한다. 현재 등록된 세 주장은 **시범 목록**이며 전체 연구의 최신성을 보증하지 않는다. 명시적으로 검토하지 않은 공급자 권리를 확정으로 취급하지 않는다.

```text
python3 scripts/doc_graph.py search place
python3 scripts/doc_graph.py search Amap
python3 scripts/doc_graph.py related UC-01 --depth 2
python3 scripts/doc_graph.py related scripts/spec_graph.py
python3 scripts/doc_graph.py changed
python3 scripts/doc_graph.py check
```

문서 추가·이동·수정 시 [운영 설명서](governance/spec-harness-and-wiki.md)의 정본/근거 구분을 적용한다. `python3 scripts/doc_graph.py build`로 파생 그래프를 갱신하고, `python3 scripts/check_product_spec.py`와 `python3 scripts/doc_graph.py check`를 실행한다. 로컬 훅은 검토 대상을 알리고 커밋 검사는 구조 오류를 잡는다. **내용의 참·거짓과 권리 허용은 담당자의 판정**이 필요하다.

## 이관 현황

2026-11-02에 60개 기존 파일을 모두 목록에 올렸다. 제품 정본·변경 이력은 원래 위치에 두고 설계·연구 문서를 기능과 관점별로 이동했다. 이전에 Git에 없던 파일이 다수 있으므로 이관 전 상태를 Git만으로 복원할 수 있다고 가정하지 않는다. `history/`는 구현 기준에서 제외한다. 다이어그램의 JSON 원본과 HTML·PNG 출력물은 별도 상태로 표시한다.
