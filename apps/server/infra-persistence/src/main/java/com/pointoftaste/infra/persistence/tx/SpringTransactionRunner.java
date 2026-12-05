package com.pointoftaste.infra.persistence.tx;

import com.pointoftaste.core.common.tx.TransactionRunner;
import java.util.Objects;
import java.util.function.Supplier;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;

@Component
public class SpringTransactionRunner implements TransactionRunner {
  private final TransactionTemplate writeTemplate;
  private final TransactionTemplate readOnlyTemplate;

  public SpringTransactionRunner(PlatformTransactionManager transactionManager) {
    Objects.requireNonNull(transactionManager, "transactionManager must not be null");
    this.writeTemplate = new TransactionTemplate(transactionManager);
    this.writeTemplate.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRED);
    this.writeTemplate.setReadOnly(false);

    this.readOnlyTemplate = new TransactionTemplate(transactionManager);
    this.readOnlyTemplate.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRED);
    this.readOnlyTemplate.setReadOnly(true);
  }

  @Override
  public <T> T runInTransaction(Supplier<T> action) {
    return writeTemplate.execute(status -> action.get());
  }

  @Override
  public void runInTransaction(Runnable action) {
    writeTemplate.executeWithoutResult(status -> action.run());
  }

  @Override
  public <T> T runInReadOnlyTransaction(Supplier<T> action) {
    return readOnlyTemplate.execute(status -> action.get());
  }
}
