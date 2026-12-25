#!/usr/bin/env python3
"""Antes x depois do ranking de skills: SQLite+regex-no-Python vs DuckDB (motor OLAP).

Prova reproduzivel do eixo 6.2 do docs/arquitetura.md ("Como testar"). Mede a MESMA
agregacao sobre o MESMO arquivo .db, e CONFERE o resultado antes de comparar tempo
(D4: mudar uma coisa de cada vez; D8: olhar a divergencia, nao so a velocidade).

Read-only. Nao altera o banco. DuckDB e dependencia OPCIONAL (so deste bench):
    py -m pip install duckdb
    py bench_ranking_duckdb.py

Achado (25/12/2026): o DuckDB (RE2) casava "excel" dentro de "excelencia" porque o
acento multi-byte virava fronteira de palavra falsa para `\\bexcel\\b`; o Python
(Unicode-aware) acertava. Logo o numero do SQLite era o certo.

Correcao (26/12/2026): no lado do DuckDB o texto passa por strip_accents() ANTES do
regex. Com o acento removido, o `\\b` ASCII do RE2 volta a bater igual ao Python e a
conferencia da IGUAIS. Licao que fica: trocar de motor NAO e so trocar de motor --
muda o dialeto de regex e o tratamento de acento; so da pra confiar no ganho de
velocidade depois de reconciliar o resultado (aqui, 1 linha: strip_accents).
"""
import collections
import os
import re
import sqlite3
import statistics
import time

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "bronze_solides.db")

# Mesmos termos do analise_mercado.py (mantidos em sincronia a mao).
LINGUAGENS = {
    "Python": r"\bpython\b", "Java": r"\bjava\b",
    "JavaScript": r"\bjavascript\b|\bjs\b", "TypeScript": r"\btypescript\b",
    "C#": r"c#|\bc\s?sharp\b|\bcsharp\b|\.net\b", "C/C++": r"c\+\+|\bcplusplus\b",
    "PHP": r"\bphp\b", "SQL": r"\bsql\b", "Go": r"\bgolang\b", "Ruby": r"\bruby\b",
    "Kotlin": r"\bkotlin\b", "Swift": r"\bswift\b", "Rust": r"\brust\b", "Scala": r"\bscala\b",
}
STACK = {
    "AWS": r"\baws\b|amazon web services", "Azure": r"\bazure\b",
    "GCP": r"\bgcp\b|google cloud", "Docker": r"\bdocker\b",
    "Kubernetes": r"\bkubernetes\b|\bk8s\b", "PowerBI": r"power\s?bi",
    "Excel": r"\bexcel\b", "React": r"\breact\b", "Angular": r"\bangular\b",
    "Node": r"\bnode\b", "Spring": r"\bspring\b",
    "DjangoFlaskFastAPI": r"\bdjango\b|\bflask\b|\bfastapi\b",
    "GitCICD": r"\bgit\b|ci/?cd|ci-cd", "Terraform": r"\bterraform\b",
}
TERMOS = {**LINGUAGENS, **STACK}
TXT = "lower(coalesce(titulo,'')||' '||coalesce(habilidades,'')||' '||coalesce(descricao,''))"
# No DuckDB, tiramos o acento do texto antes do regex. O RE2 trata `\b` como fronteira
# ASCII, entao entre "excel" e o "e" acentuado de "excelencia" ele via fronteira falsa e
# casava errado. Com strip_accents o acento vira letra ASCII e o `\b` passa a bater igual
# ao Python (Unicode-aware). So muda o lado do DuckDB; os padroes continuam identicos.
TXT_DUCK = f"strip_accents({TXT})"
ONDE = "WHERE lower(areas) LIKE '%tecnolog%'"


def _q(s):
    return "'" + s.replace("'", "''") + "'"


def sqlite_rank(con, onde):
    textos = [r[0] for r in con.execute(f"SELECT {TXT} FROM vagas {onde}").fetchall()]
    rank = collections.Counter()
    for nome, pat in TERMOS.items():
        rx = re.compile(pat)
        rank[nome] = sum(1 for t in textos if rx.search(t))
    return rank, len(textos)


def duck_rank(dcon, onde):
    sel = ", ".join(
        f"count(*) FILTER (WHERE regexp_matches(txt, {_q(pat)})) AS c{i}"
        for i, pat in enumerate(TERMOS.values()))
    q = f"WITH t AS (SELECT {TXT_DUCK} AS txt FROM vagas {onde}) SELECT {sel} FROM t"
    row = dcon.execute(q).fetchone()
    base = dcon.execute(f"SELECT count(*) FROM vagas {onde}").fetchone()[0]
    return collections.Counter(dict(zip(TERMOS.keys(), row))), base


def timeit(fn, n=5):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t0)
    return statistics.median(ts), min(ts), max(ts)


def main():
    if not os.path.exists(DB):
        print(f"[erro] banco nao encontrado: {DB}\nRode um coletor antes (ex.: coletar_solides.py).")
        return
    scon = sqlite3.connect(DB)
    total = scon.execute("SELECT COUNT(*) FROM vagas").fetchone()[0]
    tech = scon.execute(f"SELECT COUNT(*) FROM vagas {ONDE}").fetchone()[0]
    print(f"base: {total} vagas | {tech} tech\n")

    r_sql, _ = sqlite_rank(scon, ONDE)
    print("== SQLite (regex no Python, puxa todo o texto) ==")
    for label, onde in [("TECH", ONDE), ("BASE INTEIRA", "")]:
        med, lo, hi = timeit(lambda o=onde: sqlite_rank(scon, o))
        print(f"  {label:12} mediana={med*1000:8.1f} ms  (min {lo*1000:.0f} / max {hi*1000:.0f})")

    try:
        import duckdb
    except ImportError:
        print("\n(duckdb nao instalado -> so o baseline SQLite. 'py -m pip install duckdb' p/ comparar.)")
        return

    dcon = duckdb.connect()
    dcon.execute("INSTALL sqlite; LOAD sqlite;")
    dcon.execute(f"ATTACH '{DB}' AS b (TYPE sqlite); USE b;")
    r_dk, _ = duck_rank(dcon, ONDE)

    difs = {k: (r_sql[k], r_dk[k]) for k in TERMOS if r_sql[k] != r_dk[k]}
    print("\n== conferencia de resultado (D4/D8) ==")
    print("  IGUAIS" if not difs else f"  DIVERGEM (o SQLite/Python e o correto): {difs}")

    print("\n== DuckDB (regexp no motor, nao traz o texto p/ o Python) ==")
    for label, onde in [("TECH", ONDE), ("BASE INTEIRA", "")]:
        med, lo, hi = timeit(lambda o=onde: duck_rank(dcon, o))
        print(f"  {label:12} mediana={med*1000:8.1f} ms  (min {lo*1000:.0f} / max {hi*1000:.0f})")


if __name__ == "__main__":
    main()
