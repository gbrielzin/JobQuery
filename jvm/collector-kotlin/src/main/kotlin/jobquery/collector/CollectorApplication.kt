package jobquery.collector

import com.fasterxml.jackson.databind.ObjectMapper
import com.fasterxml.jackson.databind.node.ObjectNode
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.CommandLineRunner
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.jdbc.core.JdbcTemplate
import org.springframework.kafka.core.KafkaTemplate
import org.springframework.stereotype.Component
import java.net.URI
import java.net.URLEncoder
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.sql.DriverManager
import java.time.Duration
import kotlin.random.Random
import kotlin.system.exitProcess

@SpringBootApplication
class CollectorApplication

fun main(args: Array<String>) {
    val ctx = runApplication<CollectorApplication>(*args)
    exitProcess(org.springframework.boot.SpringApplication.exit(ctx))
}

@Component
class Ingestao(
    private val jdbc: JdbcTemplate,
    private val kafka: KafkaTemplate<String, String>,
    private val mapper: ObjectMapper,
    @Value("\${jobquery.topico}") private val topico: String,
) {
    /** Grava no bronze (upsert idempotente) e publica só o que é novo ou mudou. */
    fun ingere(vagas: List<VagaBruta>): BronzeDiff.Resultado {
        val existentes = HashMap<Long, String>()
        vagas.map { it.id }.chunked(1000).forEach { ids ->
            jdbc.query("SELECT id, hash_descricao FROM bronze_vagas WHERE id = ANY(?)",
                { rs, _ -> existentes[rs.getLong(1)] = rs.getString(2) }, ids.toTypedArray())
        }
        val r = BronzeDiff.classifica(vagas, existentes)
        jdbc.batchUpdate(
            """INSERT INTO bronze_vagas (id, payload, hash_descricao) VALUES (?, ?::jsonb, ?)
               ON CONFLICT (id) DO UPDATE SET payload = EXCLUDED.payload,
                 hash_descricao = EXCLUDED.hash_descricao, ultima_vez = now()""",
            vagas.associateBy { it.id }.values.map { arrayOf(it.id, mapper.writeValueAsString(it.payload), it.hash) })
        r.paraPublicar.forEach { publica(it, sintetica = false) }
        kafka.flush()
        return r
    }

    fun publica(v: VagaBruta, sintetica: Boolean) {
        val evento = mapper.createObjectNode().put("id", v.id).put("hash", v.hash)
            .put("emitidoEm", System.currentTimeMillis()).put("sintetica", sintetica)
        evento.set<ObjectNode>("payload", v.payload)
        kafka.send(topico, v.id.toString(), mapper.writeValueAsString(evento))
    }

    fun flush() = kafka.flush()
}

