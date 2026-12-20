package jobquery.processor;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

/** Integração contra o Postgres do docker-compose. Rode com JOBQUERY_PG=1. */
@EnabledIfEnvironmentVariable(named = "JOBQUERY_PG", matches = "1")
class IdempotenciaPostgresIT {

    @Test
    void mesmoEventoDuasVezesGravaUmaLinha() {
        JdbcTemplate jdbc = new JdbcTemplate(new DriverManagerDataSource(
                "jdbc:postgresql://localhost:5433/jobquery", "jobquery", "jobquery_local"));
        PrataRepository repo = new PrataRepository(jdbc);
        long id = -System.nanoTime();
        PrataVaga v = new PrataVaga(id, "h1", "Teste", "E", "Vitória", "ES", "remote", "effective", null, true);
        try {
            assertEquals(1, repo.grava(List.of(v)));
            assertEquals(0, repo.grava(List.of(v)), "o mesmo evento de novo não pode gravar");
            assertEquals(1, jdbc.queryForObject("SELECT count(*) FROM prata_vagas WHERE id = ?", Integer.class, id));
            PrataVaga editada = new PrataVaga(id, "h2", "Teste", "E", "Vitória", "ES", "remote", "effective", null, true);
            assertEquals(1, repo.grava(List.of(editada)), "texto mudou: atualiza");
        } finally {
            jdbc.update("DELETE FROM prata_vagas WHERE id = ?", id);
        }
    }
}
