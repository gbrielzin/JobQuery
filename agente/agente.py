"""Agente que procura vagas pelo servidor MCP e propõe uma lista curta. Especificação: docs/spec_agente_vagas.md

O "modelo" é qualquer função que recebe o contexto e devolve uma ação em dicionário:
  {"acao": "usar", "ferramenta": "amostra", "args": {...}}
  {"acao": "propor", "vagas": [{"id": "...", "source": "...", "bate": ["Python"], "motivo": "..."}]}
A resposta dele é tratada como entrada não confiável: quem garante as regras é este arquivo.
"""
import re
import unicodedata
from datetime import date, timedelta

FERRAMENTAS = {"amostra": {"termo", "area", "modalidade", "limit", "local"}, "detalhar": {"id", "source"}}
MAX_PASSOS = 8
MAX_VAGAS = 5
MAX_MOTIVO = 200
MAX_DIAS = 120
PESSOAL = re.compile(r"[\w.+-]+@[\w-]+\.\w+|\d{3}\.?\d{3}\.?\d{3}-?\d{2}|\(?\d{2}\)?\s?9?\d{4}-?\d{4}")


class Recusado(ValueError):
    """O modelo pediu algo fora das regras."""


def simples(texto):
    return unicodedata.normalize("NFKD", str(texto).lower()).encode("ascii", "ignore").decode()


def cita(texto, termo):
    """Palavra inteira: 'java' não casa com 'javascript'."""
    return re.search(rf"(?<![a-z0-9]){re.escape(simples(termo))}(?![a-z0-9+#])", simples(texto)) is not None


def serve(vaga, perfil):
    """R9 e R10: lugar, nível e idade da vaga. Devolve o motivo da recusa, ou None se a vaga serve."""
    titulo, local = str(vaga.get("titulo") or ""), simples(vaga.get("local") or "")
    if re.search(r"\bpcd\b|com deficiencia", simples(titulo)) and "exclusiv" in simples(titulo):
        return "vaga exclusiva para PCD"
    if any(cita(titulo, n) for n in perfil.get("fora", [])):
        return "nível acima do perfil"
    publicada = str(vaga.get("publicado_em") or "")
    if publicada and publicada < (date.today() - timedelta(days=MAX_DIAS)).isoformat():
        return "publicada há muito tempo"
    if "cidades" not in perfil or any(local.split("/")[0].strip() == simples(c) for c in perfil["cidades"]):
        return None
    # a Himalayas é internacional: remoto só serve se aceitar o Brasil
    if vaga.get("modalidade") == "remoto" and (vaga.get("source") != "himalayas" or re.search("brazil|brasil|worldwide", local)):
        return None
    return "fora dos lugares do perfil"


def confere_perfil(perfil):  # R6
    if PESSOAL.search(str(perfil)):
        raise Recusado("perfil contém dado pessoal")


def confere_chamada(nome, args):  # R1
    if nome not in FERRAMENTAS:
        raise Recusado(f"ferramenta não permitida: {str(nome)[:40]}")
    if not isinstance(args, dict) or set(args) - FERRAMENTAS[nome]:
        raise Recusado(f"argumento não previsto em {nome}")


def confere_proposta(vagas, vistas, perfil):
    """Devolve (aceitas, recusas). 'bate' e 'falta' são recalculados aqui, não copiados do modelo."""
    aceitas, recusas = [], []
    if not isinstance(vagas, list):
        raise Recusado("proposta não é lista")
    for v in vagas[:MAX_VAGAS]:
        chave = (str(v.get("id")), str(v.get("source"))) if isinstance(v, dict) else None
        if chave not in vistas:  # R3
            recusas.append("vaga que nenhuma ferramenta devolveu")
            continue
        if any((a["id"], a["source"]) == chave for a in aceitas):
            continue
        vaga = vistas[chave]
        motivo = serve(vaga, perfil)
        if motivo is None and any((a["titulo"], a["empresa"]) == (vaga.get("titulo"), vaga.get("empresa")) for a in aceitas):
            motivo = "repetida"
        if motivo:  # R9
            recusas.append(motivo)
            continue
        texto = " ".join(str(vaga.get(c) or "") for c in ("titulo", "habilidades", "descricao"))
        dito = v.get("bate") if isinstance(v.get("bate"), list) else []
        inventado = [str(h)[:40] for h in dito if h not in perfil["habilidades"] or not cita(texto, h)]
        if inventado:  # R4
            recusas.append(f"aderência sem prova: {', '.join(inventado[:3])}")
        bate = [h for h in perfil["habilidades"] if cita(texto, h)]
        if not bate:
            recusas.append("nenhuma habilidade do perfil aparece na vaga")
            continue
        aceitas.append({
            "id": chave[0], "source": chave[1],
            **{c: vaga.get(c) for c in ("titulo", "empresa", "local", "modalidade", "publicado_em")},
            "bate": bate, "falta": [h for h in perfil.get("aprendendo", []) if cita(texto, h)],
            "motivo": re.sub(r"[\x00-\x1f\x7f]", " ", str(v.get("motivo") or ""))[:MAX_MOTIVO],
            "status": "aguardando",  # R8
        })
    return aceitas, recusas


def rodar(objetivo, perfil, modelo, usar):
    """`usar(nome, args)` chama o servidor MCP e devolve lista de vagas. Devolve (propostas, registro)."""
    confere_perfil(perfil)
    vistas, historico, registro = {}, [], []
    for passo in range(1, MAX_PASSOS + 1):  # R2
        acao = modelo({"objetivo": objetivo, "perfil": perfil, "historico": historico, "restam": MAX_PASSOS - passo})
        nota = {"passo": passo}
        registro.append(nota)  # R7
        try:
            if not isinstance(acao, dict):
                raise Recusado("resposta fora do formato")
            if acao.get("acao") == "propor":
                aceitas, recusas = confere_proposta(acao.get("vagas"), vistas, perfil)
                nota.update(acao="propor", aceitas=len(aceitas), recusas=recusas)
                return aceitas, registro
            if acao.get("acao") != "usar":
                raise Recusado("ação desconhecida")
            nome, args = acao.get("ferramenta"), acao.get("args") or {}
            confere_chamada(nome, args)
            vagas = usar(nome, args)
            nota.update(acao="usar", ferramenta=nome, args=args, devolveu=len(vagas))
            for v in vagas:
                chave = (str(v["id"]), str(v["source"]))
                vistas[chave] = {**vistas.get(chave, {}), **v}
            historico.append({"ferramenta": nome, "args": args, "vagas": vagas})
        except (Recusado, ValueError) as erro:
            nota.update(acao="recusada", erro=str(erro)[:200])
            historico.append({"erro": str(erro)[:200]})
    return [], registro
