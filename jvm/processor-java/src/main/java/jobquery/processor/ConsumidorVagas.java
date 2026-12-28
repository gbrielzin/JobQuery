package jobquery.processor;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;
import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicLong;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

/** Lê os eventos do Kafka em lote, limpa (prata) e grava sem duplicar. */
@Component
public class ConsumidorVagas {
    private final ObjectMapper mapper;
    private final PrataRepository repo;
    private final Rastreio rastreio;
    private final Counter processados, descartados, gravados;
    private final Timer latencia;
    final LatenciaHistograma histograma = new LatenciaHistograma();
    final AtomicLong nProcessados = new AtomicLong(), nGravados = new AtomicLong(), nDescartados = new AtomicLong();
    final AtomicLong primeiroMs = new AtomicLong(0), ultimoMs = new AtomicLong(0);

    public ConsumidorVagas(ObjectMapper mapper, PrataRepository repo, Rastreio rastreio, MeterRegistry registry) {
        this.mapper = mapper;
        this.repo = repo;
        this.rastreio = rastreio;
        this.processados = registry.counter("jobquery.eventos.processados");
        this.descartados = registry.counter("jobquery.eventos.descartados");
        this.gravados = registry.counter("jobquery.eventos.gravados");
        this.latencia = Timer.builder("jobquery.eventos.latencia").publishPercentiles(0.5, 0.95).register(registry);
    }

    @KafkaListener(topics = "${jobquery.topico}")
    public void consome(List<ConsumerRecord<String, String>> lote) {
        var trechos = rastreio.abre(lote);
        try {
            processa(lote);
            rastreio.fecha(trechos, null);
        } catch (RuntimeException e) {
            rastreio.fecha(trechos, e);
            throw e;
        }
    }

    private void processa(List<ConsumerRecord<String, String>> lote) {
        List<Evento> eventos = new ArrayList<>(lote.size());
        for (ConsumerRecord<String, String> r : lote) eventos.add(parse(r.value()));
        List<PrataVaga> unicos = new ArrayList<>();
        for (Evento e : Deduplicador.porId(eventos)) unicos.add(PrataVaga.de(e));
        int n = repo.grava(unicos);

        long agora = System.currentTimeMillis();
        primeiroMs.compareAndSet(0, agora);
        ultimoMs.set(agora);
        for (Evento e : eventos) {
            long ms = agora - e.emitidoEm();
            histograma.registra(ms);
            latencia.record(Duration.ofMillis(Math.max(ms, 0)));
        }
        processados.increment(eventos.size());
        gravados.increment(n);
        descartados.increment(eventos.size() - n);
        nProcessados.addAndGet(eventos.size());
        nGravados.addAndGet(n);
        nDescartados.addAndGet(eventos.size() - n);
    }

    Evento parse(String json) {
        JsonNode n = mapper.readTree(json);
        return new Evento(n.path("id").asLong(0), n.path("hash").asString(""), n.path("emitidoEm").asLong(0),
                n.path("sintetica").asBoolean(false), n.path("payload"));
    }

    void zera() {
        histograma.zera();
        nProcessados.set(0); nGravados.set(0); nDescartados.set(0);
        primeiroMs.set(0); ultimoMs.set(0);
    }
}
