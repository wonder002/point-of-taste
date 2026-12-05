package com.pointoftaste.core.member.port;

import com.pointoftaste.core.member.domain.Member;
import java.util.Optional;
import java.util.UUID;

public interface MemberReadPort {
  Optional<Member> findByPublicId(UUID publicId);
}
