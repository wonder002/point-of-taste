import org.flywaydb.core.Flyway
import org.gradle.api.DefaultTask
import org.gradle.api.file.DirectoryProperty
import org.gradle.api.provider.Property
import org.gradle.api.tasks.CacheableTask
import org.gradle.api.tasks.Input
import org.gradle.api.tasks.InputDirectory
import org.gradle.api.tasks.OutputDirectory
import org.gradle.api.tasks.PathSensitive
import org.gradle.api.tasks.PathSensitivity
import org.gradle.api.tasks.TaskAction
import org.jooq.codegen.GenerationTool
import org.jooq.meta.jaxb.Configuration
import org.jooq.meta.jaxb.Database
import org.jooq.meta.jaxb.Generate
import org.jooq.meta.jaxb.Generator
import org.jooq.meta.jaxb.Jdbc
import org.jooq.meta.jaxb.Target
import org.testcontainers.postgresql.PostgreSQLContainer

@CacheableTask
abstract class GenerateJooqFromFlywayTask : DefaultTask() {

    @get:InputDirectory
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val migrationDir: DirectoryProperty

    @get:Input
    abstract val targetPackage: Property<String>

    @get:Input
    abstract val postgresImage: Property<String>

    @get:OutputDirectory
    abstract val outputDir: DirectoryProperty

    @TaskAction
    fun generate() {
        val out = outputDir.get().asFile
        if (out.exists()) {
            out.deleteRecursively()
        }
        out.mkdirs()

        PostgreSQLContainer(postgresImage.get()).use { postgres ->
            postgres.start()

            Flyway.configure()
                .dataSource(postgres.jdbcUrl, postgres.username, postgres.password)
                .locations("filesystem:${migrationDir.get().asFile.absolutePath}")
                .load()
                .migrate()

            val config = Configuration()
                .withJdbc(
                    Jdbc()
                        .withDriver("org.postgresql.Driver")
                        .withUrl(postgres.jdbcUrl)
                        .withUser(postgres.username)
                        .withPassword(postgres.password)
                )
                .withGenerator(
                    Generator()
                        .withName("org.jooq.codegen.JavaGenerator")
                        .withDatabase(
                            Database()
                                .withName("org.jooq.meta.postgres.PostgresDatabase")
                                .withInputSchema("public")
                                .withExcludes("flyway_schema_history")
                        )
                        .withGenerate(
                            Generate()
                                .withDeprecated(false)
                                .withRecords(true)
                                .withImmutablePojos(false)
                                .withFluentSetters(false)
                                .withJavaTimeTypes(true)
                        )
                        .withTarget(
                            Target()
                                .withPackageName(targetPackage.get())
                                .withDirectory(out.absolutePath)
                        )
                )

            GenerationTool.generate(config)
        }
    }
}
