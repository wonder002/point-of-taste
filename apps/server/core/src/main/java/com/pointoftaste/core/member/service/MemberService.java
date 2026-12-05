package com.pointoftaste.core.member.service;

import com.pointoftaste.core.common.id.PublicIdGenerator;
import com.pointoftaste.core.common.tx.TransactionRunner;
import com.pointoftaste.core.member.domain.Member;
import com.pointoftaste.core.member.port.MemberReadPort;
import com.pointoftaste.core.member.port.MemberWritePort;
import java.time.Clock;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Supplier;
import org.springframework.transaction.annotation.Transactional;

public class MemberService {
  private final MemberWritePort writePort;
  private final MemberReadPort readPort;
  private final PublicIdGenerator publicIdGenerator;
  private final TransactionRunner transactionRunner;
  private final Clock clock;

  public MemberService(
      MemberWritePort writePort,
      MemberReadPort readPort,
      PublicIdGenerator publicIdGenerator,
      TransactionRunner transactionRunner,
      Clock clock) {
    this.writePort = Objects.requireNonNull(writePort);
    this.readPort = Objects.requireNonNull(readPort);
    this.publicIdGenerator = Objects.requireNonNull(publicIdGenerator);
    this.transactionRunner = Objects.requireNonNull(transactionRunner);
    this.clock = Objects.requireNonNull(clock);
  }

  @Transactional
  public Member register(String displayName) {
    Member member = new Member(publicIdGenerator.nextId(), displayName, clock.instant());
    writePort.save(member);
    return member;
  }

  @Transactional(readOnly = true)
  public Optional<Member> findByPublicId(UUID publicId) {
    return readPort.findByPublicId(Objects.requireNonNull(publicId));
  }

  /**
   * Demonstrates ADR-0002 hybrid transaction policy: external I/O executes strictly outside the DB
   * transaction, and only the short DB write runs inside TransactionRunner.
   */
  public Member registerWithExternalNormalizer(Supplier<String> externalDisplayNameNormalizer) {
    String normalizedName = Objects.requireNonNull(externalDisplayNameNormalizer).get();
    return transactionRunner.runInTransaction(
        () -> {
          Member member = new Member(publicIdGenerator.nextId(), normalizedName, clock.instant());
          writePort.save(member);
          return member;
        });
  }
}
