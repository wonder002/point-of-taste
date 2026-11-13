# Point of Taste 기술 스택·논리 아키텍처 제안

작성일: 2026-10-29 · 상태: **구현 전 기술 제안** · 제품 기준: [POT-SPEC 0.2.0](../service-requirements.md)

이 문서는 제품 정본을 바꾸지 않는다. 기능 범위와 우선순위는 정본의 UC-01~13, F-07~18, C-01~08, P-01~03, G-01~08, A-05~09를 따른다. **웹과 모바일 앱을 모두 제공하고, Java/Kotlin 애플리케이션 서버와 Python LLM 서비스를 분리**한다. Java/Kotlin은 클라이언트가 아니라 서버 구현 언어다. [구성도](../architecture/point-of-taste.architecture.html)는 논리적 소유권을, [유즈케이스별 연결 흐름](use-case-runtime-flows.md)은 동기·비동기 메시지와 DB 접근을, [비동기 작업 설계](async-jobs-and-triggers.md)는 트리거·큐·재시도 규칙을, [대화 런타임](agentic-conversation-runtime.md)은 에이전트 실행·상태·승인 흐름을 보여준다. 그림은 배포 리전이나 공급자 계약 확정을 나타내지 않는다.

## 1. 설계를 결정하는 문제

1. **한 문장의 여러 조건을 정확히 다뤄야 한다.** `숯불에 구워주는 두꺼운 삼겹살, 멜젓, 성수, 지금 영업 중`은 텍스트 유사도 하나로 풀 수 없다. 필수/선호, 장소, 시각, 메뉴 속성, 근거 부족을 분리해야 한다. 따라서 모델은 질의를 구조화하고 설명을 작성하되, 후보 선별과 필수 조건 판정은 서버의 명시적 로직이 수행한다.
2. **식당과 지점은 다르다.** 저장·리뷰·예약·영업 상태·주인 권한은 지점 단위다. 내부 `place_anchor`를 기본키로 쓰고 브랜드·메뉴·별칭·원어명·외부 ID를 별도 관계로 둔다. 동명 지점은 자동 병합하지 않는다.
3. **우리가 쓸 수 있는 데이터와 외부 공급자 데이터가 다르다.** 자체 작성 리뷰, 동의받은 메뉴, 검증 이력은 자체 DB·검색 색인에 넣을 수 있다. Google Places의 `place_id`는 저장 예외지만 일반 Places 콘텐츠는 제한된다. Amap 약관은 POI 저장·캐시를 원칙적으로 제한한다. 따라서 공급자 응답은 권한 정책이 허용하는 화면에서만 조회하고, 자체 리뷰·메뉴와 같은 인덱스에 무단 복제하지 않는다. [Google Places 정책](https://developers.google.com/maps/documentation/places/web-service/policies), [Place ID 정책](https://developers.google.com/maps/documentation/places/web-service/place-id), [Amap 약관](https://lbs.amap.com/pages/terms/).
4. **AI 답변은 출처와 상태를 보여줘야 한다.** 메뉴 재료·알레르기·할랄·현재 영업·예약 확정은 잘못 단정하면 사용자 피해가 커진다. 각 주장은 `value/source/observed_at/verified_at/rights/confidence/status`로 기록하고, 답변에는 충족·미확인·불충족을 구분한다. 식당 주인의 수정과 외부 게시도 승인·감사 이력을 거친다.

## 2. 권장 스택

| 책임 | 초기 선택 | 선택 이유와 경계 |
| --- | --- | --- |
| 웹 클라이언트 | **TypeScript + Next.js** 제안 | 채팅, 장소 카드, 리뷰, 주인 화면을 제공한다. 애플리케이션 서버의 API만 호출한다. [Next.js App Router](https://nextjs.org/docs/app) |
| 모바일 클라이언트 | **구현 방식 미결** | Android·iOS의 출시 범위와 팀 역량을 정한 뒤 네이티브/공유 코드 방식을 고른다. 웹과 동일한 도메인 API와 상태 계약을 사용한다. 모바일 언어를 애플리케이션 서버 언어와 혼동하지 않는다. |
| 애플리케이션 서버 | **Kotlin + Spring Boot** 우선 제안, Java 대안 | 지점, 리뷰, 공개 판정, 주인 권한, 예약 요청, 공급자 권한을 소유한다. Kotlin은 간결한 도메인 모델과 Java 라이브러리 상호운용성이 장점이다. 팀의 Java 숙련도가 더 높으면 동일 구조를 Java로 구현한다. [Spring Boot Kotlin 지원](https://docs.spring.io/spring-boot/reference/features/kotlin.html) |
| LLM 서비스 | **Python + FastAPI + Pydantic AI 후보** | 자연어 조건 구조화, 근거 기반 설명, 번역·주장 추출·OCR 후보를 반환한다. 자체 DB에 직접 쓰지 않고 Kotlin 서버가 제공한 허용된 자료만 입력받는다. 공개/인증/예약 판정은 Kotlin 도메인 서버가 한다. [FastAPI](https://fastapi.tiangolo.com/tutorial/bigger-applications/), [Pydantic AI](https://pydantic.dev/docs/ai/core-concepts/agent/) |
| DB 접근·마이그레이션 | **PostgreSQL + Spring JDBC `JdbcClient` + Flyway** | 리뷰 버전·outbox·지점 권한의 트랜잭션을 Kotlin 서버가 소유한다. PostGIS/pgvector 검색은 SQL 제어가 중요하므로 명시적 SQL을 초기 기본값으로 둔다. [Spring JDBC](https://docs.spring.io/spring-framework/reference/data-access/jdbc/core.html), [Spring Boot Flyway](https://docs.spring.io/spring-boot/how-to/data-initialization.html) |
| 위치·의미 검색 | **PostGIS + pgvector + `pg_trgm`**, 자체 별칭 테이블 | 반경은 `ST_DWithin`, 원어/한국어 별칭은 정규화·유사도, 메뉴·리뷰 의미 유사성은 벡터로 후보를 만든다. PostgreSQL 하나로 초기 데이터와 검색 정합성을 유지한다. CJK/태국어 토큰화 품질은 별도 평가한다. [PostGIS](https://postgis.net/documentation/tips/st-dwithin/), [pgvector](https://github.com/pgvector/pgvector), [pg_trgm](https://www.postgresql.org/docs/current/pgtrgm.html) |
| 비동기 전달 | **PostgreSQL outbox + RabbitMQ** 후보 | 대화 `AgentRun`과 승인된 외부 실행의 기술 후보. 리뷰 콜드 분석의 실행 수단·큐·처리 단위는 [RP-03~06](../features/review/review-cold-pipeline-decisions.md)에서 결정한다. 큐를 선택하면 발행·소비 확인, 멱등 키, 실패 큐를 검토한다. Celery 고유 메시지 형식에 Kotlin 소비자를 묶지 않는다. [RabbitMQ 신뢰성](https://www.rabbitmq.com/docs/reliability), [Spring AMQP](https://docs.spring.io/spring-amqp/reference/amqp/receiving-messages/async-consumer.html), [Python Pika](https://www.rabbitmq.com/tutorials/tutorial-one-python) |
| 파일 | **S3 호환 비공개 객체 저장소** | 영수증·메뉴 사진은 DB 행에 참조/권한/삭제 예정일을 두고 원본은 비공개 보관한다. 업로드 URL은 짧은 기한과 객체 키 범위로 제한한다. [S3 서명 URL](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html) |
| 인증 | OIDC 제공자 후보, **Kotlin 서버의 지점별 RBAC** | 로그인 공급자는 한국/중국 접속성·개인정보 조건 검증 뒤 확정한다. 주인 권한은 로그인 토큰의 일반 역할이 아니라 `branch_grant`의 증거·범위·만료·분쟁 상태로 판정한다. |

**배포 형태:** 웹 서버, 모바일 앱, Kotlin 또는 Java Spring Boot API와 검토 작업자, Python FastAPI LLM 서비스와 콜드 작업자, PostgreSQL/RabbitMQ/객체 저장소. Python 추론 서비스는 독립 배포와 자원 상한을 두되 **제품 DB의 소유자는 애플리케이션 서버**다. 리전·클라우드 사업자는 아직 고르지 않는다. 중국 현지 접속·외부 지도 접근·데이터 국외 이전·법인 자격을 실측한다. `Google/Kakao/Amap`은 어댑터 후보이지 모두 연동 확정이라는 뜻이 아니다.

## 3. 런타임 경로와 데이터 계약

### 3.1 자연어 검색

`웹/앱 → 애플리케이션 서버 → Python의 QueryIntent 후보(지역/시각/메뉴/맛/방식/필수·선호) → 애플리케이션 서버의 자체 자료 검색(별칭·지리·벡터) → 지점 중복/원어명 확인 → 주장별 근거·최근성 판정 → Python의 근거 기반 설명 → 웹/앱 카드`. Python은 구조화와 설명을 제안한다. 애플리케이션 서버가 필수 조건의 `충족/미확인/불충족`, 지점 ID, 공급자 이용권을 확정한다. `현재 영업 중`은 조회 시각·시간대·원천·임시 휴무 불확실성을 같이 표시한다. LLM 지연·실패 시 자체 별칭/키워드 검색으로 제한된 결과를 반환하는 경로를 둔다. 관련 기준: UC-01~04, EX-01~04.

`pgvector`의 HNSW 필터는 근사 후보를 먼저 뽑은 뒤 조건으로 거르는 경우 누락 위험이 있다. 따라서 초기에는 작은 데이터에서 정확 검색을 기준선으로 삼고, 지역·영업 같은 강한 필터는 SQL로 먼저 제한해 재현율을 측정한다. [pgvector 필터 설명](https://github.com/pgvector/pgvector). 한국어·중국어·일본어·태국어 검색 평가에서 목표 재현율을 못 채울 때만 OpenSearch의 언어 분석기를 추가한다. [OpenSearch CJK](https://docs.opensearch.org/latest/analyzers/language-analyzers/cjk/), [언어 분석기 목록](https://docs.opensearch.org/latest/analyzers/language-analyzers/index/).

### 3.2 출처·권한 경계

`place_anchor`, 우리 리뷰, 메뉴 원문, 주인 공지, 근거 파일, 검증/승인 이력은 **우리 권리가 확인된 자료만** 영속화한다. 공급자 어댑터 반환값은 `provider`, `field`, `retrieved_at`, `display_allowed`, `persist_allowed`, `ai_allowed`, `attribution`, `expiry`를 동반한다. 사용권이 불분명한 필드는 저장·임베딩·모델 입력으로 이동시키지 않는다. 공급자별 정책은 계약/약관 판본과 확인일을 보존한다. Google Place ID 예외를 Amap POI ID나 사진·리뷰까지 일반화하지 않는다. 필드별 저장·캐시·표시 구조는 [장소 공급자 데이터 경계](../integrations/place-provider-data-boundaries.md), 근거 판독은 [데이터 권리 조사](../research/data/data-rights-and-research-plan-2026.md)와 [중국 공급자 검토](../research/china/china-place-source-strategy.md)에 있다.

### 3.3 리뷰·주인·외부 실행

리뷰 본문과 영수증 증거는 별개다. OCR은 결제·방문 단서 추출이며 주문 메뉴·맛·할랄을 인증하지 않는다. 리뷰 설계는 **접수 → 공개/증빙 검토 → 적재 리뷰의 콜드 분석 → 검색·추천·설명용 메타데이터 서빙/정정**의 책임을 분리한다. 분석의 주기, 변경분 발견, 큐 사용, 버전 발행, 오래된 결과의 노출은 아직 선택하지 않았다. [리뷰 경계](../features/review/review-pipeline-architecture.md)와 [RP 결정 포인트](../features/review/review-cold-pipeline-decisions.md)를 따른다. 사용자 취향·이력과 관계 그래프는 [PG 결정 포인트](../features/discovery/personalization-and-graph-decisions.md)를 따른다. 주인의 지점 신청은 사업체·관리 권한·위임 범위·만료를 운영자가 검토하고, 충돌 시 해당 지점의 게시를 보류한다. 외부 예약/게시 흐름은 `초안 → 사용자/주인 승인 → 발송 의도 저장 → 공급자 요청 → 응답 확인 → 완료/실패/불명`으로 기록한다. 재시도는 동일 의도를 중복 실행하지 않게 멱등 키를 사용하고, 응답이 없으면 완료로 표시하지 않는다. 관련 기준: UC-07, UC-10~13, EX-05, EX-08~09.

## 4. 구현 순서와 채택 게이트

구현 절편, 필수 선행 조건, 병렬 트랙, 공개 게이트는 [기능 개발 순서와 선행 조건](../planning/feature-development-order.md)을 따른다. 초기 메뉴·출처·지점 식별은 자연어 검색의 입력이며, 대화 UI는 첫 탐색 절편부터 제공한다. 리뷰 원문 조회, 리뷰 콜드 분석, 명시 취향 기반 개인화, 지점 기반 일정, 외부 예약 실행은 서로 다른 선행 관계를 가진다. 단계 번호를 일괄 출시 순서로 읽지 않는다.

처음부터 OpenSearch, Kafka, Kubernetes, 다수의 도메인별 마이크로서비스를 두지 않는다. 이는 현재 검증 전 데이터 규모에 비해 운영·정합성 비용을 늘린다는 **설계 판단**이다. 벤치마크에서 검색 재현율이나 지연이 실제 병목으로 확인되면 각각 도입한다. 기술 선택은 첫 수직 절편의 운영 결과로 ADR에 확정하고, 제품 의미가 바뀌면 별도의 제품 CR로 정본을 수정한다.

## 5. 남은 결정

- 인증·호스팅 사업자와 데이터 리전: 한국/중국 접속성, 개인정보 이전, 운영비를 실측한다.
- 외부 장소 공급자: 호출, 표시, ID/필드 저장, AI 입력, 자체 리뷰 결합을 **각각 서면 확인**한다.
- 임베딩·LLM·OCR 공급자: 한국어/중국어/일본어 품질, 비용, 지연, 데이터 처리 조건을 동일 평가셋으로 비교한다. 특정 모델을 현재 확정하지 않는다.
- 채팅 전달: 웹·모바일과 애플리케이션 서버 사이의 SSE/HTTP 스트림이 카드·출처·취소·재연결 계약 테스트를 통과해야 한다. Python 내부 스트림은 애플리케이션 서버를 거쳐 전달하고 클라이언트가 Python에 직접 인증하지 않는다.
- 검색 엔진: 4개 언어의 지점 식별과 조건 검색 평가에서 PostgreSQL 방식의 누락·지연이 드러나면 OpenSearch를 검토한다.
