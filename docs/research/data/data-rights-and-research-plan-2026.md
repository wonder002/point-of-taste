# 데이터 권리·저장 구조·조사 보강안

검토일: 2026-10-25. 이 문서는 공개된 **공급자 공식 약관·공공데이터 메타데이터·국가 승인통계의 조사 설명**을 기준으로 한다. 실제 사용 계약, 개별 데이터셋의 사진 저작권, 법인 소재지에 따른 특약은 출시 전에 확인한다. 정책 판단과 데이터 품질 판단은 별개다. `사용 권리 있음`은 `정확함`을 의미하지 않는다.

## 1. 가장 중요한 설계 수정

초기 한국 서비스의 장소 원장은 외부 지도 검색 결과를 복사해 만드는 대신, [행정안전부 일반음식점 인허가 OpenAPI](https://www.data.go.kr/data/15154916/openapi.do)를 **독립 기초 원천**으로 시범 구축한다. 해당 데이터는 업소명, 주소, 인허가일, 행정상 영업상태를 제공하고, 공공데이터포털에 `이용허락범위 제한 없음`, 일간 갱신, 개발·운영 자동승인으로 표시된다. 이 기록을 식당주인 자료, 우리 리뷰, 관광공사 데이터와 지점 단위로 검증·연결한다.

이 전환은 네 가지 원인에서 나온다.

1. Google은 Places의 업체명·주소·리뷰를 복사해 영구 목록을 만들거나 검색 결과의 순서를 바꾸는 것을 제한한다. [현행 플랫폼 약관 3.2.3](https://cloud.google.com/maps-platform/terms), [Places 정책](https://developers.google.com/maps/documentation/places/web-service/policies)
2. 2026년 현재 Google의 **30일 예외는 Places 위경도 임시 캐시**이며, 장소명·주소·사진·리뷰의 일괄 30일 보관 허가가 아니다. `place_id`는 별도 저장 예외다. [현행 서비스별 약관 14.3](https://cloud.google.com/maps-platform/terms/maps-service-terms), [ID 안내](https://developers.google.com/maps/documentation/places/web-service/place-id)
3. [NAVER API HUB 검색 특약 개정 공지](https://www.ncloud.com/support/notice/all/2243)는 결과의 독립적·원형 표시, AI·저장·상업 결합 제한을 다룬다. 기기 캐시 24시간 또는 새 질의 중 짧은 기간, 서버 이력 최대 21일은 **정해진 목적의 예외**이지 자체 식당 DB의 보관기간이 아니다. 개발자센터의 [2026-10-07 약관](https://developers.naver.com/products/intro/terms/terms.md)은 이관 중인 별도 서비스에 적용되므로 API HUB 개별 검색 특약을 대체한다고 해석하지 않는다.
4. [Amap 약관 3.5·7.3](https://lbs.amap.com/pages/terms/)은 POI·주소·위경도·리뷰까지 공급자 콘텐츠로 정의하고 저장·캐시·번역·재가공을 제한하며, 별도 사용은 문의·평가 대상으로 둔다. MCP 연결 역시 저장권을 부여하지 않는다.

따라서 **한국은 적법하게 재이용 가능한 공공 원장 + 직접 수집한 음식 경험**을 본체로 삼고, 지도 API는 현행 정보 확인·공식 이동에 한정하는 구조를 우선 검증한다. 중국은 동등한 독립 원장이 확인되기 전 자체 POI 확대를 약속하지 않는다.

## 2. 공급자별 저장·표시 정책 판독

| 원천 | 원칙적으로 다룰 수 있는 것 | 제한·주의 | 우리 운영 결정 |
|---|---|---|---|
| [행안부 일반음식점 인허가](https://www.data.go.kr/data/15154916/openapi.do) | 페이지에 제한 없는 이용허락으로 표시된 업소명·주소·인허가일·행정상 상태를 원천 표기하며 자체 DB에 반영 | 행정상 `영업/정상`은 당일 영업, 메뉴, 전화, 예약 가능성을 증명하지 않음. 카페·제과·휴게음식점 등은 업종별 별도 데이터 필요. 좌표는 EPSG:5174이며 변환·정합성 검사 필요 | 한국 장소 원장의 우선 후보. 이력 API로 폐업·이전·명칭 변경을 추적하고 사용자에게 최신 확인일 표시. [변동 이력 안내](https://localdata.go.kr/devcenter/bbs/devQnaDetail.do?bbsId=B0000100&menuNo=20003&nttId=1855&pageIndex=1&searchCnd=&searchWrd=) |
| [TourAPI 국문](https://www.data.go.kr/data/15101578/openapi.do), [영문](https://www.data.go.kr/data/15101753/openapi.do), [중문 간체](https://www.data.go.kr/data/15101764/openapi.do) | 공개 범위에서 관광·음식점 설명과 언어별 표기를 지점 보강에 사용. 포털은 저작권 사용 가능한 항목을 선별했다고 설명 | 전체 일반음식점이 아니며 언어별 수록량이 다름. 사진은 공공누리 1·3유형 등이 섞여 있어 **사진별 권리** 확인 필요. 영문·중문은 운영계정 심의승인 | 텍스트와 사진을 별도 권리 컬럼으로 취급. 우리 고유 번역과 관광공사 번역을 구분. 동기화 목록을 사용해 삭제·수정 추적 |
| [식약처 식품안심업소 지정](https://www.data.go.kr/data/15060883/openapi.do), [식품 원재료 정보](https://www.data.go.kr/data/15058665/openapi.do), [식품영양성분 표준데이터](https://www.data.go.kr/data/15100064/standard.do) | 지정 상태, 원재료 명칭과 일반 음식의 영양성분 기준 보강 | 2026-03-16부터 위생등급 `매우 우수/우수/좋음`이 `적합`으로 통일된 것으로 포털 설명이 변경됨. 원재료 사전·표준 음식 영양값은 특정 식당 메뉴의 실제 투입 성분·영양값 증거가 아님 | 날짜를 둔 지정 사실만 표시. 알레르기·할랄·메뉴 재료는 주인/메뉴 원천으로 별도 검증 |
| [Google Places](https://cloud.google.com/maps-platform/terms) | 허용된 화면에서 요청 시 검색·상세·표시. `place_id` 보관 가능 | 장소명·주소·리뷰 복사, 영구 색인, Google 콘텐츠로 콘텐츠 만들기, 비Google 지도와 결합, Google 검색결과 변경 등에 제한. 약관은 Google 기능을 재현하는 목록·디렉터리 서비스 사용도 제한하므로 **우리 서비스 전체 구성의 적합성 검토가 필요**. 위경도는 서비스별 약관의 30일 예외 | 저장 가능한 ID만 식별자 매핑으로 유지. UI의 Google 영역은 귀속 표시·현재 조회. 자체 추천은 우리 DB에서 독립적으로 계산. 주된 식당 원장은 공공·직접 원천으로 구성 |
| [Kakao Local](https://developers.kakao.com/docs/ko/local/dev-guide) | 키워드·카테고리 검색과 카카오맵 링크 | [운영정책 제5조 20호](https://developers.kakao.com/terms/ko/site-policies)는 사용자 경험 개선 목적 외 캐시 또는 최신성 유지 없는 캐시를 금지한다. 구체 기간·영구 ID 저장 허용은 해당 상품 조건 확인 필요 | 실시간 보조 조회로 한정. 대량 축적·지점 원장의 원천으로 삼지 않음 |
| [NAVER API HUB 지역 검색](https://api.ncloud-docs.com/docs/naver-api-hub-search-local) | 검색 특약에 맞는 독립 원형 결과와 원본 링크 | 위 개정 특약의 표시·AI·저장 제한. 21일은 **검색 이력** 한도이며 업체 레코드 저장 허용이 아님 | 핵심 채팅 추천·자체 랭킹·식당 DB 입력에서 제외. 상업/AI 사용은 서면 답변을 받은 뒤 재평가 |
| [Amap](https://lbs.amap.com/pages/terms/)·[Tencent MCP](https://developer.cloud.tencent.com/mcp/server/11471) | 키·쿼터·허용 범위 내 중국 지점 조회와 경로 | Amap의 POI 저장·번역·2차 사용은 별도 허락 필요. Tencent MCP는 기저 API 권한·쿼터에 종속 | 중국 지도 결과는 임시 화면·공식 앱 이동으로 제한. 서면 계약 전 우리 지점 원장에 복사하지 않음 |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | 상업적 사용·자체 보관·편집 가능 | ODbL 출처표시 및 파생 데이터베이스 공유 의무가 생길 수 있음. [공용 Nominatim](https://operations.osmfoundation.org/policies/nominatim/)은 별도 사용정책으로 최대 초당 1회, 자동완성·체계적 POI 수집 금지 | 지도/POI 실험은 분리된 데이터 계층에서 수행. 대량 검색은 OSM 추출본·자체 서버 또는 계약 공급자를 사용하고, 다른 업체의 제한된 장소 정보를 OSM에 옮기지 않음 |
| [Overture Places](https://docs.overturemaps.org/guides/places/) | 월별 공개 장소 데이터, 출처별 CDLA Permissive 2.0·Apache 2.0 | Overture 스스로 중복·잡음·속성 누락을 인정. `confidence`는 존재 가능성 점수이며 중복이나 속성 완전성을 보증하지 않음. [출처별 귀속](https://docs.overturemaps.org/attribution/) 확인 | 한국 공공 원장의 누락 탐색, 해외 지점 후보의 실험 원천. 중국·한국 도시별 실측 후 채택 |

**주의:** `공공데이터포털 등록`, `무료`, `OpenAPI`는 서로 다른 의미다. 이용허락 범위, 파일 안의 사진·상표·개인정보, 사업자별 특약을 데이터셋과 필드 단위로 확인한다. 예를 들어 TourAPI 텍스트는 활용 가능해도 사진에 공공누리 3유형이 섞여 있으므로 사진 전체를 **번역·편집·가공해** 일괄 반영할 수 없다. 3유형은 상업 이용 자체를 금지하는 유형이 아니라 `출처표시·변경금지`이며, 사진별 표시·가공 방법을 확인해야 한다. [TourAPI 포털 설명](https://www.data.go.kr/data/15101578/openapi.do), [공공누리 유형 안내](https://www.kogl.or.kr/news/promotionView.do?cPage=4&dataIdx=2&etc1=P)

## 3. 실제 DB와 동기화 운영

### 논리 모델

```text
Place(id, branch_of?, country, status, created_at)
PlaceName(place_id, language, text, source_claim_id)
PlaceAddress(place_id, text, coordinates, coordinate_system, source_claim_id)
ExternalId(place_id, provider, provider_id, allowed_storage_basis, checked_at)
Claim(id, place_id, subject, predicate, value, source_id, observed_at,
      valid_from, valid_until, confidence_state, license_id, review_state)
Source(id, publisher, dataset_or_api, version, retrieved_at, rights_profile)
Evidence(id, claim_id, evidence_type, access_policy, expires_at)
Review(id, author_id, branch_id, menu_id?, original_language, original_text,
       rights_grant, moderation_state)
```

`Place`는 공급자 응답의 사본이 아니라 **우리 내부 지점 식별자**다. 이름·주소도 원천별 `Claim`으로 보관하고, 식당주인 확인·공공 인허가·TourAPI·외부 지도 조회를 섞어 단일 무출처 사실로 만들지 않는다. 외부 ID는 공급자별 권리가 명시된 경우에만 보관한다. Google `place_id` 예외를 Amap/Tencent ID에 확대 적용하지 않는다.

### 갱신 절차

1. 행안부 인허가 파일/API의 해당 업종 전체와 이력 변동을 읽는다. `원본 제공일`, `수집일`, `업소 상태 기준일`을 따로 기록한다. [공식 이력 안내](https://localdata.go.kr/devcenter/bbs/devQnaDetail.do?bbsId=B0000100&menuNo=20003&nttId=1855&pageIndex=1&searchCnd=&searchWrd=)
2. 도로명주소, 법정동, 전화번호가 있으면 보조로 쓰되 **동일 상호만으로 지점을 병합하지 않는다.** EPSG:5174 좌표는 좌표계·변환식을 명시하고 이상치를 검토한다. [원천 필드 설명](https://www.data.go.kr/data/15154916/openapi.do)
3. TourAPI의 다국어 레코드는 자체 식당과 확률적으로 매칭한 뒤 표본 검수한다. 음식점 범위·언어별 누락을 계측한다. 사진·문구의 라이선스를 별도 보존한다.
4. 주인·사용자의 수정 제보가 오면 행정 데이터보다 최신일 수 있으나 바로 원본을 덮지 않는다. `제보/확인중/주인 확인/공식 원천 확인/상충`으로 표시한다.
5. 영업 중 검색에서는 `행정상 영업`과 `현재 문 열림`, `오늘 임시 휴업`, `주문 마감`, `예약 가능`을 별도 필드로 취급한다. 후자는 지점 직접 확인 또는 허용된 실시간 공급자가 없으면 `미확인`이다.
6. 외부 데이터 계약이 종료되면 공급자별 값·파생 인덱스를 삭제할 수 있도록 원천별 파티션·삭제 작업을 둔다. 독립 원천으로도 확인된 사실은 그 독립 증거를 남긴다.

### 개인정보 경계

영수증·리뷰·채팅에는 카드 일부 번호, 주문 내역, 종교·알레르기, 위치 동선이 들어갈 수 있다. **원본 영수증은 비공개 격리 저장**, OCR 전 마스킹·접근 제한, 추출 최소 필드, 원본·파생 결과별 보관기간, 삭제·분쟁 정책을 정한다. 리뷰 공개와 방문 인증 원본은 별도 동의를 받는다. 모델 제공자에게 보낼 내용은 사용자 입력·우리 권리의 근거로 제한하고 개인정보가 불필요하면 제거한다. [개인정보 보호법](https://law.go.kr/LSW/lsLawLinkInfo.do?ancYnChk=0&chrClsCd=010202&lsJoLnkSeq=1006185653), [개인정보위 생성형 AI 안내](https://pipc.go.kr/np/cop/bbs/selectBoardArticle.do?bbsId=BS074&mCode=C020010000%22&nttId=11410)

## 4. 기존 조사의 한계와 보강 자료

| 아직 증명하지 못한 질문 | 우선 확인할 자료·최신 확인 상태 | 자료로 답할 수 있는 범위 | 남는 한계와 보강 방법 |
|---|---|---|---|
| 방한객은 어느 국가에서 얼마나 오는가 | [관광지식정보시스템 입국관광통계](https://stat.tour.go.kr/), [한국관광 데이터랩 국가별 현황](https://datalab.visitkorea.or.kr/datalab/portal/main/getMainForm.do). 2026-10-25 현재 사이트에서 2026년 8월 출입국 통계 확인 | 월별 규모·추세·시장 우선순위 | 국적/입국 건수는 영어 능력·음식 선택의 어려움을 보여주지 않음. 관광통계는 해외거주 교포·승무원 등을 포함할 수 있어 외래관광객 **표본조사**와 모집단이 다름. [공식 정의](https://know.tour.go.kr/stat/exitTourStatDis19Re.do) |
| 외국인이 한국에서 음식·예약·결제를 어떻게 경험하는가 | [2025 외래관광객조사 **최종** 보고서](https://stat.tour.go.kr/stat/fReportsOfForeignerDis19Re.do), [2025 코드북](https://stat.tour.go.kr/stat/fCodeBookOfForeignerDis19Re.do). 최종 보고서 2026-05-26 게시, 2026년 분기는 잠정치 | 조사 문항이 있는 주제에 한해 국가·방문 형태·음식 활동·만족도·지출 비교 | 표본·가중치·문항을 먼저 확인. ‘식당 이름 검색이 어려웠다’ 같은 세부 UX는 문항이 없으면 산출 불가. 커뮤니티 제보와 현장 과업 테스트로 보강 |
| 한국인이 중국·일본 등 어디로 얼마나 가는가 | [2025 국민여행조사 확정 통계·분석편](https://stat.tour.go.kr/stat/nReportsOfForeignerDis19Re.do), [일본 JNTO 국적별 월별 방문객](https://www.jnto.go.jp/statistics/data/visitors-statistics/), 한국관광공사의 주요국 한국인 입국현황 자료 | 해외 방문지 분포(표본조사)와 상대국 입국 한국 국적자 추세를 교차 확인 | **한국 출국 통계만으로 목적 국가를 알 수 없다.** 관광지식정보시스템은 2006년 8월부터 내국인의 목적·직업·행선지 파악 불가라고 명시하며 별도 `국민해외관광객 주요행선지 통계`를 안내한다. [출국통계 설명](https://know.tour.go.kr/stat/exitTourStatDis19Re.do). JNTO는 국적 기준이지 한국 거주지·출발지 기준이 아니다. [JNTO FAQ](https://statistics.jnto.go.jp/en/faq/) |
| 방한 의향자에게 어떤 음식 경험이 중요한가 | [한국관광 데이터랩 잠재 방한여행객 조사 메타데이터](https://datalab.visitkorea.or.kr/datalab/portal/getMetaInfoList.do). 2025년 26개국·온라인 패널 중심 | 시장별 관심·방문 의향 가설 | 실제 방한객이 아니며 온라인 패널과 조사 대상국 변경의 영향이 있음. 실제 방문 조사와 분리해 해석 |
| 어느 동네가 식음료 관광과 관련 있는가 | [한국관광 데이터랩 카드·이동통신 지표](https://datalab.visitkorea.or.kr/datalab/portal/main/getMainForm.do), [데이터 분석 가이드라인](https://datalab.visitkorea.or.kr/common/board/Download.do?bcIdx=300527&cbIdx=1603&streFileNm=327a1d1e-20cb-4e5b-aa44-264abc69e398.pdf) | 지역·업종 변화의 방향, 파일럿 지역 후보 | 통신사·카드사 커버리지, 현금/해외결제·기기 미사용 누락. 카드 지출이 결제 실패나 불편을 측정하지 않음 |
| 식당이 실제 존재하고 영업 신고 상태가 정상인가 | [행안부 일반음식점 API](https://www.data.go.kr/data/15154916/openapi.do), [식약처 위생/식품안심업소 API](https://www.data.go.kr/data/15060883/openapi.do) | 행정상 지점 후보·위생 지정 사실 | 메뉴·맛·예약·카드 수용·당일 영업은 알 수 없음. 직접 식당/방문자 확인 필요 |
| 해외 지점 원장을 지도 플랫폼 없이 만들 수 있는가 | [Overture Places](https://docs.overturemaps.org/guides/places/), [OSM 라이선스](https://www.openstreetmap.org/copyright), 해당 국가 공공 레지스트리 | 라이선스가 맞는 공개 지점 후보의 시범 구성 | Overture의 국가·도시별 커버리지, 중복·폐업, OSM 파생 DB 의무 검토. 실제 현지 지점 100개 표본으로 정합률 측정 |

### 조사 해석에서 피할 오류

- **국적 → 영어 능력** 추론 금지. 국적별 입국자 수와 개인의 언어·검색 문제는 다른 변수다. 언어 선호는 설문과 실제 검색 과업에서 직접 묻는다.
- **입국 건수 → 식당 이용자 수** 추론 금지. 입국통계는 반복 방문·여행 목적이 섞일 수 있다. 실제 시장은 외래관광객조사의 개별여행 비중, 음식 활동·방문지역과 함께 추정한다.
- **커뮤니티 글 → 발생률** 추론 금지. 레딧·현지 커뮤니티는 문제 유형과 표현을 찾는 질적 근거다. 빈도나 국가 대표성은 표본조사·제품 로그에서 따로 검증한다.
- **카드 사용액 → 결제 성공률** 추론 금지. 카드 데이터는 성공한 지출의 일부다. 결제 실패는 여행자 인터뷰, 가맹점/결제사 제휴 데이터, 현장 관찰이 필요하다.
- **2025 잠정치와 확정치 혼용 금지.** 최종 보고서가 나온 주제는 2025 확정치를 기준으로 재분석하고, 2026 분기는 잠정치로 별도 표시한다. [공식 보고서 목록](https://stat.tour.go.kr/stat/fReportsOfForeignerDis19Re.do)
- **위생등급 시계열 혼용 금지.** 2026-03-16 제도 명칭·등급 체계 변화 전후를 같은 범주로 비교하지 않는다. [식약처 데이터 설명](https://www.data.go.kr/data/15060883/openapi.do)

## 5. 신뢰도·최신성 검증 절차

새 조사나 API를 서비스 판단에 넣을 때 아래 항목을 `Source` 레지스트리에 기록한다.

1. **원본성:** 원 발행기관·원문 URL·데이터셋 ID·정책 버전·게시일·자료 기준 기간. 보도기사의 재인용보다 원자료를 우선한다.
2. **측정 적합성:** 무엇을 세는가(국적, 거주지, 입국 건수, 사람, 방문 횟수, 카드 거래, 설문 응답)? 질문의 변수와 일치하지 않으면 대리 지표로만 쓴다.
3. **표본·정의:** 조사 대상, 응답 방식, 가중치, 제외자, 국가별 유효 표본 수, 문항과 선택지, 잠정/확정. [관광 데이터랩 메타데이터](https://datalab.visitkorea.or.kr/datalab/portal/getMetaInfoList.do)는 2020~2022년 외래관광객조사와 일부 조사 방식의 단절을 설명한다.
4. **최신성:** `게시일`과 `관측기간`을 분리한다. 장소 상태와 예약 링크는 짧은 주기로 재확인하고, 인구·시장 추세는 연간 확정 자료와 월별 잠정 자료를 분리한다.
5. **권리:** API 호출 허가, DB 보관, 번역·요약, 사진 사용, AI 입력, 상업 사용, 제3자 재배포를 각각 기록한다.
6. **상충 처리:** 원천끼리 다른 값을 보이면 새 값으로 덮지 않고 주장별 시간과 출처를 보관한다. 제도 개편인지, 조사 정의 변경인지, 지점 오매칭인지 확인한다.

조사 보고서의 **수치를 내부 의사결정에 인용하는 것**과 도표·설문 원문·원자료를 제품에 재배포하는 것은 다르다. 예컨대 [2025 국민여행조사 요약물](https://stat.tour.go.kr/ptourknow/tourgoInfoView19Re.do?seq=103403)에는 공공누리 상업 이용 금지·변경 금지 표시가 있다. 통계 활용 단계에서도 자료별 재이용 조건을 등록하고, 서비스 화면에는 허가된 자체 집계와 원출처 링크를 사용한다.

## 6. 다음 실제 검증 작업

2026-10-25에 공개 조사표와 최신 목적지 파일을 실제로 대조한 결과, 연결 키·시범 계산·결측 처리·확인된 판본 차이는 [통계 연결 시범 분석](statistical-linkage-pilot-2026.md)에 기록했다. 특히 한국관광공사 목적지 파일의 중국 연간 `0`은 월별 원자료가 비어 있어 실측 0으로 해석하지 않는다.

**데이터 실험:** 한국의 한 동네에서 행안부 인허가·TourAPI·Overture를 각각 100개 지점 표본으로 대조한다. `현재 존재`, `동일 지점 매칭`, `폐업/이전`, `다국어명`, `메뉴/영업시간 누락`을 사람이 검증한다. 이 실험은 공급자 평가이며 결과를 곧바로 전국 정확도로 일반화하지 않는다.

**시장 실험:** 2025 외래관광객조사와 국민여행조사의 확정 보고서·코드북에서 국가별 표본이 충분한 음식/정보 탐색/방문지 문항을 재분석한다. 일본은 JNTO 입국 통계로 규모 추세를 교차 확인한다. 중국과 동남아는 상대국 관광청/출입국 통계의 **한국 국적 입국자** 자료를 직접 찾되, 동등한 정의의 자료가 없으면 비교하지 않는다.

**현장 실험:** 방한객과 중국 방문 한국인에게 같은 과업을 준다: 특정 맛·재료로 검색, 한자 지점 확인, 예약/대기 시작, 카드·현금 조건 확인. 성공률과 실패 지점을 언어·방문 경험별로 기록한다. 공공 통계는 **누구에게 시험할지** 정하고, 현장 실험은 **실제 제품이 문제를 해결하는지** 판단하는 데 쓴다.

**출시 게이트:** 한국 자체 원장의 라이선스·오매칭·폐업 처리, 외부 지도 표시 정책, TourAPI 사진별 권리, Amap/Tencent의 해외 제공·저장·AI 권한, 개인정보 보관·삭제가 문서와 코드 양쪽에서 확인되어야 한다.
