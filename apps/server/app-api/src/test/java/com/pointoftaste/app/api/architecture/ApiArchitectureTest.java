package com.pointoftaste.app.api.architecture;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

import com.tngtech.archunit.core.domain.JavaClasses;
import com.tngtech.archunit.core.importer.ClassFileImporter;
import com.tngtech.archunit.core.importer.ImportOption;
import org.junit.jupiter.api.Test;

class ApiArchitectureTest {
  private static final JavaClasses API_CLASSES =
      new ClassFileImporter()
          .withImportOption(ImportOption.Predefined.DO_NOT_INCLUDE_TESTS)
          .importPackages("com.pointoftaste.app.api");

  @Test
  void apiModuleMustNotDependOnInfraInternalsOrPersistenceOrSecurityFrameworks() {
    noClasses()
        .should()
        .dependOnClassesThat()
        .resideInAnyPackage(
            "com.pointoftaste.infra..",
            "jakarta.persistence..",
            "org.jooq..",
            "org.springframework.security..")
        .because(
            "ADR-0002 enforces a compile-time firewall between :app-api and infrastructure modules")
        .check(API_CLASSES);
  }
}
