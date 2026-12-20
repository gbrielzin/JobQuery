package jobquery.processor;

import java.util.concurrent.atomic.AtomicLongArray;

/** Histograma simples de latência (1 ms por casa, até 10 min) para calcular p50 e p95 sem biblioteca. */
public class LatenciaHistograma {
    private static final int MAX_MS = 600_000;
    private final AtomicLongArray casas = new AtomicLongArray(MAX_MS + 1);

    public void registra(long ms) {
        casas.incrementAndGet((int) Math.max(0, Math.min(ms, MAX_MS)));
    }

    public long percentil(double p) {
        long total = 0;
        for (int i = 0; i <= MAX_MS; i++) total += casas.get(i);
        if (total == 0) return 0;
        long alvo = (long) Math.ceil(p * total), acumulado = 0;
        for (int i = 0; i <= MAX_MS; i++) {
            acumulado += casas.get(i);
            if (acumulado >= alvo) return i;
        }
        return MAX_MS;
    }

    public void zera() {
        for (int i = 0; i <= MAX_MS; i++) casas.set(i, 0);
    }
}
