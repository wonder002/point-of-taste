# 장소 식별·등록의 애플리케이션 서비스 설계

작성일: 2026-11-01 · 상태: **기술 제안, 제품 정책·공급자 권한 미확정** · 제품 기준: [POT-SPEC 0.2.0](../../service-requirements.md) UC-01·08·10·11·13, F-01~04, P-01~03, T-05. 공급자별 포트는 [장소 조회 기능·클래스 설계](place-query-capabilities-and-class-design.md), 사용자 분기는 [검색·등록 상세 흐름](place-search-registration-flows.md), 미결 정책은 [기술 유즈케이스 TP-D01~07](technical-place-use-cases.md)을 따른다.

## 1. 응집성의 기준

포트는 **외부 서비스가 수행할 수 있는 기술 작업**을 표현한다. 그 위의 애플리케이션 서비스는 **사용자가 달성하려는 결과와 그때 지켜야 할 불변식**을 소유한다. 국가나 공급자별로 `KoreaPlaceService`·`ChinaPlaceService`를 만들면 `등록`, `저장`, `리뷰 대상 확정` 규칙이 여러 곳에 복제된다. 대신 하나의 장소 식별 흐름 안에서 작업별 공급자 계획만 바꾼다.

| 애플리케이션 서비스 | 응집된 책임 | 끝나는 지점 | 핵심 의존성 |
| --- | --- | --- | --- |
| `PlaceIdentificationService` | 이름·지역으로 후보를 찾고 **사용자가 고른 지점이 무엇인지** 판정 | `SelectionOutcome` 반환. 아직 공개 지점 생성·개인 저장 안 함 | 자체 후보 조회, `ProviderRouter`, 권리 게이트, 지점 대조 |
| `PlaceIntakeService` | 새로운 실제 지점의 독립 주장·근거를 받아 중복을 확인 | `PlaceCandidate` 접수와 상태 커밋 | 자체 지점/후보 조회, 후보 저장소 |
| `PlaceDecisionService` | 검토자가 후보를 기존 지점에 연결하거나 새 `PlaceAnchor`로 승인·보류·반려 | 판정·출처·지점 ID를 원자적으로 기록 | 검토 권한, 후보/지점 저장소 |
| `SavedPlaceService` | 사용자가 **승인된 대상**을 자기 목록에 저장/제거 | 사용자 저장 트랜잭션 | 사용자·대상 권한, 저장소 |
| `PlaceReadService` | 내부 ID 상세·일괄 카드·bbox 핀·반경 조회 | 권리 있는 자체 데이터의 읽기 모델 반환 | PostgreSQL/PostGIS 조회 저장소 |

이는 별도 마이크로서비스 다섯 개가 아니다. 첫 구현은 **한 Java/Kotlin 앱 서버의 애플리케이션 계층**으로 둔다. 처음 수직 절편에는 `PlaceIdentificationService`, `PlaceIntakeService`, `PlaceReadService`만 구현하고, 실제 승인·개인 저장 과업을 붙일 때 각각 `PlaceDecisionService`·`SavedPlaceService`를 추가해도 된다. 저장소도 구현체가 PostgreSQL 하나라면 인터페이스를 무조건 만들지 않는다. `ProviderRouter`는 별도 배포 서비스가 아니라 동일 프로세스의 공급자 호출 조정자다. Python LLM 서비스가 장소를 찾을 때도 앱 서버의 `PlaceIdentificationService` 또는 자체 발견 검색 도구를 호출하며 지점 등록 판정을 직접 하지 않는다.

`PlaceIdentificationService`의 지점 대조는 초기에는 내부 메서드와 읽기 저장소로 구현한다. 동명이점·이전·다중 외부 참조 규칙이 충분히 복잡해진 후에만 `IdentityResolutionPolicy`를 별도 객체로 뺀다. 공급자별 포트는 이 계층에 직접 흩뿌리지 않고 `ProviderRouter` 뒤에 둔다.

## 2. 검색과 선택은 한 과업의 두 요청

```text
입력 중: 자체 PlaceAnchor/별칭 자동완성 → 기존 지점 선택 가능
검색 실행: 식당 소재지 + 이름 → 공급자 검색(권한 통과) + 자체 후보 대조
후보 선택: 내부 지점 선택 또는 공급자 후보 선택
  ├─ 검증된 기존 지점 → 내부 PlaceAnchorId 반환
  ├─ 동명이점·이전·불명확 → 선택 재확인 / ResolutionCase
  ├─ 새 지점 + 독립 근거 제출 가능 → PlaceIntakeService로 진행
  ├─ 외부 ID 참조만 가능 → 권한이 허용한 참조 전용 행동만 제공
  └─ 보관권·근거 없음 → 이번 검색 화면/공식 앱 이동, 지속 등록 보류
```

