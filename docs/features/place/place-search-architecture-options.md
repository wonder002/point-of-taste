# 장소 검색·등록의 세 가지 아키텍처 선택지

작성일: 2026-11-01 · 상태: **기술 선택 전 비교안** · 제품 기준: [POT-SPEC 0.2.0](../../service-requirements.md) UC-01·02·08·10·11·13, F-01~04·07, P-01~03, T-05. 실제 사용자 흐름은 [한국·글로벌·중국 상세 설계](place-search-registration-flows.md), 공급자 필드는 [API 브리지](../../integrations/place-provider-bridge.md)를 따른다.

이 문서에서 `registry`는 세 가지 뜻을 구분한다. **Place Registry**는 리뷰·메뉴·주인 권한이 붙는 자체 `PlaceAnchor` 원장(PostgreSQL)이고, **Provider Registry**는 구현된 어댑터를 찾는 코드 구성 요소이며, **Capability/Entitlement Registry**는 공급자의 기술 기능과 계약상 사용권을 판정하는 버전별 목록이다. 서비스 디스커버리용 네트워크 Service Registry를 이 단계에 도입한다는 뜻은 아니다.

## 1. 세 안이 공유하는 불변식

1. `PlaceAnchor`의 내부 ID는 공급자 ID와 다르다. `Google place_id`나 `Amap POI id`는 허용될 때만 `ExternalReference`로 연결한다. NAVER API HUB 지역 검색 공개 응답에는 장소 ID가 없다. [공급자 API 브리지](../../integrations/place-provider-bridge.md)
2. 검색 결과의 이름·주소·좌표를 자동으로 자체 지점 주장이나 지도 핀으로 영속화하지 않는다. 권한, 출처, 보관 기간을 필드와 목적별로 검사한다. T-05.
3. `find-known-place`는 공급자 후보를 지점 선택에 쓰고, `discover-by-taste`는 자체 리뷰·메뉴·주장을 조건 검색에 쓴다. 서로 같은 `PlaceAnchor`로 귀착하되 외부 순위를 자체 추천 점수로 자동 합산하지 않는다.
4. 클라이언트는 Java/Kotlin 앱 서버만 호출한다. Python LLM 서비스는 권한 검사된 자체 근거만 기본 입력으로 받으며 지점 일치를 확정하지 않는다.
5. 검색/선택/저장 접수는 사용자 응답 경로에서 처리한다. 지점 증거 검토·매핑 분쟁·ID 갱신은 후행 가능하지만 큐 사용은 아직 결정하지 않는다.

### 공통 포트: 없는 기능은 메서드로 가장하지 않는다

```kotlin
interface PlaceSearchPort {
    val provider: ProviderKey
    fun search(request: ProviderSearchRequest): ProviderSearchResult
}

interface PlaceAutocompletePort {
    val provider: ProviderKey
    fun suggest(request: ProviderSuggestRequest): ProviderSuggestResult
}

interface PlaceByIdPort {
    val provider: ProviderKey
    fun getById(id: String, fields: Set<ProviderField>): ProviderDetailResult
}

interface ProviderUsePolicy {
    fun decide(provider: ProviderKey, product: String, action: UseAction,
               region: SearchRegion, surface: DisplaySurface): UseDecision
}
```

