# 장소 검색 공급자 폴백 설계

작성일: 2026-11-01 · 상태: **기술 제안, 운영·계약 미확정** · 제품 기준: [POT-SPEC 0.2.0](../../service-requirements.md) F-01~04, UC-01·02, T-05. 상위 선택지는 [장소 검색 아키텍처 비교](place-search-architecture-options.md), 사용자 흐름은 [검색·등록 상세 설계](place-search-registration-flows.md)를 참조한다.

## 1. 무엇을 전환하는가

`KR → NAVER`라는 단일 매핑은 한국 장소 검색의 기본 공급자만 표현한다. 네이버 장애 시 카카오를 쓰려면 **지역 + 작업 + 표시 화면별 순서 있는 조회 계획**과 **실패 분류**가 추가로 필요하다. 조회 결과는 공급자별 후보이며, 공급자 간 ID는 서로 바꿔 쓸 수 없다. 검색 폴백은 후보를 찾는 방법을 바꾸는 것이지, 선택한 지점의 정체성을 바꾸는 절차가 아니다.

```text
웹/앱 → Java/Kotlin 앱 서버: 한국 장소 검색
       ├─ 자체 Place Registry 검색 (독립 자료)
       └─ SearchPlan(KR, identify, result_list)
            ├─ NAVER Local 검색
            └─ [허가된 장애 유형에서만] Kakao Local 키워드 검색
       → 출처별 후보와 가능한 행동을 반환

사용자가 한 후보 선택 → 해당 후보의 provider/id/요청 토큰 유지
       → 자체 PlaceAnchor 대조 또는 PlaceCandidate 증거 접수
       → 자체 지점/개인 저장 트랜잭션
```

