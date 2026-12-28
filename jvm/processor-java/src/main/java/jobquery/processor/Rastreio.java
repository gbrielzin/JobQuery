package jobquery.processor;

import io.micrometer.tracing.Span;
import io.micrometer.tracing.propagation.Propagator;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.common.header.Header;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.stereotype.Component;

/**
 * Continua, no Java, o rastro que o coletor Kotlin começou.
 * O Kafka entrega em lote, então o Spring não liga cada mensagem ao seu rastro: isso é feito aqui, pelo cabeçalho "traceparent".
 */
@Component
public class Rastreio {
    static final String CABECALHO = "traceparent"; // padrão W3C Trace Context
    private final Propagator propagador;

    public Rastreio(ObjectProvider<Propagator> propagador) {
        this.propagador = propagador.getIfAvailable();
    }

    /** Abre um trecho por mensagem que veio com rastro. Sem rastro (padrão), não custa nada. */
    public List<Span> abre(List<ConsumerRecord<String, String>> lote) {
        List<Span> trechos = new ArrayList<>();
        if (propagador == null) return trechos;
        for (ConsumerRecord<String, String> r : lote) {
            if (r.headers().lastHeader(CABECALHO) == null) continue;
            trechos.add(propagador.extract(r, Rastreio::le).name("limpa e grava a vaga").kind(Span.Kind.CONSUMER)
                    .tag("vaga.id", String.valueOf(r.key())).tag("lote.tamanho", String.valueOf(lote.size())).start());
        }
        return trechos;
    }

    public void fecha(List<Span> trechos, Throwable erro) {
        for (Span s : trechos) {
            if (erro != null) s.error(erro);
            s.end();
        }
    }

    static String le(ConsumerRecord<String, String> r, String chave) {
        Header h = r.headers().lastHeader(chave);
        return h == null ? null : new String(h.value(), StandardCharsets.UTF_8);
    }
}
