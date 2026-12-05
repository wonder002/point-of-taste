---
status: proposed
date: 2026-12-05
decision-makers: [project-owner, engineering]
promotion-gate: Phase 1 Walking Skeleton build and integrationTest pass
---

# ADR-0002 애플리케이션 서버 런타임, 4+1 Gradle 멀티모듈, 보안·트랜잭션 경계

## 맥락

Point of Taste 애플리케이션 서버는 [시스템 설계](../platform/system-design.md) `DES-SYSTEM-01`, `DES-SYSTEM-05`, `DES-SYSTEM-06`에 따라 인증·권한, 내부 지점·리뷰·회원 원장, 최종 공개 판정을 소유한다. 앱 코드를 작성하기 전에 언어, 런타임·빌드 버전, 모듈 간 컴파일 방화벽, API와 보안의 분리 방식, 트랜잭션 경계를 결정해야 한다.

이 문서는 **제안(`proposed`)** 상태다. 목표 최신 버전 조합(`Java 25 LTS + Spring Boot 4.2.0`)의 실제 빌드·테스트 호환성을 Phase 1 Walking Skeleton에서 실측 통과한 뒤 `accepted`로 승격한다. 충돌이 발생하면 실측 통과한 버전(`Spring Boot 4.1.x` 또는 `Java 21 LTS`)으로 조정해 확정한다.

## 검토한 선택지

- **언어:** Kotlin (`DES-SYSTEM-05` 우선 제안) vs Java (`DES-SYSTEM-05` 공식 대안).
- **Lombok:** 사용(`1.18.40+`) vs 전면 미사용(Pure Java `record` + 명시적 생성자·팩터리).
- **모듈 입도:** 단일 Gradle 모듈 vs 3모듈(`:app-api`, `:core`, `:infra-persistence`) vs 4모듈(`:infra-security` 물리 분리) vs 기능별 초기 세분화(6~7모듈).
- **API ↔ 보안 연동(DIP):** 패턴 A(`EndpointAccessPolicy` SPI 빈 역전) vs 패턴 B(`@RequireAccess` + `HandlerInterceptor` + 기동 Fail-Fast) vs 패턴 C(`/public/**` URL prefix 분리).
- **`:core` 트랜잭션 경계:** `TransactionRunner` 단일화(Spring 의존 0) vs 하이브리드(`spring-tx` `@Transactional` + 외부 I/O 시 `TransactionRunner`).

## 결정

1. **런타임과 빌드 도구 (`apps/server/`):**
   - **언어:** **Java**를 사용한다. **Lombok은 전면 미사용**하고 Pure Java `record`, `sealed interface`, 명시적 생성자를 사용한다.
   - **목표 버전:** **Java 25 LTS (Eclipse Temurin 또는 Amazon Corretto)**, **Spring Boot `4.2.0`**(Phase 1 실측 충돌 시 `4.1.x` 폴백), **Gradle 9.x Wrapper** (`./gradlew`, Kotlin DSL, `gradle/libs.versions.toml`, `build-logic` Composite Build). 루트 `allprojects {}`·`subprojects {}`와 `buildSrc`는 금지한다.
   - **패키징과 테스트 분리:** 라이브러리 모듈은 `java-library` + `platform(SpringBootPlugin.BOM_COORDINATES)`만 적용하고 `org.springframework.boot`(`bootJar`)는 실행 모듈(`:app-api`)에만 적용한다. `jvm-test-suite`로 단위 테스트(`src/test/java`)와 통합 테스트(`src/integrationTest/java`)를 분리하며, 도메인 픽스처와 인메모리 Fake는 소유 모듈별 `java-test-fixtures`(`src/testFixtures/java`)에 응집시킨다.

2. **4+1 Gradle 멀티모듈과 `runtimeOnly` 컴파일 방화벽:**
   - `build-logic`: Convention Plugins.
   - `:core`: 순수 도메인, 유즈케이스, 서비스, 포트, `sealed interface Actor`, `EndpointAccessPolicy` 계약. Spring Web, Spring Security, `spring-context`, JPA, jOOQ 의존 0. 내부 기능 패키지(`auth`, `member`, `place`, `review`) 경계는 Spring Modulith 또는 ArchUnit으로 검증한다.
   - `:infra-persistence`: JPA `*JpaEntity`, jOOQ Codegen, Flyway, 영속·트랜잭션 포트 구현체 (`implementation(:core)`).
   - `:infra-security`: Spring Security `SecurityFilterChain`, RS256 JWT/JWKS 검증, `@CurrentActor` ArgumentResolver, `@Profile({"local", "test"})` 화이트리스트 Dev 토큰 발급기 (`implementation(:core)`).
   - `:app-api`: 실행 모듈(`bootJar`). Controller, OpenAPI, `RFC 9457 ProblemDetail`, 빈 조립 (`implementation(:core)`, **`runtimeOnly(:infra-persistence)`**, **`runtimeOnly(:infra-security)`**).

3. **API와 보안의 의존성 역전 (패턴 A, `EndpointAccessPolicy` SPI):**
   - 인증(Bearer JWT 검증 → `Actor` 변환)은 URL과 무관하게 수행하고, 2차 도메인 인가(본인 투표 금지 `T-12`, 비회원 1건 미리보기 `T-09`, 지점별 주인 권한 실시간 검증 `G-01~02`)는 `:core` 유즈케이스가 담당한다.
   - 1차 인가(경로별 `AccessLevel`)는 `:app-api`가 경로 상수를 공유해 `EndpointAccessPolicy` 빈으로 선언하고, `:infra-security`의 `SecurityFilterChain`이 `List<EndpointAccessPolicy>`를 주입받아 조립한 뒤 나머지를 `.anyRequest().authenticated()`(Fail-Closed)로 닫는다.

4. **하이브리드 트랜잭션 경계 (`:core`에 `spring-tx`만 최소 허용):**
   - `:core`에 `spring-context`(`@Service`)는 넣지 않고 `:app-api`의 `@Configuration`에서 명시적으로 조립한다.
   - 외부 네트워크 I/O가 없는 단순 원장 커밋 유즈케이스는 `spring-tx`의 `@Transactional`을 사용한다.
   - 외부 지도 공급자·Python LLM·객체 저장소 호출이 섞이는 유즈케이스는 `TransactionRunner` 포트(`:infra-persistence`가 Spring `TransactionTemplate`으로 구현)로 DB 쓰기 수 ms 구간만 감싸 외부 I/O를 트랜잭션 밖에 둔다(`DES-SYSTEM-06`, `DES-PLACE-03`).
   - **ArchUnit 강제 규칙:** `..domain..` 패키지의 `spring-tx` 참조 금지, `@Transactional(propagation = REQUIRES_NEW)` 중첩 사용 금지(커넥션 풀 데드락 방지).

## 결과와 확인

- `:app-api` 컨트롤러는 JPA 엔티티·jOOQ `DSLContext`·Spring Security 내부 클래스를 컴파일 타임에 임포트할 수 없다.
- 웹·모바일 소셜 로그인(`ID-D02`), Refresh 쿠키·RTR·세션 저장소 전환(`ID-D04`)의 상세 계약은 본 ADR에서 확정하지 않고 향후 `ADR-0004`로 분리한다.
- 승격 조건: Phase 1 Walking Skeleton에서 `./gradlew check`(컴파일·Spotless·ArchUnit·단위 테스트)와 `./gradlew integrationTest`(Testcontainers PostgreSQL + Security + `EndpointAccessPolicy` 누락 검증)가 녹색 통과할 때 본 문서를 `accepted`로 승격한다.
