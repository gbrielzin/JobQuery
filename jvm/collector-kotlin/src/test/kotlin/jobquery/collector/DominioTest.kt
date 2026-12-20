package jobquery.collector

import com.fasterxml.jackson.databind.node.ObjectNode
import com.fasterxml.jackson.module.kotlin.jacksonObjectMapper
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNotEquals
import kotlin.test.assertTrue

class DominioTest {
    private val mapper = jacksonObjectMapper()

    private fun vaga(id: Long, descricao: String): VagaBruta {
        val p = mapper.createObjectNode().put("id", id).put("description", descricao)
        return VagaBruta(id, p, Hashing.daVaga(p))
    }

    @Test fun `mesma vaga duas vezes no lote gera um evento so`() {
        val r = BronzeDiff.classifica(listOf(vaga(1, "SQL"), vaga(1, "SQL")), emptyMap())
        assertEquals(1, r.paraPublicar.size)
        assertEquals(1, r.iguais)
    }

    @Test fun `vaga ja gravada e igual nao gera evento`() {
        val v = vaga(1, "SQL")
        assertTrue(BronzeDiff.classifica(listOf(v), mapOf(1L to v.hash)).paraPublicar.isEmpty())
    }

    @Test fun `descricao editada vira evento de mudanca`() {
        val r = BronzeDiff.classifica(listOf(vaga(1, "SQL e AWS")), mapOf(1L to vaga(1, "SQL").hash))
        assertEquals(1, r.mudadas.size)
    }

    @Test fun `hash muda quando a descricao muda`() =
        assertNotEquals(Hashing.sha256("a"), Hashing.sha256("b"))

    @Test fun `le as vagas do __NEXT_DATA__`() {
        val html = """<html><script id="__NEXT_DATA__" type="application/json" crossorigin="anonymous">
            {"props":{"pageProps":{"initialJobList":{"data":[{"id":7,"name":"Dev"},{"id":8,"name":"QA"}],
            "pagination":{"total":42}}}}}</script></html>"""
        val p = NextDataParser.parse(html, mapper)
        assertEquals(listOf(7L, 8L), p.vagas.map { (it as ObjectNode).path("id").asLong() })
        assertEquals(42, p.total)
    }

    @Test fun `pagina sem __NEXT_DATA__ e erro`() {
        assertFailsWith<IllegalStateException> { NextDataParser.parse("<html></html>", mapper) }
    }

    @Test fun `disjuntor abre depois de 5 erros seguidos e fecha com sucesso`() {
        val d = CircuitBreaker(5)
        repeat(4) { d.falha() }; assertTrue(!d.aberto)
        d.sucesso(); repeat(5) { d.falha() }; assertTrue(d.aberto)
    }
}