입력 중 자체 자동완성은 호출량과 지연을 줄이는 **UX 제안**이고, 검색 실행에서는 공급자 후보와 자체 후보를 출처별로 보여준다. 어느 후보를 먼저 배치할지와 공급자를 자동 호출할지는 검증할 수 있는 화면 정책으로 남긴다. 이 두 단계를 `내부 후보가 없으면 무조건 외부 검색` 같은 하나의 영구 규칙으로 고정하지 않는다.

`SelectedPlace`는 `Owned(PlaceAnchorId)`와 `External(ProviderKey, 공급자 ID가 있으면 해당 ID, 요청 범위의 선택 참조)`의 합타입으로 받는다. 클라이언트가 다시 보낸 상호·주소·좌표는 지점 주장으로 신뢰하지 않는다. Google/Amap처럼 ID 상세가 가능한 공급자는 서버가 현재 지점을 재확인할 수 있지만, 네이버 공개 검색처럼 ID가 없는 경우에는 외부 후보 선택 자체가 영속 지점 식별자가 되지 않는다. 공급자 원본 전체를 서버 세션에 장기간 보관하는 방식도 권리 확인 없이 도입하지 않는다.

`SelectionOutcome`은 아래처럼 유즈케이스에 필요한 결과만 표현한다. `view_only`와 `reference_only`의 실제 사용 가능 범위는 공급자 계약 및 P-01~03 결정 전에는 활성화하지 않는다.

```kotlin
sealed interface SelectionOutcome {
    data class Existing(val placeId: PlaceAnchorId) : SelectionOutcome
    data class Ambiguous(val choices: List<PlaceAnchorId>) : SelectionOutcome
    data class NeedsEvidence(val possibleDuplicates: List<PlaceAnchorId>) : SelectionOutcome
    data class ReferenceOnly(val provider: ProviderKey) : SelectionOutcome
    data object ViewOnly : SelectionOutcome
}
```

`Existing`은 사용자가 **자체 지점**을 골랐거나, 이미 검토된 `ExternalReference`가 동일 외부 ID를 해당 자체 지점에 연결하는 경우처럼 지점 일치 근거가 있을 때만 반환한다. 이름·좌표가 비슷하다는 점수만으로 `Existing`을 만들지 않는다. 외부 재조회는 DB 쓰기 트랜잭션 밖에서 수행하고, 그 뒤에도 등록·저장 권한을 다시 판정한다.

### 같은 지역에서도 과업별로 다른 경로

| 과업 | 라우팅 예시 | 상위 서비스가 소비하는 결과 |
| --- | --- | --- |
| 한국 식당을 이름으로 찾아 등록하려 함 | 자체 후보 + NAVER 이름 검색; 허용된 장애에 Kakao 검색 폴백 | `PlaceIdentificationService`의 출처별 후보 |
| 한국 지도에서 주변의 **새 외부 후보**를 명시적으로 찾음 | 권한 확인 후 Kakao의 반경/영역 검색 가능 | 기존 자체 지점과 다른 임시 후보 목록 |
| 한국에서 저장한 지점을 다시 엶 | 내부 `PlaceAnchorId`로 PostgreSQL 조회 | `PlaceReadService`의 자체 상세. 외부 정보는 허용된 참조가 있을 때만 보조 확인 |
| 중국에서 사용자가 고른 POI ID를 확인함 | 해당 ID의 Amap 상세 포트, 권한 게이트 | `PlaceIdentificationService`의 선택 재확인 |
| 어느 국가든 지도 핀을 불러옴 | 내부 PostGIS bbox 조회 | `PlaceReadService`의 `MapPinCompact[]` |

이 표는 기술 경로 제안이다. Kakao의 상용 검색·표시, Amap ID 보관 등 공급자별 권한이 미확인인 작업은 활성화 전까지 닫아 둔다. `ProviderRouter`의 키는 `국가 + 작업 + 화면/목적`이며, 유즈케이스 서비스가 `if (country == KR)`로 공급자 HTTP 클라이언트를 직접 고르지 않는다.

## 3. 유즈케이스별 실제 분기

