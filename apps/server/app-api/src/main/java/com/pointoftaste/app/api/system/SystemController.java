package com.pointoftaste.app.api.system;

import com.pointoftaste.core.auth.domain.Actor;
import com.pointoftaste.core.auth.domain.AnonymousActor;
import com.pointoftaste.core.auth.domain.MemberActor;
import com.pointoftaste.core.auth.security.CurrentActor;
import java.util.List;
import java.util.UUID;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class SystemController {

  @GetMapping(SystemApiPaths.HEALTH)
  public HealthResponse health() {
    return new HealthResponse("UP");
  }

  @GetMapping(SystemApiPaths.PREVIEW)
  public PreviewResponse preview(@CurrentActor Actor actor) {
    return switch (actor) {
      case AnonymousActor ignored -> new PreviewResponse(true, null);
      case MemberActor member -> new PreviewResponse(false, member.publicId());
    };
  }

  @GetMapping(SystemApiPaths.ME)
  public ActorResponse me(@CurrentActor MemberActor actor) {
    List<String> roleNames = actor.roles().stream().map(Enum::name).sorted().toList();
    return new ActorResponse(actor.publicId(), roleNames);
  }

  @GetMapping(SystemApiPaths.ADMIN_PING)
  public AdminPingResponse adminPing(@CurrentActor MemberActor actor) {
    return new AdminPingResponse(true, actor.publicId());
  }

  public record HealthResponse(String status) {}

  public record PreviewResponse(boolean anonymous, UUID memberPublicId) {}

  public record ActorResponse(UUID memberPublicId, List<String> roles) {}

  public record AdminPingResponse(boolean admin, UUID memberPublicId) {}
}