`NaverLocalAdapter`는 `PlaceSearchPort`만 구현한다. `GooglePlacesAdapter`는 검색·자동완성·ID 조회 포트를, `AmapChinaAdapter`는 권한이 확보된 범위의 포트를 구현한다. 인터페이스의 *기술적 구현 가능*과 `ProviderUsePolicy`의 *실제 사용 허가*는 독립이다. Spring은 같은 타입의 빈들을 `List` 또는 `Map<String, T>`로 주입할 수 있지만, 공급자 이름/우선순위/권한은 빈 이름에 암묵적으로 맡기지 않고 명시적 키로 검증한다. [Spring 의존성 주입 문서](https://docs.spring.io/spring-framework/reference/core/beans/annotation-config/autowired.html)

## 2. 안 A — 지역별 Strategy + Adapter

### 구조

```text
PlaceLookupService
  └─ RegionStrategySelector (KR / GLOBAL / CN_MAINLAND)
       ├─ KR: NaverLocalAdapter
       ├─ GLOBAL: GooglePlacesAdapter
       └─ CN_MAINLAND: AmapChinaAdapter
  └─ ProviderUsePolicy (코드에 선언된 권리 게이트)
  └─ PlaceRegistry (자체 지점·주장·외부 참조)
```

라우터는 식당 소재지에서 한 기본 공급자를 고른다. 앱 서버는 동시에 자체 `PlaceRegistry`를 조회하고, 공급자 후보와 자체 후보를 출처별로 응답한다. 공급자 검색 결과를 선택하면 `PlaceByIdPort`가 있는 공급자만 ID를 재조회한다. NAVER 후보는 독립 자료의 기존 지점과 대조하거나 신규 지점 근거 제출로 간다. Amap ID 보관권이 없으면 영구 링크를 만들지 않는다. 등록·저장 트랜잭션은 세 공급자 모두 같은 앱 서버 도메인 서비스에서 처리한다.

**장점:** 구현량·호출 수·지연 경로가 작고, 실패 원인을 특정하기 쉽다. 한 지역·한 공급자에 대한 계약 테스트를 빠르게 만들 수 있다. 공급자 응답을 잘못 섞을 위험도 비교적 작다.

**단점:** 공급자별 계약·기능 차이가 `when(region)`과 서비스 조건문에 흩어지기 쉽다. 대체 공급자, 계약 판본, 국가별 롤아웃을 추가할수록 조건문이 늘어난다. 설정 변경에 재배포가 필요하며 어떤 권리 근거로 호출·저장했는지 감사하기 어렵다.

**적합:** 초기 한두 지역의 수직 절편, 공급자·계약이 고정되어 있고 호출 정책이 단순할 때.

## 3. 안 B — Capability/Entitlement Registry + Adapter Router

### 구조

```text
PlaceLookupService
  ├─ ProviderRouter
  │    ├─ CapabilityRegistry: search / suggest / byId / country / locale / limits
  │    ├─ EntitlementRegistry: display / retainId / cacheField / AI / mapSurface
  │    └─ ProviderHealth: enabled / outage / quota
  ├─ ProviderAdapterRegistry: Google / Naver / Amap 구현
  └─ PlaceRegistry + RegistrationService + SavedPlaceService
```

기술 능력, 계약상 사용권, 현재 운영 가능 상태를 **서로 다른 차원**으로 관리한다. 라우터는 `region + purpose + surface + required_capability`에 대해 후보 공급자를 고르되, `EntitlementRegistry`가 `allowed`이고 해당 기능을 구현한 경우에만 실행한다. `unknown`은 기본적으로 실행/저장을 막는다. 예를 들어 `KR + identify`는 NAVER 검색이 가능하나 `byId=false`; `GLOBAL + retainId`는 Google ID 저장 허용으로 기록하되 `directory_product_use=unverified`; `CN_MAINLAND + retainId`는 Amap 계약 전 `unknown`이다. 기술 가능 여부를 권한으로 승격하지 않는다.

레지스트리 항목 예시(값은 **설계 상태**, 실제 계약 확정이 아님):

```yaml
provider: amap
product: china_poi_2
region: CN_MAINLAND
technical: {search: true, suggest: true, get_by_id: true}
entitlements:
  display_current_result: review_required
  retain_place_id: unknown
  use_for_llm: unknown
evidence: https://lbs.amap.com/pages/terms
status: proposal
```

처음에는 **버전이 붙은 읽기 전용 설정 파일**로 시작하고, 계약·배포 국가·상품이 늘어 운영자가 권리 판본을 자주 바꾸게 될 때 PostgreSQL 관리 테이블로 옮기는 안이다. 어느 단계든 설정 변경은 리뷰와 배포 승인 대상이며, 지난 판본과 적용 기간을 보존한다. 어댑터 구현 자체는 Spring 빈/코드에 두고, 레지스트리 JSON/YAML이 임의 URL이나 스크립트를 실행하게 만들지 않는다.

**장점:** 세 공급자의 비대칭 기능과 권리 상태를 정확히 표현한다. 새 국가·보조 공급자·계약 변경의 영향 범위를 한 곳에서 찾고, 사용자에게 `view_only`, `id_linkable` 같은 실제 가능한 행동을 반환하기 쉽다. 권리 근거와 호출 판본을 감사할 수 있다.

**단점:** 레지스트리 스키마, 검증기, 정책 테스트, 변경 승인 절차가 필요하다. 잘못된 설정은 여러 지역을 동시에 막거나 과도하게 열 수 있다. 코드에 기능이 없는데 설정에 `true`인 불일치를 시작 시 검사해야 한다. 런타임 DB 설정까지 너무 일찍 도입하면 운영 표면만 커진다.

**적합:** 한국·글로벌·중국을 하나의 제품에서 운영하되 공급자 기능과 계약이 다르고, 앞으로 권한·지역을 확장할 계획일 때. **현 단계 권장안.**

## 4. 안 C — Federated Search Planner + Identity Resolution Workflow

### 구조

```text
User query
  └─ QueryPlanner (목적·지역·표시권한에 따른 조회 계획)
       ├─ PlaceRegistry search
       ├─ Provider A search
       └─ Provider B search (허가된 경우만)
  └─ Source-separated ResultComposer
  └─ IdentityResolutionWorkflow
       ├─ 후보 선택·교차공급자 대조
       ├─ 증거/중복/이전 검토
       └─ 내부 지점 연결·등록 승인
```

예를 들어 한국에서 NAVER 결과와 Google 결과를 동시에 조회해 **각 공급자의 별도 후보 섹션**에 표시할 수 있다. 후보의 자동 병합은 하지 않으며, 같은 지점인지에 대한 대조는 *권리 있는 독립 자료와 사용자/운영자 확인*을 거친다. 등록의 장기 상태(`selected → evidence_pending → review_pending → linked/created/rejected/disputed`)를 워크플로로 명시한다. 검색의 동기 fan-out과 등록의 후행 검토는 서로 다른 실행 경로다. Google 콘텐츠를 다른 지도나 다른 공급자 결과와 결합하는 표시 방식은 계약 검토를 통과한 구성에서만 사용한다. [Google Places 표시 정책](https://developers.google.com/maps/documentation/places/web-service/policies)

**장점:** 한 공급자의 누락·장애를 다른 공급자로 보완할 수 있다. 국가별 언어·지점 커버리지와 교차공급자 식별 품질을 평가하기 좋다. 검토 상태가 많아져도 지점 연결·등록 결정을 추적하기 쉽다.

**단점:** 외부 호출 비용·지연·쿼터와 중복 후보가 늘어난다. 서로 다른 결과를 한 화면에 놓는 것 자체가 공급자 표시 정책과 충돌할 수 있다. 자동 대조가 부정확하면 리뷰가 잘못된 지점에 붙는 위험이 커진다. 워크플로 상태/재시도/보상과 운영 도구까지 필요하다. 단일 공급자 검증 전에는 비용 대비 효익을 확인할 수 없다.

**적합:** 실제 표본에서 단일 공급자의 누락·오연결이 크고, 두 공급자의 병행 표시·재사용 권한과 운영 예산을 확보했을 때.

## 5. 비교와 선택

| 기준 | A 지역 Strategy | B 기능·권한 Registry | C 연합 검색·검토 Workflow |
| --- | --- | --- | --- |
| 검색 호출 | 지역당 기본 1개 공급자 | 정책이 고른 1개, 허용된 대안 | 복수 공급자 동시 가능 |
| NAVER `getById` 없음 | 분기 코드에서 처리 | `get_by_id=false`로 명시 | 교차공급자 대조 가능하나 자동 ID 생성 불가 |
| Amap ID 보관권 미결 | 조건문/플래그로 차단 | `retain_place_id=unknown`으로 fail closed | 대조 후에도 권한 없이 Amap ID 저장 불가 |
| 계약/국가 추가 | 코드 수정·배포 | 판본 있는 정책 변경 + 필요한 어댑터 배포 | 정책·어댑터·화면·검토 흐름 모두 변경 |
| 지연·호출 비용 | 가장 낮을 가능성 | A와 유사, 라우팅 검사 비용은 작음 | 가장 높을 가능성; 실제 측정 필요 |
| 운영·검토 복잡도 | 낮음 | 중간 | 높음 |
| 오연결 대응 | 수동 검토 | 상태/권리/근거를 중앙화 | 더 풍부하나 후보 중복·오매칭 관리 필수 |

**권장:** B의 **버전 있는 Capability/Entitlement Registry + 분리된 포트/어댑터**를 채택하되, 초기 라우팅은 A처럼 `KR→NAVER`, `GLOBAL→Google`, `CN_MAINLAND→Amap`의 한 기본 공급자로 시작한다. 네이버 장애 시 카카오를 쓰는 **조건부 검색 폴백**은 [별도 설계](place-provider-fallback-design.md)로 다룬다. 이는 `지역별 한 공급자`라는 실행 단순성을 유지하면서도 *기술 기능*, *계약 권한*, *운영 상태*를 섞지 않기 때문이다. C의 다중 공급자 fan-out은 표본에서 누락 문제와 비용 대비 효과가 확인되고 표시권한이 확보된 후 결정한다. 이 권장은 기술 제안이지 제품·계약 확정이 아니다.

### 구현 순서와 검증 게이트

1. `PlaceSearchPort`, `PlaceAutocompletePort`, `PlaceByIdPort`를 분리하고 Google/NAVER/Amap 어댑터의 **모의 응답 계약 테스트**를 만든다. NAVER가 ID 포트를 구현하지 않아도 시스템이 동작해야 한다.
2. `CapabilityRegistry`는 공식 API 문서 기반으로 생성/검증하고, `EntitlementRegistry`는 계약·약관 근거와 담당자 승인으로만 수정한다. 미확인 권한은 차단한다. 공식 필드 매핑은 [기계 판독 브리지](../../integrations/place-provider-bridge.json)에서 시작한다.
3. 지역·목적·표시면·권리 조합별 라우팅 표를 검증한다. `검색 가능`과 `ID 저장 가능`을 서로 다른 판정으로 확인한다. 지역 모호·공급자 장애·쿼터 초과도 테스트한다.
4. 사용자 선택 → 기존 자체 지점 대조 → 독립 신규 근거 접수 → 개인 저장/재열람의 수직 절편을 한국 한 지역에서 수행하고, 같은 계약을 Google·Amap 테스트 계정으로 반복한다.
5. 검색 지연, 후보 누락, 잘못된 자동 연결, 권리 게이트 차단 건수, 운영 검토량을 측정한다. 복수 공급자 검색이나 DB 관리 레지스트리는 이 결과로 ADR에 결정한다.

**결정 전 확인:** NAVER의 안정 장소 ID/상세 인터페이스, Amap ID 보관·해외 운영 권한, Google 제품 형태의 디렉터리 적합성, 외부 후보와 자체 카드의 표시 조건. 어느 아키텍처도 API 약관의 빈 권한을 대신 만들 수 없다.

## 6. `GLOBAL`을 나중에 세분화할 때 필요한 요구사항

현재 `KR / GLOBAL / CN_MAINLAND`는 **라우팅 프로필**이다. `GLOBAL`이라는 국가를 지점 DB에 저장하지 않는다. `PlaceAnchor`에는 실제 국가·행정구역·도시와 권리 있는 좌표를 남기고, 라우팅 정책이 그 지점에 적용할 프로필을 계산한다. 이후 일본·대만·동남아의 일부 국가 또는 특정 도시를 별도 프로필로 분리해도 기존 리뷰·저장·내부 지점 ID를 옮길 필요가 없어야 한다. 아래는 가능한 **추가 요구사항 후보**이며 채택 결정이 아니다.

| 사례 | 필요할 수 있는 요구사항 | 얻는 이점 | 비용·위험 | 규칙을 늘릴 근거 |
| --- | --- | --- | --- | --- |
| **국가별 검색 품질 차이**: 일본과 다른 국가에서 원어 상호·지점 검색 품질이 다름 | 국가별 기본 공급자·검색어 언어·도시 편향을 달리 설정 | 정확한 지점 선택률 개선 | 국가별 계약·품질 평가·운영 부담 | 같은 평가셋에서 특정 국가의 누락/오연결이 반복되고 대안 공급자의 권한과 개선 효과가 확인될 때 |
| **국가 안의 도시 차이**: 수도와 지방, 관광지와 일반 지역의 커버리지가 다름 | 국가 기본 규칙 아래 **도시 예외** 한 개를 추가할 수 있음 | 전국을 일괄 교체하지 않고 문제 지역 개선 | 예외가 많아지면 라우팅 설명·테스트가 어려움 | 특정 도시에서 반복되는 결함이 있고 국가 단위 변경보다 도시 예외의 이익이 클 때 |
| **경계 지역**: 홍콩·마카오·대만 등을 중국 본토와 같은 규칙으로 처리할지 | 실제 소재국/지역 코드와 공급자 상품·계약 적용 범위를 명시 | 잘못된 중국 본토 API/좌표계 적용 방지 | 행정 구분과 계약 적용 지역을 따로 유지해야 함 | 공급자 문서·계약의 적용 지역과 실측 커버리지로 결정. 지리적 추정만으로 합치지 않음 |
| **언어·문자 차이**: 한국어로 찾는 일본 식당, 한자 간체/번체, 로마자 별칭 | 조회 언어·음역/별칭은 `locale`와 자체 `PlaceName`으로 처리 | 같은 지점을 여러 언어에서 찾음 | 번역을 공식명으로 오인하거나 자동완성 비용 증가 | 실제 검색어 로그와 지점 선택 평가에서 언어별 누락이 나타날 때. 언어를 별도 지리 프로필로 만들 필요는 없음 |
| **여행 전과 현지의 접속 환경 차이** | 식당 소재지와 별개로 **현재 사용자의 네트워크/앱 이용 가능성**을 표시 | 출발 전 확인한 지점을 현지에서도 열 수 있음 | 실시간 접속 상태, 앱 설치 여부, 개인정보 처리가 복잡 | 중국 방문 등에서 실제 접근 실패가 관측될 때; 국적·GPS만으로 접속 가능성을 추정하지 않음 |
| **검색·지도·길찾기의 공급자 차이** | `place_search`, `place_details`, `map_render`, `navigation_handoff`를 다른 *작업*으로 라우팅 | 검색에 강한 서비스와 현지 이동에 적합한 앱을 각각 활용 | 공급자 콘텐츠의 타 지도 표시·좌표 변환·링크 권리 충돌 | 한 공급자가 모든 작업을 충족하지 못하고, 각 작업의 계약·ID/좌표 연결이 검증될 때 |
| **기본 공급자 장애·쿼터 초과** | 해당 지역에서 허용된 대체 공급자 또는 자체 결과만 남기는 실패 정책 | 서비스 전체 실패 방지 | 출처가 바뀌면 후보·표시 조건·비용이 달라짐 | 실제 장애/쿼터 위험이 크고 대체 공급자의 표시·계약 조건이 확인될 때 |
| **공급자 교체·ID 변경** | 기존 `ExternalReference`에 공급자·상품 판본·확인일을 유지하고 새 ID는 별도 연결 | 저장·리뷰가 기존 내부 지점에 남음 | 교차 ID 매칭 검토 비용 | 공급자 변경 또는 ID 만료/이전 사례가 쌓일 때. 기존 ID를 새 ID로 덮어쓰지 않음 |
| **특정 지점 방문 이유**: 본점·촬영지·전망 지점 | 공급자 검색 후보와 자체 `VisitReasonClaim`을 **지점 단위**로 대조 | 같은 체인의 가까운 다른 매장으로 잘못 안내하지 않음 | 지점별 근거 수집·갱신 부담 | UC-09/J-08의 실제 일정 과업에서 오연결이 확인될 때 |

### 어느 정도까지 세분화할 것인가

| 수준 | 라우팅 규칙 | 장점 | 단점·도입 조건 |
| --- | --- | --- | --- |
| **0. 현재 기본값** | `KR`, `CN_MAINLAND`, 나머지 `GLOBAL` | 규칙과 테스트가 적고 공급자 계약 검증이 쉬움 | 나라별 품질 차이를 놓칠 수 있음. 각 국가의 실제 코드는 DB/검색 요청에 보존 |
| **1. 국가별 예외** | 기본값 위에 `JP`, `TW` 등 **검증된 국가만** override | 대부분의 시장 차이를 설명 가능한 규칙으로 해결 | 국가별 표본·권한·회귀 테스트 필요. 첫 확장 후보 |
| **2. 도시별 예외** | 특정 국가 안에서 도시/행정구역 override | 지역별 공급자 커버리지 차이 대응 | 지역 경계·동명 도시·예외 수 관리. 국가 규칙으로 해결되지 않는 결함이 반복될 때만 |
| **3. 요청별 동적 선택/복수 검색** | 실시간 품질 점수·비용·언어·장애를 보고 공급자를 선택하거나 fan-out | 품질·가용성 최적화 가능 | 설명 가능성, 비용, 표시 권한, 실험/모니터링 부담이 큼. 앞 단계에서 해결 불가할 때만 |

**권장 최소 구현:** 실제 `country_code`와 선택적 도시 식별자를 입력으로 유지하고, 운영 설정은 `default → country override → city override`의 **우선순위만** 지원한다. 그러나 최초 설정 파일에는 기본 프로필 세 개만 둔다. 도시 예외를 위한 테이블·관리 화면·규칙 언어를 미리 만들지 않는다. `locale`은 검색어/결과 언어를 정하는 별도 입력이며, 사용자의 국적·퀴진·리뷰 관점을 공급자 라우팅 키로 쓰지 않는다.

```text
route(place.country, place.city?, operation, purpose, display_surface)
  → matching profile: city override > country override > default
  → implemented capability? AND entitled use? AND currently available?
  → one provider plan + allowed actions + source-specific display rules
```

`operation`은 적어도 **후보 검색/ID 상세/개인 저장의 ID 보관 판정/지도 표시/길찾기 앱 이동**을 구분한다. 이는 처음부터 모든 작업에 별도 공급자를 지정하자는 뜻이 아니라, *한 공급자에서 검색할 수 있다*는 사실을 *그 ID를 저장하고 다른 지도에 그릴 수 있다*는 권한으로 전파하지 않기 위한 경계다. 한 지역의 공급자를 바꿔도 기존 `PlaceAnchor`와 리뷰는 유지하고 `ExternalReference`만 별도 검토한다.

### 예외를 추가하는 검증 절차

1. 먼저 해당 국가/도시의 실제 식당 과업에서 **정확한 지점 선택률, 누락률, 동명이점 오연결, 원어명 검색 실패**를 측정한다. 지역·언어·체인/독립 가게를 섞어 표본을 만든다.
2. 대안 공급자가 후보 발견뿐 아니라 ID 재조회·표시·ID 보관·지도 이동을 어느 범위까지 허용하는지 확인한다. 공급자 권한이 하나라도 미확인이면 그 작업은 라우팅 계획에서 제외한다.
3. 새 예외가 해결하는 결함과 추가 호출 비용/지연, 운영 검토량을 기존 기본 규칙과 비교한다. 수치 합격선은 평가셋과 제품 단계에서 정하며 이 문서에서 임의로 만들지 않는다.
4. 채택 시 설정 판본과 적용 국가/도시·작업·권리 근거를 기록하고, 이전 프로필로 되돌릴 수 있게 한다. 국가/도시 경계와 동명 지점의 회귀 사례를 추가한다.

따라서 지금 필요한 확장점은 **지역 코드를 보존하는 입력 계약, 분리된 공급자 포트, 버전 있는 권한 판정, 내부 지점 ID**까지다. 동적 점수 엔진, 모든 국가별 어댑터, 운영자용 규칙 편집 UI는 실제 품질·계약 문제가 확인되기 전에는 만들 근거가 없다.
