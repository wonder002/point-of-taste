package com.pointoftaste.core.member;

import com.pointoftaste.core.member.domain.Member;
import com.pointoftaste.core.member.port.MemberReadPort;
import com.pointoftaste.core.member.port.MemberWritePort;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

public final class InMemoryMemberRepository implements MemberWritePort, MemberReadPort {
  private final Map<UUID, Member> store = new ConcurrentHashMap<>();

  @Override
  public void save(Member member) {
    store.put(member.publicId(), member);
  }

  @Override
  public Optional<Member> findByPublicId(UUID publicId) {
    return Optional.ofNullable(store.get(publicId));
  }
}
