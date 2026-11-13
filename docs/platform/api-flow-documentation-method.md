# 화면·사용자 흐름·API 계약의 문서화 방법

작성일: 2026-11-01 · 상태: **기술 문서화 제안, API 경로 미확정** · 제품 정본: [POT-SPEC 0.2.0](../service-requirements.md) UC-01·08·10·11·13, F-01~04, P-01~03, T-05. 전체 기능과 교차 여정은 [기능 영역·여정 지도](../planning/feature-map-and-journeys.md), 구현 검토 자료는 [장소 식별·등록 애플리케이션 흐름](../features/place/place-entry-application-flows.md), [공급자 포트](../features/place/place-query-capabilities-and-class-design.md)를 따른다.

## 1. 설계 단위와 관계

`화면`, `사용자 과업`, `API 작업`, `서버 내부 호출`은 서로 다른 단위다. 한 화면에서 여러 API를 호출하고, 한 API를 여러 화면에서 재사용할 수 있다. 클라이언트가 지금 입력 중인 값은 API 호출 없이 바뀔 수도 있다. 따라서 **화면 이름으로 API 하나씩 생성하지 않는다.**

```text
제품 유즈케이스·BDD (왜, 어떤 결과인가)
  → 사용자 흐름·화면 이벤트 (언제 무엇을 요청하는가)
  → API 작업 ID와 계약 (클라이언트가 무엇을 보낼/받을 수 있는가)
  → 애플리케이션 서비스 (권한·판정·트랜잭션)
  → 저장소·외부 포트 (어디서 데이터를 얻고 쓰는가)
```

