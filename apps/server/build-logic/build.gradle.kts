plugins {
    `kotlin-dsl`
}

dependencies {
    implementation(platform(libs.spring.boot.dependencies))
    implementation(libs.spring.boot.gradle.plugin)
    implementation(libs.spotless.gradle.plugin)

    // Dependencies used by GenerateJooqFromFlywayTask (versions aligned with Spring Boot BOM)
    implementation(libs.testcontainers.postgresql)
    implementation(libs.flyway.core)
    implementation(libs.flyway.database.postgresql)
    implementation(libs.postgresql)
    implementation(libs.jooq.codegen)
    implementation(libs.jooq.meta)
}
