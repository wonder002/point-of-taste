package com.pointoftaste.app.api.system;

import com.pointoftaste.core.auth.security.AccessLevel;
import com.pointoftaste.core.auth.security.EndpointAccessPolicy;
import com.pointoftaste.core.auth.security.EndpointRule;
import java.util.List;
import org.springframework.stereotype.Component;

@Component
public class SystemAccessPolicy implements EndpointAccessPolicy {
  @Override
  public List<EndpointRule> rules() {
    return List.of(
        new EndpointRule("GET", SystemApiPaths.HEALTH, AccessLevel.PUBLIC),
        new EndpointRule("GET", SystemApiPaths.PREVIEW, AccessLevel.OPTIONAL_AUTH),
        new EndpointRule("GET", SystemApiPaths.ME, AccessLevel.AUTHENTICATED),
        new EndpointRule("GET", SystemApiPaths.ADMIN_PING, AccessLevel.ADMIN));
  }
}
