package jobquery.processor;

import static org.junit.jupiter.api.Assertions.*;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.List;
import org.junit.jupiter.api.Test;

class ProcessadorTest {
    private final ObjectMapper mapper = new ObjectMapper();

    private Evento evento(long id, String hash) {
        ObjectNode p = mapper.createObjectNode().put("id", id).put("name", " Analista de Dados ")
                .put("careerPageName", "Banco X").put("city", "Vitória").put("state", "Espírito Santo")
                .put("workplaceType", "hybrid").put("type", "vacancy_type_effective")
                .put("publishedDate", "2026-12-01T10:00:00.000Z");
        return new Evento(id, hash, 0, false, p);
    }

    @Test
    void bronzeViraPrataComCamposLimpos() {
        PrataVaga v = PrataVaga.de(evento(1, "h"));
        assertEquals("Analista de Dados", v.titulo());
        assertEquals("Banco X", v.empresa());
        assertEquals("Vitória", v.cidade());
        assertEquals("hybrid", v.modeloTrabalho());
        assertEquals("effective", v.tipo());
        assertEquals(2026, v.publicadaEm().getYear());
    }

    @Test
    void campoVazioViraNuloEDataRuimNaoQuebra() {
        ObjectNode p = mapper.createObjectNode().put("id", 2).put("city", "  ").put("publishedDate", "ontem");
        PrataVaga v = PrataVaga.de(new Evento(2, "h", 0, false, p));
        assertNull(v.cidade());
        assertNull(v.publicadaEm());
    }

    @Test
    void mesmoEventoDuasVezesNoLoteViraUm() {
        assertEquals(1, Deduplicador.porId(List.of(evento(1, "h"), evento(1, "h"))).size());
    }

    @Test
    void chaveDeDeduplicacaoUsaIdEHash() {
        assertNotEquals(evento(1, "a").chave(), evento(1, "b").chave());
    }

    @Test
    void percentisDoHistograma() {
        LatenciaHistograma h = new LatenciaHistograma();
        for (int i = 1; i <= 100; i++) h.registra(i);
        assertEquals(50, h.percentil(0.50));
        assertEquals(95, h.percentil(0.95));
    }
}
