package com.pointoftaste.core.auth.domain;

public sealed interface Actor permits AnonymousActor, MemberActor {
  default boolean isAuthenticated() {
    return this instanceof MemberActor;
  }
}
