package com.pointoftaste.core.member.domain;

import java.time.Instant;
import java.util.Objects;
import java.util.UUID;

public record Member(UUID publicId, String displayName, Instant createdAt) {
  public Member {
    Objects.requireNonNull(publicId, "publicId must not be null");
    Objects.requireNonNull(displayName, "displayName must not be null");
    Objects.requireNonNull(createdAt, "createdAt must not be null");
    String trimmed = displayName.trim();
    if (trimmed.isEmpty() || trimmed.length() > 80) {
      throw new IllegalArgumentException("displayName must be between 1 and 80 characters");
    }
    displayName = trimmed;
  }
}
