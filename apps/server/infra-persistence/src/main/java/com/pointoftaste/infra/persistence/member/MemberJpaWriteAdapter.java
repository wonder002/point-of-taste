package com.pointoftaste.infra.persistence.member;

import com.pointoftaste.core.member.domain.Member;
import com.pointoftaste.core.member.port.MemberWritePort;
import org.springframework.stereotype.Repository;

@Repository
public class MemberJpaWriteAdapter implements MemberWritePort {
  private final MemberSpringDataRepository repository;

  public MemberJpaWriteAdapter(MemberSpringDataRepository repository) {
    this.repository = repository;
  }

  @Override
  public void save(Member member) {
    MemberJpaEntity entity =
        new MemberJpaEntity(member.publicId(), member.displayName(), member.createdAt());
    repository.save(entity);
  }
}
