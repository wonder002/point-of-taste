# 제품 명세 하네스와 LLM 위키 운영안

작성일: 2026-10-28 · 성격: **운영 설명서**. 현재 제품 규칙은 [POT-SPEC 정본](service-requirements.md)에만 있다. 이 문서는 정본의 9~10절을 실행하는 도구와 절차를 설명한다.

## 1. 왜 문서 전체보다 단위가 필요한가

문서 전체 해시 하나는 변경 발생만 알려 준다. `로컬` 정의 변경이 리뷰 분류·검색 화면·BDD에 어떤 영향을 주는지는 알려 주지 않는다. 반대로 파일을 쪼개어 각 파일을 정본으로 만들면 어느 파일이 우선인지 다시 모호해진다. 따라서 **사람이 읽는 정본은 한 파일**, 기계가 추적하는 원자는 안정적인 ID의 행으로 둔다.

| 계층 | 예 | 권위와 역할 |
| --- | --- | --- |
| 현재 규범 | `docs/service-requirements.md` | 유일한 현재 제품 명세. 요구사항, 미결 정책, UC, 수용 예시, 용어, 명시적 관계 |
| 결정 기록 | `docs/history/CHANGELOG.md`, `docs/history/changes/CR-*.json` | 왜 바뀌었는지, 어떤 단위·관계가 어떻게 바뀌었는지. 현재 규범이 아님 |
| 근거 자료 | 그 밖의 `docs/*.md` | 조사·플랫폼 문서·가설. 출처와 시점에 따라 재검증 |
| 파생 검색 인덱스 | `docs/generated/spec-index.json` | 정본에서 결정적으로 재생성하는 단위 해시·관계·역참조용 자료. 직접 편집 금지 |
| Git 커밋 | `6b7899b`부터 | 정본 파일과 이력의 실제 이전 판을 복구하고 비교 |

### 해시의 의미

`scripts/spec_graph.py`는 표의 각 ID 행과 표 밖 문장을 담은 `SEC-00~10`을 `id`, `kind`, 정규화된 셀 배열로 읽는다. SEC는 기존 최상위 절 번호를 유지하며 새 절은 뒤에 추가한다. 유니코드 NFC와 연속 공백 축약 후 키 순서가 고정된 UTF-8 JSON에 SHA-256을 적용한다. ID가 같은 행의 문구·상태·추적 열이 변하면 해당 단위 해시가 바뀐다. 릴리스 지문은 기준판, 정렬된 단위 ID/해시, 관계 목록으로 계산한다. 따라서 **단위 지문은 변경 위치**, **릴리스 지문은 전체 기준 상태**를 가리킨다.

이것은 암호학적 변경 감지이며 의미 판정이 아니다. 동의어 교체도 해시가 바뀔 수 있고, 논리적으로 모순인 두 단위도 각각 정상 해시를 가질 수 있다. 용어의 실제 의미, 근거의 최신성, 관계 누락은 PM·도메인 담당자가 검토한다.

## 2. 관계와 변경 영향

현재 그래프에는 UC 표의 `implements`, EX 표의 `tests`·`asserts`, 10절의 명시적 `depends_on`·`uses_term`이 있다. 관계의 출발·도착 ID가 존재하지 않으면 빌드가 실패한다. 관계의 이유는 REL 단위에 포함되어 관계 설명이 바뀌어도 해시로 감지된다.

```mermaid
flowchart LR
  TERM[TERM-06: 퀴진 국가 사람] -->|uses_term 역방향 영향| D[D-09: 메뉴 퀴진 기준]
  D -->|implements 역방향 영향| UC[UC-05: 리뷰 비교]
  D -->|asserts 역방향 영향| EX[EX-07: 다중 분류]
```

`impact`는 관계를 방향과 무관하게 따라 1단계와 2단계 검토 후보를 보여준다. 이것은 **수정이 필요한 확정 목록**이 아니라 놓치지 않기 위한 검토 목록이다. 새 관계가 필요한데 기록되지 않았다면 자동 영향 분석도 놓친다. CR 검토 시 명시적 관계 추가·삭제 여부를 함께 묻는다.

## 3. 한 변경 묶음의 처리 순서

1. 변경 이유가 하나인지 판단하고 CR ID를 부여한다. 제품 의도, 공식 근거, 조사 가설, 기술 제약을 구분한다. 서로 다른 원인을 하나의 패치 노트로 섞지 않는다.
2. `python3 scripts/spec_graph.py show <ID>`와 `impact <ID> --depth 2`로 현재 문구·관계를 본다. 이전 상태의 릴리스 지문과 최신 Git 커밋을 기록한다.
3. 정본의 관련 단위와 관계를 **같은 변경**에서 수정한다. 용어 정의가 바뀌면 그 용어를 쓰는 요구사항, UC, EX를 검토하고 필요한 것만 수정한다. 폐기 ID는 다른 의미로 재사용하지 않는다.
4. 기준판을 올리고 `python3 scripts/spec_graph.py build`로 파생 인덱스를 재생성한다. `python3 scripts/spec_graph.py diff --base <변경 전 정본 커밋>`으로 단위별 `before/after` 해시, 관계 추가·삭제, 직·간접 검토 대상을 얻는다.
5. `docs/history/changes/CR-*.json`에 변경 전 커밋과 기계 판독 diff를 저장하고, `CHANGELOG.md`에 문제·대안·결정 이유·출처 신뢰도·결정자·미결 사항을 적는다. 패치 노트의 `base_ref`가 직전 정본 커밋이 아니면 검사가 실패한다.
6. `python3 scripts/check_product_spec.py`와 `uvx pre-commit run --all-files`를 실행한 뒤 정본·CR·파생 인덱스를 한 Git 커밋으로 묶는다. 다른 브랜치가 먼저 정본을 바꿨으면 새 기준판에서 diff와 CR을 다시 계산한다.

