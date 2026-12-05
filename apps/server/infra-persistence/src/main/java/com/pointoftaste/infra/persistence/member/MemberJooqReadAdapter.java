package com.pointoftaste.infra.persistence.member;

import static com.pointoftaste.infra.persistence.jooq.generated.tables.Members.MEMBERS;

import com.pointoftaste.core.member.domain.Member;
import com.pointoftaste.core.member.port.MemberReadPort;
import java.util.Optional;
import java.util.UUID;
import org.jooq.DSLContext;
import org.springframework.stereotype.Repository;

@Repository
public class MemberJooqReadAdapter implements MemberReadPort {
  private final DSLContext dsl;

  public MemberJooqReadAdapter(DSLContext dsl) {
    this.dsl = dsl;
  }

  @Override
  public Optional<Member> findByPublicId(UUID publicId) {
    return dsl.select(MEMBERS.PUBLIC_ID, MEMBERS.DISPLAY_NAME, MEMBERS.CREATED_AT)
        .from(MEMBERS)
        .where(MEMBERS.PUBLIC_ID.eq(publicId))
        .fetchOptional(
            record ->
                new Member(
                    record.get(MEMBERS.PUBLIC_ID),
                    record.get(MEMBERS.DISPLAY_NAME),
                    record.get(MEMBERS.CREATED_AT).toInstant()));
  }
}
