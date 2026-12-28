plugins {
    id("org.springframework.boot") version "3.5.6" apply false
    id("io.spring.dependency-management") version "1.1.7" apply false
    kotlin("jvm") version "2.2.20" apply false
    kotlin("plugin.spring") version "2.2.20" apply false
}
subprojects {
    repositories { mavenCentral() }
    // versões exatas em gradle.lockfile; atualizar com: gradle dependencies --write-locks
    dependencyLocking { lockAllConfigurations() }
}
