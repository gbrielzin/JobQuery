"""Confere o que a IA devolveu antes de chegar à planilha.

O e-mail é escrito por qualquer pessoa, então a resposta da IA é tratada como entrada não confiável
(OWASP para LLM: prompt injection e tratamento da saída). Regra fixa em código, sem outra IA julgando.
"""
import re
from urllib.parse import urlsplit

TIPOS = {"confirmacao", "atualizacao", "alerta", "outro"}
ETAPAS = {"inscrito", "teste", "entrevista", "aprovado", "reprovado", "outro"}
TAMANHO = {"empresa": 80, "cargo": 120, "status": 120}
# link fora desta lista não é gravado; a pessoa abre pelo e-mail original
DOMINIOS = ("gupy.io", "linkedin.com", "solides.com.br", "predictiveindex.com")


def link_confiavel(link) -> bool:
    try:
        u = urlsplit(str(link))
        host = (u.hostname or "").lower()
    except ValueError:
        return False
    return u.scheme == "https" and not u.username and any(host == d or host.endswith("." + d) for d in DOMINIOS)


def valida(e: dict) -> tuple[dict, list[str], list[str]]:
    """Devolve (registro limpo, problemas que barram, avisos). Com problema, nada é gravado."""
    limpo, problemas, avisos = dict(e), [], []
    if e.get("tipo") not in TIPOS:
        problemas.append("tipo fora da lista")
    if e.get("etapa") is not None and e.get("etapa") not in ETAPAS:
        problemas.append("etapa fora da lista")
    for campo, maximo in TAMANHO.items():
        v = e.get(campo)
        if v is None:
            continue
        if not isinstance(v, str):
            problemas.append(f"{campo} não é texto")
        elif len(v) > maximo:
            problemas.append(f"{campo} longo demais")
        elif re.search(r"[\x00-\x1f\x7f]", v):
            problemas.append(f"{campo} com caractere de controle")
        elif v.lstrip()[:1] in ("=", "+", "-", "@"):
            problemas.append(f"{campo} parece fórmula do Excel")
    if e.get("link") and not link_confiavel(e["link"]):
        limpo["link"] = None
        avisos.append("link de site desconhecido não foi gravado")
    return limpo, problemas, avisos