현재 [네이버 지역 검색 공개 응답](https://api.ncloud-docs.com/docs/naver-api-hub-search-local.md)은 장소 ID 및 ID 상세 조회를 제공하지 않는다. [카카오 로컬 키워드 검색](https://developers.kakao.com/docs/ko/local/dev-guide)은 `documents[].id`, `place_name`, 주소, 좌표, `place_url`을 반환한다. 카카오 로컬 문서에서 공개된 장소 ID 상세 조회 API는 확인되지 않았으므로 `PlaceByIdPort`를 구현한다고 가정하지 않는다. 카카오 URL 랜딩과 실시간 검색은 별도 기능이다.

## 2. 최소 구성

| 구성 요소 | 책임 | 초기 형태 |
| --- | --- | --- |
| `PlaceSearchPort` | 공급자별 검색 요청/응답 변환 | NAVER, Kakao 별도 어댑터 |
| `SearchPlanResolver` | 소재국/도시, 작업, 화면에서 순서 있는 후보 공급자 선정 | 버전 있는 정적 설정 |
| `ProviderUsePolicy` | 검색·표시·ID 보관·지도 결합 등 목적별 권한 판정 | 근거와 상태가 붙은 읽기 전용 표. `unknown`은 차단 |
| 오류 분류 | 타임아웃, 5xx, 429, 입력 오류, 계약 오류, 정상 빈 결과 구분 | 초기에는 각 어댑터가 `SearchOutcome` 반환 |
| `ProviderHealth` | 반복 장애/쿼터 제한 시 호출 억제와 회복 시험 | 장애 패턴이 관측되면 별도 도입 |
| 응답 구성 | 공급자·출처·허용 행동을 응답에 유지 | 초기에는 실행 서비스가 담당, 후보 자동 병합 없음 |
| `PlaceRegistry` | 자체 `PlaceAnchor`, 독립 자료, 저장 상태 | PostgreSQL 소유 |

위 표는 **책임 목록**이지 각각을 별도 서비스·클래스·DB 테이블로 만들라는 뜻이 아니다. 초기 구현은 아래 3개 코드 경계와 버전 있는 설정으로 충분하다.

### 초기 구현의 최소 경계: Adapter 둘 + Strategy 하나 + 실행 서비스 하나

```kotlin
interface PlaceSearchProvider {
    val key: ProviderKey
    fun search(request: PlaceSearchQuery): SearchOutcome
}

sealed interface SearchOutcome {
    data class Found(val candidates: List<ProviderCandidate>) : SearchOutcome
    data class Failed(val kind: FailureKind) : SearchOutcome
}

data class SearchRoute(
    val providers: List<ProviderKey>, // 한국 장소 검색: NAVER, KAKAO
    val fallbackOn: Set<FailureKind>,
    val version: Int,
)

class ProviderSearchRouter(
    private val providers: Map<ProviderKey, PlaceSearchProvider>,
    private val routes: PlaceSearchRoutes,
    private val usePolicy: ProviderUsePolicy,
) {
    fun search(query: PlaceSearchQuery): PlaceSearchResponse {
        val route = routes.forQuery(query)
        var lastFailure = FailureKind.NO_AVAILABLE_PROVIDER
        for (key in route.providers) {
            if (!usePolicy.maySearchAndDisplay(key, query)) continue
            when (val result = providers.getValue(key).search(query)) {
                is SearchOutcome.Found -> return PlaceSearchResponse(key, result.candidates, route.version)
                is SearchOutcome.Failed -> {
                    lastFailure = result.kind
                    if (result.kind !in route.fallbackOn) {
                        return PlaceSearchResponse.unavailable(result.kind)
                    }
                }
            }
        }
        return PlaceSearchResponse.unavailable(lastFailure)
    }
}
```

여기서 **Adapter**는 네이버/카카오의 HTTP, 인증, 필드 매핑, 공급자별 오류 해석만 맡는다. **Strategy**는 어느 공급자를 어떤 순서·조건으로 시도할지 담은 `SearchRoute` 값이다. **실행 서비스**는 그 계획을 순서대로 실행하며 정책을 확인한다. `Found(emptyList())`는 정상 결과이므로 자동 폴백하지 않는다. 예시는 구조 설명용이며 실제 구현에서는 전체 요청 마감 시간·후보 표시 권한·내부 검색 결과와의 조합을 추가한다.

초기에는 `PlaceSearchRoutes`를 `when(region, operation)`과 설정 파일로 만들고, `ProviderUsePolicy`도 버전 있는 설정 조회로 구현한다. `CapabilityRegistry`, `EntitlementRegistry`, `FailureClassifier`, `ResultComposer`를 처음부터 각각 독립 객체로 만들 필요는 없다. 기능 차이는 포트 구현 여부와 설정 검증으로, 오류 분류는 어댑터의 `SearchOutcome`으로, 응답 구성은 실행 서비스로 시작한다. 장애 패턴이 관측되면 그때 회로 차단기와 `ProviderHealth`를 분리한다. 도시별 규칙·플러그인 로딩·DB 기반 정책 편집기·범용 워크플로 엔진도 실제 요구가 생길 때 도입한다.

앱 시작 시 경로에 적힌 공급자 키에 대응하는 어댑터가 정확히 하나씩 있는지, 폴백의 검색·표시 권한이 `allowed`인지 검사한다. 설정 오류를 사용자 요청 중에 발견하지 않게 하기 위해서다.

반대로 공급자 호출과 지점 등록을 같은 `Provider` 인터페이스에 넣거나, 모든 공급자에 `getById()`를 강제하지 않는다. `PlaceByIdPort`는 실제 ID 조회 기능을 가진 공급자에만 별도 구현한다. `ProviderSearchRouter`의 반환값을 받은 [상위 유즈케이스 서비스](place-entry-application-flows.md)가 후보 선택·지점 대조를 진행하고, 신규 후보 접수와 승인은 각각 `PlaceIntakeService`·`PlaceDecisionService`가 맡는다.

예시 설정은 **운영 제안**이다. Kakao 검색의 상용 서비스 사용·표시 권한 확인 전에는 활성화하지 않는다.

```yaml
route_id: kr_identify_result_list
version: 1
primary: NAVER_LOCAL
fallbacks:
  - provider: KAKAO_LOCAL
    on: [timeout, network_error, upstream_5xx, quota_429, circuit_open]
max_provider_attempts: 2
empty_result: return_empty_with_other_source_action
```

라우터가 실행 전에 `capability == true`, `entitlement == allowed`, `health != disabled`, 남은 요청 시간과 예산을 모두 검사한다. 실패 분류는 **서버가 실제 받은 응답과 예외**에 기반한다. 공급자 장애가 아닌 사용자 네트워크 중단은 서버가 두 번째 공급자를 호출할 이유가 없다. 설정은 순서와 조건만 지정하며 임의 URL/코드를 실행하지 않는다.

## 3. 전환 기준과 사용자 경험

| 기본 공급자 결과 | 자동 폴백 | 처리 이유 |
| --- | --- | --- |
| 타임아웃·접속 실패·5xx | 제안: 예 | 같은 조회를 수행할 수 없는 일시 장애 |
| 429·쿼터 소진 | 제안: 예, 대체 공급자 쿼터와 계약 확인 후 | 즉시 재시도는 호출량만 늘릴 수 있음. 제한 해제까지 기본 공급자 억제 |
| 회로 차단 상태 | 제안: 예 | 알려진 장애에 매 요청 대기하지 않음 |
| 200 + 결과 0개 | 기본: 아니오 | 정상 응답이며 다른 공급자의 결과가 더 좋다는 증거가 아님. `다른 지도에서 찾기`는 사용자 행동으로 제공 가능 |
| 400 등 잘못된 질의 | 아니오 | 질의 정정이 먼저. 같은 입력을 다른 API로 보내면 오류를 숨김 |
| 401·403·계약/키 오류 | 자동 전환은 운영 판단 | 공급자 설정 또는 권한 문제를 경보. 대체 공급자 권한이 독립적으로 확인된 경우에만 임시 운영 전환 |
| 후보 선택 후 상세/등록 단계 실패 | 아니오 | 다른 공급자 후보를 같은 지점으로 간주할 수 없음. 기존 선택 유지하고 재확인/증거 접수 안내 |

자동 폴백 결과에는 `provider=KAKAO_LOCAL`, `route_version`, `degraded=true` 등 출처와 품질 상태를 서버 응답과 운영 로그에 유지한다. 사용자에게는 카카오 출처를 표시하고, 공급자별 표시·브랜드 규칙을 적용한다. 양쪽 모두 실패하면 자체 지점 후보만 보여주되, **외부 장소 검색이 제한된 상태**를 알린다. 자체 후보가 없으면 재시도나 직접 장소 제보를 제시한다. 외부 후보와 자체 후보의 동명·인접 관계를 자동 동일 지점으로 확정하지 않는다.

## 4. 동기 실행과 저장 경계

검색 폴백은 사용자의 조회 응답에 필요한 **동기** 작업이다. 처음에는 네이버 호출 후 허가된 실패일 때 카카오를 한 번만 호출한다. 병렬 호출·hedging·중첩 재시도는 지연, 비용, 표시 권한을 측정한 뒤 결정한다. 공급자별 타임아웃과 전체 요청 마감 시간을 분리하여 첫 호출이 전체 시간을 소진하지 않게 한다. 실제 시간값은 네트워크/비용 측정으로 정한다.

사용자 선택 이후의 자체 지점 매칭·후보 접수·북마크 저장은 앱 서버와 PostgreSQL의 별도 흐름이다. 검색 성공을 곧바로 `PlaceAnchor` 생성으로 해석하지 않는다. 이미 선택한 NAVER 후보가 사라졌다고 Kakao ID를 생성하거나 덮어쓰지 않는다. 공급자간 매핑은 독립 근거와 확인 절차가 있는 별도 `ResolutionCase`로 다룬다. 리뷰·메뉴·추천 근거는 자체 지점 ID에 귀속한다.

## 5. 데이터 권한과 카카오 특이점

[카카오 담당자의 2026-10-19~20 답변](https://devtalk.kakao.com/t/api-id/152228)은 로컬 API 응답의 주소·좌표 저장과 정적 JSON 공개를 허용하지 않고, 장소 ID·URL을 카카오맵 랜딩에 저장하는 구조는 가능하다고 설명했다. 해당 문의는 **비영리 개인 맛집 지도** 사례다. 우리 상용 서비스의 검색 후보 표시, ID 보관, 자체 지도 핀, 네이버 결과와 같은 화면에 배치, AI 입력에 관한 권한은 각각 카카오 측에 확인해야 한다. 답변의 허용 범위를 포괄적 상용 이용권으로 확대하지 않는다.

따라서 폴백 후보의 카카오 `place_name`·주소·좌표는 허용된 검색 화면의 일시 표시 데이터로만 취급하고, 자체 DB의 지점명·주소·PostGIS 좌표·추천 색인에 자동 복사하지 않는다. 카카오 ID/URL 보관도 우리 사용 사례의 권한 검증 후 켠다. 자체 핀에는 독립 취득한 주소/좌표만 쓴다. 후보 선택 세션에는 원본 필드 전체가 아니라 공급자 키·후보 참조·만료 시각·정책 판본을 두며, 재확인 방법은 공급자별 실제 API 능력에 맞춘다.

## 6. 검증과 결정 게이트

1. 카카오에 **상용 장소 검색·후보 표시·ID/URL 보관·자체 지도와 함께 표시·네이버 장애 시 전환**을 명시해 서면 확인한다. 권한별 상태를 별도로 기록한다.
2. NAVER/Kakao 모의 어댑터로 성공, 빈 결과, 타임아웃, 5xx, 429, 400, 권한 오류, 양쪽 장애, 회복을 계약 테스트한다. 특히 선택 후 공급자 ID가 바뀌지 않는지 검사한다.
3. 대표 한국 식당·동명 체인 지점 평가셋으로 폴백 후보 선택 정확도, 오연결, 응답 지연, 호출량·비용을 비교한다. 활성화 기준 수치는 측정 후 ADR로 정한다.
4. 운영에는 공급자별 실패 유형, 회로 상태, 폴백 비율, 선택 완료율, 잘못된 지점 신고를 기록한다. 검색어와 원본 응답은 민감정보/재사용 권한 검토 없이 로그에 남기지 않는다.

이 문서는 제품 정본을 바꾸지 않는다. 폴백 활성화·빈 결과에서 자동 전환 여부·제한값·권한 확인 결과는 아직 **결정 포인트**다.
