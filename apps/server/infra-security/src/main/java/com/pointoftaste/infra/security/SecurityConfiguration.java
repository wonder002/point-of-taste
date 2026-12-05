package com.pointoftaste.infra.security;

import com.pointoftaste.core.auth.security.EndpointAccessPolicy;
import com.pointoftaste.core.auth.security.EndpointRule;
import java.util.Collection;
import java.util.List;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationConverter;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
@EnableWebSecurity
public class SecurityConfiguration {

  @Bean
  SecurityFilterChain securityFilterChain(
      HttpSecurity http, List<EndpointAccessPolicy> policies, JwtDecoder jwtDecoder)
      throws Exception {
    http.csrf(AbstractHttpConfigurer::disable)
        .sessionManagement(
            session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .oauth2ResourceServer(
            oauth2 ->
                oauth2.jwt(
                    jwt ->
                        jwt.decoder(jwtDecoder)
                            .jwtAuthenticationConverter(jwtAuthenticationConverter())))
        .authorizeHttpRequests(
            auth -> {
              for (EndpointAccessPolicy policy : policies) {
                for (EndpointRule rule : policy.rules()) {
                  HttpMethod method = HttpMethod.valueOf(rule.httpMethod());
                  switch (rule.accessLevel()) {
                    case PUBLIC, OPTIONAL_AUTH ->
                        auth.requestMatchers(method, rule.pathPattern()).permitAll();
                    case AUTHENTICATED ->
                        auth.requestMatchers(method, rule.pathPattern()).authenticated();
                    case ADMIN -> auth.requestMatchers(method, rule.pathPattern()).hasRole("ADMIN");
                  }
                }
              }
              // Fail-Closed default (ADR-0002): any unregistered route requires authentication.
              auth.anyRequest().authenticated();
            });

    return http.build();
  }

  private JwtAuthenticationConverter jwtAuthenticationConverter() {
    JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
    converter.setJwtGrantedAuthoritiesConverter(SecurityConfiguration::extractRoleAuthorities);
    return converter;
  }

  private static Collection<GrantedAuthority> extractRoleAuthorities(Jwt jwt) {
    List<String> roles = jwt.getClaimAsStringList("roles");
    if (roles == null) {
      return List.of();
    }
    return roles.stream()
        .map(role -> (GrantedAuthority) new SimpleGrantedAuthority("ROLE_" + role))
        .toList();
  }
}
