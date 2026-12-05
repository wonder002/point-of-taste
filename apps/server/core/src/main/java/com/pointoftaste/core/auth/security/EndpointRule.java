package com.pointoftaste.core.auth.security;

import java.util.Objects;

public record EndpointRule(String httpMethod, String pathPattern, AccessLevel accessLevel) {

  public EndpointRule {
    Objects.requireNonNull(httpMethod, "httpMethod must not be null");
    Objects.requireNonNull(pathPattern, "pathPattern must not be null");
    Objects.requireNonNull(accessLevel, "accessLevel must not be null");
    httpMethod = httpMethod.trim().toUpperCase();
    if (httpMethod.isEmpty()) {
      throw new IllegalArgumentException("httpMethod must not be blank");
    }
    if (!pathPattern.startsWith("/")) {
      throw new IllegalArgumentException("pathPattern must start with '/'");
    }
  }
}
