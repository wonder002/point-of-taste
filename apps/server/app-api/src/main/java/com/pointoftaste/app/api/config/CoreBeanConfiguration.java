package com.pointoftaste.app.api.config;

import com.pointoftaste.core.common.id.PublicIdGenerator;
import com.pointoftaste.core.common.id.UuidV7PublicIdGenerator;
import com.pointoftaste.core.common.tx.TransactionRunner;
import com.pointoftaste.core.member.port.MemberReadPort;
import com.pointoftaste.core.member.port.MemberWritePort;
import com.pointoftaste.core.member.service.MemberService;
import java.time.Clock;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class CoreBeanConfiguration {

  @Bean
  Clock systemClock() {
    return Clock.systemUTC();
  }

  @Bean
  PublicIdGenerator publicIdGenerator() {
    return new UuidV7PublicIdGenerator();
  }

  @Bean
  MemberService memberService(
      MemberWritePort writePort,
      MemberReadPort readPort,
      PublicIdGenerator publicIdGenerator,
      TransactionRunner transactionRunner,
      Clock systemClock) {
    return new MemberService(
        writePort, readPort, publicIdGenerator, transactionRunner, systemClock);
  }
}
