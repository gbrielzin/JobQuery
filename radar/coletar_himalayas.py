#!/usr/bin/env python3
"""Coletor BRONZE da fonte REMOTA INTERNACIONAL (Himalayas) via MCP publico.

Ingestao multi-fonte em TABELA UNICA: grava na MESMA tabela `vagas` do
warehouse do JobQuery (dados/bronze_solides.db), com o discriminador
`source='himalayas'`. Assim Solides (BR), Gupy, LinkedIn e Himalayas
(remoto global) convivem numa so tabela, com chave composta (id, source) ->
dedupe por fonte, uma query unica cruza o mercado inteiro. Boa pratica de
System Design: um schema, varios produtores, a origem vira coluna.

Porta aberta oficial: endpoint publico da Himalayas (https://mcp.himalayas.app),
MCP streamable-HTTP, somente leitura, sem login/OAuth para a BUSCA de vagas.
Usa o SDK `mcp` (mesmo padrao do coletar_solides.py). Educado (pausa entre
paginas), reconecta sozinho quando o backend oscila, retoma de onde parou e e
idempotente (INSERT OR REPLACE por (id, source)).

IMPORTANTE sobre o formato: ao contrario da Solides (JSON), a Himalayas
devolve TEXTO/markdown legivel (uma ficha por vaga, campos com emoji). Este
coletor PARSEIA esse texto para as colunas do warehouse.

Teto de alcance REAL (medido em 24/12/2026, reporte honesto):
  - O cabecalho anuncia ~123.987 vagas (~6199 paginas de 20), MAS a API NAO
    deixa varrer tudo: depois de ~160 paginas seguidas o IP e estrangulado e as
    paginas voltam VAZIAS sem o marcador "No jobs found". A ideia de "pagina 5000
    vem cheia" era vies de sobrevivente (sonda isolada passava; varredura
    sustentada, nao). Coletamos ~3.208 vagas como AMOSTRA e paramos de propo-
    sito -> NAO re-rodar varredura em massa nem martelar o endpoint (D7/D15).
  - --worldwide            : ~1103 vagas 100%% remotas "worldwide" (~55 pags).
  - --keyword "X"          : usa search_jobs; a busca por palavra e LIMITADA a
                             5000 resultados (teto do servidor).

Uso:
    py coletar_himalayas.py --selftest        # 1 pagina, prova que grava
    py coletar_himalayas.py                   # mercado remoto inteiro (~124k)
    py coletar_himalayas.py --worldwide       # so vagas worldwide
    py coletar_himalayas.py --keyword "data engineer"
    py coletar_himalayas.py --max-pages 3     # smoke test
    py coletar_himalayas.py --sleep 0.8       # mais educado

Nao burla protecao de terceiro: so consome a API publica que a Himalayas abriu.
"""
import argparse
import asyncio
import datetime
import json
import os
import re
import sqlite3

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = "https://mcp.himalayas.app"
PAGE_SIZE = 20  # a Himalayas fixa 20 vagas por pagina (sem parametro de take)
MAX_FALHAS_SEGUIDAS = 25

# Mesmo schema do coletar_solides.py -> mesma tabela, mesmo warehouse.
COLS = [
    "id", "titulo", "empresa", "local", "modalidade", "home_office",
    "senioridade", "contrato", "salario", "pcd", "vagas_abertas",
    "publicado_em", "beneficios", "habilidades", "areas", "descricao",
]

_SLUGS_RE = re.compile(r'company_slug\s+"([^"]+)",\s*job_slug\s+"([^"]+)"')
_FOUND_RE = re.compile(r'Found\s+([\d,]+)\s+jobs')
_APPLY_RE = re.compile(r'(https://himalayas\.app/\S+)')


def ensure_db(con):
    cols = ", ".join(c + " TEXT" for c in COLS)
    con.execute(f"CREATE TABLE IF NOT EXISTS vagas ({cols}, source TEXT, "
                "collected_at TEXT, PRIMARY KEY (id, source))")
    con.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
    con.commit()


def _flat(value):
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return "" if value is None else str(value)


def upsert(con, vagas, source, now):
    rows = [[_flat(v.get(c)) for c in COLS] + [source, now] for v in vagas]
    ph = ", ".join(["?"] * (len(COLS) + 2))
    con.executemany(
        f"INSERT OR REPLACE INTO vagas ({', '.join(COLS)}, source, collected_at) "
        f"VALUES ({ph})", rows)
    con.commit()


def _clean(s):
    """Tira emoji/markers (💵 🏢 • ** etc.) do inicio e as bordas, mantendo
    letras acentuadas e $ do salario."""
    if not s:
        return ""
    s = s.replace("**", "").strip()
    i = 0
    while i < len(s) and (ord(s[i]) > 0x2000 or s[i] in " \t•*"):
        i += 1
    return s[i:].strip()


def _bullets(s):
    """Normaliza listas 'A • B • C' -> 'A, B, C'."""
    return ", ".join(p.strip() for p in s.split("•") if p.strip())