| 사례 | `PlaceIdentificationService`의 동기 결과 | 다음 서비스와 쓰기 | 사용자에게 보이는 상태 |
| --- | --- | --- | --- |
| **A. 자체 지점이 정확히 존재** | `Existing(placeId)` | 리뷰 작성이면 해당 ID로, 개인 저장이면 `SavedPlaceService`로 | 바로 선택·이동 가능 |
| **B. 외부 검색에서 지점을 찾았고 기존 지점과 일치가 확인됨** | `Existing(placeId)`; 허용된 외부 ID 연결은 별도 판정 | 동일 지점에 붙임. 외부 참조 연결은 권리·판정 근거 기록 | 기존 지점과 공급자 출처 구분 |
| **C. 같은 상호의 여러 지점 또는 이전 의심** | `Ambiguous(choices)` | 자동 연결·리뷰 이관 없음. 필요하면 `ResolutionCase` 접수 | 주소·지점 특징을 비교해 재선택 |
| **D. 외부 후보는 있으나 자체 지점은 없음** | `NeedsEvidence` | 사용자가 직접 확인한 상호·주소/방문·주인 근거를 `PlaceIntakeService`에 제출 | `PlaceCandidate` 접수 후 검토 상태 표시 |
| **E. 네이버 검색 후보처럼 안정 ID가 없음** | 기존 자체 지점과 확인 가능하면 A/B, 아니면 D 또는 `ViewOnly` | 네이버 링크·좌표로 가짜 ID 생성 안 함 | 직접 근거 제출 또는 공식 지도 이동 |
| **F. Google/Amap ID는 있으나 보관권·독립 근거가 부족** | 권한에 따라 `ReferenceOnly` 또는 `ViewOnly` | 공개 지점·리뷰 대상 자동 생성 안 함. ID 보관권 미확인이면 지속 저장 차단 | 가능한 행동과 제한 이유 설명 |
| **G. 공급자 장애** | 자체 후보는 계속 반환. 조건부 폴백은 검색에서만 수행 | 선택된 다른 공급자의 ID로 자동 치환 안 함 | 외부 확인 불가/다른 공급자 출처 표시 |
| **H. 주인이라고 주장하며 새 식당 신청** | D와 같은 지점 후보 식별 | `PlaceIntakeService`의 지점 신청과 UC-11의 **관리 권한 증명·승인**은 별도 판정 | 지점 등록과 주인 권한 상태를 각각 표시 |

리뷰를 쓰려는 사용자가 D 상태에 도달했을 때 리뷰 초안을 어느 범위까지 보관할지, `ReferenceOnly`에 개인 저장을 허용할지는 아직 제품 결정이 필요하다. 기술 설계가 이를 `확정`으로 만들지 않는다.

## 4. 클래스 관계: 기능 서비스가 포트를 조합한다

```mermaid
classDiagram
direction LR
class PlaceIdentificationService {
  +findCandidates(command) CandidateResults
  +resolveSelection(command) SelectionOutcome
}
class PlaceIntakeService {
  +submitEvidence(command) IntakeReceipt
}
class PlaceDecisionService {
  +decide(command) DecisionReceipt
}
class SavedPlaceService {
  +save(command) SavedPlaceId
}
class PlaceReadService {
  +getById(id) PlaceDetail
  +getCards(ids) PlaceCard[]
  +getPins(viewport) MapPinCompact[]
}
class ProviderRouter {
  +searchName(region, query)
  +getById(providerId)
}
class PlaceLookupRepository {
  +findNames(region, query)
  +findPossibleDuplicates(evidence)
}
class PlaceCommandRepository {
  +insertCandidate(candidate)
  +commitDecision(decision)
}
class PlaceReadRepository {
  +findById(id)
  +findCards(ids)
  +findPins(viewport)
}
class SavedPlaceRepository {
  +upsert(userId, target)
}
class PlaceSearchPort {
  <<interface>>
  +searchName(query)
}
class PlaceByIdPort {
  <<interface>>
  +getById(providerId)
}
PlaceIdentificationService --> PlaceLookupRepository : 자체 후보·대조
PlaceIdentificationService --> ProviderRouter : 외부 후보·재확인
ProviderRouter --> PlaceSearchPort : 이름 검색
ProviderRouter --> PlaceByIdPort : 가능한 공급자만
PlaceIntakeService --> PlaceLookupRepository : 중복 확인
PlaceIntakeService --> PlaceCommandRepository : 후보 접수
PlaceDecisionService --> PlaceCommandRepository : 승인·이력 커밋
SavedPlaceService --> SavedPlaceRepository : 개인 저장
PlaceReadService --> PlaceReadRepository : 상세·카드·핀
```

