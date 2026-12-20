package jobquery.processor;

import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.Timestamp;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.ConnectionCallback;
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
        if (vagas.isEmpty()) return 0;
        int n = vagas.size();
        Long[] id = new Long[n]; String[] hash = new String[n], titulo = new String[n], empresa = new String[n],
                cidade = new String[n], estado = new String[n], modelo = new String[n], tipo = new String[n];
        Timestamp[] publicada = new Timestamp[n]; Boolean[] sintetica = new Boolean[n];
        int i = 0;
        for (PrataVaga v : vagas) {
            id[i] = v.id(); hash[i] = v.hash(); titulo[i] = v.titulo(); empresa[i] = v.empresa(); cidade[i] = v.cidade();
            estado[i] = v.estado(); modelo[i] = v.modeloTrabalho(); tipo[i] = v.tipo(); sintetica[i] = v.sintetica();
            publicada[i] = v.publicadaEm() == null ? null : Timestamp.from(v.publicadaEm().toInstant());
            i++;
        }
        // Um único comando por lote (unnest) e RETURNING: conta exatamente as linhas escritas.
        Integer gravadas = jdbc.execute((ConnectionCallback<Integer>) c -> {
            try (PreparedStatement ps = c.prepareStatement("""
                    WITH escritas AS (
                      INSERT INTO prata_vagas (id, hash_descricao, titulo, empresa, cidade, estado, modelo_trabalho, tipo, publicada_em, sintetica)
                      SELECT * FROM unnest(?::bigint[], ?::text[], ?::text[], ?::text[], ?::text[], ?::text[], ?::text[], ?::text[], ?::timestamptz[], ?::boolean[])
                      ON CONFLICT (id) DO UPDATE SET hash_descricao = EXCLUDED.hash_descricao, titulo = EXCLUDED.titulo,
                        empresa = EXCLUDED.empresa, cidade = EXCLUDED.cidade, estado = EXCLUDED.estado,
                        modelo_trabalho = EXCLUDED.modelo_trabalho, tipo = EXCLUDED.tipo, publicada_em = EXCLUDED.publicada_em,
                        atualizado_em = now()
                      WHERE prata_vagas.hash_descricao IS DISTINCT FROM EXCLUDED.hash_descricao
                      RETURNING 1)
                    SELECT count(*) FROM escritas
                    """)) {
                ps.setArray(1, c.createArrayOf("bigint", id));
                ps.setArray(2, c.createArrayOf("text", hash));
                ps.setArray(3, c.createArrayOf("text", titulo));
                ps.setArray(4, c.createArrayOf("text", empresa));
                ps.setArray(5, c.createArrayOf("text", cidade));
                ps.setArray(6, c.createArrayOf("text", estado));
                ps.setArray(7, c.createArrayOf("text", modelo));
                ps.setArray(8, c.createArrayOf("text", tipo));
                ps.setArray(9, c.createArrayOf("timestamptz", publicada));
                ps.setArray(10, c.createArrayOf("boolean", sintetica));
                try (ResultSet rs = ps.executeQuery()) {
                    rs.next();
                    return rs.getInt(1);
                }
            }
        });
        return gravadas == null ? 0 : gravadas;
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
