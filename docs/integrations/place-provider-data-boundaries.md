# 장소 공급자 데이터의 저장·캐시·표시 경계

작성일: 2026-10-30 · 상태: **기술·운영 설계 제안, 계약 확인 전** · 제품 기준: [POT-SPEC 0.2.0](../service-requirements.md)의 F-01~04, F-07~18, P-01~03, T-05, UC-01·02·08, O-05. 기존 [데이터 권리 조사](../research/data/data-rights-and-research-plan-2026.md)를 현재 공식 문서와 다시 대조한 설계안이다. 제품 명세를 변경하지 않는다.

## 1. 지도 API와 장소 원장은 다른 물건

지도 앱이 쓰는 외부 서비스는 적어도 ① 지도 화면/타일, ② 장소 검색·상세(POI), ③ 주소/좌표 변환, ④ 길찾기, ⑤ 사진·리뷰, ⑥ 예약/웨이팅으로 나뉜다. 한 공급자의 API 키가 이 모든 데이터의 보관·재가공 권한을 주지는 않는다. Point of Taste의 자연어 검색과 리뷰는 장기적으로 반복 조회·추천·분석이 필요하므로 **우리 권리가 확인된 지점 원장**이 중심이어야 한다. 외부 POI는 후보 발견, 일시 표시, 현지 지도 열기, 최신 상태 확인을 맡는다.

```mermaid
flowchart LR
  U[웹·앱] --> A[Java/Kotlin 앱 서버]
  A --> O[(자체 지점·메뉴·리뷰·출처 원장)]
  A --> S[자체 검색 색인]
  A --> P[공급자별 어댑터]
  P --> G[Google/Kakao/Naver/Amap 등]
  P --> T[(허용 범위의 일시 캐시)]
  A --> L[공급자 출처를 구분한 카드]
  O --> L
  T --> L
  A --> Y[Python LLM 서비스]
  O --> Y
```