이 그림은 **의존성 방향**이다. `PlaceIntakeService`가 공급자 어댑터를 직접 호출하지 않는 이유는 지점 주장의 근거와 중복 검토가 공급자 종류에 따라 달라지면 안 되기 때문이다. 신규 지점 등록에 외부 참조를 추가할 때도 공급자 필드 자체를 `PlaceClaim`으로 복사하지 않는다. `PlaceDecisionService`는 운영자 판정 및 원자적 DB 커밋을 맡고, 검색 색인·지도 파생물 갱신은 커밋 뒤의 별도 작업으로 둔다. 트리거·큐는 아직 결정하지 않는다.

## 5. 동기 경계와 실패 범위

| 요청 | 동기 완료 조건 | 장애가 격리되어야 하는 범위 |
| --- | --- | --- |
| 후보 검색 | 자체/허용된 외부 후보와 출처·가용 상태 반환 | 공급자 실패가 자체 검색 실패로 번지지 않음 |
| 후보 선택 | 현재 참조 확인, 자체 지점 대조, `SelectionOutcome` 반환 | 선택 이후 다른 공급자로 자동 갈아타지 않음 |
| 새 지점 신청 | 제출자가 직접 제공한 근거·중복 후보·접수 상태 DB 커밋 | 운영 승인·검색 색인 반영은 기다리지 않음 |
| 운영 판정 | 권한·근거 확인, 채택 주장·지점 ID·결정 이력 원자적 커밋 | 색인 작업 실패가 승인 기록을 지우지 않음 |
| 개인 저장 | 대상의 허용 상태·사용자 권한 확인, 멱등 저장 커밋 | 외부 상세 장애가 기존 자체 지점 저장을 막지 않음 |
| 상세·지도 조회 | 자체 DB 조회 및 표시 권한 반영 | 외부 최신 정보가 실패해도 자체 정보의 출처·현재성은 유지 |

## 6. 검토용 BDD 예시

```gherkin
Scenario: 기존 지점에 리뷰를 붙이려는 경우
  Given 같은 이름의 다른 지점이 별도로 등록되어 있고
  When 사용자가 정확한 자체 지점을 선택하면
  Then 시스템은 선택한 PlaceAnchorId를 반환한다
  And 다른 지점의 리뷰를 자동으로 연결하지 않는다

Scenario: 외부 검색에서만 발견한 지점을 등록하려는 경우
  Given 자체 원장에 확인된 지점이 없고
  When 사용자가 공급자 후보를 고른 뒤 독립된 지점 근거를 제출하면
  Then 시스템은 PlaceCandidate 접수 상태를 반환한다
  And 공급자 검색값만으로 공개 PlaceAnchor를 만들지 않는다

Scenario: 공급자 ID가 없는 후보를 선택한 경우
  Given 네이버 공개 지역 검색 결과를 보고 있고
  When 사용자가 후보를 선택하면
  Then 시스템은 링크나 좌표에서 가짜 장소 ID를 만들지 않는다
  And 자체 지점 확인 또는 독립 근거 제출 경로를 제공한다
```

이 예시는 기술 분기 검토용이다. 제품 정본에 새로운 확정 수용 기준을 추가하지 않는다. 화면 순서, 직접 제보에 필요한 최소 근거, 등록 검토자, 참조 전용 저장 범위는 [TP-D01~03](technical-place-use-cases.md)과 POT-SPEC의 관련 미결 항목에서 결정해야 한다.

## 7. 여러 API로 이루어진 사용자 흐름을 관리하는 방법

회원가입·온보딩·장소 추가의 공통점은 **하나의 사용자 목표가 여러 요청과 사용자 대기 시간을 가로지른다**는 것이다. 그러나 모든 단계가 하나의 서버 트랜잭션이거나 하나의 큐 작업이어야 한다는 뜻은 아니다. 아래 세 상태를 분리한다.

