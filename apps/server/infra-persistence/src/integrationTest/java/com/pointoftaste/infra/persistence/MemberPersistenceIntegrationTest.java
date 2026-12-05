package com.pointoftaste.infra.persistence;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.pointoftaste.core.common.id.UuidV7PublicIdGenerator;
import com.pointoftaste.core.common.tx.TransactionRunner;
import com.pointoftaste.core.member.domain.Member;
import com.pointoftaste.core.member.port.MemberReadPort;
import com.pointoftaste.core.member.port.MemberWritePort;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;

@SpringBootTest(classes = PersistenceIntegrationTestApplication.class)
@Testcontainers
class MemberPersistenceIntegrationTest {

  @Container @ServiceConnection
  static final PostgreSQLContainer POSTGRES = new PostgreSQLContainer("postgres:18-alpine");

  @Autowired private MemberWritePort writePort;
  @Autowired private MemberReadPort readPort;
  @Autowired private TransactionRunner transactionRunner;

  private final UuidV7PublicIdGenerator idGenerator = new UuidV7PublicIdGenerator();

  @Test
  void writesWithJpaAndReadsBackWithTypeSafeJooqByPublicId() {
    // given
    UUID publicId = idGenerator.nextId();
    Instant createdAt = Instant.parse("2026-12-05T06:00:00Z");
    Member member = new Member(publicId, "seoul-ramen-fan", createdAt);

    // when
    transactionRunner.runInTransaction(() -> writePort.save(member));
    Optional<Member> loaded =
        transactionRunner.runInReadOnlyTransaction(() -> readPort.findByPublicId(publicId));

    // then
    assertThat(publicId.version()).isEqualTo(7);
    assertThat(loaded).contains(member);
  }

  @Test
  void transactionRunnerRollsBackWhenRuntimeExceptionOccurs() {
    // given
    UUID publicId = idGenerator.nextId();
    Member member = new Member(publicId, "rollback-check", Instant.parse("2026-12-05T06:05:00Z"));

    // when / then
    assertThatThrownBy(
            () ->
                transactionRunner.runInTransaction(
                    () -> {
                      writePort.save(member);
                      throw new IllegalStateException("forced rollback");
                    }))
        .isInstanceOf(IllegalStateException.class);

    Optional<Member> afterRollback =
        transactionRunner.runInReadOnlyTransaction(() -> readPort.findByPublicId(publicId));
    assertThat(afterRollback).isEmpty();
  }
}
