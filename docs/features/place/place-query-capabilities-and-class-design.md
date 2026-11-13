# 장소 조회 기능·포트·클래스 설계

작성일: 2026-11-01 · 상태: **기술 제안, 공급자 계약 미확정** · 기준: [POT-SPEC 0.2.0](../../service-requirements.md) F-01~04·07, P-01~03, T-05, UC-01·02·08. [공급자 인터페이스 브리지](../../integrations/place-provider-bridge.md), [폴백 설계](place-provider-fallback-design.md), [라우팅 그림](../../architecture/place-query-routing.html), [상위 유즈케이스 서비스](place-entry-application-flows.md)와 함께 읽는다.

## 1. 먼저 ID와 조회 목적을 분리한다

| 사용자 행동 | 사용하는 키·범위 | 기본 데이터 소유자 | 외부 API 역할 |
| --- | --- | --- | --- |
| 아직 모르는 장소를 이름으로 찾음 | 이름·지역·언어, 선택적 중심점 | 자체 원장 우선, 부족하면 공급자 | 새 후보 식별. 이름 검색은 네이버·카카오·Google·고덕 모두 가능 |
| 저장한 장소를 다시 엶 | **내부 `PlaceAnchorId`** | PostgreSQL | 허용된 `ExternalReference`가 있을 때만 현재 상세를 보조 조회 |
| 지도에서 여러 핀을 봄 | bbox/viewport, 줌, 필터 | PostGIS | 화면의 모든 핀을 외부 ID로 조회하지 않음 |
| 저장 목록 여러 개를 봄 | 내부 ID 배열 | PostgreSQL | 권한과 UX 필요성이 있을 때만 일부 외부 현재 정보를 별도 조회 |
| 주변 장소를 **새로** 찾음 | 중심점 + 반경 + 종류/검색어 | 자체 PostGIS 또는 기능을 가진 공급자 | 지역·작업에 맞는 `nearby`/`area` API 활용 |

`PlaceAnchorId`는 우리 서비스의 지점 ID다. `ProviderPlaceId(provider, id)`는 공급자 내부 ID이며 권한이 허용될 때만 연결한다. 두 타입을 문자열 하나로 합치지 않는다. 외부 ID가 없거나 만료되어도 우리 리뷰·저장·지점 지도는 자체 지점에 남는다. 자체 좌표는 독립된 권리 있는 출처에서 얻은 것만 사용한다.

**중요한 구분:** `batchGetByIds(ids, COMPACT)`는 **우리 내부 ID 여러 개의 짧은 요약**을 한 SQL 질의로 가져오는 일이다. 외부 공급자가 여러 장소 ID를 한 API 호출에 넣어주는 기능과 다르다. 지도 이동마다 네이버/Google/카카오/고덕의 상세 API를 핀 수만큼 호출하면 비용·쿼터·지연이 핀 개수에 비례하고, 네이버에는 공개 ID 상세 API도 없다.

## 2. 공식 API 기능 대조

| 작업 | NAVER API HUB | Kakao Local | Google Places (New) | 高德/Amap POI 2.0 |
| --- | --- | --- | --- | --- |
| 이름·문구 검색 | `/search/v1/local`, `query`, 최대 5건 | `/v2/local/search/keyword.json`, `query`, 위치·사각형 제한 가능 | `places:searchText`, `textQuery`, 필드 마스크 | `/v5/place/text`, `keywords`, `region` |
| ID로 상세 | 공개 지역 검색 명세에 없음 | 공개 Local REST 문서에서 확인 못함 | `GET /v1/places/{place_id}`, 필드 마스크 | `/v5/place/detail?id=...` |
| 여러 외부 ID를 한 호출로 상세 | 없음 | 확인 못함 | 공개 `places.get`은 단일 리소스. Places 전용 다중 ID 상세 메서드 확인 못함 | `detail`의 `id`에 **최대 10개**를 `|`로 전달 |
| 중심점·반경 후보 검색 | 공개 지역 검색에 좌표 입력 없음 | 키워드 검색은 `x,y,radius`; 카테고리 검색도 가능. 반경 최대 20 km | `places:searchNearby`의 원형 `locationRestriction`; 종류와 필드 마스크 | `/v5/place/around`, `location,radius`; 반경 0~50 km |
| 지도 사각형·영역 후보 검색 | 공개 지역 검색에 없음 | 키워드/카테고리 검색의 `rect` | 텍스트 검색 `locationRestriction.rectangle`은 문서상 **범주형 검색어에 한정**. 일반 이름 검색은 `locationBias` 또는 별도 조건 판단 | `/v5/place/polygon`, 사각형은 두 꼭짓점 가능 |
| 좌표계·권리 유의 | 응답 좌표를 자체 핀으로 자동 저장하지 않음 | 응답 주소·좌표 저장 제한에 관한 담당자 답변 존재 | 필드 마스크·표시·저장·과금 조건별 확인 | 중국 본토 GCJ-02, ID 보관·재사용권 확인 필요 |

