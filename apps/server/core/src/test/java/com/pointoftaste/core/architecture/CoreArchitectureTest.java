package com.pointoftaste.core.architecture;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.methods;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

import com.tngtech.archunit.core.domain.JavaClasses;
import com.tngtech.archunit.core.domain.JavaMethod;
import com.tngtech.archunit.core.importer.ClassFileImporter;
import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.lang.ArchCondition;
import com.tngtech.archunit.lang.ConditionEvents;
import com.tngtech.archunit.lang.SimpleConditionEvent;
import org.junit.jupiter.api.Test;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

class CoreArchitectureTest {
  private static final JavaClasses CORE_CLASSES =
      new ClassFileImporter()
          .withImportOption(ImportOption.Predefined.DO_NOT_INCLUDE_TESTS)
          .importPackages("com.pointoftaste.core");

  @Test
  void coreMustNotDependOnForbiddenFrameworkPackages() {
    noClasses()
        .should()
        .dependOnClassesThat()
        .resideInAnyPackage(
            "org.springframework.context..",
            "org.springframework.stereotype..",
            "org.springframework.web..",
            "org.springframework.security..",
            "jakarta.persistence..",
            "org.jooq..")
        .because("ADR-0002 allows only spring-tx inside :core")
        .check(CORE_CLASSES);
  }

  @Test
  void domainPackagesMustNotDependOnSpringTransaction() {
    noClasses()
        .that()
        .resideInAPackage("..domain..")
        .should()
        .dependOnClassesThat()
        .resideInAPackage("org.springframework.transaction..")
        .because("ADR-0002 forbids spring-tx references inside ..domain.. packages")
        .check(CORE_CLASSES);
  }

  @Test
  void transactionalMethodsMustNeverUseRequiresNew() {
    methods()
        .that()
        .areAnnotatedWith(Transactional.class)
        .should(notUseRequiresNewPropagation())
        .because("ADR-0002 bans Propagation.REQUIRES_NEW to prevent connection-pool deadlocks")
        .check(CORE_CLASSES);
  }

  private static ArchCondition<JavaMethod> notUseRequiresNewPropagation() {
    return new ArchCondition<>("not use Propagation.REQUIRES_NEW") {
      @Override
      public void check(JavaMethod method, ConditionEvents events) {
        Transactional annotation = method.getAnnotationOfType(Transactional.class);
        if (annotation.propagation() == Propagation.REQUIRES_NEW) {
          events.add(
              SimpleConditionEvent.violated(
                  method, method.getFullName() + " uses forbidden Propagation.REQUIRES_NEW"));
        }
      }
    };
  }
}
