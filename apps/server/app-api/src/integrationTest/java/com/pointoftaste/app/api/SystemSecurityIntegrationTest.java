package com.pointoftaste.app.api;

import static org.assertj.core.api.Assertions.assertThat;

import com.pointoftaste.app.api.member.MemberApiPaths;
import com.pointoftaste.app.api.member.MemberController;
import com.pointoftaste.app.api.system.SystemApiPaths;
import com.pointoftaste.app.api.system.SystemController;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.web.client.RestClient;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("test")
@Testcontainers
class SystemSecurityIntegrationTest {

  @Container @ServiceConnection
  static final PostgreSQLContainer POSTGRES = new PostgreSQLContainer("postgres:18-alpine");

  private static final UUID FIXED_MEMBER_ID =
      UUID.fromString("0196e8c0-0000-7000-8000-000000000001");
  private static final UUID FIXED_ADMIN_ID =
      UUID.fromString("0196e8c0-0000-7000-8000-000000000002");

  @LocalServerPort private int port;

  private RestClient client;

  @BeforeEach
  void setUp() {
    this.client =
        RestClient.builder()
            .baseUrl("http://localhost:" + port)
            .defaultStatusHandler(status -> true, (request, response) -> {})
            .build();
  }

  @Test
  void publicHealthEndpointIsAccessibleWithoutToken() {
    // when
    ResponseEntity<SystemController.HealthResponse> response =
        client
            .get()
            .uri(SystemApiPaths.HEALTH)
            .retrieve()
            .toEntity(SystemController.HealthResponse.class);

    // then
    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(response.getBody()).isNotNull();
    assertThat(response.getBody().status()).isEqualTo("UP");
  }

  @Test
  void optionalAuthEndpointResolvesAnonymousAndMemberActor() {
    // given
    String memberToken = issueDevToken(FIXED_MEMBER_ID, List.of("MEMBER"));

    // when
    ResponseEntity<SystemController.PreviewResponse> anonymousResponse =
        client
            .get()
            .uri(SystemApiPaths.PREVIEW)
            .retrieve()
            .toEntity(SystemController.PreviewResponse.class);

    ResponseEntity<SystemController.PreviewResponse> memberResponse =
        client
            .get()
            .uri(SystemApiPaths.PREVIEW)
            .header(HttpHeaders.AUTHORIZATION, "Bearer " + memberToken)
            .retrieve()
            .toEntity(SystemController.PreviewResponse.class);

    // then
    assertThat(anonymousResponse.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(anonymousResponse.getBody()).isNotNull();
    assertThat(anonymousResponse.getBody().anonymous()).isTrue();
    assertThat(anonymousResponse.getBody().memberPublicId()).isNull();

    assertThat(memberResponse.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(memberResponse.getBody()).isNotNull();
    assertThat(memberResponse.getBody().anonymous()).isFalse();
    assertThat(memberResponse.getBody().memberPublicId()).isEqualTo(FIXED_MEMBER_ID);
  }

  @Test
  void authenticatedAndAdminAndUnregisteredEndpointsEnforceFailClosedSecurity() {
    // given
    String memberToken = issueDevToken(FIXED_MEMBER_ID, List.of("MEMBER"));
    String adminToken = issueDevToken(FIXED_ADMIN_ID, List.of("ADMIN"));

    // when / then: AUTHENTICATED without token -> 401
    ResponseEntity<Void> meUnauthenticated =
        client.get().uri(SystemApiPaths.ME).retrieve().toBodilessEntity();
    assertThat(meUnauthenticated.getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);

    // when / then: AUTHENTICATED with member token -> 200
    ResponseEntity<SystemController.ActorResponse> meAuthenticated =
        client
            .get()
            .uri(SystemApiPaths.ME)
            .header(HttpHeaders.AUTHORIZATION, "Bearer " + memberToken)
            .retrieve()
            .toEntity(SystemController.ActorResponse.class);
    assertThat(meAuthenticated.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(meAuthenticated.getBody()).isNotNull();
    assertThat(meAuthenticated.getBody().memberPublicId()).isEqualTo(FIXED_MEMBER_ID);
    assertThat(meAuthenticated.getBody().roles()).containsExactly("MEMBER");

    // when / then: ADMIN with MEMBER token -> 403; with ADMIN token -> 200
    ResponseEntity<Void> adminAsMember =
        client
            .get()
            .uri(SystemApiPaths.ADMIN_PING)
            .header(HttpHeaders.AUTHORIZATION, "Bearer " + memberToken)
            .retrieve()
            .toBodilessEntity();
    assertThat(adminAsMember.getStatusCode()).isEqualTo(HttpStatus.FORBIDDEN);

    ResponseEntity<SystemController.AdminPingResponse> adminAsAdmin =
        client
            .get()
            .uri(SystemApiPaths.ADMIN_PING)
            .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
            .retrieve()
            .toEntity(SystemController.AdminPingResponse.class);
    assertThat(adminAsAdmin.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(adminAsAdmin.getBody()).isNotNull();
    assertThat(adminAsAdmin.getBody().admin()).isTrue();

    // when / then: unregistered path -> Fail-Closed 401
    ResponseEntity<Void> unregistered =
        client.get().uri("/api/v1/system/unregistered").retrieve().toBodilessEntity();
    assertThat(unregistered.getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);
  }

  @Test
  void memberRegistrationRoundTripsThroughHttpSecurityJpaAndJooq() {
    // given
    String memberToken = issueDevToken(FIXED_MEMBER_ID, List.of("MEMBER"));

    // when: POST creates via JPA
    ResponseEntity<MemberController.MemberResponse> created =
        client
            .post()
            .uri(MemberApiPaths.MEMBERS)
            .header(HttpHeaders.AUTHORIZATION, "Bearer " + memberToken)
            .contentType(MediaType.APPLICATION_JSON)
            .body(new MemberController.RegisterMemberRequest("taste-explorer"))
            .retrieve()
            .toEntity(MemberController.MemberResponse.class);

    // then
    assertThat(created.getStatusCode()).isEqualTo(HttpStatus.CREATED);
    assertThat(created.getBody()).isNotNull();
    UUID publicId = created.getBody().publicId();
    assertThat(publicId.version()).isEqualTo(7);

    // when: GET reads via jOOQ
    ResponseEntity<MemberController.MemberResponse> loaded =
        client
            .get()
            .uri(MemberApiPaths.MEMBER_BY_ID, publicId)
            .header(HttpHeaders.AUTHORIZATION, "Bearer " + memberToken)
            .retrieve()
            .toEntity(MemberController.MemberResponse.class);

    // then
    assertThat(loaded.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(loaded.getBody()).isNotNull();
    assertThat(loaded.getBody().publicId()).isEqualTo(publicId);
    assertThat(loaded.getBody().displayName()).isEqualTo("taste-explorer");
  }

  private String issueDevToken(UUID memberPublicId, List<String> roles) {
    ResponseEntity<TokenResponse> response =
        client
            .post()
            .uri("/api/v1/dev/tokens")
            .contentType(MediaType.APPLICATION_JSON)
            .body(Map.of("memberPublicId", memberPublicId.toString(), "roles", roles))
            .retrieve()
            .toEntity(TokenResponse.class);
    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
    assertThat(response.getBody()).isNotNull();
    return response.getBody().accessToken();
  }

  private record TokenResponse(String accessToken) {}
}
