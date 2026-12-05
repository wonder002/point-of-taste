---
status: accepted
date: 2026-12-05
accepted_date: 2026-12-05
decision-makers: [project-owner, engineering]
verified_by: PR #7 (451f887)
---

# ADR-0003 영속성 계층(JPA + jOOQ + Flyway)과 Selective Dual-Key 식별자 전략

## 맥락

Point of Taste 애플리케이션 서버는 [시스템 설계](../platform/system-design.md) `DES-SYSTEM-01`·`DES-SYSTEM-05`·`DES-SYSTEM-06`, [장소 설계](../features/place/place-design.md) `DES-PLACE-01`, [리뷰 설계](../features/review/review-design.md) `DES-REVIEW-01`·`DES-REVIEW-04`·`DES-REVIEW-06`에 따라 지점·회원·리뷰·투표·검토 이력을 단일 PostgreSQL 원장에 저장한다.

Slice 1부터 이미 비회원 미리보기 1건 선정(`T-12` 최다 도움됨 + 최신순 + 결정적 ID 동률 해소)과 다중 관점 중복 제외 집계(`EX-07`) 같은 비단순 읽기 쿼리가 필요하며, 추후 PostGIS·`pg_trgm`·`pgvector` 확장을 단계적으로 수용해야 한다. 또한 핵심 테이블의 PK·FK 타입 변경은 운영 이후 수 릴리스가 걸리는 비가역적 변경이므로 초기에 식별자 전략을 정해야 한다.

