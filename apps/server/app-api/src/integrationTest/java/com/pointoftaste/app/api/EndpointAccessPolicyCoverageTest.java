package com.pointoftaste.app.api;

import static org.assertj.core.api.Assertions.assertThat;

import com.pointoftaste.core.auth.security.EndpointAccessPolicy;
import com.pointoftaste.core.auth.security.EndpointRule;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.servlet.mvc.method.RequestMappingInfo;
import org.springframework.web.servlet.mvc.method.annotation.RequestMappingHandlerMapping;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;

@SpringBootTest
@ActiveProfiles("test")
@Testcontainers
class EndpointAccessPolicyCoverageTest {

  @Container @ServiceConnection
  static final PostgreSQLContainer POSTGRES = new PostgreSQLContainer("postgres:18-alpine");

  @Autowired
  @Qualifier("requestMappingHandlerMapping")
  private RequestMappingHandlerMapping handlerMapping;

  @Autowired private List<EndpointAccessPolicy> policies;

  @Test
  void everyApiControllerRouteMustBeDeclaredInAnEndpointAccessPolicy() {
    // given
    Set<String> declaredRules = new HashSet<>();
    for (EndpointAccessPolicy policy : policies) {
      for (EndpointRule rule : policy.rules()) {
        declaredRules.add(rule.httpMethod() + " " + rule.pathPattern());
      }
    }

    // when
    Set<String> missingRoutes = new HashSet<>();
    for (RequestMappingInfo info : handlerMapping.getHandlerMethods().keySet()) {
      Set<String> patterns = info.getPatternValues();
      Set<RequestMethod> methods = info.getMethodsCondition().getMethods();
      for (String pattern : patterns) {
        if (!pattern.startsWith("/api/")) {
          continue;
        }
        for (RequestMethod method : methods) {
          String key = method.name() + " " + pattern;
          if (!declaredRules.contains(key)) {
            missingRoutes.add(key);
          }
        }
      }
    }

    // then
    assertThat(declaredRules).isNotEmpty();
    assertThat(missingRoutes)
        .as("All /api/** routes must be declared in an EndpointAccessPolicy bean (ADR-0002)")
        .isEmpty();
  }
}
