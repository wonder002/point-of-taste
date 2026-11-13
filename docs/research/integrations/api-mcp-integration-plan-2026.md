# API·MCP·제휴 연동 실행안 (2026-10-25)

## 1. 결론과 판단 기준

우리 제품의 핵심은 `장소 검색 API를 채팅 화면에 붙이는 것`이 아니라, **여행자의 언어로 묻고 → 정확한 지점을 식별하고 → 우리 리뷰·메뉴·식당주인 정보로 취향과 제약을 판단하고 → 현지 서비스에서 방문을 완료하게 하는 것**이다. 그러므로 외부 공급자는 장소 발견·현행 상태·이동·예약 실행을 맡고, 우리 서비스는 직접 수집한 경험과 설명을 맡는다.

**API 문서의 존재, 계정으로 호출할 수 있음, 상업 서비스에서 표시할 수 있음, 응답을 보관·AI에 넣을 수 있음, 타사 리뷰와 섞을 수 있음, 예약을 대신 생성할 수 있음은 각각 다른 권한이다.** 특히 MCP는 호출 방식이며 데이터 이용 계약을 확장하지 않는다. 공급자별로 `계정 자격 → 호출 권한 → 상업·해외 제공 → 표시·귀속 → 저장 → AI 사용 → 쓰기/예약 → 비용`을 따로 승인받는다.

아래 상태는 `공개 문서로 확인`, `신청·심사`, `개별 제휴`, `공개 경로 미확인`으로 구분한다. 문서에 공개 API가 없다는 것은 비공개 제휴가 불가능하다는 뜻이 아니다. 권한 조건은 출시 전 계약·약관 원문으로 재확인해야 한다.

## 2. 기능별 공급자 지도

