package com.pointoftaste.core.common.tx;

import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Supplier;

public final class RecordingTransactionRunner implements TransactionRunner {
  private final ThreadLocal<Boolean> active = ThreadLocal.withInitial(() -> false);
  private final AtomicInteger writeTxCount = new AtomicInteger();
  private final AtomicInteger readOnlyTxCount = new AtomicInteger();

  @Override
  public <T> T runInTransaction(Supplier<T> action) {
    writeTxCount.incrementAndGet();
    active.set(true);
    try {
      return action.get();
    } finally {
      active.set(false);
    }
  }

  @Override
  public void runInTransaction(Runnable action) {
    runInTransaction(
        () -> {
          action.run();
          return null;
        });
  }

  @Override
  public <T> T runInReadOnlyTransaction(Supplier<T> action) {
    readOnlyTxCount.incrementAndGet();
    active.set(true);
    try {
      return action.get();
    } finally {
      active.set(false);
    }
  }

  public boolean isTransactionActive() {
    return Boolean.TRUE.equals(active.get());
  }

  public int writeTxCount() {
    return writeTxCount.get();
  }

  public int readOnlyTxCount() {
    return readOnlyTxCount.get();
  }
}
