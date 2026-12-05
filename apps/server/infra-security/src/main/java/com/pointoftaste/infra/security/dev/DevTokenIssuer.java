package com.pointoftaste.infra.security.dev;

import com.pointoftaste.core.auth.domain.Role;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import org.springframework.context.annotation.Profile;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.stereotype.Component;

@Component
@Profile({"local", "test"})
public class DevTokenIssuer {
  private final JwtEncoder jwtEncoder;

  public DevTokenIssuer(JwtEncoder jwtEncoder) {
    this.jwtEncoder = jwtEncoder;
  }

  public String issueAccessToken(UUID memberPublicId, Set<Role> roles) {
    Instant now = Instant.now();
    List<String> roleNames = roles.stream().map(Enum::name).sorted().toList();
    JwtClaimsSet claims =
        JwtClaimsSet.builder()
            .issuer("point-of-taste-dev")
            .subject(memberPublicId.toString())
            .issuedAt(now)
            .expiresAt(now.plus(15, ChronoUnit.MINUTES))
            .claim("roles", roleNames)
            .build();
    JwsHeader header = JwsHeader.with(SignatureAlgorithm.RS256).keyId("pot-dev-rsa-1").build();
    return jwtEncoder.encode(JwtEncoderParameters.from(header, claims)).getTokenValue();
  }
}