| 기능 | 실제 API·MCP 또는 경로 | 현재 접근성 | 우리 제품에서 맡길 일 | 출시 판단 |
|---|---|---|---|---|
| 한국·해외 지점 검색 | [Google Places API (New) Text Search/Details](https://developers.google.com/maps/documentation/places/web-service/op-overview) | Cloud 프로젝트·결제·키로 신청 가능. 필드별 과금 | 사용자가 찾는 지점 후보와 실시간 상세 조회, Google 지도 연결 | **초기 도입 후보.** Places 콘텐츠는 원칙적으로 장기 저장 금지, `place_id`는 예외. 자체 리뷰/메뉴 인덱스로 사용하지 않는다. [정책](https://developers.google.com/maps/documentation/places/web-service/policies), [ID 정책](https://developers.google.com/maps/documentation/places/web-service/place-id) |
| 한국 지점 보조 검색 | [Kakao Local 키워드·카테고리 검색](https://developers.kakao.com/docs/ko/local/dev-guide) | 앱 REST API 키로 호출 가능, 쿼터·이용정책 확인 필요 | 한글 지점명 검색, 주소·좌표·카카오맵 URL 확인 | **기술 검증 후보.** 저장·재표시·다른 지도와 결합 조건은 별도 법무/제휴 확인. 식당 정보 수정 API는 아니다. |
| 한국 지점 보조 검색 | [NAVER API HUB 지역 검색](https://api.ncloud-docs.com/docs/naver-api-hub-search-local) | NAVER Cloud 계정·API 상품 신청 | 원본 검색 결과를 별도 영역에서 제공하거나 네이버 이동 | **핵심 자연어 검색에서 제외 권고.** [2026년 개정 약관 공지](https://www.ncloud.com/support/notice/all/2243)의 독립·원형 표시, 저장·AI 입력·수익화 제한을 검토하면 자체 카드·랭킹·LLM 근거와 결합하기 어렵다. 상업 사용 모델은 서면 질의 후 결정. 기존 개발자센터 검색 API와 [이관 일정](https://developers.naver.com/notice/article/32530)을 혼동하지 않는다. |
| 한국 관광 다국어 기초 데이터 | [한국관광공사 TourAPI/한국관광콘텐츠랩](https://api.visitkorea.or.kr/) | 개발키 발급 후 운영계정 신청·심사 | 일부 음식점·관광지 기초 정보, 영문·일문·중문 등 제공 범위 검증 | **기초 데이터 후보.** 음식점 전체 목록, 메뉴·알레르기·현재 영업·방문 후기의 대체재는 아니다. 콘텐츠별 이용조건·갱신주기·상업 이용을 확인한다. |
| 중국 본토 지점 검색·길찾기 | [高德 POI 2.0 Web API](https://lbs.amap.com/api/webservice/guide/api/newpoisearch), [공식 MCP](https://lbs.amap.com/api/mcp-server/gettingstarted) | Web API 키 또는 MCP 키. 한국 법인 자격·상업 이용·보관은 별도 협의 | 중국어 지점 후보, 지점 ID·좌표, 주변·경로 검색 | **우선 제휴 타깃.** 공식 MCP는 Streamable HTTP `https://mcp.amap.com/mcp?key=…`와 npm 패키지를 제공하지만 POI 재배포·영구 저장·LLM 사용 허가는 아니다. 공개 API의 v5 POI 2.0과 오래된 v3 예제를 섞지 않는다. [약관](https://lbs.amap.com/pages/terms/)과 [해외 법인 FAQ](https://developer.amap.com/faq/account/information/40457)를 계약 담당자에게 재확인. |
| 중국 본토 대체 지도 | [腾讯位置服务 WebServiceAPI·공식 MCP](https://developer.cloud.tencent.com/mcp/server/11471) | 계정·키·해당 WebServiceAPI 권한 및 쿼터 필요 | 지점 검색·상세·경로·거리 행렬의 기술 대체안 | **동시 계약 검증.** Tencent 공식 설명 자체가 MCP가 WebServiceAPI 권한/쿼터에 종속된다고 명시한다. 해외 제공·저장·AI 응답·자체 리뷰 결합을 서면 확인. |
| 국내 예약·웨이팅 | [캐치테이블 비즈 공식 입점](https://biz.catchtable.co.kr/n/main), 캐치테이블 글로벌 앱 | 식당 입점 경로 확인. 일반 여행자 대신 예약 생성·상태 조회하는 공개 API는 이번 조사에서 확인 못함 | 정확한 지점의 공식 예약·웨이팅 채널로 이동 | **초기는 딥링크/앱 안내.** 직접 예약·대기 상태를 표시하려면 소비자 예약 API 또는 제휴 계약, 지점 매핑, 취소·노쇼·결제 정책이 필요. |
| 중국 예약·대기 | [美团 기술서비스협력센터](https://developer.meituan.com/ability-center/list), [小红书 미니프로그램](https://miniapp.xiaohongshu.com/doc/DC137160) | 주로 매장/기술 서비스 사업자 온보딩·위임 | 확인된 지점의 공식 예약·대기·미니프로그램으로 연결 | **초기는 현지 채널 연결.** Meituan에 예약·대기 능력이 있어도 임의의 식당에 대한 소비자 예약 권한은 아니다. 小红书는 POI에 미니프로그램 예약 서비스를 거는 매장 측 경로다. |
| 식당주인 → Google 지도 게시 | [Google Business Profile APIs](https://developers.google.com/my-business/content/overview) | [프로젝트 접근 승인](https://developers.google.com/my-business/content/basic-setup), 식당 OAuth·지점 권한 필요 | 승인된 영업시간·설명·게시물 등 지원 필드 수정, 상태 추적 | **신청·심사 후.** 주인의 구체적 사전 동의가 필요하고 API 성공과 실제 공개는 별개다. [정책](https://developers.google.com/my-business/content/policies) |
| 식당주인 → Apple 지도 게시 | [Apple Business 파트너/위임](https://business.apple.com/docs/onboarding-guide/place-card) | 파트너 자격·주인 위임 | 지원되는 카드 필드·액션 링크 관리 | **파트너 신청 후.** 초기에는 주인용 수정 초안과 공식 포털 이동. |
| 식당주인 → NAVER·Kakao 게시 | [NAVER 스마트플레이스](https://help.naver.com/service/30026/contents/20460?lang=ko&osType=COMMONOS), [Kakao 매장관리](https://kakaobusiness.gitbook.io/main/channel/run/mystore) | 공식 주인 관리 화면 확인. 범용 외부 쓰기 API는 공개 문서에서 미확인 | 플랫폼별 수정안·증빙 생성, 주인의 제출·반영 확인 | **초기는 사람을 통한 제출.** `원클릭 자동 동기화`로 판매하지 않는다. 정식 파트너 API를 요청한다. |
| 영수증 글자 인식 | [CLOVA OCR 영수증 인식](https://api.ncloud-docs.com/docs/en/ai-application-service-ocr), [Google Cloud Vision OCR](https://docs.cloud.google.com/vision/docs/ocr) | 과금 계정·키로 사용 가능 | 식당명·날짜·주문 내역 후보 추출 | **자체 구현 가능.** OCR은 방문 증명 API가 아니다. 중복·도용 탐지, 사용자 이의제기, 개인정보 최소화는 우리 운영 책임. |

### 빠져 있는 API가 의미하는 것

- **알레르기·할랄·원재료:** 일반 지도 API의 음식점 카테고리나 평점으로 판정할 수 없다. 식당주인 메뉴별 입력, 포장·공식 메뉴 근거, 사용자의 현장 제보를 별도 스키마로 쌓고 `주인 확인 / 메뉴 근거 / 리뷰 추정 / 미확인`을 표시한다. 종교적 적합성은 인증기관·인증 범위를 확인하기 전 `할랄 인증`이라 표현하지 않는다.
- **맛의 세밀한 표현:** `덜 달다`, `마늘이 강하다`, `멜젓`, `숯불에 구워준다`, `콜키지 무료`는 지도 제공자의 고정 필드가 아니다. 우리 리뷰·메뉴·주인 답변에서 근거 문장을 찾고, 조건별로 확실/불확실/반증을 표시한다.
- **체인·본점·뷰가 좋은 특정 지점:** 공급자의 브랜드 검색만으로 특정 지점의 속성이 증명되지 않는다. 브랜드와 지점의 관계, `본점/대표지점/작품 등장/뷰가 유명함`은 출처가 있는 자체 주장으로 관리한다.
- **영수증 리뷰 인증:** 네이버의 방문 인증을 가져오는 공개 API는 확인되지 않았다. OCR을 써도 `문서와 방문이 일치할 가능성`만 판단한다. [네이버 공식 인증 설명](https://help.naver.com/service/19485/contents/9766)을 그대로 우리 배지로 복제하지 않는다.

## 3. 제품에서의 실제 호출 흐름

### A. 한국 방문자가 영어로 찾는다

> “Hongdae에서 지금 영업 중이고, 숯불에 구워주는 두꺼운 삼겹살과 멜젓이 있는 곳. 너무 달지 않았으면 좋겠어.”

1. 우리 자연어 파서가 지역, 시간, 음식, 서비스, 맛 조건을 구조화한다. 외부 지도 응답을 LLM에 넣는 것은 공급자별 허가가 있을 때만 한다.
2. **우리 자체 리뷰·메뉴·주인 공지 인덱스**에서 멜젓·직접 구워줌·단맛 근거를 찾는다. 이 축은 처음부터 모두 열거하지 않고 원문 인용+동의어·다국어 표현으로 검색한다.
3. 후보 지점의 현행 식별/영업 여부는 허용된 Places·Kakao API로 필요할 때 조회한다. Google Places Text Search에는 `openNow`와 `FieldMask`가 있으나, 모든 맛 조건을 외부 지도 검색의 필드로 강제하지 않는다. [공식 문서](https://developers.google.com/maps/documentation/places/web-service/text-search)
4. 답변 카드에 `이 조건의 근거`, `주인 확인 시점`, `영업 정보 확인 시점`, `방문/예약 버튼`을 각각 둔다. 영업시간 API 값과 임시 휴업은 다를 수 있으므로 `영업 확정`으로 단정하지 않는다.
5. 외부 결과를 표시할 때 로고·귀속·지도 사용 제한을 지키며 자체 리뷰의 출처와 구분한다. [Google 표시 정책](https://developers.google.com/maps/documentation/places/web-service/policies)

### B. 한국인이 상하이에서 중국어 지점을 찾는다

1. 한국어 의도를 중국어 검색어 후보로 변환하지만, 지도 검색 결과의 중국어 상호·주소를 임의로 번역해 지점 ID처럼 취급하지 않는다.
2. 계약된 Amap 또는 Tencent에서 **지점 후보와 경로**를 조회한다. 한 브랜드에 여러 지점이 있으면 본점·뷰 지점 같은 자체 근거를 겹쳐 보여주고, 사용자가 최종 지점을 선택하게 한다.
3. 일정 계산은 `유니크한 지점`을 먼저 고정하고, 체인 후보를 경로 주변에 배치한다. 거리·이동시간은 공식 경로 API가 허용될 때 갱신한다. 이동시간과 대기시간은 별개로 표시한다.
4. 식당을 선택하면 지점과 연결된 Amap 지도, Dianping/Meituan 예약·대기, 브랜드 미니프로그램의 **정확한 채널**로 이동한다. 연결이 검증되지 않은 지점은 검색어 복사와 사용법 안내만 제공한다.

### C. 식당주인이 “돼지고기 육수 메뉴가 생겼고 월요일은 쉰다”고 말한다

1. 비서는 문장을 `지점`, `메뉴·원재료`, `휴무 시작일`, `외부 채널`로 쪼개고 원재료의 위험성을 주인에게 재확인한다.
2. 주인이 **우리 서비스의 공지**를 승인하면 즉시 게시한다. 외부 지도별 필드가 다르므로 채널별 수정안을 별도 생성한다.
3. Google은 접근 승인·OAuth·해당 지점 권한이 있으면 명시적 승인을 남기고 API 전송한다. Apple은 파트너 위임 후 가능 범위만 전송한다. NAVER·Kakao는 주인이 공식 화면에 제출하도록 돕는다.
4. 각 채널의 상태를 `초안 → 주인 승인 → 제출/전송 → 플랫폼 검토 → 실제 공개 확인/반려`로 추적한다. API 응답 200은 여행자에게 공개됐다는 뜻이 아니다.

## 4. 데이터·권한 설계

### 어댑터가 실제로 호출하는 최소 기능

| 내부 함수 | 외부 호출 예 | 요청/응답에서 필요한 최소값 | 저장과 실행 경계 |
|---|---|---|---|
| `findPlaceCandidates(query, area)` | Google `POST https://places.googleapis.com/v1/places:searchText` + `X-Goog-FieldMask`, Kakao `GET /v2/local/search/keyword.json`, Amap POI 2.0 `/v5/place/text`, Tencent `placeSuggestion` | 검색 문장, 지역·언어 → 공급자 ID·표시명·위치·원본 URL | 후보 응답은 계약상 허용된 화면에만 표시. 자체 장소 레코드로 자동 복사하지 않음 |
| `getPlaceStatus(providerId)` | Google Place Details (New), Amap `/v5/place/detail`, Tencent `placeDetail` | 지점 ID → 갱신 가능한 영업시간·상태·출처 시각 | `지금 영업 중`은 조회 시점의 공급자 진술. 임시 휴무와 주문 가능 여부를 별도로 확인 |
| `getRoute(origin, destination)` | Amap 경로 API/MCP 또는 Tencent `directionTransit`, `directionWalking`, `matrix` | 확정된 지점 좌표 → 이동시간·경로 | 동선 계산에만 사용. 여행자의 식사 예약 상태로 전환하지 않음 |
| `publishOwnerChange(channel, location, patch)` | 승인된 GBP Business Information/게시물 API, Apple 파트너 API | 식당 OAuth·지점 권한·필드별 승인·변경안 | `전송 성공` 뒤 별도 공개 확인. 미지원 NAVER·Kakao 채널은 작업 지시서 생성 |
| `extractReceipt(image)` | CLOVA OCR Receipt 또는 Vision `DOCUMENT_TEXT_DETECTION` | 업로드된 이미지 → 추출 후보 | OCR 결과를 방문 확정으로 승격하지 않음. 카드·개인정보 마스킹과 삭제 정책 적용 |

Google Places의 `FieldMask`는 표시할 항목과 과금을 동시에 좌우한다. 검색에 `id`, `displayName`, `formattedAddress` 등 필요한 필드만 요청하고, 영업시간·사진 등은 사용자가 특정 지점을 열 때 조회한다. 실제 필드별 청구 등급은 출시 시점의 [공식 과금표](https://developers.google.com/maps/documentation/places/web-service/usage-and-billing)로 계산한다. Kakao Local은 [REST API 키를 `Authorization: KakaoAK ...` 헤더](https://developers.kakao.com/docs/ko/local/dev-guide)에 넣는다. Amap MCP의 키는 서버 비밀로 관리하고 브라우저·LLM 프롬프트·분석 로그에 노출하지 않는다.

공급자 응답이 시간 초과·쿼터 초과·권한 오류이면 **우리 자체 데이터가 있는 카드만 남기고 `현행 상태 미확인`으로 강등**한다. 다른 공급자의 값으로 몰래 대체해 동일한 출처처럼 보이지 않게 한다. 지도 ID가 여러 지점을 가리키거나 변경된 경우에는 자동 병합하지 않고 지점 검토 큐로 보낸다.

`PlaceAnchor`는 우리 내부 UUID에 외부 공급자 ID를 연결한다. Google `place_id`는 저장 예외가 명시되어 있지만, Google 장소명·주소·사진·리뷰를 그 ID와 함께 영구 보관해 자체 디렉터리를 만들 수 있다는 뜻은 아니다. 다른 공급자의 ID 저장도 같은 권리가 있다고 유추하지 않는다. [Google ID 안내](https://developers.google.com/maps/documentation/places/web-service/place-id)

각 필드에는 `값`, `원천`, `이용권한`, `취득시각`, `검증시각`, `신뢰상태`를 붙인다. 리뷰 원문·메뉴·주인 공지는 우리 권리로 확보한 데이터만 검색 색인과 LLM 근거에 넣는다. 외부 API는 `ProviderAdapter`별로 표시/저장/AI 허용 정책을 코드에서 강제한다. 예를 들어 `canPersist=false`인 응답은 로그·캐시·벡터 DB로 복사하지 않는다. 모델 입력 가능 여부는 공급자마다 별도 플래그로 관리한다.

MCP는 두 층으로 쓴다. **제품 런타임**은 계약된 API 어댑터를 통해 호출 횟수·필드·출처·오류를 통제한다. **내부 조사·운영 도구**는 Amap/Tencent 공식 MCP로 지점 조사나 경로 검증을 수행할 수 있지만, 그 결과를 자동으로 제품 DB에 승격하지 않는다. AI 에이전트가 MCP 도구를 여러 번 호출할 수 있으므로 별도 쿼터·비용 상한을 둔다. Tencent 공식 문서도 MCP 호출이 기저 WebServiceAPI 권한과 쿼터를 소비한다고 명시한다. [공식 설명](https://developer.cloud.tencent.com/mcp/server/11471)

공급자별 최소 운영 지표는 `검색 호출/성공률/비용`, `지점 선택 오류`, `영업시간 오판 신고`, `예약 링크 도달·완료 확인`, `주인 변경 공개까지 시간`, `계약상 보관/AI 위반 건수`다. Google은 FieldMask에 따라 청구 SKU가 달라지므로 검색에는 최소 필드, 상세 화면에는 필요한 추가 필드만 요청한다. [과금 안내](https://developers.google.com/maps/documentation/places/web-service/usage-and-billing)

## 5. 실제로 보내야 할 제휴·권한 요청서

| 상대 | 요청할 권한·답변 | 권한이 없을 때 제품 경로 |
|---|---|---|
| Google Maps Platform | Places의 상업적 서비스 구성, 자체 리뷰와 병렬 표시, AI 추론 입력 가능 범위, 사진·리뷰·영업시간 표시와 갱신, 국가별 비용·쿼터 | 정책이 명확한 필드만 조회·표시. 자체 리뷰는 독립 데이터로 제공 |
| Google Business Profile | 멀티매장 SaaS 접근 승인, OAuth 지점 위임, 수정 가능한 필드, 검토·공개 상태 조회, 게시물·리뷰 답변 가능 범위 | 주인에게 공식 관리 화면과 수정 초안 제공 |
| NAVER Cloud / 스마트플레이스 | API HUB 검색결과를 상업 앱·AI 검색에 사용할 수 있는지, 자체 결과와 결합·보관·수익화 조건, 스마트플레이스 주인 위임 쓰기 제휴 여부 | API HUB를 핵심 추천에 사용하지 않음. 네이버 지도/스마트플레이스 공식 화면으로 연결 |
| Kakao | Local 결과 저장·자체 리뷰와 결합·지도/로고 표시 조건, 매장관리 대행 API/파트너 자격 | 조회는 승인된 범위만, 수정은 주인용 가이드 |
| Amap / Tencent | 한국 법인 자격, 중국 밖 이용자 제공, POI ID·상호·주소 저장, 자체 리뷰 결합, 번역·LLM 실시간 입력, 지도·경로 표시, 상업 라이선스, 쿼터·단가 | 중국어 명칭과 공식 앱 이동만 지원. 자체 독립 리뷰만 보유 |
| 캐치테이블 | 국내·글로벌 동일 지점 ID 매핑, 공식 앱 딥링크, 여행자 예약·웨이팅 생성/변경/취소 API, 상태 웹훅, 결제·노쇼·고객지원 책임 | 정확한 지점의 공식 예약 화면 안내. 예약 완료로 표시하지 않음 |
| Meituan/Dianping·小红书 | 한국 법인/현지 파트너 자격, 소비자 예약 또는 매장 기술 서비스 범위, 지점 매핑, 미니프로그램 딥링크, 상태 조회·취소, 중국 개인정보·결제 책임 | 현지 앱으로 이동하고 중국어 지점명·예약 절차 번역 안내 |
| 한국관광공사 | 상업 사용, 식당 데이터 범위·언어·갱신주기, 콘텐츠 저장·수정·출처 표기, 운영계정 승인 | 확인된 데이터만 기초 설명에 활용 |

**요청 순서:** (1) Google Places·Kakao·TourAPI 개발키로 최소 검색 검증 → (2) Amap/Tencent에 계약·권한을 병렬 질의 → (3) 캐치테이블과 지도별 주인 게시 제휴를 지점 사례 10곳으로 제안 → (4) 권한 회신에 맞춰 자동 연동 범위를 확정한다. 어느 단계에서도 외부 데이터의 크롤링·우회 저장을 출시 일정의 전제로 삼지 않는다.

## 6. 첫 출시 범위와 게이트

**계약 없이 만들 수 있는 핵심:** 채팅형 요구 해석, 우리 리뷰·메뉴·주인 공지에 대한 근거 검색, 파일럿 지역 공공 인허가 데이터로 검증한 장소 후보와 자체 장소 앵커, 다국어 설명, 사용자가 남긴 방문 자료의 단계별 신뢰 표시, 공식 앱으로의 이동, 주인용 다국어 수정 초안. 공공 원천의 권리·좌표·폐업 갱신 검증은 [데이터 권리·조사 보강안](../data/data-rights-and-research-plan-2026.md)을 따른다.

**API 키와 공개 조건 확인 후 추가:** Google Places 기반 지점 후보·현재 상태, Kakao 보조 검색, TourAPI 기초 관광정보, OCR 추출. 중국은 Amap/Tencent의 계정 자격과 상업·해외 제공 조건이 통과해야 제품 내 결과를 보여준다.

**파트너 계약 이후에만 약속:** 앱 내부에서 외부 예약/웨이팅 실행, 플랫폼별 식당 정보 자동 게시, 중국 POI의 장기 보관·자체 검색 색인, 외부 리뷰/메뉴 본문의 재사용. 이 권한이 없을 때는 사용자에게 공식 앱으로 넘겨 완료하도록 설계한다.

### 조사 범위와 신뢰도

위 기능·접근 경로는 공급자 공식 문서와 공식 입점 페이지로 확인했다. `연동 불가`가 아니라 `공개 문서에서 일반 사업자용 권한을 확인하지 못함`으로 기록한 항목이 있다. 가격·쿼터·약관·해외 법인 자격은 계정, 사용량, 계약 시점에 따라 달라질 수 있으므로 실제 출시용 견적과 서면 이용 허락은 별도 취득해야 한다.
