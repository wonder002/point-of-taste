package com.pointoftaste.core.auth.domain;

public record AnonymousActor() implements Actor {
  public static final AnonymousActor INSTANCE = new AnonymousActor();
}
