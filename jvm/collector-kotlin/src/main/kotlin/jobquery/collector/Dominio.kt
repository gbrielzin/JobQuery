package jobquery.collector

import com.fasterxml.jackson.databind.JsonNode
import com.fasterxml.jackson.databind.ObjectMapper
import com.fasterxml.jackson.databind.node.ObjectNode
import java.security.MessageDigest

/** Uma vaga crua, como a Gupy entrega, mais a "impressão digital" da descrição. */
data class VagaBruta(val id: Long, val payload: ObjectNode, val hash: String)

/** Impressão digital da descrição: se a empresa editar o texto, o hash muda. */
object Hashing {
    fun sha256(texto: String): String =
        MessageDigest.getInstance("SHA-256").digest(texto.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }

    fun daVaga(payload: JsonNode): String = sha256(payload.path("description").asText(""))
}

/** Decide o que é novo, o que mudou e o que é igual (idempotência: igual não gera evento). */
object BronzeDiff {
    data class Resultado(val novas: List<VagaBruta>, val mudadas: List<VagaBruta>, val iguais: Int) {
        val paraPublicar get() = novas + mudadas
    }

    fun classifica(chegando: List<VagaBruta>, existentes: Map<Long, String>): Resultado {
        val unicas = chegando.associateBy { it.id }.values // mesma vaga 2x no lote = 1
        val novas = unicas.filter { it.id !in existentes }
        val mudadas = unicas.filter { it.id in existentes && existentes[it.id] != it.hash }
        return Resultado(novas, mudadas, chegando.size - novas.size - mudadas.size)
    }
}

/** Lê o JSON escondido na página do portal (__NEXT_DATA__) e devolve a lista de vagas. */
object NextDataParser {
    private val regex = Regex("""<script id="__NEXT_DATA__" type="application/json">(.*?)</script>""", RegexOption.DOT_MATCHES_ALL)

    data class Pagina(val vagas: List<ObjectNode>, val total: Int)

    fun parse(html: String, mapper: ObjectMapper): Pagina {
        val json = regex.find(html)?.groupValues?.get(1) ?: error("página sem __NEXT_DATA__")
        val lista = mapper.readTree(json).path("props").path("pageProps").path("initialJobList")
        val vagas = lista.path("data").filterIsInstance<ObjectNode>()
        return Pagina(vagas, lista.path("pagination").path("total").asInt(vagas.size))
    }
}

/** Disjuntor: depois de N erros seguidos, para de pedir (protege o site e o meu IP). */
class CircuitBreaker(private val maxErrosSeguidos: Int) {
    var errosSeguidos = 0; private set
    val aberto get() = errosSeguidos >= maxErrosSeguidos
    fun sucesso() { errosSeguidos = 0 }
    fun falha() { errosSeguidos++ }
}
