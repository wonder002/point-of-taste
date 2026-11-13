# 대화형 인터페이스와 에이전트 실행 설계

작성일: 2026-10-29 · 2026-10-30 보완 · 상태: **구현 전 기술 제안** · 제품 기준: [POT-SPEC 0.2.0](../service-requirements.md)의 C-01~08, UC-01~09·12, F-07~18, R-01~07, A-05~09. 대화형 화면은 제품 제안이고, 에이전트 런타임은 그 동작을 검토하기 위한 기술 설계다. 제품 정본의 `확정/제안/미결` 상태를 바꾸지 않는다. 사용자 취향·장기 이력·관계 그래프는 [PG-01~14](../features/discovery/personalization-and-graph-decisions.md)에서 별도로 결정한다.

## 1. 왜 검색 API 하나로는 부족한가

`숯불에 구워주는 두꺼운 삼겹살, 멜젓, 성수, 지금 영업 중` 다음에 `강남으로 바꾸고 맵지 않은 걸로`라고 말하면 새 문장만 검색할 수 없다. 앞선 필수/선호 조건과 선택한 지점을 기억하되, 강남·맵기만 바꾸어야 한다. 검색 결과 뒤 `두 번째 식당 메뉴 보여줘`, `이 지점 저장해줘`, `예약해줘`는 각각 **후보 참조·조회·내부 저장·외부 실행 제안**으로 효과가 다르다. 따라서 대화 텍스트만 모델에 다시 넣는 방식은 상태·권한·승인·재시도 경계를 정의하지 못한다.

```mermaid
flowchart LR
  UI[웹·모바일 채팅 화면] -->|명령, SSE 구독| APP[Java/Kotlin 앱 서버]
  APP -->|Conversation·Intent·Run·Proposal 원장| DB[(PostgreSQL)]
  DB -->|outbox relay| Q[agent-interactive 큐]
  Q --> PY[Python 에이전트 작업자]
  PY -->|허용된 읽기 도구 호출| APP
  APP -->|자체 근거·권한 게이트| DB
  APP -->|허용된 현재 조회| SRC[지도·예약 공급자]
  PY -->|구조화된 후보·진행 이벤트| APP
  APP -->|검증된 카드·상태 스트림| UI
```