def _parse_result(result):
    """Extrai o texto (markdown) de um CallToolResult da Himalayas."""
    if getattr(result, "isError", False):
        raise RuntimeError("tool retornou isError")
    for block in result.content:
        text = getattr(block, "text", None)
        if text:
            return text
    raise RuntimeError("sem conteudo de texto no resultado")


def parse_jobs(text):
    """Parseia o markdown da Himalayas -> (lista de vagas, total_informado).

    Cada vaga e um bloco separado por '---'. Mapeia os campos (titulo, empresa,
    local, contrato, salario, publicado_em, habilidades, areas, descricao=link)
    para as colunas do warehouse; o resto fica nulo.
    """
    m = _FOUND_RE.search(text)
    total = int(m.group(1).replace(",", "")) if m else None

    vagas = []
    for bloco in text.split("\n---"):
        slug = _SLUGS_RE.search(bloco)
        if not slug:
            continue
        company_slug, job_slug = slug.group(1), slug.group(2)
        linhas = [ln for ln in bloco.splitlines() if ln.strip()]

        titulo = empresa = contrato = local = salario = ""
        publicado_em = habilidades = areas = apply_url = ""

        # indice da linha "Posted ..."; a ficha de tipo/local vem logo antes.
        idx_posted = next((i for i, ln in enumerate(linhas)
                           if "Posted " in ln), None)
        if idx_posted is not None:
            publicado_em = _clean(linhas[idx_posted]).replace("Posted ", "").strip()
            if idx_posted >= 1:
                tipo_local = _clean(linhas[idx_posted - 1])
                if "•" in tipo_local:
                    parte = tipo_local.split("•", 1)
                    contrato = parte[0].strip()
                    local = _clean(parte[1])
                else:
                    contrato = tipo_local

        for i, ln in enumerate(linhas):
            if ln.lstrip().startswith("\U0001F680"):          # 🚀 titulo
                titulo = _clean(ln)
            elif "Key Skills:" in ln:                          # 🛠️ skills
                habilidades = _bullets(ln.split("Key Skills:", 1)[1].replace("**", ""))
            elif "company_slug" in ln:
                continue
            elif "Apply on Himalayas" in ln:                   # 🔗 link oficial
                a = _APPLY_RE.search(ln)
                if a:
                    apply_url = a.group(1)
            elif ln.lstrip().startswith("\U0001F3E2") and "Company Page" not in ln:
                if not empresa:                                 # 🏢 nome da empresa
                    empresa = _clean(ln)
            elif ln.lstrip().startswith("\U0001F4B5"):          # 💵 salario
                salario = _clean(ln)
            elif ln.lstrip().startswith("\U0001F4C2"):          # 📂 categorias
                areas = _bullets(_clean(ln))

        if not local:
            local = "Remoto"

        vagas.append({
            "id": f"{company_slug}/{job_slug}",
            "titulo": titulo,
            "empresa": empresa,
            "local": local,              # pais(es) que a vaga aceita, ou "Remoto"
            "modalidade": "remoto",      # Himalayas e 100%% remoto por definicao
            "home_office": "sim",
            "senioridade": None,         # nao vem na listagem em massa
            "contrato": contrato,        # Full-time / Contractor / Part-time ...
            "salario": salario,
            "pcd": None,
            "vagas_abertas": None,
            "publicado_em": publicado_em,
            "beneficios": None,          # na listagem so ha link, nao o conteudo
            "habilidades": habilidades,
            "areas": areas,
            "descricao": apply_url,      # sem coluna de URL: guarda o link oficial
        })
    return vagas, total


async def _buscar(session, page, args):
    if args.keyword:
        tool, targs = "search_jobs", {"keyword": args.keyword, "page": page}
        if args.country:
            targs["country"] = args.country
        if args.worldwide:
            targs["worldwide"] = True
    else:
        tool, targs = "get_jobs", {"page": page}
        if args.worldwide:
            targs["worldwide"] = True
        elif args.country:
            targs["country"] = args.country
    text = _parse_result(await session.call_tool(tool, targs))
    vagas, total = parse_jobs(text)
    # "No jobs found" = fim REAL da paginacao. Pagina vazia SEM esse marcador
    # e texto de throttle/anomalia -> NAO e fim; quem chama trata como falha.
    is_end = "No jobs found" in text
    return vagas, total, is_end


