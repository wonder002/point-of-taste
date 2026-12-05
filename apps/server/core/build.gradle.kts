plugins {
    id("pot.library-conventions")
}

dependencies {
    // ADR-0002: :core allows spring-tx only (no spring-context, web, security, jpa, or jooq).
    api(libs.jspecify)
    implementation(libs.spring.tx)
    implementation(libs.uuid.creator)

    testImplementation(libs.archunit.junit5)
}
