"""Status fixo da planilha de candidaturas (lista única, usada pela planilha e pelo sincronizar)."""
import unicodedata

STATUS = ["Enviada", "Em processo", "Entrevista", "Não avançou", "Vaga encerrada", "Aprovado", "Não enviada"]
ABERTOS = {"Em processo", "Entrevista", "Não enviada"}


def _n(t) -> str:
    return " ".join(unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower().split())


def categoria(texto) -> str:
    s = _n(texto)
    regras = [
        (("perdid",), "Não avançou"),
        (("aprovad", "admissao"), "Aprovado"),
        (("entrevist",), "Entrevista"),
        (("nao avan", "reprov", "recusad", "nao seguir", "seguiram com outro"), "Não avançou"),
        (("encerrad", "congelad", "cancelad"), "Vaga encerrada"),
        (("descartad", "parou", "pendente", "sem envio", "listada", "incomplet", "nao finalizad", "falta finalizar", "ainda nao finalizada", "confirme sua identidade"), "Não enviada"),
        (("avancou", "em andamento", "etapa", "test lab", "respondida", "desbloquead", "teste", "redacao"), "Em processo"),
        (("enviad", "aguard", "finalizada", "recebida", "realizada", "confirm"), "Enviada"),
    ]
    for chaves, cat in regras:
        if any(k in s for k in chaves):
            return cat
    return "Enviada"
