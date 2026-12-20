"""Teste de carga sintético do JobQuery: JVM (Kotlin -> Kafka -> Java -> Postgres) x linha de base Python+SQLite.

Uso: py -3 carga.py 10000 100000 1000000      (com o docker compose e o processor-java no ar)
     py -3 carga.py --so-python 10000          (só a linha de base)
Resultados vão para resultados_carga.csv. Todos os números são de TESTE DE CARGA SINTÉTICO.
"""
import csv, json, os, random, sqlite3, subprocess, sys, tempfile, time, urllib.request
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
CSV = AQUI / "resultados_carga.csv"
API = "http://localhost:8081"
JAR = AQUI / "collector-kotlin" / "build" / "libs" / "collector-kotlin.jar"


def ram_livre_gb():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"], capture_output=True, text=True).stdout
    return round(int(out.strip() or 0) / 1024 / 1024, 1)


_TOKEN = None


def token():
    """Pede o JWT à API com o usuário de dev (as mesmas variáveis do processor-java)."""
    global _TOKEN
    if _TOKEN is None:
        senha = os.environ.get("JOBQUERY_API_PASSWORD")
        if not senha:
            sys.exit("Defina JOBQUERY_API_PASSWORD (a mesma usada ao subir o processor-java).")
        corpo = json.dumps({"usuario": os.environ.get("JOBQUERY_API_USER", "dev"), "senha": senha}).encode()
        req = urllib.request.Request(API + "/api/auth/token", data=corpo, method="POST",
                                     headers={"Content-Type": "application/json"})
        _TOKEN = json.loads(urllib.request.urlopen(req, timeout=30).read())["access_token"]
    return _TOKEN


def api(caminho, metodo="GET"):
    req = urllib.request.Request(API + caminho, method=metodo, headers={"Authorization": "Bearer " + token()})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


def grava_csv(linha):
    novo = not CSV.exists()
    with CSV.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["data", "rotulo", "escala", "stack", "eventos_s", "p50_ms", "p95_ms",
                                          "tempo_total_s", "duplicados_entrada", "linhas_unicas_esperadas",
                                          "linhas_gravadas", "duplicados_gravados", "ram_livre_gb"])
        if novo:
            w.writeheader()
        w.writerow(linha)
    print(linha)


def jvm(n):
    api("/api/carga/zerar", "POST")
    antes = api("/api/carga/resumo")["linhas_sinteticas_na_prata"]
    t0 = time.time()
    saida = subprocess.run(["java", *os.environ.get("JOBQUERY_GERADOR_OPTS", "-Xmx256m").split(), "-jar", str(JAR), "--jobquery.modo=loadtest", f"--jobquery.carga.eventos={n}"],
                           capture_output=True, text=True, cwd=JAR.parent.parent.parent).stdout
    linha = next(l for l in saida.splitlines() if l.startswith("CARGA"))
    info = dict(kv.split("=") for kv in linha.split()[1:])
    while True:  # espera o consumidor zerar o lag
        r = api("/api/carga/resumo")
        if r["processados"] >= n:
            break
        time.sleep(1)
    total = time.time() - t0
    gravadas = r["linhas_sinteticas_na_prata"] - antes
    unicos = int(info["unicos"])
    grava_csv(dict(data=datetime.now().isoformat(timespec="seconds"), rotulo="teste de carga sintético", escala=n,
                   stack="Kotlin+Kafka+Java+Postgres", eventos_s=r["eventos_por_segundo"], p50_ms=r["latencia_p50_ms"],
                   p95_ms=r["latencia_p95_ms"], tempo_total_s=round(total, 1), duplicados_entrada=info["duplicados_enviados"],
                   linhas_unicas_esperadas=unicos, linhas_gravadas=gravadas, duplicados_gravados=gravadas - unicos,
                   ram_livre_gb=ram_livre_gb()))


def python_sqlite(n):
    """Linha de base: o caminho atual (varredura.grava, upsert sequencial no SQLite) com o mesmo volume."""
    sys.path.insert(0, str(RAIZ / "radar"))
    import varredura
    base = [json.loads(j) for (j,) in sqlite3.connect(RAIZ / "radar" / "dados" / "bronze_gupy.db").execute("SELECT json FROM vagas")]
    for b in base:
        b.pop("description", None)
    tmp = Path(tempfile.mkdtemp()) / "carga.db"
    varredura.DB = tmp
    con = varredura.conecta()
    rnd = random.Random(42)
    emitidas, dup, lote = [], 0, []
    t0 = time.time()
    for i in range(n):
        if emitidas and rnd.random() < 0.10:
            dup += 1
            v = emitidas[rnd.randrange(len(emitidas))]
        else:
            v = dict(base[len(emitidas) % len(base)], id=9_000_000_000_000 + len(emitidas))
            emitidas.append(v)
        lote.append(v)
        if len(lote) == 12:  # o portal entrega 12 vagas por página
            varredura.grava(con, lote, datetime.now().isoformat(timespec="seconds"), "2026-12-20")
            con.commit()  # como na varredura real: commit a cada página
            lote = []
    if lote:
        varredura.grava(con, lote, datetime.now().isoformat(timespec="seconds"), "2026-12-20")
        con.commit()
    total = time.time() - t0
    gravadas = con.execute("SELECT count(*) FROM vagas").fetchone()[0]
    con.close()
    grava_csv(dict(data=datetime.now().isoformat(timespec="seconds"), rotulo="teste de carga sintético", escala=n,
                   stack="Python+SQLite (antes)", eventos_s=round(n / total), p50_ms="", p95_ms="",
                   tempo_total_s=round(total, 1), duplicados_entrada=dup, linhas_unicas_esperadas=len(emitidas),
                   linhas_gravadas=gravadas, duplicados_gravados=gravadas - len(emitidas), ram_livre_gb=ram_livre_gb()))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--so-python":
        for n in args[1:]:
            python_sqlite(int(n))
    else:
        for n in args:
            jvm(int(n))
