package jobquery.processor;

import java.sql.Timestamp;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class PrataRepository {
    private final JdbcTemplate jdbc;

    public PrataRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    /**
     * Upsert idempotente: só grava se a vaga é nova ou se o texto mudou (hash diferente).
     * Devolve quantas linhas foram de fato escritas; o resto eram duplicados.
     */
    public int grava(Collection<PrataVaga> vagas) {
        List<Object[]> args = new ArrayList<>(vagas.size());
        for (PrataVaga v : vagas) {
            args.add(new Object[] {v.id(), v.hash(), v.titulo(), v.empresa(), v.cidade(), v.estado(),
                    v.modeloTrabalho(), v.tipo(), v.publicadaEm() == null ? null : Timestamp.from(v.publicadaEm().toInstant()),
                    v.sintetica()});
        }
        int[] r = jdbc.batchUpdate("""
                INSERT INTO prata_vagas (id, hash_descricao, titulo, empresa, cidade, estado, modelo_trabalho, tipo, publicada_em, sintetica)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (id) DO UPDATE SET hash_descricao = EXCLUDED.hash_descricao, titulo = EXCLUDED.titulo,
                  empresa = EXCLUDED.empresa, cidade = EXCLUDED.cidade, estado = EXCLUDED.estado,
                  modelo_trabalho = EXCLUDED.modelo_trabalho, tipo = EXCLUDED.tipo, publicada_em = EXCLUDED.publicada_em,
                  atualizado_em = now()
                WHERE prata_vagas.hash_descricao IS DISTINCT FROM EXCLUDED.hash_descricao
                """, args);
        int gravadas = 0;
        for (int n : r) gravadas += Math.max(n, 0);
        return gravadas;
    }

    public List<Map<String, Object>> porCidade() {
        return jdbc.queryForList("SELECT cidade, count(*) AS vagas FROM prata_vagas WHERE NOT sintetica GROUP BY cidade ORDER BY vagas DESC LIMIT 50");
    }

    public List<Map<String, Object>> porModelo() {
        return jdbc.queryForList("SELECT modelo_trabalho, count(*) AS vagas FROM prata_vagas WHERE NOT sintetica GROUP BY modelo_trabalho ORDER BY vagas DESC");
    }

    public List<Map<String, Object>> vagas(String cidade) {
        return jdbc.queryForList("""
                SELECT id, titulo, empresa, cidade, modelo_trabalho, tipo, publicada_em FROM prata_vagas
                WHERE NOT sintetica AND (?::text IS NULL OR cidade = ?) ORDER BY publicada_em DESC NULLS LAST LIMIT 100
                """, cidade, cidade);
    }

    public long contaSinteticas() {
        Long n = jdbc.queryForObject("SELECT count(*) FROM prata_vagas WHERE sintetica", Long.class);
        return n == null ? 0 : n;
    }
}
