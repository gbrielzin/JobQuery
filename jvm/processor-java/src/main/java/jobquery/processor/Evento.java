package jobquery.processor;

import com.fasterxml.jackson.databind.JsonNode;

/** O que chega pelo Kafka: a vaga crua + a impressão digital da descrição. */
public record Evento(long id, String hash, long emitidoEm, boolean sintetica, JsonNode payload) {

    /** Chave de deduplicação: a mesma vaga com o mesmo texto é o mesmo evento. */
    public String chave() {
        return id + ":" + hash;
    }
}