Python 서비스에는 **AI 입력이 허용된 자료만** 전달한다. 공급자 응답을 잠깐 화면에 보여줄 수 있다는 사실은 임베딩·번역·요약·학습 권한을 뜻하지 않는다. 외부 POI를 내부 색인에 슬쩍 넣거나 다른 지도 위에 섞어 표시하는 것도 별도 검토가 필요하다. Google **Places API** 결과는 지도 위 표시 시 Google Map을 요구하고, 지도 없이 표시하면 로고·귀속 표시를 요구하며, 비Google 지도와의 결합을 제한한다. 다만 **Places UI Kit**에는 비Google 지도 표시의 별도 예외가 있다. 이것도 저장·파생 콘텐츠 이용권을 넓히지는 않는다. [Google Places 정책](https://developers.google.com/maps/documentation/places/web-service/policies), [서비스별 약관 14~15절](https://cloud.google.com/maps-platform/terms/maps-service-terms).

## 2. 보관 단위는 공급자가 아니라 `필드 × 출처 × 용도`

| 분류 | 예시 | 초기 권장 처리 | 이유·주의 |
| --- | --- | --- | --- |
| **자체 영속 원장** | 내부 `place_anchor`, 자체 리뷰/사진, 주인이 제공하고 권한 확인된 메뉴·공지, 독립 검증한 원어명·주소·좌표, 허용된 공공데이터 | PostgreSQL·객체 저장소에 출처/버전/수정·삭제 정책과 함께 보관; 우리 검색·추천의 기본 입력 | 독립 자료라도 정확도·최신성은 별개다. 공공데이터는 레코드/사진별 라이선스와 수정·삭제 통지를 확인한다. |
| **허용된 외부 참조** | Google `place_id`, 계약상 보관 가능한 공급자 ID/원본 링크 | `ExternalReference`로 별도 보관; `place_anchor`를 대체하지 않음 | Google place ID는 저장 예외가 있고 오래된 ID는 갱신 권고가 있다. 이 예외를 Amap·Naver·Kakao ID에 일반화하지 않는다. [Google Place ID](https://developers.google.com/maps/documentation/places/web-service/place-id) |
| **조건부 일시 캐시** | 계약이 허용한 좌표나 상세 필드 | 필드별 `expires_at`, 표시·재사용 목적, 삭제 작업을 둔 별도 저장소; 만료 후 재조회 | Google Places의 **최대 30일 예외는 위도·경도**에 대한 것이며 업체명·주소·사진·리뷰 전체의 30일 허가가 아니다. [Google 서비스별 약관 14.3](https://cloud.google.com/maps-platform/terms/maps-service-terms) |
| **요청/화면 한정 표시** | 공급자 검색 결과의 이름·영업시간·평점·사진 등 보관권이 없는 필드 | 허용된 UI에서 출처·필요한 귀속과 함께 표시; DB·검색 색인·LLM 입력·로그/백업에 남기지 않음 | 응답을 브라우저나 앱이 보여줄 수 있어도 서버의 영속 저장 권한은 별개다. 표시 화면과 지도 조합도 공급자별 확인한다. |
| **미허용/미확인** | 리뷰 본문 재복제, 공급자 사진 재호스팅, POI 전체 색인, 임베딩·AI 요약, 타 공급자로 데이터 전달 | 차단하고 계약·정책 확인 항목으로 남김 | 기능이 기술적으로 가능하다는 이유로 권리를 추정하지 않는다. |

**주의:** 우리 리뷰가 어떤 공급자의 장소 검색 결과를 통해 작성됐더라도 리뷰 원문은 우리 자료일 수 있다. 그러나 그 리뷰를 정확한 실제 지점에 연결하려면 대상 지점을 검토해야 한다. 공급자 응답을 사용자가 그대로 다시 입력하게 하는 것은 독립 수집으로 취급하지 않는다. 개인 저장 목록은 내부 지점 ID 또는 **보관이 허용된 외부 ID**를 대상으로 삼을 수 있지만, 외부 ID만 저장한 항목은 자체 식당 원장이 아니며 재방문 시 공급자 필드를 다시 조회한다. 외부 ID 보관권도 없고 내부 지점을 만들 독립 근거도 없다면 지속 저장 기능의 범위를 제한해야 한다. [정본 P-01~03](../service-requirements.md).

## 3. 현재 공급자별 초기 판정

| 공급자·자료 | 확인된 정책/특성 | Point of Taste의 기본안 | 아직 확인할 것 |
| --- | --- | --- | --- |
| **Google Places** | Places 콘텐츠의 사전 수집·캐시·저장은 예외 외 제한. `place_id` 저장 예외; **Places API** 위경도 최대 30일 임시 캐시. Places API 결과의 지도 위 표시 시 Google Map; 지도 없이 표시 시 로고·귀속. Places UI Kit는 비Google 지도 표시의 별도 예외. 기본 약관은 Google 서비스를 이용한 목록/디렉터리 서비스도 제한한다. [기본 약관 3.2.3](https://cloud.google.com/maps-platform/terms), [Places 정책](https://developers.google.com/maps/documentation/places/web-service/policies), [서비스별 약관](https://cloud.google.com/maps-platform/terms/maps-service-terms), [ID 관리](https://developers.google.com/maps/documentation/places/web-service/place-id) | 자체 지점에 ID 연결·요청 시 상세 조회도 **우리 제품 형태의 계약 적합성 확인을 전제로 한 후보**. Google 내용으로 자체 식당 원장·벡터 색인을 채우지 않음 | 우리 서비스가 금지된 목록/디렉터리로 해석되는지, 자체 콘텐츠와 한 화면에 표시하는 조건, 어떤 API 제품을 쓰는지, 계정 소재지별 약관 |
| **NAVER API HUB 지역 검색** | 검색 API가 네이버 등록 업체를 반환한다. 기존 조사에 특약의 표시·저장·AI 제한이 기록되어 있으나, 이번 확인에서 [개정 공지](https://www.ncloud.com/support/notice/all/2243) 본문은 시행일만 확인되고 세부 특약 원문을 공개 페이지에서 재검증하지 못했다. [API 문서](https://api.ncloud-docs.com/docs/naver-api-hub-search-local) | 자체 랭킹/AI/장소 DB의 원천으로 사용하지 않음. 별도 특약 원문과 서면 답변 확보 전에는 범위를 넓히지 않음 | 계약 판본, 응답/ID/링크 보관, 원형 표시, AI·상업 결합, 클라이언트/서버 캐시의 정확한 허용 범위 |
| **Kakao Local** | 운영정책은 이용 경험 개선 목적 외 캐시, 최신 데이터로 유지하지 않는 캐시, 승인 없는 검색 엔진/디렉터리 입력을 제한한다. [카카오 운영정책 제5조 20·30호](https://developers.kakao.com/terms/ko/site-policies) | 지점 후보 확인·공식 카카오맵 연결의 보조 경로로 검토; 자체 원장 대량 축적은 하지 않음 | 상품별 ID/필드 보관, 허용 캐시 기간, 지도 외 카드와 다른 공급자 지도 결합 |
| **Amap/高德** | 약관은 저장·캐시·번역·파생 DB 등을 제한하고 별도 권한을 요구한다. 제7.9조는 제7.1~7.8조가 상충하는 오프라인 계약보다 우선한다고도 명시한다. [Amap 약관 3.7·7.3·7.9](https://lbs.amap.com/pages/terms/) | 중국 현지 후보 조회/공식 앱 이동을 우선 검토. POI ID·명칭·좌표 장기 보관이나 AI 결합은 명시 권한 전 보류 | 한국 법인 계정, 해외 사용자 제공, POI ID 보관, 자체 리뷰 결합, 서면 특약과 제7.9조 관계. [중국 공급자 검토](../research/china/china-place-source-strategy.md) |
| **Foursquare OS Places 데이터셋** | 별도 공개 **데이터셋**에 `fsq_place_id`, 이름, 주소, 좌표 등이 있고 Apache 2.0과 NOTICE 조건이 적용된다. 실시간 Places **API의 계약과 혼동하지 않는다**. [스키마](https://docs.foursquare.com/data-products/docs/places-os-data-schema), [라이선스 공지](https://opensource.foursquare.com/places-notice-txt/) | 재이용 조건을 확인해 자체 원장의 초기 후보로 적재하고, 사용자가 검색·선택하면 이름·주소·좌표를 출처와 함께 등록할 수 있는지 검증 | 국가/도시별 식당 커버리지·오매칭·폐업·갱신 주기, API 사용 시 별도 권리, 원자료에 포함된 제3자 속성의 범위 |
| **OpenStreetMap 및 허용된 공공데이터** | OSM 자료는 ODbL 출처 표시·파생 DB 공유 조건을 준수하면 보관·가공 가능하다. 공용 Nominatim은 앱 전체 1 req/s 등 별도 사용 제한. [OSM 라이선스](https://www.openstreetmap.org/copyright), [Nominatim 정책](https://operations.osmfoundation.org/policies/nominatim/) | 자체 지점 원장의 후보·배경 지도 실험에 검토하되 ODbL 영향과 원천 분리를 설계. 대량 검색은 공용 Nominatim에 기대지 않음 | OSM과 자체/공급자 데이터의 DB 결합 방식, 지역별 식당 커버리지, 공공데이터 레코드·사진별 라이선스 |

이 표는 **현재 공식 공개 자료로 확인된 기본값**이다. 실제 구매 계약·추가 허가가 더 넓거나 좁은 권한을 정할 수 있다. 공급자 교체 가능성을 위해 어댑터마다 `기능`, `필드`, `국가`, `계정/계약 판본`, `표시 화면`, `보관`, `캐시 기간`, `AI 입력`, `출처 표시`, `삭제 의무`를 기록한다.

## 4. `검색`, `장소 찾기`, `추가`는 서로 다른 작업

사용자가 식당을 찾는 화면과 운영 원장에 지점을 추가하는 작업은 같은 공급자 검색 API를 호출할 수 있다. 그러나 **API 응답을 사용한 목적과 다음에 쓰는 데이터가 다르므로 저장 경계를 별도로 설계**한다. 특히 `검색 결과에 나타남 → 우리 장소로 등록됨`은 자동 전이가 아니다.

| 작업 | 사용자의 의도 | 우선 읽는 우리 데이터 | 외부에서 요청할 데이터 | 응답 뒤 우리 쪽에 남길 데이터 |
| --- | --- | --- | --- | --- |
| **A. 음식·조건 탐색** | `성수에서 두꺼운 삼겹살, 멜젓`처럼 조건에 맞는 곳 발견 | 권리 확보된 지점·메뉴·주인 정보·우리 리뷰/허용된 파생 메타데이터·영업 주장 | 원칙적으로 자체 추천 근거를 만들기 위해 외부 POI를 긁지 않음. 현재 영업·방문 링크 등 특정 필드는 허용된 API/화면에서 필요할 때 조회 | 검색 의도·사용자 선택 등 우리 행동 데이터만 정책에 따라 저장. 외부 콘텐츠를 자체 추천 인덱스에 넣지 않음 |
| **B. 정확한 장소 찾기** | 사용자가 이미 아는 지점의 원어명·주소·지도 목적지를 확인 | 내부 지점·별칭·확인된 외부 참조·이전/동명 상태 | 자체 결과가 모호하거나 없으면 적합한 공급자의 **검색/상세 결과**를 요청. 공급자별 표시 조건에 맞는 별도 결과 영역 또는 공식 앱 이동 | 확인 전에는 외부 응답의 업체명·주소·좌표를 영구 저장하지 않음. 허용된 ID/링크와 사용자가 선택했다는 사실만 목적에 맞게 보관 가능 |
| **C. 장소 추가·연결 신청** | 리뷰·주인 정보·메뉴를 달 지점이 우리 DB에 없음 | 기존 지점/후보 중복 검사, 공공·개방 자료, 이용자/주인 직접 제출 자료와 근거 | 외부 검색은 **동일 지점 여부를 판별할 후보**로만 사용. 필요하면 ID/상세를 확인하되 우리 원장의 원천으로 복사하지 않음 | 독립 근거로 확인된 지점 주장과 내부 ID, 신청·검토 이력. 공급자 ID는 보관권이 있는 경우에만 별도 매핑 |
| **D. 장소 저장** | 나중에 같은 곳을 다시 찾음 | 내부 지점 ID 또는 보관이 허용된 외부 ID, 사용자의 목록·메모 | 재방문 시 외부 상세/상태를 다시 조회 | 사용자의 저장 행과 허용된 대상 식별자. 외부 표시 필드의 과거 스냅샷은 허가 없이 저장하지 않음 |

**A와 B의 차이:** A는 우리 근거를 사용한 **자체 순위·자연어 설명**이 핵심이다. B는 검색자가 이미 지점을 알고 있을 때 공급자의 **장소 식별·이동** 기능이 유용하다. B의 외부 결과를 A의 추천 후보에 무조건 합치면, 공급자 순위·콘텐츠를 변형하거나 AI 입력·비허용 지도에 결합할 수 있다. 따라서 `provider_search_allowed`, `combined_card_allowed`, `rerank_allowed`, `ai_input_allowed`, `map_surface_allowed`가 모두 별도 권한이다. NAVER API HUB 지역 검색은 검색어에 대해 업체명·주소·링크 등을 반환하지만, 이것만으로 내부 추천의 사용권이 생기지는 않는다. [지역 검색 API](https://api.ncloud-docs.com/docs/naver-api-hub-search-local), [Google Places 표시 정책](https://developers.google.com/maps/documentation/places/web-service/policies).

### C. 장소 추가의 상태 전이

```text
요청 시 외부 검색 결과 ──선택──> 외부 참조 임시 후보
                                  │ 공급자 ID 보관권만 확인
                                  └──> 외부 ID 기반 개인 저장 후보 (우리 식당 원장은 아님)

사용자·주인·허용된 공공/개방 자료 ──증거 제출──> 자체 지점 후보
                                                  │ 동명·이전·지점 검토
                                                  └──> place_anchor + 출처별 장소 주장
                                                           │ 허용된 경우에만
                                                           └──> 외부 ID 매핑
```

`외부 참조 임시 후보`는 검색 응답의 수명만 가진다. Google `place_id`처럼 ID 보관이 허용되면 **개인 저장 목록의 대상 참조**로 쓸 수 있지만, 그 자체가 우리 지점의 이름·주소·좌표·메뉴를 영구 보관할 권리를 주지 않는다. 다른 공급자는 ID 보관 자체가 미확인일 수 있다. 공급자 ID를 찾을 수 없거나 폐기되면 원래 지점이 무엇인지 다시 확인하며 임의의 동명 지점으로 옮기지 않는다. [Google Place ID 안내](https://developers.google.com/maps/documentation/places/web-service/place-id), [정본 P-02~03](../service-requirements.md).

### `등록하기`를 눌렀을 때 실제 저장 가능한 행

아래 표는 **Google Places API 결과만** 후보 출처인 상황이다. 반대로 재이용 가능한 공공 원장, Foursquare OS Places 데이터셋, 권한을 확인한 주인/이용자 제출 자료를 검색 원천으로 쓰면, 그 원천이 허용한 이름·주소·좌표를 등록 폼에 자동 입력하고 출처와 함께 우리 원장에 저장하는 경로가 가능하다. **검색 자동완성의 편리함과 저장 권리는 별개**이며, 같은 Foursquare라도 공개 데이터셋과 상용/API 응답의 이용 조건은 별도로 확인한다. [Foursquare OS 스키마](https://docs.foursquare.com/data-products/docs/places-os-data-schema), [데이터셋 NOTICE](https://opensource.foursquare.com/places-notice-txt/).

| 값 | Google Places API 결과를 선택한 경우의 기본 판정 | 우리 원장에서의 형태 |
| --- | --- | --- |
| 이용자가 직접 타이핑한 검색어·가게 이름 표현 | 이용자가 입력한 **검색어/주장**으로 목적·보관기간에 맞춰 기록할 수 있으나 실제 지점의 공식 상호로 자동 확정하지 않음. 자동완성 후보를 선택해 채워진 공급자 명칭은 직접 입력한 값과 구분 | `SearchIntent` 또는 `UserPlaceClaim`, 검증 전 `PlaceName`의 공식명으로 승격 금지 |
| `user_id`, 선택 시각, 등록 목적(저장/리뷰/주인 신청), 사용자가 직접 쓴 메모·리뷰 | **우리 쪽에서 생성된 사실**로 보관 가능. 개인정보/콘텐츠 동의와 보관 정책은 별도 | `SavedPlace` 또는 제출/검토 이력 |
| 내부 UUID, 상태(`external_reference_only`/`candidate`/`verified`) | **우리 시스템의 식별·검토 상태**로 생성 가능. 단, 외부 결과를 수집한 디렉터리로 변형하지 않음 | `PlaceAnchor` 또는 분리된 후보/저장 참조. 어느 시점에 생성할지는 제품 정책 |
| Google `place_id` | API 문서상 장기 보관 예외. 다만 제품의 **디렉터리 사용 적합성**은 별개 | 허용 시 `ExternalReference(provider, id, checked_at, rights_basis)` |
| Google이 반환한 이름·주소·전화·웹사이트·영업시간·평점·리뷰·사진 | Places API 응답이라는 이유만으로 영구 저장할 수 없음 | 요청 시 허용된 UI 표시. 직접 제출·허용된 공공자료 등 **독립 원천**이 있으면 그 원천의 별도 주장으로 보관 |
| Google Places API의 위경도 | 서비스별 약관의 **최대 30일 임시 캐시** 예외. 내부 영구 좌표로 승격하지 않음 | 허용 시 만료·삭제가 있는 `ProviderCache`; 독립 좌표가 있다면 별개 `PlaceClaim` |

이것은 **Google Places API의 공개 약관 기준 예시**이지 모든 공급자의 공통 규칙이 아니다. 특히 Google 기본 약관 3.2.3(d)는 목록/디렉터리 서비스에서 Google Maps Core Services를 쓰는 것을 제한한다. 따라서 `place_id`를 저장할 수 있다는 사실만으로 Point of Taste의 등록·리뷰 모델 전체가 허용된다고 결론 내릴 수 없다. 실제 제품 시나리오를 제시해 공급자에게 확인해야 한다. 같은 Google 내에서도 **Geocoding API**에는 목적이 한정된 주소/좌표 보관 예외가 따로 있으므로 Places 규칙을 다른 API에 자동 적용하지 않는다. [Google 기본 약관](https://cloud.google.com/maps-platform/terms), [서비스별 약관 6·14~15절](https://cloud.google.com/maps-platform/terms/maps-service-terms).

**리뷰/주인 정보는 한 단계 더 엄격하다.** 리뷰 원문을 접수하더라도 대상 지점이 미확정이면 공개·지점별 집계 전에 대상 확인이 필요하다. 주인 계정의 장소 추가 신청은 권한 확인과 지점 확인을 함께 거친다. `접수 후 보류`, 필요한 증거, 보류 중 리뷰/공지의 노출 범위는 아직 제품 정책 제안이며 UC-10~13, O-01·03·05의 결정이 선행된다. 이 흐름에서 외부 검색 결과를 사용자가 다시 타이핑하게 하여 자체 자료로 가장하지 않는다.

### 읽기와 쓰기의 데이터 계약

| 계층/모델 | 장기 보관 대상 | 조회·갱신 방식 |
| --- | --- | --- |
| `PlaceAnchor`, `PlaceClaim`, `Menu`, `Review` | 권리와 출처가 확인된 우리 지점 식별·메뉴·경험 원장 | 앱 서버가 PostgreSQL에서 관리; 자체 검색 색인과 Python에 전달할 근거의 원천 |
| `PlaceCandidate`, `ResolutionCase` | 독립 자료로 제출된 지점 후보와 중복/이전 검토 이력 | 외부 결과 사본은 넣지 않음; 승인/반려/보류를 기록 |
| `ExternalReference` | 공급자별 **보관 허용 ID/링크만** | 지점과 1:1을 가정하지 않고 매핑 상태·확인 시각·권리 근거를 기록 |
| `ProviderResult` | 원칙적으로 없음 | 요청 범위 메모리 객체. 공급자별 표시 영역으로 전달하고 로그에서 본문을 제외 |
| `ProviderCache` | 계약이 필드·목적·기간을 허용한 값만 | 별도 TTL/삭제와 제공자 귀속. 자체 원장이나 벡터 색인으로 자동 승격 금지 |
| `SavedPlace` | 이용자의 선택·목록·메모와 허용된 대상 참조 | 내부 지점이면 즉시 우리 카드, 외부 ID뿐이면 재방문 시 허용된 공급자 조회 |

재방문 때 우리 원장은 즉시 읽되 공급자가 소유한 현재 영업시간·평점/사진·예약 상태는 허용 범위에서 다시 조회한다. 공급자 장애나 계약 만료 시 과거 응답을 현재 사실로 표시하지 않는다. 지점 이전·폐업·동명 분쟁은 내부 관계를 검토 상태로 바꾸고 리뷰/저장 연결을 자동으로 다른 지점에 옮기지 않는다.

물리적으로는 `owned_place/claim/review/menu`, `place_candidate/resolution_case`, `external_reference`, `provider_cache`를 분리하고 각각 다른 보관·백업·접근 정책을 적용한다. `provider_cache`에는 **허용된 필드만** 넣으며 `provider`, `field`, `source_api`, `terms_version`, `purpose`, `retrieved_at`, `expires_at`, `attribution`, `ai_allowed`, `persist_basis`를 기록한다. 기본값은 `persist_allowed=false`, `ai_allowed=false`다. TTL은 통일 숫자가 아니라 **공급자·API·필드·계약별 정책 값**이다. HTTP/CDN/브라우저 캐시와 애플리케이션 로그에도 같은 경계를 적용한다.

## 5. 먼저 결정할 계약 질문

첫 도입 대상 공급자마다 다음을 서면으로 확인한다: **① 검색/상세/지도/경로/사진 중 허용 API ② 지점 ID 영구 보관·갱신 ③ 이름·주소·좌표·영업·평점·사진의 필드별 캐시와 기간 ④ 우리 리뷰·메뉴와 같은 카드에 표시 ⑤ 자체 순위/검색 색인/임베딩/LLM 입력 ⑥ 타 지도·외부 앱 연결 ⑦ 해외 법인·해외 이용자 제공 ⑧ 변경·삭제·귀속 의무 ⑨ 요금·쿼터·장애 시 표시**. 어느 항목도 `API 호출 가능`에서 자동으로 따라오지 않는다.