**앱 서버가** 사용자 인증, 대화 소유권, 지점 ID, 원장 상태, 공급자 이용권, 도구 권한, 최종 카드 구성, 실행 승인과 외부 부작용을 소유한다. **Python 에이전트가** 의도 해석, 필요한 읽기 도구 선택, 후보 비교·설명·짧은 확인 질문을 수행한다. Python에 DB 쓰기 권한이나 예약/게시 공급자 자격증명을 주지 않는다. 에이전트 출력은 후보이며 앱 서버가 현재 원장 버전과 출처를 검증해 공개한다. [Pydantic AI 도구](https://pydantic.dev/docs/ai/tools-toolsets/tools/)와 [구조화 출력](https://pydantic.dev/docs/ai/core-concepts/output/)은 이 계약의 구현 후보이지 제품 정책의 근거가 아니다.

## 2. 서로 다른 지속 상태

| 상태 | 원장 필드 예시 | 역할 |
| --- | --- | --- |
| `Conversation` | `conversation_id`, owner, locale, `revision`, `retention_policy` | 접근 권한과 대화의 순서. UI에 보이는 메시지 목록의 부모 |
| `Turn` | `turn_id`, role, content_ref, created_at, `client_request_id` | 사용자의 발화와 완료된 답변을 순서대로 보존. 재전송 중복 방지 |
| `SearchIntent` | version, 지역·시간·메뉴·필수/선호·제외 조건, 각 조건의 출처와 수정 이력 | 후속 발화의 명시적 변경만 적용. 모델의 기억이 아니라 구조화 상태가 기준 |
| `SelectionContext` | `place_anchor_id`, menu_id, 후보 목록 버전, 사용자가 고른 지점 | `두 번째`·`이 식당`의 참조 해소. 후보가 바뀌면 번호만으로 선택하지 않음 |
| `AgentRun` | run_id, turn_id, base_revision, status, deadline, tool_budget, prompt/model/toolset version | 이번 발화를 처리하는 제한된 실행. 실패·취소·재개를 추적 |
| `ActionProposal` | proposal_id, 대상 지점·채널·비용·공유 정보·만료·근거, status | 예약·게시 같은 부작용의 검토안. 대화 답변이나 클릭만으로 실행하지 않음 |
| `EvidenceRef` | 내부 출처 ID, 현재 공개 버전, 관찰·확인 시각, 사용권 범위 | 카드와 설명의 근거를 현재 상태에 다시 연결 |

`SearchIntent`의 조건은 모두 고정 축으로 정의할 필요가 없다. 예를 들어 `마늘 향 강함`, `달지 않음`, `콜키지 무료`는 원문 표현·대상(메뉴/지점/서비스)·필수/선호·부정/가정·근거 요구를 가진 조건 객체로 보존한다. 검증된 식당 사실, 방문자의 경험, 미확인을 구분해 매칭한다. 조건의 구체적인 기본 해석과 되묻기 기준은 O-09의 제품 결정이다.

### 개인화 상태와의 경계

`SearchIntent`는 **이번 대화에서 적용 중인 검색 조건**이다. 사용자가 여러 여행에 걸쳐 유지하기를 원하는 취향, 한 여행의 동행자·예산 같은 맥락, 저장·리뷰·방문 이력, 사용자를 식당·메뉴와 연결하는 관계는 각각 다른 목적의 데이터다. 한 발화의 `마늘 향 강한 음식`을 계정의 영구 선호로 자동 저장하거나, 장소 저장을 `좋아함`으로 변환하는 규칙은 아직 정하지 않았다.

```mermaid
flowchart LR
  U[현재 발화] --> I[대화별 SearchIntent]
  P[명시적 선호·추론 후보] --> X[개인화 입력 게이트]
  C[여행·동행 맥락] --> X
  H[저장·평가·방문 이력] --> X
  G[사용자-메뉴-지점 관계 후보] --> X
  I --> R[검색·추천 요청]
  X -->|허용된 범위만| R
  M[리뷰 기반 메타데이터 후보] --> R
  R --> O[근거·조건·불확실성 카드]
```

이 그림은 **입력의 출처와 권한 경계**다. 프로필·그래프의 저장소, 갱신 방식, 유사 사용자 노출·친구 추천 여부는 PG-01~14에서 결정한다. 리뷰 메타데이터가 언제·어떻게 생성되는지는 [RP-01~14](../features/review/review-cold-pipeline-decisions.md)의 결정이다.

## 3. 온라인 실행과 큐의 관계

채팅은 **대화형 온라인 작업**이다. 리뷰 콜드 분석과 같은 실행 용량을 쓰면 분석 적체가 사용자 답변을 지연시킬 수 있다. 아래 `agent-interactive` 큐·작업자 구조는 **대화 실행의 기술 후보**다. 앱 서버가 발화와 `AgentRun`·outbox를 함께 기록하고 Python 작업자가 제한된 도구 호출을 수행하는 방식의 장단점을 검증해야 한다. 이 후보를 쓴다면 큐 메시지에는 run ID만 넣고 발화·프로필·영수증·위치 원문을 싣지 않는다. 리뷰 콜드 분석의 실행 기술은 별도 RP-03~06에서 결정한다.

| 실행 | 경계 |
| --- | --- |
| `POST` 발화 | 인증·중복 키·대화 revision 검사와 원장 커밋은 동기. 성공은 **발화 접수**를 뜻함 |
| `agent-interactive` | 빠른 시작을 목표로 하는 비동기 실행. 검색·추천·설명에 필요한 읽기 도구만 사용하며 단계·시간·토큰·도구 호출 예산을 제한 |
| Python → 앱 서버 | 내부 인증이 붙은 도구 API. 앱 서버가 입력 범위·사용자 권한·공급자 이용권을 매 호출 검증. 실시간 공급자 조회는 허용된 경우에만 제한 시간 적용 |
| 결과 전달 | `GET /conversations/{id}/runs/{run_id}/events` SSE. 상태·조건 변화·카드·설명 블록·최종 답변을 구분. 끊기면 저장된 스냅샷과 이벤트 sequence로 재연결 |
| 완료 | 앱 서버가 카드의 지점·메뉴 ID, 근거 버전, 필수 조건 상태를 재검사한 뒤 `Turn` 답변과 `SearchIntent` 변경을 원장에 확정 |

이 방식에서 **큐는 실행을 깨우는 전달 수단**이고, 채팅 진행 상태는 `AgentRun`이 소유한다. 재전달된 run은 lease/상태·version으로 중복 실행을 막고, 이미 완료된 답변을 다시 만들지 않는다. 한 대화에는 초기에 활성 run을 하나만 허용한다. 사용자가 `중지`하면 취소 상태를 기록해 아직 시작하지 않은 실행을 폐기하고, 진행 중인 작업자는 다음 도구 호출 전 취소 여부를 확인한다. 외부 공급자 호출이 이미 끝난 경우에는 취소가 그 결과를 되돌린다는 보장은 하지 않는다. 후속 발화는 이전 run의 완료·취소 이후 새 revision에 적용한다.

SSE는 결과 **전달** 수단이다. 스트림 연결이 끊겼다는 이유로 새 에이전트 실행을 만들지 않는다. 진행 이벤트는 의미 있는 블록 단위로 DB에 저장하고, 재접속 시 마지막 이벤트 ID 이후를 재생하거나 현재 스냅샷을 반환한다. 글자별 토큰을 모두 원장에 쓰는 방식은 피한다. Spring MVC의 SSE 지원과 끊김·타임아웃 처리는 [Spring 공식 문서](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-ann-async.html)를 따른다.

## 4. 읽기 도구 계약과 승인 경계

| 에이전트가 요청할 수 있는 도구 | 앱 서버가 확인할 것 | 반환값 |
| --- | --- | --- |
| `search_places(QueryIntent)` | 대상 지역, 허용된 데이터 원천, 현재 공개 버전 | 실제 지점 ID·메뉴 ID·조건별 근거/미확인 |
| `get_place_detail(place_id)` | 지점 식별·현재 영업/메뉴·원천 만료 | 원문명·주소·메뉴·출처·관찰 시각 |
| `get_review_evidence(place_id, menu_id, perspective)` | published 상태·리뷰/번역 버전·관점 분류 근거 | 원문 구간과 경험 신호, 표본·상충 |
| `get_visit_channels(place_id, date, party_size)` | 공식 경로와 국가별 앱 판본·이용권 | 예약/웨이팅 안내, 확인되지 않은 조건 |
| `compare_route_candidates(fixed, flexible)` | 특정 지점 고정·외부 경로 사용권 | 동선 후보, 우회·영업 충돌 |
| `get_owner_draft(place_id)` | 지점 담당자 권한·초안 범위 | 주인만 볼 수 있는 변경안과 누락 필드 |

모델이 이름을 만들어 `get_place_detail`에 넘겨도 앱 서버는 실제 내부 ID와 공개 상태를 검증한다. 외부 공급자 데이터는 해당 계약이 AI 입력·재표시를 허용하는 경우에만 도구 결과에 포함한다. 도구 결과는 실행 시점의 스냅샷이며, `현재 영업 중`·식이·예약 같은 변동 가능 사실은 최종 카드에서 다시 확인한다. 예약·저장·주인 게시·리뷰 수정 같은 쓰기 작업은 이 **읽기 도구 목록에 넣지 않는다**. 모델은 `ActionProposal`을 만들 수 있고, 앱 서버가 대상·권한·비용을 보여준 뒤 사용자/주인의 명시적 승인 API가 별도로 실행한다. 내부 저장처럼 비교적 낮은 위험의 변경도 사용자 명령, 지점 ID, 멱등 키를 앱 서버에서 검증한 뒤 처리한다.

## 5. 시퀀스 A: 복합 검색과 후속 조건 수정

```mermaid
sequenceDiagram
  participant U as 웹/모바일 사용자
  participant A as Java/Kotlin 앱 서버
  participant D as PostgreSQL
  participant Q as agent-interactive
  participant P as Python 에이전트
  U->>A: POST 발화 + client_request_id + expected_revision
  A->>D: Turn + AgentRun + outbox 커밋
  A-->>U: turn_id/run_id, accepted
  U->>A: GET run events (SSE)
  D->>Q: outbox relay: AgentRunRequested
  Q->>P: run_id
  P->>A: run 컨텍스트/현재 SearchIntent 조회
  A->>D: 권한·revision·선택 지점 조회
  A-->>P: 허용된 대화 요약과 조건 vN
  P->>P: 발화 해석 → 조건 patch 후보
  P->>A: search_places(조건 patch 후보)
  A->>A: 조건·필수/선호·원천·지점 검증
  A->>D: 자체 근거 검색
  D-->>A: 후보·출처·공개 버전
  A-->>P: 조건별 충족/미확인/불충족 카드 데이터
  P->>A: 설명·카드 참조·조건 patch 후보
  A->>D: base_revision 비교, SearchIntent vN+1 + 답변 확정
  A-->>U: SSE 조건 chip·카드·근거·완료
  U->>A: POST 다음 발화 '강남으로 바꾸고 맵지 않은 걸로'
  A->>D: 다음 Turn + AgentRun + outbox
  Note over P,A: 새 run은 vN+1을 읽고 지역·맵기만 patch
```

`성수`를 `강남`으로 바꾸어도 `숯불`, `두꺼운 삼겹살`, `멜젓`은 유지한다. 다만 `지금`의 시각과 영업 판정은 새 요청 시각으로 다시 계산한다. `맵지 않은`의 대상이 메뉴인지 소스인지 결과를 크게 바꾸면 짧게 되묻는다. 확인 가능한 후보는 가정을 표시해 먼저 보여줄 수 있다. 이는 C-03~05와 O-09의 검토 대상이다.

## 6. 시퀀스 B: 대화에서 예약 요청으로 넘어가기

```mermaid
sequenceDiagram
  participant U as 사용자
  participant A as Java/Kotlin 앱 서버
  participant P as Python 에이전트
  participant D as PostgreSQL
  participant IQ as agent-interactive
  participant Q as reservation-execute
  participant X as 허용된 공급자
  U->>A: '두 번째 가게 내일 2명 예약해줘'
  A->>D: Turn + AgentRun + outbox 커밋
  D->>IQ: outbox relay: AgentRunRequested
  IQ->>P: run_id
  P->>A: 현재 후보 버전·선택 지점 조회
  P-->>A: 지점 후보 + 누락 정보 + ActionProposal 후보
  A->>D: 후보 목록 버전·지점·채널·조건 재확인
  alt 지점 또는 비용/취소 조건이 불명확
    A-->>U: 확인 질문 또는 공식 채널 안내
  else 실행 가능 채널과 정보 확인
    A->>D: ActionProposal 초안 저장
    A-->>U: 지점·날짜·인원·공유 정보·금전 조건 검토 카드
    U->>A: 별도 승인 API(proposal_id, version, idempotency key)
    A->>D: 권한·만료·비용 재검사, 승인+실행 의도+outbox 커밋
    A-->>U: 요청 접수·요청 ID
    D->>Q: outbox relay: ReservationApproved
    Q->>X: 공급자 멱등 키로 요청
    X-->>A: 확인/반려/응답 불명 근거
    A->>D: 실행 상태 갱신
    A-->>U: 상태 조회/알림: 확정은 공급자 증거 있을 때만
  end
```

`두 번째`는 **현재 후보 목록 버전**에 묶고, 목록이 바뀌면 지점을 다시 고르게 한다. 사용자가 채팅에서 `예약해줘`라고 말한 것은 요청 의도이며 A-06·A-07의 검토·금전 조건 승인을 대체하지 않는다. 공급자 쓰기 권한이 없으면 공식 링크/단계별 안내만 제공한다. 외부 실행·타임아웃 복구는 [비동기 작업 설계](async-jobs-and-triggers.md)의 예약 상태 기계를 따른다.

## 7. 시퀀스 C: 식당 담당자의 대화형 변경안

```mermaid
sequenceDiagram
  participant O as 확인된 지점 담당자
  participant A as Java/Kotlin 앱 서버
  participant P as Python 비서
  participant D as PostgreSQL
  participant H as 운영 검토자
  participant IQ as agent-interactive
  participant Q as channel-publish
  participant X as 허용된 외부 채널
  O->>A: '성수점 내일부터 멜젓 옵션 추가, 알레르기 표기 변경'
  A->>D: 담당 지점·역할·만료 확인, Turn/Run + outbox 커밋
  D->>IQ: outbox relay: AgentRunRequested
  IQ->>P: run_id
  P->>A: 허용된 지점 현재 정보 조회
  P-->>A: 지점·메뉴·적용일·옵션·식이 주장별 변경안 후보
  A->>D: 변경안 초안·근거·누락 필드 저장
  A-->>O: 전후 비교, 애매한 날짜/재료 질문
  O->>A: 답변·자체 서비스/채널별 승인
  A->>D: 권한 재확인, 고위험 식이 주장 검토 상태
  H->>A: 필요한 근거 판정
  A->>D: 승인된 자체 정보와 채널별 발송 의도 기록
  D->>Q: outbox relay: ChannelPublicationApproved
  Q->>X: 허용된 채널에 전송
  X-->>A: 채널별 접수·검토·노출 확인 근거
  A-->>O: 자체 공개와 채널 상태를 따로 표시
```

식이·알레르기 주장은 사용자 발화에서 사실로 자동 승격하지 않는다. 주인 권한의 지점 범위와 위험 주장 검토는 앱 서버가 통제한다. 외부 채널별 명시 승인과 노출 확인은 M-01~06 및 UC-12의 상태이며, 세부 검토 정책은 O-03·04·06에서 결정한다.

## 8. 실패·동시성·평가 기준

| 상황 | 기대 동작 |
| --- | --- |
| Python 모델/API 지연·실패 | run을 `failed` 또는 제한된 부분 결과로 종료. 앱 서버의 자체 텍스트/별칭 검색과 근거 카드는 별도 제공 가능. 필수 조건을 임의로 충족 처리하지 않음 |
| SSE 연결 끊김 | run은 원장 상태에 따라 계속 진행. 클라이언트가 같은 run_id의 스냅샷/이벤트를 다시 읽음; 새 실행 중복 생성 금지 |
| 같은 발화 재전송 | `client_request_id`로 같은 turn/run 반환 |
| 두 기기에서 동시에 후속 발화 | `expected_revision` 비교. 충돌하면 최신 조건을 보여주고 사용자의 변경을 다시 적용하게 함; 조용히 덮어쓰기 금지 |
| 오래된 후보 카드에서 저장/예약 | 카드의 후보 목록·지점·정보 버전 재확인. 지점이 다르거나 조건이 바뀌면 재검토 |
| 모델이 근거 없는 지점·할랄·영업 사실 생성 | 앱 서버가 내부 ID·출처·현재 공개/검증 상태를 확인하고 제거 또는 `미확인`으로 표시 |
| 도구 호출 무한 반복/비용 초과 | run별 호출 수·단계·시간·토큰 예산에서 종료하고 지금까지 확인한 근거만 반환 |

최소 관측 단위는 `conversation_id → turn_id → run_id → tool_call_id → evidence_ref → card_id → proposal_id`이다. 사용자 메시지 전문이나 영수증을 일반 추적 로그에 넣지 않는다. `첫 카드까지 시간`, `답변 완료 시간`, `되묻기 비율`, `필수 조건 오탐`, `지점 선택 정정률`, `근거 없는 카드 거절률`, `승인 전 외부 실행 0건`, `중복 실행 0건`, `스트림 재연결 성공률`을 측정한다. 모델·프롬프트·도구 스키마·출처 판본별 평가셋은 EX-01~05, EX-10~11을 시작점으로 만든다.

**구현 순서:** (1) 대화 원장과 조건 patch·카드·SSE 재연결, (2) 읽기 전용 검색/메뉴/리뷰 도구와 근거 검증, (3) 저장·일정·방문 채널로 이어지는 구조화 카드, (4) 승인안과 예약/주인 게시의 별도 실행. 복잡한 다중 에이전트나 범용 자율 계획자는 초기 필수 요소가 아니다. 실제 평가에서 단일 실행의 도구 예산이나 도메인 분리가 한계로 확인될 때 도입한다.
