#!/usr/bin/env python3
"""Extrai skills das vagas tech via LLM (camada PRATA). Produtização do ciclo IA do loop.

Prova-de-conceito em `docs/artigos/2026-12-26_ia-vs-regex-extracao-skills.md` mostrou que o
LLM pega skill em alta que o regex de 28 termos não vê. Este script é o passo de PRODUTIZAR:
roda sobre a fatia tech, grava as skills numa tabela nova (prata) e é resumível.

NÃO roda sozinho e NÃO é chamado por nada ainda — é rodado à mão, com o ok de custo do Gabriel.

Modos
-----
  py extrair_skills_llm.py --estimate      # OFFLINE: só estima custo/tokens, NÃO gasta, NÃO precisa de chave
  py extrair_skills_llm.py --limit 20      # teste barato (~centavos): processa só 20 vagas
  py extrair_skills_llm.py                 # fatia tech inteira ainda não extraída (resumível)

Requisitos (só pros modos que chamam a API)
------------------------------------------
  py -m pip install anthropic
  ANTHROPIC_API_KEY no ambiente, ou num arquivo .env (NÃO versionado — F3) com a linha:
      ANTHROPIC_API_KEY=sk-ant-...

Custo: Haiku 5.5 ($0,10/1M tokens entrada, $0,50/1M saída). Estimativa na fatia tech (~2.914
vagas) ≈ US$ 0,60, uma passada. Rodar SEM --estimate GASTA DINHEIRO -> só com o ok do Gabriel (F4).
Read-only no que importa: só CRIA/escreve a tabela `skills_llm`; não altera `vagas`.
"""
import argparse
import json
import os
import re
import sqlite3
import sys

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "bronze_solides.db")
MODELO = "claude-haiku-5-5"            # worker barato pra extração em massa
ONDE_TECH = "WHERE lower(areas) LIKE '%tecnolog%'"
TXT = "coalesce(titulo,'')||' '||coalesce(habilidades,'')||' '||coalesce(descricao,'')"
PRECO_IN, PRECO_OUT = 0.10, 0.50       # US$ por 1M tokens (Haiku 5.5, conferir no painel)

PROMPT = (
    "Você extrai skills técnicas de uma descrição de vaga. Responda SÓ com um array JSON de "
    "strings — cada uma uma skill/ferramenta/tecnologia concreta citada no texto "
    '(ex.: ["Python","AWS","n8n","Power BI","Flutter"]). Normalize o nome (ex.: "node.js" -> '
    '"Node.js"). NÃO invente o que não está no texto. Sem nenhuma skill técnica, responda [].'
)


def conectar():
    if not os.path.exists(DB):
        sys.exit(f"[erro] banco não encontrado: {DB}\nRode um coletor antes (ex.: coletar_solides.py).")
    return sqlite3.connect(DB)


def garantir_tabela(con):
    con.execute(
        "CREATE TABLE IF NOT EXISTS skills_llm ("
        " id TEXT, source TEXT, skills_json TEXT, modelo TEXT, criado_em TEXT,"
        " PRIMARY KEY (id, source))")
    con.commit()


def pendentes(con, limite=None):
    q = (f"SELECT v.id, v.source, {TXT} FROM vagas v "
         f"LEFT JOIN skills_llm s ON s.id = v.id AND s.source = v.source "
         f"{ONDE_TECH} AND s.id IS NULL")
    if limite:
        q += f" LIMIT {int(limite)}"
    return con.execute(q).fetchall()


def estimar(con):
    rows = con.execute(f"SELECT {TXT} FROM vagas {ONDE_TECH}").fetchall()
    n = len(rows)
    chars = sum(len(r[0] or "") for r in rows)
    tok_in = chars / 4 + n * 90          # ~4 chars/token (heurística) + prompt do sistema por vaga
    tok_out = n * 60                     # ~60 tokens de array JSON por vaga
    custo = tok_in / 1e6 * PRECO_IN + tok_out / 1e6 * PRECO_OUT
    falta = len(pendentes(con))
    print(f"fatia tech: {n} vagas ({falta} ainda sem extração)")
    print(f"tokens estimados (1 passada): ~{tok_in/1e6:.2f}M entrada, ~{tok_out/1e6:.2f}M saída")
    print(f"custo estimado (Haiku 5.5): ~US$ {custo:.2f}")
    print("[offline] heurística de 4 chars/token; NADA foi chamado nem gasto.")


def extrair_uma(client, texto):
    msg = client.messages.create(
        model=MODELO,
        max_tokens=400,
        thinking={"type": "disabled"},   # extração simples: sem pensar, mais barato/rápido
        system=PROMPT,
        messages=[{"role": "user", "content": texto[:6000]}],
    )
    bruto = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text").strip()
    m = re.search(r"\[.*\]", bruto, re.S)   # pega o array mesmo se vier com texto em volta
    try:
        return json.loads(m.group(0)) if m else []
    except json.JSONDecodeError:
        return []


def carregar_env():
    """Lê ANTHROPIC_API_KEY de um .env ao lado do projeto, se ainda não estiver no ambiente."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = os.path.join(raiz, ".env")
    if os.path.exists(env):
        with open(env, encoding="utf-8") as f:
            for linha in f:
                if linha.strip().startswith("ANTHROPIC_API_KEY="):
                    os.environ["ANTHROPIC_API_KEY"] = linha.split("=", 1)[1].strip()


def rodar(con, limite):
    carregar_env()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("[erro] ANTHROPIC_API_KEY não encontrada. Rode com --estimate (grátis) ou "
                 "configure a chave (veja o cabeçalho). A chave é sua — não a comite (F3).")
    try:
        from anthropic import Anthropic
    except ImportError:
        sys.exit("[erro] pacote 'anthropic' não instalado. Rode: py -m pip install anthropic")
    import datetime

    client = Anthropic()
    fila = pendentes(con, limite)
    print(f"a processar: {len(fila)} vagas (modelo {MODELO}) ...")
    feitas = 0
    for vid, src, texto in fila:
        skills = extrair_uma(client, texto or "")
        con.execute(
            "INSERT OR REPLACE INTO skills_llm VALUES (?,?,?,?,?)",
            (vid, src, json.dumps(skills, ensure_ascii=False), MODELO,
             datetime.datetime.now().isoformat(timespec="seconds")))
        feitas += 1
        if feitas % 50 == 0:
            con.commit()
            print(f"  {feitas}/{len(fila)} ...")
    con.commit()
    print(f"pronto: {feitas} vagas extraídas -> tabela skills_llm.")


def main():
    ap = argparse.ArgumentParser(description="Extrai skills das vagas tech via LLM (camada prata).")
    ap.add_argument("--estimate", action="store_true", help="só estima custo/tokens (offline, não gasta)")
    ap.add_argument("--limit", type=int, default=None, help="processa no máximo N vagas (teste barato)")
    args = ap.parse_args()

    con = conectar()
    if args.estimate:
        estimar(con)
        return
    garantir_tabela(con)
    rodar(con, args.limit)


if __name__ == "__main__":
    main()
