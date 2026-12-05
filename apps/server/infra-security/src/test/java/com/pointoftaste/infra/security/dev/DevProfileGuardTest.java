package com.pointoftaste.infra.security.dev;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.context.annotation.Profile;

class DevProfileGuardTest {

  @Test
  void allDevAuthBeansMustUseLocalAndTestWhitelistProfileOnly() {
    // given
    List<Class<?>> devAuthClasses =
        List.of(
            DevRsaKeyConfiguration.class,
            DevTokenIssuer.class,
            DevTokenController.class,
            DevTokenController.DevTokenAccessPolicy.class);

    // when / then
    for (Class<?> clazz : devAuthClasses) {
      Profile profile = clazz.getAnnotation(Profile.class);
      assertThat(profile)
          .as("Class %s must declare @Profile whitelist", clazz.getName())
          .isNotNull();
      assertThat(profile.value()).containsExactlyInAnyOrder("local", "test");
    }
  }
}
