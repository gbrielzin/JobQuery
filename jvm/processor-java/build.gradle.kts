plugins {
    java
    id("org.springframework.boot")
    id("io.spring.dependency-management")
}

group = "jobquery"
java { toolchain { languageVersion.set(JavaLanguageVersion.of(21)) } }

dependencies {
    implementation("org.springframework.boot:spring-boot-starter-webmvc")
    implementation("org.springframework.boot:spring-boot-starter-actuator")
    implementation("org.springframework.boot:spring-boot-starter-jdbc")
    implementation("org.springframework.boot:spring-boot-starter-kafka")
    implementation("org.springframework.boot:spring-boot-starter-opentelemetry")
    implementation("org.springframework.boot:spring-boot-starter-security")
    implementation("org.springframework.boot:spring-boot-starter-security-oauth2-resource-server")
    runtimeOnly("org.postgresql:postgresql")
    runtimeOnly("io.micrometer:micrometer-registry-prometheus") // sem isto, /actuator/prometheus dá 404
    testImplementation("org.springframework.boot:spring-boot-starter-webmvc-test")
    testImplementation("org.springframework.boot:spring-boot-starter-security-test")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
    testRuntimeOnly("org.postgresql:postgresql")
    constraints {
        // o kafka-clients 4.4.0 pede versões com falha conhecida; ver docs/adr/ADR-006
        runtimeOnly("at.yawk.lz4:lz4-java:1.11.4")
        runtimeOnly("org.xerial.snappy:snappy-java:1.1.10.13")
    }
}

tasks.withType<Test> {
    useJUnitPlatform()
    maxHeapSize = "256m"
    environment("JOBQUERY_PG", System.getenv("JOBQUERY_PG") ?: "")
}
