"""Radar de vagas: coleta as vagas do portal da Gupy (busca pública) e acumula num SQLite.

Bronze: guarda a vaga inteira (com descrição) e quando foi vista pela 1ª e última vez.
Ritmo leve: 1 página a cada 3-6 s, no máximo 9 páginas por termo.

Uso:
    python coletar_gupy.py            # uma rodada
    python coletar_gupy.py --loop 3   # roda de 3 em 3 horas (deixar o notebook ligado)
"""
import json
import random
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).parent
DB = AQUI / "dados" / "vagas.db"
LOG = AQUI / "dados" / "coleta.log"

TERMOS = [
    "auxiliar de logística", "estoque", "almoxarifado", "auxiliar administrativo", "assistente administrativo",
    "estágio", "estágio dados", "analista de dados", "dados júnior", "power bi", "business intelligence",
    "sql", "python", "suporte técnico", "analista de sistemas júnior", "engenheiro de dados",
]
PAGINAS = 9


def log(msg):
    LOG.parent.mkdir(exist_ok=True)
    linha = f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(linha, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def abrir_db():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS vagas (
        id INTEGER PRIMARY KEY, nome TEXT, empresa TEXT, cidade TEXT, estado TEXT,
        modelo TEXT, tipo TEXT, publicada TEXT, prazo TEXT, url TEXT, descricao TEXT,
        pcd INTEGER, termo TEXT, primeira_vez TEXT, ultima_vez TEXT)""")
    con.execute("CREATE TABLE IF NOT EXISTS rodadas (inicio TEXT, fim TEXT, paginas INTEGER, vistas INTEGER, novas INTEGER, erros INTEGER)")
    return con


def pagina(termo, n):
    url = "https://portal.gupy.io/job-search/" + urllib.parse.quote(f"term={termo}") + (f"&page={n}" if n > 1 else "")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "pt-BR"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("página sem dados (mudou o formato?)")
    lista = json.loads(m.group(1))["props"]["pageProps"]["initialJobList"]
    return lista["data"], lista["pagination"]["total"]


def rodada(con):
    inicio = datetime.now().isoformat(timespec="seconds")
    paginas = vistas = novas = erros = 0
    for termo in TERMOS:
        for n in range(1, PAGINAS + 1):
            try:
                jobs, total = pagina(termo, n)
            except Exception as e:  # rede, bloqueio ou mudança de formato: registra e segue
                erros += 1
                log(f"ERRO {termo} p{n}: {e}")
                if "403" in str(e) or "429" in str(e):
                    log("PARADO: a Gupy recusou (403/429). Não insisto.")
                    return paginas, vistas, novas, erros
                break
            paginas += 1
            agora = datetime.now().isoformat(timespec="seconds")
            for j in jobs:
                vistas += 1
                existe = con.execute("SELECT 1 FROM vagas WHERE id=?", (j["id"],)).fetchone()
                if existe:
                    con.execute("UPDATE vagas SET ultima_vez=? WHERE id=?", (agora, j["id"]))
                else:
                    novas += 1
                    con.execute("INSERT INTO vagas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                        j["id"], j.get("name"), j.get("careerPageName"), j.get("city"), j.get("state"),
                        j.get("workplaceType"), j.get("type"), j.get("publishedDate"), j.get("applicationDeadline"),
                        j.get("jobUrl"), j.get("description"), int(bool(j.get("disabilities"))), termo, agora, agora))
            con.commit()
            if n * 12 >= total or not jobs:
                break
            time.sleep(random.uniform(3, 6))
    con.execute("INSERT INTO rodadas VALUES (?,?,?,?,?,?)", (inicio, datetime.now().isoformat(timespec="seconds"), paginas, vistas, novas, erros))
    con.commit()
    log(f"rodada ok: {paginas} páginas, {vistas} vistas, {novas} novas, {erros} erros, total no banco {con.execute('SELECT COUNT(*) FROM vagas').fetchone()[0]}")
    return paginas, vistas, novas, erros


if __name__ == "__main__":
    horas = float(sys.argv[sys.argv.index("--loop") + 1]) if "--loop" in sys.argv else 0
    con = abrir_db()
    while True:
        rodada(con)
        if not horas:
            break
        log(f"próxima rodada em {horas} h")
        time.sleep(horas * 3600)
