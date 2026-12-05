package com.pointoftaste.infra.security.dev;

import com.pointoftaste.core.auth.domain.Role;
import com.pointoftaste.core.auth.security.AccessLevel;
import com.pointoftaste.core.auth.security.EndpointAccessPolicy;
import com.pointoftaste.core.auth.security.EndpointRule;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
@Profile({"local", "test"})
public class DevTokenController {
  public static final String DEV_TOKENS_PATH = "/api/v1/dev/tokens";

  private final DevTokenIssuer issuer;

  public DevTokenController(DevTokenIssuer issuer) {
    this.issuer = issuer;
  }

  @PostMapping(DEV_TOKENS_PATH)
  public DevTokenResponse issue(@RequestBody DevTokenRequest request) {
    Set<Role> roles =
        (request.roles() == null || request.roles().isEmpty())
            ? Set.of(Role.MEMBER)
            : request.roles();
    return new DevTokenResponse(issuer.issueAccessToken(request.memberPublicId(), roles));
  }

  public record DevTokenRequest(UUID memberPublicId, Set<Role> roles) {}

  public record DevTokenResponse(String accessToken) {}

  @Component
  @Profile({"local", "test"})
  public static class DevTokenAccessPolicy implements EndpointAccessPolicy {
    @Override
    public List<EndpointRule> rules() {
      return List.of(new EndpointRule("POST", DEV_TOKENS_PATH, AccessLevel.PUBLIC));
    }
  }
}
