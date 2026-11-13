# 외부 장소 API → Point of Taste 지점 연결 브리지

확인일: 2026-11-01 · 상태: **기술 매핑 제안, 공급자 권한 확인 전** · 기계 판독본: [place-provider-bridge.json](place-provider-bridge.json)

이 문서는 공급자의 **공식 API 목적과 응답 스키마**를 우리의 [POT-SPEC](../service-requirements.md) F-01~04, F-07, P-01~03, T-05 및 UC-01·02·08에 매핑한다. 제품 규칙이나 공급자 계약을 바꾸지 않는다. 공급자 API에 필드가 존재한다는 사실은 그 값을 저장·재배포·AI에 입력할 권한을 뜻하지 않는다. 기존 [데이터 권리 경계](place-provider-data-boundaries.md)와 함께 읽는다.

## 1. 공급자의 목적과 우리의 목적

| 공급자 | 공식 문서가 설명하는 용도 | 우리가 연결할 과업 | 핵심 차이 |
| --- | --- | --- | --- |
| Google Places (New) | 텍스트·근처 검색, 입력 자동완성, 장소 ID 기반 상세 조회. [REST 참조](https://developers.google.com/maps/documentation/places/web-service/reference/rest) | UC-01 지점 선택, UC-08 선택 지점 재확인 | `place_id` 저장 예외는 명시적이나, 목록 서비스·콘텐츠 저장 제한은 별개. [ID 정책](https://developers.google.com/maps/documentation/places/web-service/place-id), [기본 약관 3.2.3](https://cloud.google.com/maps-platform/terms) |
| NAVER API HUB 지역 검색 | 네이버 지역 서비스의 업체·기관 **검색 결과 제공**. [지역 검색](https://api.ncloud-docs.com/docs/naver-api-hub-search-local.md) | UC-01 한국 지점 후보를 사용자에게 보여주기 | 공개 응답에는 안정적인 장소 ID가 없고 ID 상세 조회 메서드도 확인되지 않았다. 검색 결과 `link`가 네이버 플레이스 ID 또는 링크라고 가정하지 않는다. |
| 高德地图/Amap 중국 본토 POI 2.0 | 키워드·주변·폴리곤·POI ID 검색. [POI 2.0 기본 문서](https://lbs.amap.com/api/webservice/guide/api/newpoisearch) | UC-01 중국 지점 선택·재확인, UC-08 현지 지도 이동 | `id`와 ID 상세 조회는 있으나 ID의 장기 보관 권리는 미확인. 기업 개발자 시험 서비스의 생산 쿼터도 협의 대상. [약관](https://lbs.amap.com/pages/terms) |

**범위:** Amap은 중국 본토 `/v5/place/*`를 기준으로 한다. 별도 [해외 Places API](https://lbs.amap.com/api/web-service/guide/searchs)는 다른 호스트, 권한 신청, WGS84 기본 좌표를 쓰므로 이 브리지에 섞지 않는다. Google Places (New)와 구 API도 섞지 않는다. 네이버는 2026년 이관 후 신규 연동 경로인 NAVER API HUB 기준이다. [이관 공지](https://developers.naver.com/notice/article/32530)

## 2. 공식 요청·응답 인터페이스

| 공급자·작업 | 요청 | 식별·화면에 필요한 응답 | 문서상 제약·해석 |
| --- | --- | --- | --- |
| Google 자동완성 | `POST /v1/places:autocomplete`, JSON `input`, 선택적 지역·언어·`sessionToken` | `suggestions[].placePrediction.placeId`, `text` 또는 `structuredFormat` | `queryPrediction`은 장소가 아니므로 지점 연결 대상에서 제외. 세션 토큰은 자동완성→선택 상세 조회에 연결. [메서드](https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places/autocomplete), [세션](https://developers.google.com/maps/documentation/places/web-service/using-session-tokens) |
| Google 텍스트 검색 | `POST /v1/places:searchText`, JSON `textQuery`; `X-Goog-FieldMask` 필수 | `places[].id`; 선택한 마스크에 따라 `displayName.text`, `formattedAddress`, `location` 등 | 필드 마스크는 검색에서는 `places.id`처럼 `places.` 접두어. 필요한 필드만 요청하며 요금도 필드에 따라 달라짐. [메서드](https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places/searchText), [마스크](https://developers.google.com/maps/documentation/places/web-service/choose-fields) |
| Google ID 상세 | `GET /v1/places/{place_id}`, `X-Goog-FieldMask`; 선택적 `languageCode`·`regionCode` | `id`, 요청한 `displayName`, `formattedAddress`, `businessStatus`, `movedPlaceId` 등 | ID만 요청해 오래된 ID를 갱신 가능. `movedPlaceId`는 이전한 **다음 장소**를 가리키며 자동 리뷰 이전 근거가 아님. [상세](https://developers.google.com/maps/documentation/places/web-service/reference/rest/v1/places/get), [이전](https://developers.google.com/maps/documentation/places/web-service/place-details) |
| NAVER 지역 검색 | `GET /search/v1/local?query=...&display=1..5&start=1&sort=random\|comment&format=json\|xml`; `X-NCP-APIGW-API-KEY-ID/KEY` | `items[].title`, `link`, `category`, `address`, `roadAddress`, `mapx`, `mapy` | 최대 5개, `start=1`; JSON/XML. `link`는 문서상 상세 정보 URL이지만 예시는 업체 홈페이지. **장소 ID 없음.** `mapx/mapy`는 문서상 WGS84 문자열. [공식 Markdown](https://api.ncloud-docs.com/docs/naver-api-hub-search-local.md) |
| Amap 입력 힌트 | `GET /v3/assistant/inputtips?keywords=...&datatype=poi` | `tips[].id`, `name`, `district`, `address`, `location` | 힌트 유형이 POI일 때만 `id`를 POI ID로 해석. 입력 힌트는 POI 2.0과 별도 v3 API. [입력 힌트 문서](https://lbs.amap.com/api/webservice/guide/api-advanced/inputtips) |
| Amap 키워드 검색 | `GET /v5/place/text?key=...&keywords=...&region=...`; 필요 시 `city_limit`, `types`, `page_size` | `pois[].id`, `name`, `address`, `location`, `typecode`; 선택적 `show_fields=business` 정보 | `location`은 중국 본토 지도 좌표계 GCJ-02이며 문자열 `경도,위도`. `show_fields` 없이는 기본 필드만. [POI 2.0](https://lbs.amap.com/api/webservice/guide/api/newpoisearch), [좌표계](https://lbs.amap.com/api/javascript-api-v2/guide/abc/basetype) |
| Amap ID 상세 | `GET /v5/place/detail?key=...&id=...`; 선택적 `show_fields` | `pois[]`의 POI ID·이름·주소·위치·선택 필드 | 한 번에 최대 10개 ID를 `\|`로 전달 가능. 성공도 HTTP 코드만이 아니라 `status`·`infocode` 확인. [POI 2.0](https://lbs.amap.com/api/webservice/guide/api/newpoisearch) |

**판본 차이:** Amap의 [고급 POI 2.0 문서](https://lbs.amap.com/api/webservice/guide/api-advanced/newpoisearch)는 다국어 결과용 `langCode`를 설명하지만 이는 별도 상용 협의 대상이다. 기본 API에 이미 다국어 사용권이 있다고 해석하지 않는다. 네이버의 이전 Developers 지역 검색 문서는 같은 기능의 구 경로이므로 신규 구현은 HUB 호스트·인증 헤더를 따른다.

## 3. 중간 모델과 필드 매핑

```text
사용자 입력 → ProviderSearchRequest → 공급자 API
                                 ↓
                   ProviderCandidateView (요청/화면 한정)
                                 ↓ 사용자가 정확한 지점 선택
                   ExternalPlaceLink (허용된 ID만 지속 보관)
                                 ↕ 검증된 경우 연결
                   PlaceAnchor (우리 내부 지점 ID)
                                 ↕
                   자체 리뷰·메뉴·식당 주장
```

| 중간 필드 | Google 원천 | NAVER 원천 | Amap 원천 | 용도·보관 |
| --- | --- | --- | --- | --- |
| `provider_place_id` | `placePrediction.placeId` / `places[].id` | **없음** | `tips[].id`(POI만) / `pois[].id` | Google은 ID 저장 가능. Amap은 보관권 확인 전 요청 한정. 네이버 `link`나 좌표로 ID를 합성하지 않음. |
| `label` | 자동완성 `text.text` 또는 `displayName.text` | `items[].title` | `tips[].name` / `pois[].name` | 후보 화면용 공급자 콘텐츠. 우리 공식 상호로 자동 승격하지 않음. |
| `address_hint` | `formattedAddress` 또는 자동완성 표시 텍스트 | `roadAddress` / `address` | `address`, `district` | 동명이점 구분용 일시 표시. 독립 출처가 있을 때만 자체 주소 주장 생성. |
| `point_hint` | `location.latitude/longitude` | `mapx/mapy` | `location` 문자열 | 후보 대조용. 원천 좌표계·보관권을 유지하며 자체 지도 핀으로 무단 전환하지 않음. |
| `category_hint` | `types`, `primaryType` | `category` | `typecode` | 공급자 분류이며 우리 음식 분류와 자동 동일시하지 않음. |
| `current_state_hint` | `businessStatus`, `movedPlaceId` | 문서상 없음 | 선택적 `business.opentime_today/week` | 영업시간≠실시간 영업 보증. 네이버 상태는 이 API로 판단 불가. |

`ProviderCandidateView`는 공급자 응답의 **일시적 표시 모델**이다. `ExternalPlaceLink`는 내부 `place_anchor_id`, 공급자, 허용된 외부 ID, 매핑 상태(`candidate/verified/disputed/retired`), 확인 시각, 권리 근거만 둔다. 공급자 ID 하나를 식당의 영구 정체성으로 쓰지 않는다. `PlaceAnchor`의 자체 이름·주소·좌표는 독립된 권리 원천을 요구한다. Google ID만 보관 가능한 상황은 지점 원장이나 자체 지도 핀을 만들었다고 처리하지 않는다. [데이터 경계](place-provider-data-boundaries.md)

### 유즈케이스별 왕복

1. **UC-01 정확한 지점 선택:** 자체 후보를 확인하고 부족하면 해당 공급자 검색을 호출한다. 외부 결과는 출처를 분리해 표시한다. 사용자가 지점을 선택하면 ID가 있는 Google/Amap은 권한 게이트를 거쳐 참조 후보를 만든다. 네이버는 공개 API만으로 안정 ID 연결이 안 되므로 후보 확인·외부 이동만 제공하고 공식 식별 인터페이스를 별도로 협의한다.
2. **UC-02 자연어 추천:** 우리 리뷰·메뉴·검증 주장으로 조건을 판단한다. 외부 API 후보는 지점 식별 보조이며, 공급자 콘텐츠의 자체 검색 인덱싱·LLM 입력은 별도 권한이 있을 때만 연다.
3. **UC-08 저장·재확인:** 내부 지점에 연결된 참조나 보관 허용 ID를 저장한다. 재열람 시 해당 공급자 ID 조회로 현재 내용을 확인한다. ID 삭제·이전·다중 후보면 `disputed`로 돌리고 리뷰를 자동 이관하지 않는다.

## 4. 권리 게이트: 기술 지원과 허가를 분리

| 공급자 | ID 획득/재조회 | ID 지속 보관 | 외부 콘텐츠의 내부 원장·AI 사용 | 출시 전 결정 |
| --- | --- | --- | --- | --- |
| Google | 확인 | [공식 ID 예외](https://developers.google.com/maps/documentation/places/web-service/place-id) 확인 | 기본 약관상 저장·디렉터리·AI 모델 이용 제한. [약관 3.2.3](https://cloud.google.com/maps-platform/terms) | Point of Taste 화면·목록·리뷰 결합 사용 방식의 계약 적합성 확인 |
| NAVER | 지역 검색은 확인, ID/ID 재조회는 **미확인** | 미확인 | 검색 API의 목적·표시 조건 및 현행 HUB 특약 확인 필요 | 공식 장소 ID 발급/상세 인터페이스와 ID·링크 보관권을 서면 문의 |
| Amap | 확인 | **미확인** | 일반 약관상 저장·캐시·번역·파생 이용 제한. [약관 3.5·7.3·7.9](https://lbs.amap.com/pages/terms) | 한국 법인의 계정·생산 사용·POI ID 장기 보관·자체 리뷰 결합 권한을 서면 문의 |

## 5. 문서 수집과 갱신 형식

이 저장소의 **해설·결정은 Markdown**, 어댑터가 참조할 **정규화 계약은 JSON**으로 둔다. 공식 공급자 원본을 복사한 JSON을 우리 계약으로 착각하지 않는다.

| 공급자 | 공식에서 받을 수 있는 형식 | 주기 점검 방법 |
| --- | --- | --- |
| Google | 공식 [Discovery JSON](https://places.googleapis.com/$discovery/rest?version=v1)과 [릴리스 노트](https://developers.google.com/maps/documentation/places/web-service/release-notes) RSS | Discovery의 메서드·필드 구조 변경을 자동 비교; 정책·요금 변경은 별도 검토 |
| NAVER | API HUB [공식 Markdown 원문](https://api.ncloud-docs.com/docs/naver-api-hub-search-local.md)과 [llms.txt 색인](https://api.ncloud-docs.com/llms.txt) | Markdown의 갱신일·요청/응답 표 변경을 비교; API HUB 약관은 별도 확인 |
| Amap | 공식 POI 2.0·입력 힌트 HTML 문서와 약관; **공식 OpenAPI/Discovery는 이번 조사에서 확인 못함** | HTML의 메서드·파라미터·응답 표와 약관 개정일을 추적; 소스 형태가 바뀌면 수집기 수정 |

점검 결과는 `source_url`, `retrieved_at`, `source_updated_at`, `sha256`, `changed_paths`, `review_status`로 남긴다. **공식 문서 diff → 매핑 영향 분석 → 권리 검토 → 승인된 JSON·Markdown 수정** 순서로 처리한다. 구조 자동 추출은 가능하지만 `ID 보관 가능` 같은 계약 판정은 자동 승격하지 않는다. API 키가 생긴 뒤에는 각 공급자에서 검색→선택→ID 재조회 계약 테스트를 추가한다. 현재 API 호출 성공·실제 데이터 품질은 검증하지 않았다.