이 문서는 Phase 1 Walking Skeleton([PR #7](https://github.com/wonder002/point-of-taste/pull/7), `451f887`)에서 Flyway `V1`, Testcontainers `PostgreSQL 18.7` 기반 캐시 가능 jOOQ 코드 생성, Hibernate 7 `ddl-auto=validate` 및 JPA/jOOQ 통합 테스트가 로컬과 GitHub Actions CI에서 모두 통과해 **확정(`accepted`)** 상태로 승격되었다.

## 검토한 선택지

- **데이터베이스:** PostgreSQL (17/18) vs PostgreSQL 19(`.0` 초기 릴리스) vs MySQL 8.4.
- **데이터 접근 계층:** Spring Data JDBC/`JdbcClient` 단독(Raw SQL 컴파일 미검수) vs JPA + QueryDSL(원본 `com.querydsl` 유지보수 중단·CVE-2024-49203 및 JPQL 한계) vs **Spring Data JPA(쓰기) + jOOQ(읽기) + Flyway**.
- **jOOQ 코드 생성:** `DDLDatabase`(H2 SQL 파서 기반, PostgreSQL 전용 문법 한계) vs **Docker Testcontainers PostgreSQL + Flyway 기반 실제 카탈로그 생성**.
- **식별자 전략:** 전 테이블 단일 `BIGINT` vs 전 테이블 단일 `UUIDv7` vs 전 테이블 Dual-Key vs **Selective Dual-Key**.

## 결정

1. **데이터베이스와 마이그레이션:**
   - **PostgreSQL**(초기 컨테이너 기준 `PostgreSQL 18`, 앱 생성 `UUIDv7`을 사용해 프로덕션 매니지드 DB가 `17`이어도 호환 유지)을 단일 원장으로 사용한다.
   - 스키마 변경은 **Flyway** SQL 파일(`V*__*.sql`)을 단일 진실 원천으로 관리한다. 개발·테스트(`local`, `test`)는 기동 시 자동 적용하되, 프로덕션(`prod`)은 앱 기동 자동 실행을 끄고 배포 파이프라인의 별도 Migration Job과 Expand-and-Contract 전략(앱 DML 계정과 마이그레이션 DDL 계정 분리)을 따른다.

2. **역할 분리 영속 계층 (컴파일 타임 미검수 Raw SQL 배제):**
   - **쓰기 원장:** **Spring Data JPA (Hibernate 7)** 를 사용한다. `:infra-persistence`에 별도 `*JpaEntity`를 두고 포트 구현체에서 `:core`의 순수 도메인 모델과 매핑한다.
   - **복잡 조회·집계·검색:** **jOOQ**를 사용한다. Flyway 스키마를 Docker Testcontainers PostgreSQL에 적용해 `build/generated-src/jooq`에 타입 안전 클래스를 생성하며(Git 미커밋), Gradle 입력(`db/migration`)·출력 캐싱으로 스키마 미변경 시 Docker 재기동을 생략한다.
   - **Flush 일관성 규칙:** Command 유즈케이스(JPA)와 Query 유즈케이스(jOOQ)를 분리해 동일 트랜잭션 내 JPA 쓰기 직후 jOOQ 읽기를 섞지 않는다. 부득이 혼합할 때는 명시적 `flush()`를 호출하고 동일 JDBC 커넥션 공유를 통합 테스트로 검증한다.
   - **커넥션 풀 보호 설정:** `spring.jpa.open-in-view=false`, `spring.jpa.hibernate.ddl-auto=validate`, `spring.datasource.hikari.auto-commit=false`, `spring.jpa.properties.hibernate.connection.provider_disables_autocommit=true`, `spring.datasource.hikari.connection-timeout=3000`을 기본값으로 고정한다.

3. **Selective Dual-Key 식별자 전략 (Reversibility 기준):**
   - **핵심 관계형 엔티티 (`Member`, `PlaceAnchor`, `Review`):** 외부 노출과 자식 FK 참조 증폭(RAF)이 높으므로 **Dual-Key**를 적용한다. 내부 PK는 `BIGINT` PostgreSQL `SEQUENCE`(`GenerationType.SEQUENCE`, `allocationSize = 50`, Hibernate 배치 `INSERT` 유지 및 앱 생성 UUID `@Id`의 `merge()`/`SELECT` 선행 함정 회피), 외부 식별자는 **서버 생성 `UUIDv7` `public_id UNIQUE NOT NULL`** 을 사용한다.
   - **내부 종속 엔티티:** `HelpfulVote`는 복합 PK `(review_id, member_id)`(동시 중복 투표 최종 방어), `PlaceClaim`·`ExternalReference`·`ReviewTranslation`·`VisitEvidence`·`ModerationHistory`는 내부 `BIGINT` PK + 부모 `BIGINT` FK를 사용한다.
   - **비동기 실행·추적 단위 (`AgentRun`, `Outbox`, `IdempotencyKey`):** 추후 도입 시 단일 `UUIDv7`을 검토한다.
   - **경계 통제:** 컨트롤러, 외부 API, 타 기능 공개 포트는 오직 `public_id (UUIDv7)`만 노출하고 내부 `BIGINT` PK는 `:infra-persistence` 바깥으로 유출하지 않는다. jOOQ 조회는 `WHERE r.public_id = :publicId` 단일 JOIN으로 처리한다.

4. **테스트 계층 분리:**
   - `:core` 단위 테스트(`src/test/java`)는 DB와 H2 없이 `Port` 인메모리 Fake로 실행한다.
   - `:infra-persistence` 통합 테스트(`src/integrationTest/java`)는 Testcontainers PostgreSQL 싱글톤 컨테이너(`@ServiceConnection`)로 Flyway DDL, 제약조건, 동시성 경합, JPA·jOOQ 동작을 검증한다.

## 결과와 확인

- 스키마 컬럼명이나 타입이 바뀌면 jOOQ 컴파일 에러와 Hibernate `ddl-auto=validate`가 런타임 전에 불일치를 차단한다.
- 단일 DB가 아닌 멀티 리전·샤딩 DB로 동일 엔티티의 독립 쓰기가 필요해지면 신규 테이블의 단일 `UUIDv7` 정책을 재검토한다.
- **Phase 1 실측 통과 범위 (PR #7 `451f887`):** `PostgreSQL 18.7`(`Testcontainers 2.0.5`, `postgres:18-alpine`), Flyway `V1__create_members.sql`(`BIGINT SEQUENCE(50)` + `UUID public_id UNIQUE`), `GenerateJooqFromFlywayTask`(최초 540ms 생성 후 재실행 시 `UP-TO-DATE` 캐시 적중), `PersistenceJpaConfiguration` 기반 `@EntityScan`/`@EnableJpaRepositories` 격리, `open-in-view=false`·`ddl-auto=validate`·`hikari.auto-commit=false`, `MemberPersistenceIntegrationTest`(JPA 쓰기 + jOOQ 읽기 + `SpringTransactionRunner` 롤백).
- **후속 검증 범위 (미구현 항목 명시):** 프로덕션 배포 파이프라인의 별도 Flyway Migration Job과 앱 DML/마이그레이션 DDL 계정 분리는 배포 인프라 단계에서 구현·검증한다.
