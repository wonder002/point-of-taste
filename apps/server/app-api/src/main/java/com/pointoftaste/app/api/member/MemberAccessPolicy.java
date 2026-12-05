package com.pointoftaste.app.api.member;

import com.pointoftaste.core.auth.security.AccessLevel;
import com.pointoftaste.core.auth.security.EndpointAccessPolicy;
import com.pointoftaste.core.auth.security.EndpointRule;
import java.util.List;
import org.springframework.stereotype.Component;

@Component
public class MemberAccessPolicy implements EndpointAccessPolicy {
  @Override
  public List<EndpointRule> rules() {
    return List.of(
        new EndpointRule("POST", MemberApiPaths.MEMBERS, AccessLevel.AUTHENTICATED),
        new EndpointRule("GET", MemberApiPaths.MEMBER_BY_ID, AccessLevel.AUTHENTICATED));
  }
}