async def run(args):
    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    con = sqlite3.connect(args.db)
    ensure_db(con)
    source = "himalayas"
    now = datetime.datetime.now().isoformat(timespec="seconds")
    meta_key = "last_page_himalayas"   # chave propria: nao colide com solides

    start_page = 1
    if args.restart:
        con.execute("DELETE FROM meta WHERE k=?", (meta_key,))
        con.commit()
    else:
        row = con.execute("SELECT v FROM meta WHERE k=?", (meta_key,)).fetchone()
        if row and row[0]:
            start_page = int(row[0]) + 1
            print(f"[resume] continuando da pagina {start_page}", flush=True)
    page = start_page
    last = None
    falhas = 0

    while True:
        try:
            async with streamable_http_client(URL) as (read, write, *_):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    while True:
                        vagas, total, is_end = await _buscar(session, page, args)
                        if last is None and total is not None:
                            tp = max(1, -(-total // PAGE_SIZE))  # ceil
                            last = tp if args.max_pages == 0 else min(tp, args.max_pages)
                            print(f"[inicio {now}] total_vagas={total} "
                                  f"total_paginas={tp} coletando_ate={last} "
                                  f"page_size={PAGE_SIZE}", flush=True)
                        if not vagas:
                            # fim REAL so com o marcador do servidor ou ao bater o teto.
                            # pagina vazia sem marcador = throttle -> retry (vai pro except).
                            if is_end or (last is not None and page >= last):
                                cnt = con.execute("SELECT COUNT(*) FROM vagas WHERE "
                                                  "source=?", (source,)).fetchone()[0]
                                print(f"[FIM {datetime.datetime.now():%H:%M:%S}] "
                                      f"pagina {page} fim; coletadas_unicas={cnt} "
                                      f"db={args.db}", flush=True)
                                con.close()
                                return
                            raise RuntimeError(
                                f"pagina {page} sem vagas e sem 'No jobs found' "
                                f"(possivel throttle) -> retry")
                        falhas = 0  # so zera quando REALMENTE veio vaga
                        upsert(con, vagas, source, now)
                        con.execute("INSERT OR REPLACE INTO meta (k,v) VALUES (?,?)",
                                    (meta_key, str(page)))
                        con.commit()
                        if page % 20 == 0:
                            cnt = con.execute("SELECT COUNT(*) FROM vagas WHERE "
                                              "source=?", (source,)).fetchone()[0]
                            print(f"[{datetime.datetime.now():%H:%M:%S}] page {page}/"
                                  f"{last} unicas={cnt}", flush=True)
                        if last is not None and page >= last:
                            cnt = con.execute("SELECT COUNT(*) FROM vagas WHERE "
                                              "source=?", (source,)).fetchone()[0]
                            print(f"[FIM {datetime.datetime.now():%H:%M:%S}] "
                                  f"coletadas_unicas={cnt} db={args.db}", flush=True)
                            con.close()
                            return
                        page += 1
                        await asyncio.sleep(args.sleep)
        except Exception as exc:
            falhas += 1
            if falhas >= MAX_FALHAS_SEGUIDAS:
                print(f"[ABORTA] {falhas} falhas seguidas na page {page}: {exc}",
                      flush=True)
                con.close()
                return
            espera = min(5 * falhas, 60)
            print(f"[reconnect {falhas}] page {page}: {exc} -> espera {espera}s",
                  flush=True)
            await asyncio.sleep(espera)


async def selftest(args):
    """Coleta SO uma pagina, mostra o que veio e prova que gravou no banco."""
    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    con = sqlite3.connect(args.db)
    ensure_db(con)
    source = "himalayas"
    now = datetime.datetime.now().isoformat(timespec="seconds")
    antes = con.execute("SELECT COUNT(*) FROM vagas WHERE source=?",
                        (source,)).fetchone()[0]
    async with streamable_http_client(URL) as (read, write, *_):
        async with ClientSession(read, write) as session:
            await session.initialize()
            vagas, total, _ = await _buscar(session, 1, args)
    print(f"[selftest] total_no_servidor={total} vagas_na_pagina={len(vagas)}")
    if vagas:
        ex = vagas[0]
        print("[selftest] exemplo:")
        for k in ("id", "titulo", "empresa", "local", "contrato", "salario",
                  "publicado_em", "areas", "habilidades", "descricao"):
            v = ex.get(k)
            v = (v[:110] + "...") if isinstance(v, str) and len(v) > 110 else v
            print(f"    {k:13}= {v}")
    upsert(con, vagas, source, now)
    depois = con.execute("SELECT COUNT(*) FROM vagas WHERE source=?",
                         (source,)).fetchone()[0]
    print(f"[selftest] linhas source='himalayas' no banco: antes={antes} "
          f"depois={depois} (gravou {depois - antes} novas; resto ja existia)")
    print(f"[selftest] OK db={args.db}")
    con.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sleep", type=float, default=1.0)
    ap.add_argument("--max-pages", type=int, default=0, help="0 = todas")
    ap.add_argument("--worldwide", action="store_true",
                    help="so vagas 100%% remotas worldwide (~1103)")
    ap.add_argument("--keyword", default=None,
                    help="usa search_jobs (teto de 5000 resultados)")
    ap.add_argument("--country", default=None, help="filtra por pais")
    ap.add_argument("--restart", action="store_true", help="recomeca da pagina 1")
    ap.add_argument("--selftest", action="store_true",
                    help="coleta 1 pagina e prova a gravacao")
    ap.add_argument("--db", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "dados", "bronze_solides.db"))
    args = ap.parse_args()
    if args.selftest:
        asyncio.run(selftest(args))
    else:
        asyncio.run(run(args))


if __name__ == "__main__":
    main()
