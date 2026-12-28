plugins {
    id("org.springframework.boot") version "4.2.1" apply false
    id("io.spring.dependency-management") version "1.1.7" apply false
    kotlin("jvm") version "2.4.21" apply false
    kotlin("plugin.spring") version "2.4.21" apply false
}
subprojects {
    repositories { mavenCentral() }
    // versões exatas em gradle.lockfile; atualizar com: gradle dependencies --write-locks
    dependencyLocking { lockAllConfigurations() }
}
