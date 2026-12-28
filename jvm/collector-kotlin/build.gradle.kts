plugins {
    id("org.springframework.boot")
    id("io.spring.dependency-management")
    kotlin("jvm")
    kotlin("plugin.spring")
}

group = "jobquery"
java { toolchain { languageVersion.set(JavaLanguageVersion.of(21)) } }

dependencies {
    implementation("org.springframework.boot:spring-boot-starter-jdbc")
    implementation("org.springframework.boot:spring-boot-starter-jackson")
    implementation("org.springframework.boot:spring-boot-starter-kafka")
    implementation("org.springframework.boot:spring-boot-starter-opentelemetry")
    implementation("tools.jackson.module:jackson-module-kotlin")
    implementation("org.jetbrains.kotlin:kotlin-reflect")
    runtimeOnly("org.postgresql:postgresql")
    implementation("org.xerial:sqlite-jdbc:3.50.3.0")
    testImplementation("org.jetbrains.kotlin:kotlin-test-junit5")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
    constraints {
        // o kafka-clients 4.4.0 pede versões com falha conhecida; ver docs/adr/ADR-006
        runtimeOnly("at.yawk.lz4:lz4-java:1.11.4")
        runtimeOnly("org.xerial.snappy:snappy-java:1.1.10.13")
    }
}

kotlin { compilerOptions { freeCompilerArgs.addAll("-Xjsr305=strict") } }
tasks.withType<Test> { useJUnitPlatform(); maxHeapSize = "256m" }
// ferramenta do plugin do Kotlin (não vai no programa): força a versão sem falha conhecida
configurations.matching { it.name == "kotlinBouncyCastleConfiguration" }.configureEach {
    resolutionStrategy.eachDependency { if (requested.group == "org.bouncycastle") useVersion("1.87") }
}
