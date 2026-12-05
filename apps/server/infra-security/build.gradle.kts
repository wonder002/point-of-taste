plugins {
    id("pot.library-conventions")
}

dependencies {
    implementation(project(":core"))
    implementation(libs.spring.boot.starter.security)
    implementation(libs.spring.boot.starter.oauth2.resource.server)
    implementation(libs.spring.boot.starter.webmvc)
}