근거: [네이버 지역 검색](https://api.ncloud-docs.com/docs/naver-api-hub-search-local.md), [카카오 Local](https://developers.kakao.com/docs/ko/local/dev-guide), [Google Text Search](https://developers.google.com/maps/documentation/places/web-service/text-search), [Google Nearby Search](https://developers.google.com/maps/documentation/places/web-service/nearby-search), [Google Place Details](https://developers.google.com/maps/documentation/places/web-service/place-details), [고덕 POI 2.0](https://lbs.amap.com/api/webservice/guide/api/newpoisearch), [카카오 담당자 답변](https://devtalk.kakao.com/t/api-id/152228). `확인 못함`은 API가 절대 존재하지 않는다는 뜻이 아니라 검토한 공개 명세에서 해당 계약을 찾지 못했다는 뜻이다.

Google Text Search의 `locationBias`는 범위 밖 결과도 줄 수 있다. `locationRestriction`은 문서상 범주형 질의에서만 사용할 수 있으므로, 임의 상호명과 bbox를 항상 하나의 엄격한 검색으로 번역하지 않는다. Google Nearby Search는 원형 범위와 필드 마스크를 요구한다. Amap `around`와 `polygon`은 서로 다른 엔드포인트다. Kakao의 `rect`와 `radius`도 검색 요청의 제한 조건이지 우리가 응답 좌표를 소유한다는 뜻이 아니다.

## 3. 애플리케이션 API: 화면이 원하는 투영을 분리한다

아래 경로는 읽기 투영을 설명하는 **예시**이며 확정 HTTP 계약이 아니다. 경로·메서드 결정 전에는 [사용자 흐름과 API 작업 ID의 매핑](../../platform/api-flow-documentation-method.md)을 기준으로 중복 제안을 정리한다.

```text
GET  /v1/places/search?q=...&country=KR&near=...       신규 후보 식별
GET  /v1/places/{placeAnchorId}                         저장 지점 상세
POST /v1/places:batchGet {ids:[...], projection:"card"} 저장 목록 요약
GET  /v1/map/places?bbox=...&zoom=...&filters=...       내부 핀 요약
GET  /v1/places/nearby?center=...&radiusMeters=...      내부 지점 주변 조회
```

지도 응답의 `MapPinCompact`는 `placeAnchorId`, 권리 있는 좌표, 짧은 자체 표시명, 표시 상태, 필요 시 소수의 자체 요약 필드만 담는다. 핀을 누르면 `GET /v1/places/{id}`로 상세를 가져온다. bbox는 PostGIS의 공간 인덱스가 적용되는 `ST_Intersects`/범위 연산, 반경은 미터 단위 `geography`의 `ST_DWithin`으로 처리한다. [PostGIS 반경 검색](https://postgis.net/documentation/tips/st-dwithin/), [공간 인덱스](https://postgis.net/documentation/faq/spatial-indexes/). 실제 지도 응답의 최대 핀 수·클러스터링·타일 전환은 밀도 측정 후 정한다.

`/places/search`는 신규 지점 식별용이고 `/map/places`는 **이미 자체 원장에 있는 지점**을 보여주는 API다. 지도 안의 신규 외부 POI 탐색을 원하면 별도 사용자 행동으로 `discoverExternal(area, type)`를 호출한다. 지도 이동마다 외부 전역 POI 검색을 자동 호출하지 않는다. 공급자 결과는 출처와 일시 표시 권한을 유지하며 자체 핀과 무단 병합하지 않는다.

## 4. 인터페이스 분리와 조합

**현재 검토 중인 네 공급자가 제공하는 이름 검색**만 필수 `PlaceSearchPort`로 둔다. `getById`, `getManyByIds`, `nearby`, `area`는 필요한 공급자만 구현하는 **선택적 기능 인터페이스**다. 국가별 클래스를 상속해서 기능을 늘리는 대신, 어댑터가 여러 작은 인터페이스를 구현한다. 같은 국가에서 작업별 공급자가 달라져도 라우터의 계획만 바뀐다.

```mermaid
classDiagram
direction LR
class PlaceReadService {
  +getPlace(PlaceAnchorId)
  +getCards(ids)
  +getMapPins(viewport)
  +getNearbyOwned(center, radius)
}
class PlaceIdentificationService {
  +findCandidates(query)
  +resolveSelection(selection)
}
class PlaceReadRepository {
  <<interface>>
  +findById(PlaceAnchorId)
  +findCards(ids)
  +findPins(viewport)
  +findWithinRadius(center, meters)
}
class ProviderRouter {
  +plan(country, operation, surface)
}
class ProviderUsePolicy {
  +allow(provider, operation, usage)
}
class PlaceSearchPort {
  <<interface>>
  +searchName(query)
}
class PlaceByIdPort {
  <<interface>>
  +getById(ProviderPlaceId)
}
class BatchPlaceByIdPort {
  <<interface>>
  +getManyByIds(ids)
}
class NearbyPlaceSearchPort {
  <<interface>>
  +searchNearby(center, radius, type)
}
class AreaPlaceSearchPort {
  <<interface>>
  +searchArea(viewport, type)
}
class NaverAdapter
class KakaoAdapter
class GoogleAdapter
class AmapAdapter
class PostgisPlaceRepository
PlaceReadService --> PlaceReadRepository : own data
PlaceIdentificationService --> PlaceReadRepository : existing candidates
PlaceIdentificationService --> ProviderRouter : external candidate route
ProviderRouter --> ProviderUsePolicy : rights gate
ProviderRouter --> PlaceSearchPort : operation port
ProviderRouter --> PlaceByIdPort : optional
ProviderRouter --> BatchPlaceByIdPort : optional
ProviderRouter --> NearbyPlaceSearchPort : optional
ProviderRouter --> AreaPlaceSearchPort : optional
PostgisPlaceRepository ..|> PlaceReadRepository
NaverAdapter ..|> PlaceSearchPort
KakaoAdapter ..|> PlaceSearchPort
KakaoAdapter ..|> NearbyPlaceSearchPort
KakaoAdapter ..|> AreaPlaceSearchPort
GoogleAdapter ..|> PlaceSearchPort
GoogleAdapter ..|> PlaceByIdPort
GoogleAdapter ..|> NearbyPlaceSearchPort
AmapAdapter ..|> PlaceSearchPort
AmapAdapter ..|> PlaceByIdPort
AmapAdapter ..|> BatchPlaceByIdPort
AmapAdapter ..|> NearbyPlaceSearchPort
AmapAdapter ..|> AreaPlaceSearchPort
```

Kakao의 `NearbyPlaceSearchPort`/`AreaPlaceSearchPort` 구현은 키워드 또는 카테고리 검색에 제한 조건을 붙이는 방식이다. Google의 텍스트 검색 사각형 제한을 일반 `AreaPlaceSearchPort`로 무조건 노출하지 않는다. 표의 `AreaPlaceSearchPort`는 초기에는 Kakao/Amap만 예시 구현하고, Google은 명확한 범주형 검색 사용 사례가 검증되면 별도 조건으로 추가한다. `BatchPlaceByIdPort`는 Amap의 실제 다중 ID 기능을 표현한다. Google 단일 ID 호출을 여러 번 하는 것은 앱 서버의 **제한된 fan-out**이지 공급자의 batch 기능이 아니다.

`ProviderRouter.plan(KR, NAME_SEARCH)`는 NAVER 우선/Kakao 조건부 폴백일 수 있고, `plan(KR, NEARBY_DISCOVERY)`는 권한이 있다면 Kakao일 수 있다. 같은 국가라도 작업별 공급자를 고른다. `ID_DETAIL`은 사용자가 선택한 `ProviderPlaceId.provider`로만 보낸다. 다른 공급자의 ID로 폴백하지 않는다. `MAP_PINS`, `INTERNAL_BY_ID`, `INTERNAL_BATCH`는 공급자 라우터를 거치지 않고 자체 원장을 읽는다.

## 5. 개발 순서와 검증

1. 내부 `PlaceAnchorId`/`ProviderPlaceId`를 다른 타입으로 만들고, 내부 ID 상세·batch 카드·bbox 핀·반경 조회를 먼저 구현한다. 한 화면 지도 이동이 외부 API 0회인지 확인한다.
2. `PlaceSearchPort`와 NAVER 어댑터부터 붙인다. 신규 후보 선택은 자체 지점 대조·등록 흐름으로 연결한다.
3. Kakao 검색 폴백의 상용 이용·표시 권한을 확인하고 `PlaceSearchPort` 어댑터를 활성화한다. 오류별 전환은 [폴백 설계](place-provider-fallback-design.md)를 따른다.
4. Google/Amap의 `PlaceByIdPort`, 필요한 경우 `NearbyPlaceSearchPort`/`AreaPlaceSearchPort`, Amap `BatchPlaceByIdPort`를 실제 사용자 과업과 권한이 확인될 때 추가한다. 포트가 없으면 억지로 이름 검색 결과를 ID 상세인 것처럼 반환하지 않는다.
5. 저장 목록 20~50개, 지도 viewport 이동, 반경 변경, 공급자 장애, 동명 체인 지점, ID 만료/이전을 관찰해 응답 시간·호출량·오연결·권한 위반을 검증한다.

필드별 보관·표시·AI 입력 권리는 이 클래스 구조만으로 확보되지 않는다. 포트 구현과 운영 활성화는 별도 상태다.
