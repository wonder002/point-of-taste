plugins {
    id("pot.library-conventions")
    id("pot.integration-test")
}

val generateJooq by tasks.registering(GenerateJooqFromFlywayTask::class) {
    group = "codegen"
    description = "Generates type-safe jOOQ sources from Flyway migrations using Testcontainers PostgreSQL."
    migrationDir.set(layout.projectDirectory.dir("src/main/resources/db/migration"))
    targetPackage.set("com.pointoftaste.infra.persistence.jooq.generated")
    postgresImage.set(libs.versions.postgresImage)
    outputDir.set(layout.buildDirectory.dir("generated-src/jooq"))
}

sourceSets.named("main") {
    java.srcDir(generateJooq.flatMap { it.outputDir })
}

dependencies {
    implementation(project(":core"))
    implementation(libs.spring.boot.starter.data.jpa)
    implementation(libs.spring.boot.starter.jooq)
    implementation(libs.spring.boot.starter.flyway)
    runtimeOnly(libs.flyway.database.postgresql)
    runtimeOnly(libs.postgresql)

    "integrationTestImplementation"(testFixtures(project(":core")))
    "integrationTestImplementation"(libs.spring.boot.starter.test)
    "integrationTestImplementation"(libs.spring.boot.testcontainers)
    "integrationTestImplementation"(libs.testcontainers.junit.jupiter)
    "integrationTestImplementation"(libs.testcontainers.postgresql)
    "integrationTestRuntimeOnly"(libs.junit.platform.launcher)
}
