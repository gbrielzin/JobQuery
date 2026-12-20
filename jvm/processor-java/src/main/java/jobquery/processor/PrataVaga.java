package jobquery.processor;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.OffsetDateTime;

/** A vaga limpa (camada prata): só os campos que a análise usa. */
public record PrataVaga(long id, String hash, String titulo, String empresa, String cidade, String estado,
                        String modeloTrabalho, String tipo, OffsetDateTime publicadaEm, boolean sintetica) {

    /** Bronze → prata: traduz o JSON da Gupy para colunas com nome em português. */
    public static PrataVaga de(Evento e) {
        JsonNode p = e.payload();
        return new PrataVaga(e.id(), e.hash(), texto(p, "name"), texto(p, "careerPageName"),
                texto(p, "city"), texto(p, "state"), texto(p, "workplaceType"),
                tipo(texto(p, "type")), data(texto(p, "publishedDate")), e.sintetica());
    }

    private static String texto(JsonNode p, String campo) {
        JsonNode n = p.path(campo);
        return n.isMissingNode() || n.isNull() || n.asText().isBlank() ? null : n.asText().trim();
    }

    /** "vacancy_type_effective" → "effective" (efetivo), "vacancy_type_talent_pool" → "talent_pool". */
    static String tipo(String bruto) {
        return bruto == null ? null : bruto.replaceFirst("^vacancy_type_", "");
    }

    private static OffsetDateTime data(String iso) {
        try {
            return iso == null ? null : OffsetDateTime.parse(iso);
        } catch (Exception ex) {
            return null;
        }
    }
}
