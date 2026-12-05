package com.pointoftaste.core.common.id;

import com.github.f4b6a3.uuid.UuidCreator;
import java.util.UUID;

public final class UuidV7PublicIdGenerator implements PublicIdGenerator {
  @Override
  public UUID nextId() {
    return UuidCreator.getTimeOrderedEpoch();
  }
}
