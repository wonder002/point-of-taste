plugins {
    id("pot.spring-application")
    id("pot.integration-test")
}

dependencies {
    implementation(project(":core"))
    // ADR-0002 compile-time firewall: :app-api cannot import JPA, jOOQ, or Spring Security internals.
    runtimeOnly(project(":infra-persistence"))
    runtimeOnly(project(":infra-security"))

    implementation(libs.spring.boot.starter.webmvc)
    implementation(libs.spring.boot.starter.validation)
    implementation(libs.spring.boot.starter.actuator)

    testImplementation(libs.archunit.junit5)

    "integrationTestImplementation"(libs.spring.boot.starter.test)
    "integrationTestImplementation"(libs.spring.boot.testcontainers)
    "integrationTestImplementation"(libs.testcontainers.junit.jupiter)
    "integrationTestImplementation"(libs.testcontainers.postgresql)
    "integrationTestRuntimeOnly"(libs.junit.platform.launcher)
}
