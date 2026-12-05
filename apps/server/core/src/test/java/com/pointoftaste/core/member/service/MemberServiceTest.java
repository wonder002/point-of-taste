package com.pointoftaste.core.member.service;

import static org.assertj.core.api.Assertions.assertThat;

import com.pointoftaste.core.common.id.UuidV7PublicIdGenerator;
import com.pointoftaste.core.common.tx.RecordingTransactionRunner;
import com.pointoftaste.core.member.InMemoryMemberRepository;
import com.pointoftaste.core.member.domain.Member;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.concurrent.atomic.AtomicBoolean;
import org.junit.jupiter.api.Test;

class MemberServiceTest {
  private static final Instant FIXED_TIME = Instant.parse("2026-12-05T06:00:00Z");

  @Test
  void registerGeneratesUuidV7PublicIdAndPersistsMember() {
    // given
    InMemoryMemberRepository repository = new InMemoryMemberRepository();
    RecordingTransactionRunner txRunner = new RecordingTransactionRunner();
    MemberService service =
        new MemberService(
            repository,
            repository,
            new UuidV7PublicIdGenerator(),
            txRunner,
            Clock.fixed(FIXED_TIME, ZoneOffset.UTC));

    // when
    Member saved = service.register("  miso-lover  ");

    // then
    assertThat(saved.publicId().version()).isEqualTo(7);
    assertThat(saved.displayName()).isEqualTo("miso-lover");
    assertThat(saved.createdAt()).isEqualTo(FIXED_TIME);
    assertThat(service.findByPublicId(saved.publicId())).contains(saved);
  }

  @Test
  void externalNormalizerExecutesOutsideTransactionBoundary() {
    // given
    InMemoryMemberRepository repository = new InMemoryMemberRepository();
    RecordingTransactionRunner txRunner = new RecordingTransactionRunner();
    MemberService service =
        new MemberService(
            repository,
            repository,
            new UuidV7PublicIdGenerator(),
            txRunner,
            Clock.fixed(FIXED_TIME, ZoneOffset.UTC));
    AtomicBoolean txActiveDuringExternalCall = new AtomicBoolean(true);

    // when
    Member saved =
        service.registerWithExternalNormalizer(
            () -> {
              txActiveDuringExternalCall.set(txRunner.isTransactionActive());
              return "normalized-gourmet";
            });

    // then
    assertThat(txActiveDuringExternalCall.get()).isFalse();
    assertThat(txRunner.writeTxCount()).isEqualTo(1);
    assertThat(repository.findByPublicId(saved.publicId())).contains(saved);
  }
}