@Component
class Runner(
    private val ingestao: Ingestao,
    private val mapper: ObjectMapper,
    @Value("\${jobquery.modo}") private val modo: String,
    @Value("\${jobquery.sqlite}") private val sqlite: String,
    @Value("\${jobquery.live.estado}") private val estado: String,
    @Value("\${jobquery.live.termos}") private val termos: List<String>,
    @Value("\${jobquery.live.max-pedidos}") private val maxPedidos: Int,
    @Value("\${jobquery.live.pausa-ms}") private val pausaMs: Long,
    @Value("\${jobquery.live.max-erros-seguidos}") private val maxErros: Int,
    @Value("\${jobquery.carga.eventos}") private val eventosCarga: Int,
    @Value("\${jobquery.carga.duplicados}") private val fracaoDuplicados: Double,
) : CommandLineRunner {

    override fun run(vararg args: String) = when (modo) {
        "seed" -> seed()
        "live" -> live()
        "loadtest" -> carga()
        else -> error("modo desconhecido: $modo")
    }

    private fun lerSqlite(): List<VagaBruta> =
        DriverManager.getConnection("jdbc:sqlite:$sqlite").use { c ->
            c.createStatement().executeQuery("SELECT json FROM vagas").use { rs ->
                generateSequence { if (rs.next()) rs.getString(1) else null }.map {
                    val p = mapper.readTree(it) as ObjectNode
                    VagaBruta(p.path("id").asLong(), p, Hashing.daVaga(p))
                }.toList()
            }
        }

    private fun seed() {
        val t0 = System.nanoTime()
        val r = ingestao.ingere(lerSqlite())
        println("SEED novas=${r.novas.size} mudadas=${r.mudadas.size} iguais=${r.iguais} " +
            "publicadas=${r.paraPublicar.size} ms=${(System.nanoTime() - t0) / 1_000_000}")
    }

    private fun live() {
        val http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(15)).build()
        val disjuntor = CircuitBreaker(maxErros)
        val coletadas = mutableListOf<VagaBruta>()
        var pedidos = 0
        loop@ for (termo in termos) for (pagina in 1..10) {
            if (pedidos >= maxPedidos || disjuntor.aberto) break@loop
            val url = "https://portal.gupy.io/job-search/term=${enc(termo)}&state=${enc(estado)}&page=$pagina"
            pedidos++
            try {
                val resp = http.send(HttpRequest.newBuilder(URI(url)).header("User-Agent", "Mozilla/5.0").header("Accept-Language", "pt-BR")
                    .timeout(Duration.ofSeconds(30)).build(), HttpResponse.BodyHandlers.ofString())
                if (resp.statusCode() != 200) error("HTTP ${resp.statusCode()}")
                val p = NextDataParser.parse(resp.body(), mapper)
                disjuntor.sucesso()
                coletadas += p.vagas.map { VagaBruta(it.path("id").asLong(), it, Hashing.daVaga(it)) }
                println("LIVE termo=$termo pagina=$pagina vagas=${p.vagas.size} total=${p.total}")
                Thread.sleep(pausaMs)
                if (p.vagas.size < 12 || pagina * 12 >= minOf(p.total, 100)) continue@loop
            } catch (e: Exception) {
                disjuntor.falha(); println("LIVE erro (${disjuntor.errosSeguidos} seguidos): ${e.message}")
                Thread.sleep(pausaMs)
            }
        }
        val r = ingestao.ingere(coletadas)
        println("LIVE pedidos=$pedidos coletadas=${coletadas.size} novas=${r.novas.size} mudadas=${r.mudadas.size} iguais=${r.iguais} disjuntor_aberto=${disjuntor.aberto}")
    }

    /** Teste de carga sintético: ids falsos em cima das vagas reais, com duplicados de propósito. */
    private fun carga() {
        val base = lerSqlite().map {
            val p = it.payload.deepCopy(); p.remove("description"); p.put("_sintetica", true); it.copy(payload = p)
        }
        val idBase = 9_000_000_000_000L + (System.currentTimeMillis() / 1000 % 100_000) * 10_000_000L
        val rnd = Random(42)
        var unicos = 0 // não guarda as vagas em memória: a vaga k é sempre recriada igual (mesmo id, mesmo hash)
        fun sintetica(k: Int): VagaBruta {
            val molde = base[k % base.size]
            val id = idBase + k
            return VagaBruta(id, molde.payload.deepCopy().put("id", id), molde.hash)
        }
        var dup = 0
        val t0 = System.nanoTime()
        for (i in 0 until eventosCarga) {
            val v = if (unicos > 0 && rnd.nextDouble() < fracaoDuplicados) {
                dup++; sintetica(rnd.nextInt(unicos))
            } else {
                sintetica(unicos++)
            }
            ingestao.publica(v, sintetica = true)
        }
        ingestao.flush()
        val ms = (System.nanoTime() - t0) / 1_000_000
        println("CARGA eventos=$eventosCarga unicos=$unicos duplicados_enviados=$dup produzir_ms=$ms id_base=$idBase")
    }

    private fun enc(s: String) = URLEncoder.encode(s, Charsets.UTF_8).replace("+", "%20")
}
