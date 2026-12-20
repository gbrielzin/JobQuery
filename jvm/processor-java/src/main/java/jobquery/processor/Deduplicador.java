package jobquery.processor;

import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.Map;

/** Dentro de um lote, a mesma vaga pode chegar várias vezes: fica a última. */
public final class Deduplicador {
    private Deduplicador() {}

    public static Collection<Evento> porId(Iterable<Evento> eventos) {
        Map<Long, Evento> ultimo = new LinkedHashMap<>();
        for (Evento e : eventos) ultimo.put(e.id(), e);
        return ultimo.values();
    }
}
