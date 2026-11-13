---
name: product-spec-governance
description: Point of Taste의 제품 요구사항, 유즈케이스, BDD, 정책 또는 구현 범위를 추가·수정·보완·검토할 때 유일한 정본과 결정 이력을 동기화한다.
---

# 제품 명세 관리

1. `docs/service-requirements.md`의 기준판·상태·관련 ID를 먼저 읽는다. `python3 scripts/spec_graph.py show <ID>`와 `impact <ID> --depth 2`로 연결 단위를 확인하고 필요한 근거 자료만 추가로 읽는다. `docs/history/`는 이전 결정을 확인할 때만 사용한다.
2. 변경을 **표현 정리**, **제안 추가**, **확정 의미 변경/철회** 중 하나로 분류한다. 사용자 발언, 조사 사실, PM 제안을 구분한다. 사실 주장에는 출처·정의·확인 시점을 적고 상충 자료를 숨기지 않는다.
3. 의미가 달라지면 `docs/history/CHANGELOG.md`에 다음 CR ID를 만들고 문제, 이전 문구·상태, 새 결정·상태, 대안·이유, 결정자, 영향받는 요구사항·UC·EX·TERM·REL, 검증·롤백 조건을 남긴다. 사용자가 승인한 방향 외의 세부 정책은 `제안`으로 둔다.
4. 현재 상태는 정본 한 파일에서만 수정한다. 요구사항 ID를 다른 뜻으로 재사용하지 않고, 철회 시 대체 ID 또는 이유를 기록한다. 요구사항·UC·BDD 예시·용어·명시적 관계의 연결을 같은 변경에서 갱신한다.
5. 기준판을 올리고 `python3 scripts/spec_graph.py build`를 실행한다. `diff --base <직전 정본 커밋>`의 단위별 전후 SHA-256, 추가·삭제된 관계와 검토 대상 목록을 `docs/history/changes/CR-*.json`에 기록한다. `docs/generated/spec-index.json`은 직접 편집하지 않는다.
6. `python3 scripts/check_product_spec.py`와 `uvx pre-commit run --all-files`를 실행한다. 검사가 해시·연결만 확인한다는 한계를 인정하고, 의미 변경은 수용 기준을 읽어 수동 검토한다. 상세 절차는 [운영 설명서](../../../docs/governance/spec-harness-and-wiki.md)를 따른다.

개발 요청이면 해당 작업에 `POT-SPEC` 기준판과 구현한 요구사항·UC-ID를 명시한다. 기존 초안의 내용이 더 그럴듯해 보여도 정본을 건너뛰어 구현하지 않는다.
