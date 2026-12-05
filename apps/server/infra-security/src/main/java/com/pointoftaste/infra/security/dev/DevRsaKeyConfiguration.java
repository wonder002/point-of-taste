package com.pointoftaste.infra.security.dev;

import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.RSAKey;
import com.nimbusds.jose.jwk.source.ImmutableJWKSet;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.NoSuchAlgorithmException;
import java.security.interfaces.RSAPrivateKey;
import java.security.interfaces.RSAPublicKey;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.oauth2.jwt.NimbusJwtEncoder;

@Configuration
@Profile({"local", "test"})
public class DevRsaKeyConfiguration {

  @Bean
  KeyPair devRsaKeyPair() {
    try {
      KeyPairGenerator generator = KeyPairGenerator.getInstance("RSA");
      generator.initialize(2048);
      return generator.generateKeyPair();
    } catch (NoSuchAlgorithmException e) {
      throw new IllegalStateException("RSA KeyPairGenerator unavailable", e);
    }
  }

  @Bean
  JwtDecoder devJwtDecoder(KeyPair devRsaKeyPair) {
    return NimbusJwtDecoder.withPublicKey((RSAPublicKey) devRsaKeyPair.getPublic()).build();
  }

  @Bean
  JwtEncoder devJwtEncoder(KeyPair devRsaKeyPair) {
    RSAKey rsaKey =
        new RSAKey.Builder((RSAPublicKey) devRsaKeyPair.getPublic())
            .privateKey((RSAPrivateKey) devRsaKeyPair.getPrivate())
            .keyID("pot-dev-rsa-1")
            .build();
    return new NimbusJwtEncoder(new ImmutableJWKSet<>(new JWKSet(rsaKey)));
  }
}
