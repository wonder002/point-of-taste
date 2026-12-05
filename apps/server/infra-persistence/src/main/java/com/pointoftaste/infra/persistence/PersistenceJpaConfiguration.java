package com.pointoftaste.infra.persistence;

import org.springframework.boot.persistence.autoconfigure.EntityScan;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

@Configuration
@EntityScan(basePackages = "com.pointoftaste.infra.persistence")
@EnableJpaRepositories(basePackages = "com.pointoftaste.infra.persistence")
public class PersistenceJpaConfiguration {}