예: `TERM-06`이 바뀌면 현재 그래프의 직접 검토 대상은 `D-09`, 다음 단계는 `UC-05`·`EX-07`이다. 실제 변경이 이 세 단위의 문구 수정까지 요구하는지는 사람이 판단한다. [CR-20261028-02의 전체 단위·관계 패치](history/changes/CR-20261028-02.json)가 실제 예다.

## 4. LLM 위키의 범위

현재 단계의 위키는 외부 서비스가 아니라 **정본에서 생성한 검색 가능한 개념 그래프**다. LLM은 먼저 용어·ID를 찾고 주변 단위를 읽은 다음에만 답한다.

```text
python3 scripts/spec_graph.py search '할랄'
python3 scripts/spec_graph.py show U-08
python3 scripts/spec_graph.py impact TERM-06 --depth 2
python3 scripts/spec_graph.py check
```

검색 결과는 `할랄`이 등장하는 단위를 찾는다. `show`는 현재 정의와 한 단계 이웃을 제공한다. `impact`는 변경 시 검토할 단위망을 제공한다. 답변에는 **기준판, 해당 ID, 확정/제안/미결 상태**를 함께 적는다. 조사 자료의 사실을 제품 규칙처럼 답하지 않고, 오래된 초안의 용어로 현재 정의를 덮어쓰지 않는다.

다음 확장에는 출처 단위 `SRC`와 `evidenced_by` 관계가 필요하다. 원문 URL·발행기관·버전·확인일·적용 시장·라이선스와 주장 ID를 기록하고, 시한이 지난 주장만 재검증한다. 그 전에는 생성 인덱스를 외부 리서치의 신뢰도 판단기로 사용하지 않는다. 의미 검색이나 LLM 요약은 **파생 색인**으로 추가할 수 있지만, 명시적 ID·관계·출처를 자동 변경하지 않는다.

## 5. 다른 도구의 채택 판단

| 도구 | 확인한 공식 기능 | 이 프로젝트의 결정 |
| --- | --- | --- |
| [pre-commit](https://pre-commit.com/) | 저장소의 검사를 Git 커밋 전에 실행. 로컬 훅 설정을 버전 관리할 수 있음 | **설치·사용:** 4.7.0을 로컬에 설치하고 `.pre-commit-config.yaml`에서 정본·패치 검사를 실행한다. 수동 `--no-verify`는 가능하므로 최종 강제력은 CI/브랜치 규칙이 필요 |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md) | 변경 제안·델타·작업·보관 흐름과 별도 `openspec/specs/` 정본 | **패턴만 참조:** 현재 단일 정본과 중복 트리를 만들지 않기 위해 CLI는 설치하지 않음. 코드베이스가 생긴 뒤 정본을 외부 입력으로 유지하는 방법이 확인되면 재평가 |
| [GitHub Spec Kit](https://github.com/github/spec-kit/blob/main/README.md?plain=1) | 기능별 명세→계획→작업→구현 흐름 | **추후 검토:** 앱 코드와 기능 단위 작업이 생기면 `POT-SPEC` ID를 입력 계약으로 넣어 사용. 현재 설치 시 별도 제품 명세가 늘어남 |
| [MADR](https://github.com/adr/madr/blob/develop/README.md) | 중요한 기술 선택의 이유·대안을 남기는 ADR 템플릿 | **양식만 참조:** 제품 결정은 CR로 관리. 추후 DB·지도 공급자 등 코드 아키텍처 결정은 별도 ADR을 도입할 수 있음 |
| [Microsoft GraphRAG](https://github.com/microsoft/graphrag/blob/main/docs/index/methods.md) | LLM 기반 개체·관계 추출과 커뮤니티 요약. 표준 색인은 비용이 들고 빠른 방식은 노이즈가 큼 | **보류:** 현재 소규모 명시 단위에는 재현 가능한 파서가 더 적합. 조사 문서가 커지고 한국어·중국어 관계 추출의 정확도를 평가할 때 실험 |

이 저장소에는 아직 Git 원격이 없다. 따라서 GitHub의 [필수 상태 검사](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches?apiVersion=2022-11-28)를 현재 활성화할 수 없다. 원격을 연결하면 동일한 스크립트를 CI로 실행하고 정본 변경에 필수 검사·담당자 검토를 적용한다. 로컬 `pre-commit`은 빠른 피드백, CI는 우회하기 어려운 합병 게이트를 담당한다.
