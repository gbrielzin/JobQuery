#!/usr/bin/env python3
"""Coletor BRONZE do mercado de vagas via MCP publico da Solides (SDK oficial).

Porta aberta oficial: endpoint publico, sem login, somente leitura
(https://mcp.solides.com.br/ats/candidate). Usa o SDK `mcp` (streamable-HTTP),
que cuida do handshake/sessao. Educado (pausa entre paginas), reconecta sozinho
quando o backend oscila, retoma de onde parou e e idempotente (INSERT OR REPLACE
por id). Grava tudo cru (16 campos + descricao) em SQLite = camada bronze.

Uso:
    py coletar_solides.py                 # portal inteiro, todas as areas
    py coletar_solides.py --area tecnologia
    py coletar_solides.py --max-pages 3   # smoke test
    py coletar_solides.py --sleep 0.8     # mais educado

Nao burla protecao de terceiro: so consome a API que a Solides abriu.
"""
import argparse
import asyncio
import datetime
import json
import os
import sqlite3

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = "https://mcp.solides.com.br/ats/candidate"
COLS = [
    "id", "titulo", "empresa", "local", "modalidade", "home_office",
    "senioridade", "contrato", "salario", "pcd", "vagas_abertas",
    "publicado_em", "beneficios", "habilidades", "areas", "descricao",
]
MAX_FALHAS_SEGUIDAS = 25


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


def _parse(result):
    """Extrai o payload JSON de um CallToolResult."""
    if getattr(result, "isError", False):
        raise RuntimeError("tool retornou isError")
    for block in result.content:
        text = getattr(block, "text", None)
        if text:
            return json.loads(text)
    raise RuntimeError("sem conteudo de texto no resultado")


async def _buscar(session, page, take, area):
    args = {"page": page, "take": take}
    if area:
        args["occupationAreas"] = [area]
    return _parse(await session.call_tool("buscar_vagas", args))


async def run(args):
    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    con = sqlite3.connect(args.db)
    ensure_db(con)
    source = "solides" + (f":{args.area}" if args.area else "")
    now = datetime.datetime.now().isoformat(timespec="seconds")

    start_page = 1
    if args.restart:
        con.execute("DELETE FROM meta WHERE k='last_page'")
        con.commit()
    else:
        row = con.execute("SELECT v FROM meta WHERE k='last_page'").fetchone()
        if row and row[0]:
            start_page = int(row[0]) + 1
            print(f"[resume] continuando da pagina {start_page}", flush=True)
    page = start_page
    last = None
    falhas = 0

    while True:
        try:
            async with streamable_http_client(URL) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    while True:
                        data = await _buscar(session, page, args.take, args.area)
                        falhas = 0
                        if last is None:
                            tp = data.get("total_paginas", 1)
                            last = tp if args.max_pages == 0 else min(tp, args.max_pages)
                            print(f"[inicio {now}] total_vagas={data.get('total_vagas')} "
                                  f"total_paginas={tp} coletando_ate={last} "
                                  f"take={args.take}", flush=True)
                        upsert(con, data.get("vagas", []), source, now)
                        con.execute("INSERT OR REPLACE INTO meta (k,v) VALUES "
                                    "('last_page',?)", (str(page),))
                        con.commit()
                        if page % 20 == 0:
                            cnt = con.execute("SELECT COUNT(*) FROM vagas WHERE "
                                              "source=?", (source,)).fetchone()[0]
                            print(f"[{datetime.datetime.now():%H:%M:%S}] page {page}/"
                                  f"{last} unicas={cnt}", flush=True)
                        if page >= last:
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--take", type=int, default=50)
    ap.add_argument("--sleep", type=float, default=0.6)
    ap.add_argument("--max-pages", type=int, default=0, help="0 = todas")
    ap.add_argument("--area", default=None)
    ap.add_argument("--restart", action="store_true", help="recomeca da pagina 1")
    ap.add_argument("--db", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "dados", "bronze_solides.db"))
    args = ap.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
