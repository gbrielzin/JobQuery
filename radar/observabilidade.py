#!/usr/bin/env py
# -*- coding: utf-8 -*-
"""Observabilidade do MCP de mercado (JobQuery / radar).

Transforma o log de auditoria append-only (dados/audit_log.jsonl, uma linha
JSON por chamada de tool) em metricas de uso e taxa de erro. E o "painel"
textual sobre o motor: o mesmo papel que CloudWatch/Grafana fazem sobre um
servico em producao -- medir volume, erros e tendencia a partir de log
estruturado, sem instrumentar o codigo que gera o log.

Campos esperados por linha: ts (ISO UTC), tool, args, status
(ok / erro_validacao / erro_rate_limit / erro_execucao), detalhe (opcional).

So stdlib. Uso:
    py observabilidade.py --selftest
"""

import os
import json
from collections import Counter
from datetime import datetime

# Caminho padrao do audit log, relativo a este arquivo (radar/dados/audit_log.jsonl).
_AQUI = os.path.dirname(os.path.abspath(__file__))
AUDIT_LOG_PADRAO = os.path.join(_AQUI, "dados", "audit_log.jsonl")


def carregar(caminho=None):
    """Le o audit log (JSONL) e devolve (eventos, puladas).

    Tolera linhas corrompidas: as que nao sao JSON valido ou nao sao objeto
    sao puladas e contadas. Linhas em branco nao contam como corrompidas.
    Retorna a lista de dicts e o numero de linhas puladas.
    """
    caminho = caminho or AUDIT_LOG_PADRAO
    eventos = []
    puladas = 0
    with open(caminho, "r", encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha:
                continue
            try:
                obj = json.loads(linha)
            except (ValueError, json.JSONDecodeError):
                puladas += 1
                continue
            if not isinstance(obj, dict):
                puladas += 1
                continue
            eventos.append(obj)
    return eventos, puladas


def _dia_do_ts(ts):
    """Extrai a data (YYYY-MM-DD) de um ts ISO; devolve '?' se nao der."""
    if not isinstance(ts, str) or not ts:
        return "?"
    try:
        # fromisoformat lida com offset +00:00; corta sufixo Z se vier.
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        # fallback: a data e tudo antes do 'T'.
        return ts.split("T", 1)[0] if "T" in ts else "?"


def metricas(eventos):
    """Calcula as metricas de uso a partir da lista de eventos.

    Retorna dict com:
      total            -- numero de chamadas
      por_tool         -- dict tool -> contagem
      por_status       -- dict status -> contagem
      taxa_erro        -- % de chamadas com status != 'ok' (0..100, float)
      por_dia          -- dict 'YYYY-MM-DD' -> contagem
      tool_mais_usada  -- (tool, contagem) ou None se vazio
    """
    total = len(eventos)
    por_tool = Counter(e.get("tool", "?") for e in eventos)
    por_status = Counter(e.get("status", "?") for e in eventos)
    por_dia = Counter(_dia_do_ts(e.get("ts")) for e in eventos)

    erros = sum(c for s, c in por_status.items() if s != "ok")
    taxa_erro = (erros / total * 100.0) if total else 0.0

    tool_mais_usada = por_tool.most_common(1)[0] if por_tool else None

    return {
        "total": total,
        "por_tool": dict(por_tool),
        "por_status": dict(por_status),
        "taxa_erro": taxa_erro,
        "por_dia": dict(por_dia),
        "tool_mais_usada": tool_mais_usada,
    }


def _tabela(titulo, pares, ordenar_por_valor=True):
    """Monta uma tabela textual simples 'chave ... valor' a partir de pares."""
    linhas = ["", titulo, "-" * len(titulo)]
    if not pares:
        linhas.append("  (sem dados)")
        return "\n".join(linhas)
    itens = list(pares)
    if ordenar_por_valor:
        itens.sort(key=lambda kv: (-kv[1], str(kv[0])))
    else:
        itens.sort(key=lambda kv: str(kv[0]))
    larg = max(len(str(k)) for k, _ in itens)
    for k, v in itens:
        linhas.append("  {:<{w}}  {}".format(str(k), v, w=larg))
    return "\n".join(linhas)


def relatorio(caminho=None):
    """Imprime no terminal um relatorio legivel do audit log."""
    eventos, puladas = carregar(caminho)
    m = metricas(eventos)

    print("=" * 52)
    print("OBSERVABILIDADE DO MCP DE MERCADO (JobQuery / radar)")
    print("=" * 52)
    print("Fonte: {}".format(caminho or AUDIT_LOG_PADRAO))
    print("Total de chamadas: {}".format(m["total"]))
    if puladas:
        print("Linhas corrompidas puladas: {}".format(puladas))

    # Taxa de erro em destaque.
    print("")
    print("####################################")
    print("#  TAXA DE ERRO: {:.1f}%".format(m["taxa_erro"]))
    erros = sum(c for s, c in m["por_status"].items() if s != "ok")
    print("#  ({} de {} chamadas != ok)".format(erros, m["total"]))
    print("####################################")

    if m["tool_mais_usada"]:
        print("")
        print("Tool mais usada: {} ({} chamadas)".format(
            m["tool_mais_usada"][0], m["tool_mais_usada"][1]))

    print(_tabela("Chamadas por tool", m["por_tool"].items()))
    print(_tabela("Chamadas por status", m["por_status"].items()))
    print(_tabela("Chamadas por dia", m["por_dia"].items(), ordenar_por_valor=False))
    print("")


def _criar_exemplo(caminho):
    """Escreve 3 linhas de exemplo (uma corrompida) para o selftest sem log real."""
    exemplos = [
        {"ts": "2026-12-24T12:00:00+00:00", "tool": "estatisticas", "args": {}, "status": "ok"},
        {"ts": "2026-12-24T12:00:01+00:00", "tool": "amostra",
         "args": {"limit": 999}, "status": "erro_validacao",
         "detalhe": "'limit' fora da faixa 1..50 (recebido 999)."},
        {"ts": "2026-12-25T09:30:00+00:00", "tool": "contar",
         "args": {"modalidade": "remoto"}, "status": "ok"},
    ]
    with open(caminho, "w", encoding="utf-8") as f:
        for e in exemplos:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def _selftest():
    """Roda sobre o audit log real; se nao existir, usa dado de exemplo."""
    if os.path.exists(AUDIT_LOG_PADRAO):
        relatorio(AUDIT_LOG_PADRAO)
        print("[selftest] OK -- rodou sobre o audit_log real.")
        return

    import tempfile
    tmp = os.path.join(tempfile.gettempdir(), "audit_log_exemplo.jsonl")
    _criar_exemplo(tmp)
    print("[selftest] AVISO: audit_log real nao encontrado em:")
    print("           {}".format(AUDIT_LOG_PADRAO))
    print("[selftest] Rodando com DADO DE EXEMPLO em: {}".format(tmp))
    print("")
    relatorio(tmp)
    print("[selftest] OK -- rodou com dado de exemplo (nao e o log real).")


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        _selftest()
    else:
        relatorio()