| 상태 | 소유자 | 장소 추가 예시 | 영속화 기준 |
| --- | --- | --- | --- |
| 화면 진행·미제출 입력 | 웹/앱 UI | 검색어, 열어 본 후보, 폼의 현재 페이지 | 새로고침·기기 변경 후 복원이 필요하다는 요구가 생기기 전에는 서버 워크플로 행을 만들지 않음 |
| 완료된 서버 사실 | 앱 서버 + PostgreSQL | 접수된 `PlaceCandidate`, 검토 판정, 승인된 `PlaceAnchor` | 요청별 검증과 DB 커밋으로 저장. 서버가 정본 |
| 후행 파생 상태 | 앱 서버의 작업 처리 | 승인 이후 검색 색인·지도 파생물 반영 | 실패 복구와 재처리가 필요할 때 작업 기록·트리거를 별도 설계 |

### 장소 추가의 요청 연결 예시

```mermaid
sequenceDiagram
  actor U as 웹·앱 사용자
  actor R as 운영 검토자
  participant A as 앱 서버 API
  participant I as PlaceIdentificationService
  participant T as PlaceIntakeService
  participant D as PlaceDecisionService
  participant DB as PostgreSQL
  U->>A: 후보 검색(이름·지역)
  A->>I: findCandidates
  I-->>A: 자체 지점·외부 후보, 출처
  A-->>U: 출처별 후보
  U->>A: 한 후보 선택
  A->>I: resolveSelection
  I-->>A: Existing / Ambiguous / NeedsEvidence / ViewOnly
  A-->>U: 선택 판정과 다음 행동
  alt Existing
    U->>A: 이후 리뷰·저장 과업에 내부 지점 ID 사용
  else NeedsEvidence
    U->>A: 독립 근거와 등록 신청 제출
    A->>T: submitEvidence
    T->>DB: 후보·근거·접수 상태 커밋
    T-->>A: intakeId, 검토 상태
    A-->>U: 접수 ID와 현재 상태
    Note over U,D: 사용자가 앱을 닫아도 접수 상태는 남음
    R->>A: 후보 승인·보류·반려
    A->>D: decide
    D->>DB: 검토 판정·출처·지점 ID 원자적 커밋
    U->>A: intakeId로 현재 상태 조회
    A->>DB: 접수 상태·다음 행동 조회
    DB-->>A: 현재 상태
    A-->>U: 현재 상태와 nextActions
  end
```

구현 시에는 `GET /place-intakes/{intakeId}` 같은 상태 조회 API가 접수 상태와 `nextActions`를 반환하도록 제안한다. `nextActions`는 `추가 증거 제출`, `기존 지점 선택`, `검토 결과 확인`처럼 서버 판정에서 나오며, 웹과 앱에 서로 다른 판정 로직을 복제하지 않는다. API 경로와 상태 이름은 구현 전 계약으로 정한다.

**진행 ID의 수명:** 후보 검색의 `requestId`는 요청 관측/짧은 선택 맥락용이고, `intakeId`는 제출 뒤에도 남는 업무 ID다. `PlaceAnchorId`는 승인된 실제 지점 ID다. 세 값을 하나의 `flowId`로 대체하지 않는다. 앱을 닫았다가 돌아와야 하는 것은 `intakeId`로 조회한다. 검색 중 화면 복원을 위한 서버 측 임시 draft는 요구가 확인된 후 도입한다.

**트랜잭션의 길이:** 검색·선택·외부 API 호출과 사용자 입력 대기 사이에 DB 트랜잭션을 열어 두지 않는다. `PlaceIntakeService.submitEvidence()`와 `PlaceDecisionService.decide()`는 각각 자기 DB 변경만 원자적으로 커밋한다. 중복 제출에는 멱등 키를, 운영 판정에는 현재 상태/버전 검사와 권한·감사 기록을 둔다. 여러 API의 순서를 화면이 안내하되, 서버는 각 요청의 전제 조건을 다시 확인한다. [Spring 선언적 트랜잭션 문서](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative.html)

**오래 걸리는 흐름:** 제출 후 사람의 승인, 외부 게시, 재시도·보상, 여러 독립 시스템의 원자성 문제가 실제로 생기면 상태 기반 프로세스 관리나 워크플로 엔진을 평가한다. AWS는 사람의 승인 동안 멈추는 상태 기계 예시를 제공하고, Microsoft의 Saga 문서는 독립 서비스의 로컬 트랜잭션을 조정하는 상황을 다룬다. 현재 한 앱 서버와 PostgreSQL 안에서 처리할 장소 신청에 이를 기본 전제로 두지 않는다. [AWS 사람 승인 워크플로](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-human-approval.html), [Microsoft Saga 패턴](https://learn.microsoft.com/en-us/azure/architecture/patterns/saga)
