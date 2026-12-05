package com.pointoftaste.core.common.tx;

import java.util.function.Supplier;

/**
 * Programmatic transaction boundary port for use cases that mix external network I/O with DB writes
 * (ADR-0002, DES-SYSTEM-06). Deliberately exposes no REQUIRES_NEW propagation to prevent
 * connection-pool deadlocks.
 */
public interface TransactionRunner {
  <T> T runInTransaction(Supplier<T> action);

  void runInTransaction(Runnable action);

  <T> T runInReadOnlyTransaction(Supplier<T> action);
}
