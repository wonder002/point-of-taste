package com.pointoftaste.core.auth.domain;

import java.util.Objects;
import java.util.Set;
import java.util.UUID;

public record MemberActor(UUID publicId, Set<Role> roles) implements Actor {
  public MemberActor {
    Objects.requireNonNull(publicId, "publicId must not be null");
    roles = Set.copyOf(Objects.requireNonNull(roles, "roles must not be null"));
  }

  public boolean hasRole(Role role) {
    return roles.contains(role);
  }
}
