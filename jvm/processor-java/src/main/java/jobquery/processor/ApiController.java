package jobquery.processor;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class ApiController {
    private final PrataRepository repo;
    private final ConsumidorVagas consumidor;

    public ApiController(PrataRepository repo, ConsumidorVagas consumidor) {
        this.repo = repo;
        this.consumidor = consumidor;
    }

    @GetMapping("/api/stats/por-cidade")
    public List<Map<String, Object>> porCidade() { return repo.porCidade(); }

    @GetMapping("/api/stats/por-modelo")
    public List<Map<String, Object>> porModelo() { return repo.porModelo(); }

    @GetMapping("/api/vagas")
    public List<Map<String, Object>> vagas(@RequestParam(required = false) String cidade) { return repo.vagas(cidade); }

    /** Resumo do teste de carga: vazão, latência e duplicados. */
    @GetMapping("/api/carga/resumo")
    public Map<String, Object> resumo() {
        Map<String, Object> m = new LinkedHashMap<>();
        long proc = consumidor.nProcessados.get();
        long janela = consumidor.ultimoMs.get() - consumidor.primeiroMs.get();
        m.put("processados", proc);
        m.put("gravados", consumidor.nGravados.get());
        m.put("descartados", consumidor.nDescartados.get());
        m.put("janela_ms", janela);
        m.put("eventos_por_segundo", janela > 0 ? Math.round(proc * 1000.0 / janela) : 0);
        m.put("latencia_p50_ms", consumidor.histograma.percentil(0.50));
        m.put("latencia_p95_ms", consumidor.histograma.percentil(0.95));
        m.put("linhas_sinteticas_na_prata", repo.contaSinteticas());
        return m;
    }

    @PostMapping("/api/carga/zerar")
    public Map<String, Object> zerar() {
        consumidor.zera();
        return Map.of("ok", true);
    }
}
