package com.pointoftaste.core.member.port;

import com.pointoftaste.core.member.domain.Member;

public interface MemberWritePort {
  void save(Member member);
}