API 작업은 화면 조각이나 DB 테이블의 복제가 아니라 **클라이언트가 재사용할 수 있는 명확한 결과**를 단위로 정한다. 서버 내부에서 2~3개 포트를 호출해도 외부 API 작업은 하나일 수 있고, 사용자 대기·재선택·증거 제출이 끼어 있으면 하나의 과업이 여러 API 작업으로 나뉜다. Microsoft API 설계 문서는 도메인 모델과 비즈니스 제약을 API에 표현하고, 과도한 왕복 호출을 피하라고 설명한다. [Microsoft API 설계](https://learn.microsoft.com/en-us/azure/architecture/microservices/design/api-design)

## 2. 같은 화면과 과업을 나눠 보는 예

| 화면 또는 과업 | 가능한 화면 이벤트 | API 작업 ID 초안 | 서로 다른 결과/재사용 이유 |
| --- | --- | --- | --- |
| 장소 추가 검색 화면 | 이름 입력, 검색 실행, 후보 선택 | `place.suggestOwned`(선택), `place.findCandidates`, `place.resolveSelection` | 입력 중 제안과 확정 검색은 호출 조건이 다름. 선택 판정은 리뷰·저장·주인 신청에서 재사용 |
| 장소 추가 근거 화면 | 근거 입력, 제출, 나중에 상태 확인 | `place.submitIntake`, `place.getIntake` | 폼 입력 자체는 서버 요청이 아님. 제출·재조회는 다른 작업 |
| 운영자 검토 화면 | 후보 보기, 승인·보류·반려 | `place.getReviewCase`, `place.decideIntake` | 일반 사용자와 권한·상태 변경이 다름 |
| 지도 화면 | 영역 이동, 핀 선택, 저장 버튼 | `place.listMapPins`, `place.getDetail`, `savedPlace.create` | 영역 조회는 compact 다건, 핀 선택은 단건 상세, 저장은 사용자 쓰기 |
| 저장 목록 화면 | 목록 열기, 한 장소 열기 | `savedPlace.list`, `place.getDetail` | 장소 상세 작업을 지도·목록·리뷰 시작 화면에서 재사용 |

ID와 경로는 아직 확정 계약이 아니다. 특히 장소 검색의 기존 문서에는 `GET /place-candidates`, `GET /v1/place-lookup`, `GET /v1/places/search`가 모두 **초안 예시**로 남아 있다. 구현 전 `place.findCandidates`의 외부 경로·메서드·요청/응답은 **하나의 OpenAPI 계약**으로 결정하고, 다른 문서는 그 `operationId`를 참조한다. 제품 정본은 제품 행동의 기준이고, OpenAPI는 구현 시 HTTP 계약의 기준이다. 기존 연구 문서의 경로 문자열을 구현 기준으로 승격하지 않는다.

## 3. 한 유즈케이스의 연결표

아래는 UC-01에서 UC-10·11의 장소 선택까지 이어질 때의 **검토용 매핑**이다. 행은 화면 하나나 API 하나가 아니라 **사용자 행동 또는 상태 전이**다.

| 단계 | 입력 사건·전제 | API 작업 ID | 서버 책임·트랜잭션 | 결과·다음 행동 | 실패·복귀 |
| --- | --- | --- | --- | --- | --- |
| 1. 후보 탐색 | 사용자 지역·검색어 입력 | `place.findCandidates` | 자체 후보 + 권한이 있는 공급자 검색. 읽기 | 출처별 후보 | 공급자 장애면 자체 후보와 가용 상태 |
| 2. 지점 선택 | 자체 ID 또는 공급자 후보 선택 | `place.resolveSelection` | 선택 재확인·동명이점 판정. 외부 호출은 쓰기 트랜잭션 밖 | `Existing` / `Ambiguous` / `NeedsEvidence` / `ViewOnly` | 불명확하면 재선택; 다른 공급자 ID로 자동 치환하지 않음 |
| 3. 근거 제출 | `NeedsEvidence` + 직접 제공한 주장·근거 | `place.submitIntake` | 중복·권한 검사, `PlaceCandidate` 접수 커밋 | `intakeId`, 접수 상태 | 멱등 재제출; 증거 부족은 상태로 설명 |
| 4. 검토 대기 | 접수 ID가 있음 | `place.getIntake` | 본인·운영자 접근권 검사, DB 상태 조회 | 현재 상태와 허용된 다음 행동 | 접수 ID가 유효하지 않거나 권한 없으면 구분 |
| 5. 운영 판정 | 운영자가 근거 검토 | `place.decideIntake` | 승인·기존 지점 연결·보류/반려 및 이력 원자적 커밋 | 판정 상태, 승인 시 `PlaceAnchorId` | 상태 버전 충돌·권한 오류·증거 부족 처리 |
| 6. 후속 과업 | 검증된 자체 지점 ID가 있음 | `savedPlace.create` 또는 리뷰 작성 작업 | 해당 과업의 권한·중복·저장 규칙 | 저장/리뷰 결과 | 지점 상태가 바뀌면 재검사 |

**추적 링크:** 각 사용자 흐름은 `UC-ID`/`F-ID`를, 각 행은 안정적인 `operationId`를, OpenAPI 작업에는 해당 유즈케이스 링크를 남긴다. 화면 파일 또는 디자인 프레임은 관련 흐름 행을 가리킨다. API 경로가 바뀌어도 `operationId`와 제품 ID의 의미는 검토하며 유지한다. 제품 의미가 바뀌면 CR, 순수 아키텍처 선택은 ADR로 기록한다.

## 4. 무엇을 어느 문서에 남기는가

| 문서/산출물 | 담을 내용 | 정본 관계 |
| --- | --- | --- |
| `POT-SPEC` | 사용자 목표, 제품 규칙, 유즈케이스, BDD 수용 기준 | 제품 의미의 유일한 정본 |
| **흐름표**(이 문서의 3절 방식) | 행동·전제·상태 전이·API 작업 ID·실패/복귀·소유 서비스 | 작업 간 관계의 기술 설계. 한 과업당 필요한 만큼만 작성 |
| **시퀀스/동적 다이어그램** | 사용자·웹/앱·앱 서버·DB·공급자의 호출 순서와 동기/후행 경계 | 호출이 복잡하거나 장애 경계가 중요한 흐름에만 작성. C4 작성자도 동적 다이어그램을 복잡한 상호작용에 선택적으로 쓰라고 권고 |
| **상태 전이표** | `PlaceCandidate`처럼 요청 뒤에도 남는 상태, 허용 전이·권한·재시도 | 영속 업무 상태가 생길 때 작성. 검색창의 임시 입력은 제외 |
| **OpenAPI** | 확정 HTTP 경로·메서드, `operationId`, 인증, 요청/응답 스키마, 오류, 예시, 멱등성 | 앱 서버 HTTP 계약의 정본. 구현·클라이언트와 일치 검사 |
| **공급자 브리지·권리 표** | 외부 API 기능, 필드, 보관·표시·AI 사용 권한과 근거 | 내부 API 계약과 분리. 공급자 응답을 자체 데이터로 자동 승격하지 않음 |

OpenAPI는 HTTP 작업을 기계와 사람이 읽을 수 있게 기술한다. 여러 요청의 **전체 사용자 여정과 분기 이유**까지 한 파일에 밀어 넣기보다는 흐름표와 필요한 시퀀스를 연결한다. 공식 OpenAPI 명세는 작업, 매개변수, 요청/응답, 인증과 작업 간 링크를 표현할 수 있다. Microsoft는 버전 관리된 OpenAPI와 실제 동작의 일치 검증, 오류·재시도·비동기 상태 문서화를 권고한다. [OpenAPI 명세](https://spec.openapis.org/oas/latest.html), [Microsoft API 구현 가이드](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-implementation), [C4 동적 다이어그램](https://c4model.com/diagrams/dynamic)

## 5. 클라이언트와 서버의 조합 경계

1. 웹/앱이 사용자 입력·화면 전환을 관리한다. 서버가 반환한 `SelectionOutcome`이나 업무 상태에 따라 다음 화면/행동을 보여준다. 클라이언트의 화면 상태만으로 등록 승인이나 권한을 결정하지 않는다.
2. 하나의 사용자 행동에 여러 내부 데이터 소스가 필요하면 앱 서버의 유즈케이스 서비스가 조합한다. 예를 들어 `place.findCandidates`는 자체 지점 조회와 공급자 검색을 조정한다. 공급자별 자격 증명·보관권·폴백은 서버에 남는다.
3. 화면 로딩이 여러 독립 API를 호출해도 된다. 왕복 호출이 많아 지연과 중복 조합이 실제 문제로 나타나면 **화면에 필요한 읽기 모델**이나 집계 API를 만든다. 웹·앱이 서로 다른 계약을 요구할 때 BFF를 평가한다. 처음부터 모든 화면에 하나의 거대 응답을 만들지 않는다. [Microsoft API 설계](https://learn.microsoft.com/en-us/azure/architecture/microservices/design/api-design), [AWS API 조합 패턴](https://docs.aws.amazon.com/prescriptive-guidance/latest/modernization-data-persistence/api-composition.html)
4. 접수 뒤 운영 검토처럼 HTTP 요청보다 오래 걸리는 일은 **접수 상태를 영속화하고 상태 조회 경로를 제공**한다. 실제 후행 처리를 시작했을 때의 `202 Accepted`/상태 URL/재시도 계약은 구현 시 명시한다. 사람이 결정을 기다리는 `PlaceCandidate`를 자동 백그라운드 작업 완료와 동일시하지 않는다. [Microsoft 비동기 요청-응답 패턴](https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply)

## 6. 이 저장소에 적용할 최소 절차

1. 새 기능을 시작할 때 `UC-ID → 사용자 행동/상태 → operationId → 앱 서버 소유 서비스 → 저장/외부 포트` 한 줄을 먼저 쓴다.
2. 동일 `operationId`가 두 화면에서 쓰이는지, 한 화면이 어떤 작업을 호출하는지 매핑을 검토한다. 중복 API와 거대 화면 API를 모두 피하는 근거다.
3. 상태 전이·외부 장애·장기 대기가 있는 대표 흐름에만 시퀀스/상태도를 그린다. 단순 조회마다 다이어그램을 만들지 않는다.
4. 경로와 스키마를 확정하는 단계에서 **한 권위 있는 OpenAPI 계약**을 만들고 계약 테스트로 구현과 일치시킨다. 소스 파일은 도메인별로 나눌 수 있지만 중복 정의와 서로 다른 배포 계약을 만들지 않는다. 그때 기존 초안 경로를 하나로 정리하고 모든 흐름표에 `operationId`를 연결한다.
5. 제품 의미·공급자 권리·기술 구조가 바뀌면 각각 POT-SPEC CR·권리 근거·ADR을 갱신한다. 이 문서의 매핑은 제품 정본을 바꾸지 않는다.
