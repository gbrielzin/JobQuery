"""Junta as coletas da Gupy (que ficavam em bancos separados) à tabela única `vagas`, com source='gupy'.

Idempotente: a chave é (id, source), então rodar de novo não duplica. Não acessa a internet.
Uso: py -3 radar/importar_gupy.py
"""
import html
import json
import re
import sqlite3
from pathlib import Path

DADOS = Path(__file__).parent / "dados"
MODALIDADE = {"on-site": "presencial", "hybrid": "hibrido", "remote": "remoto"}
COLUNAS = ("id", "titulo", "empresa", "local", "modalidade", "pcd", "publicado_em", "descricao", "source", "collected_at")


def limpa(texto):
    """Tira HTML e espaço repetido."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", texto or ""))).strip()


def linha(id_, nome, empresa, cidade, estado, modelo, pcd, publicada, descricao, visto):
    local = "/".join(x for x in (cidade, estado) if x)
    sim = str(pcd).lower() in ("1", "true")
    return (str(id_), limpa(nome), limpa(empresa), local, MODALIDADE.get(modelo, modelo or ""),
            "sim" if sim else "nao", (publicada or "")[:10], limpa(descricao), "gupy", visto)


def ler(dados=DADOS):
    """A coleta mais nova vem por último e vence quando a vaga está nas duas."""
    velha, nova = dados / "vagas.db", dados / "bronze_gupy.db"
    if velha.exists():
        con = sqlite3.connect(f"file:{velha.as_posix()}?mode=ro", uri=True)
        for r in con.execute("SELECT id,nome,empresa,cidade,estado,modelo,pcd,publicada,descricao,ultima_vez FROM vagas"):
            yield linha(*r)
        con.close()
    if nova.exists():
        con = sqlite3.connect(f"file:{nova.as_posix()}?mode=ro", uri=True)
        for texto, visto in con.execute("SELECT json, ultima_vez FROM vagas"):
            j = json.loads(texto)
            yield linha(j["id"], j.get("name"), j.get("careerPageName"), j.get("city"), j.get("state"),
                        j.get("workplaceType"), j.get("disabilities"), j.get("publishedDate"), j.get("description"), visto)
        con.close()


def gravar(con, linhas):
    sql = f"INSERT OR REPLACE INTO vagas ({','.join(COLUNAS)}) VALUES ({','.join('?' * len(COLUNAS))})"
    with con:
        con.executemany(sql, linhas)


if __name__ == "__main__":
    con = sqlite3.connect(DADOS / "bronze_solides.db")
    conta = lambda: dict(con.execute("SELECT source, COUNT(*) FROM vagas GROUP BY 1"))  # noqa: E731
    print("antes ", conta())
    gravar(con, ler())
    print("depois", conta())
