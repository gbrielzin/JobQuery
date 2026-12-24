#!/usr/bin/env python3
"""Analise OURO do bronze coletado: ranking de linguagens/stack + retrato do mercado.
Le o SQLite bronze e agrega. Read-only, leve. Fonte dos numeros: a propria coleta.
Uso: py analise_mercado.py
"""
import collections
import os
import re
import sqlite3

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados", "bronze_solides.db")

LINGUAGENS = {
    "Python": r"\bpython\b",
    "Java": r"\bjava\b",
    "JavaScript": r"\bjavascript\b|\bjs\b",
    "TypeScript": r"\btypescript\b",
    "C#": r"c#|\bc\s?sharp\b|\bcsharp\b|\.net\b",
    "C/C++": r"c\+\+|\bcplusplus\b",
    "PHP": r"\bphp\b",
    "SQL": r"\bsql\b",
    "Go": r"\bgolang\b",
    "Ruby": r"\bruby\b",
    "Kotlin": r"\bkotlin\b",
    "Swift": r"\bswift\b",
    "Rust": r"\brust\b",
    "Scala": r"\bscala\b",
}
STACK = {
    "AWS": r"\baws\b|amazon web services",
    "Azure": r"\bazure\b",
    "GCP/Google Cloud": r"\bgcp\b|google cloud",
    "Docker": r"\bdocker\b",
    "Kubernetes": r"\bkubernetes\b|\bk8s\b",
    "Power BI": r"power\s?bi",
    "Excel": r"\bexcel\b",
    "React": r"\breact\b",
    "Angular": r"\bangular\b",
    "Node": r"\bnode\b",
    "Spring": r"\bspring\b",
    "Django/Flask/FastAPI": r"\bdjango\b|\bflask\b|\bfastapi\b",
    "Git/CI-CD": r"\bgit\b|ci/?cd|ci-cd",
    "Terraform": r"\bterraform\b",
}


def conta(con, termos, onde=""):
    cur = con.execute(f"SELECT lower(coalesce(titulo,'')||' '||coalesce(habilidades,'')"
                      f"||' '||coalesce(descricao,'')) FROM vagas {onde}")
    textos = [row[0] for row in cur.fetchall()]
    rank = collections.Counter()
    for nome, pat in termos.items():
        rx = re.compile(pat)
        rank[nome] = sum(1 for t in textos if rx.search(t))
    return rank, len(textos)


def dist(con, coluna):
    q = (f"SELECT CASE WHEN {coluna} IS NULL OR {coluna}='' THEN '(vazio)' ELSE {coluna} END, "
         f"COUNT(*) FROM vagas GROUP BY 1 ORDER BY 2 DESC")
    return con.execute(q).fetchall()


def main():
    con = sqlite3.connect(DB)
    total = con.execute("SELECT COUNT(*) FROM vagas").fetchone()[0]
    tech = con.execute("SELECT COUNT(*) FROM vagas WHERE lower(areas) LIKE '%tecnolog%'").fetchone()[0]
    print(f"### BASE: {total} vagas coletadas | {tech} na area Tecnologia\n")

    print("### MODALIDADE")
    for v, n in dist(con, "modalidade"):
        print(f"  {v:12} {n:6}  ({100*n/total:.0f}%)")

    print("\n### SENIORIDADE")
    for v, n in dist(con, "senioridade")[:8]:
        print(f"  {v:28} {n:6}")

    print("\n### TOP 10 AREAS")
    for v, n in con.execute("SELECT areas, COUNT(*) FROM vagas WHERE areas!='' "
                            "GROUP BY areas ORDER BY 2 DESC LIMIT 10"):
        print(f"  {n:6}  {v[:50]}")

    print("\n### RANKING DE LINGUAGENS (quantas vagas pedem) - base TECNOLOGIA")
    onde = "WHERE lower(areas) LIKE '%tecnolog%'"
    rank, base = conta(con, LINGUAGENS, onde)
    for nome, n in rank.most_common():
        print(f"  {nome:12} {n:5}  ({100*n/base:.1f}% das {base} vagas tech)")

    print("\n### RANKING DE STACK/FERRAMENTAS - base TECNOLOGIA")
    rankt, _ = conta(con, STACK, onde)
    for nome, n in rankt.most_common():
        print(f"  {nome:22} {n:5}  ({100*n/base:.1f}%)")

    print("\n### TOP 12 EMPRESAS (geral)")
    for v, n in con.execute("SELECT empresa, COUNT(*) FROM vagas GROUP BY empresa "
                            "ORDER BY 2 DESC LIMIT 12"):
        print(f"  {n:5}  {v[:45]}")

    sal = con.execute("SELECT COUNT(*) FROM vagas WHERE salario NOT LIKE '%o informado%' "
                      "AND salario!=''").fetchone()[0]
    print(f"\n### SALARIO: {sal} de {total} ({100*sal/total:.0f}%) divulgam faixa "
          f"(o resto = 'Nao informado').")
    con.close()


if __name__ == "__main__":
    main()
