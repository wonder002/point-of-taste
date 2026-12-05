package com.pointoftaste.infra.security;

import com.pointoftaste.core.auth.domain.Actor;
import com.pointoftaste.core.auth.domain.AnonymousActor;
import com.pointoftaste.core.auth.domain.MemberActor;
import com.pointoftaste.core.auth.domain.Role;
import com.pointoftaste.core.auth.security.CurrentActor;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import org.jspecify.annotations.Nullable;
import org.springframework.core.MethodParameter;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.web.bind.support.WebDataBinderFactory;
import org.springframework.web.context.request.NativeWebRequest;
import org.springframework.web.method.support.HandlerMethodArgumentResolver;
import org.springframework.web.method.support.ModelAndViewContainer;

public class CurrentActorArgumentResolver implements HandlerMethodArgumentResolver {

  @Override
  public boolean supportsParameter(MethodParameter parameter) {
    return parameter.hasParameterAnnotation(CurrentActor.class)
        && Actor.class.isAssignableFrom(parameter.getParameterType());
  }

  @Override
  public Object resolveArgument(
      MethodParameter parameter,
      @Nullable ModelAndViewContainer mavContainer,
      NativeWebRequest webRequest,
      @Nullable WebDataBinderFactory binderFactory) {
    Actor actor = resolveCurrentActor();
    if (!parameter.getParameterType().isInstance(actor)) {
      throw new AccessDeniedException(
          "Authenticated MemberActor is required for parameter: " + parameter.getParameterName());
    }
    return actor;
  }

  private static Actor resolveCurrentActor() {
    Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
    if (authentication instanceof JwtAuthenticationToken jwtAuth && jwtAuth.isAuthenticated()) {
      Jwt jwt = jwtAuth.getToken();
      UUID publicId = UUID.fromString(jwt.getSubject());
      Set<Role> roles = parseRoles(jwt.getClaimAsStringList("roles"));
      return new MemberActor(publicId, roles);
    }
    return AnonymousActor.INSTANCE;
  }

  private static Set<Role> parseRoles(@Nullable List<String> rawRoles) {
    if (rawRoles == null || rawRoles.isEmpty()) {
      return Set.of(Role.MEMBER);
    }
    EnumSet<Role> parsed = EnumSet.noneOf(Role.class);
    for (String raw : rawRoles) {
      parsed.add(Role.valueOf(raw));
    }
    return Set.copyOf(parsed);
  }
}
