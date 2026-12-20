"""Varredura bronze da Gupy por estado: coleta o máximo de vagas, todas as áreas.

Camada bronze: guarda a vaga crua (JSON do portal) sem interpretar nada. Análise vem depois.

Como varre, se cada busca do portal devolve no máximo 100 vagas:
  1. palavras-semente (TERMOS) × estado;
  2. busca que bate o teto (100) está cortada → repete por cidade;
  3. bola de neve: palavras dos títulos coletados viram buscas novas;
  4. para quando a fila acaba ou o limite de pedidos chega.

Idempotente: a vaga é chave pelo ID da Gupy (rodar de novo não duplica);
`vistas_dia` guarda 1 registro por vaga por dia (base para sazonalidade).
Educado: 1 pedido a cada PAUSA segundos, sem login; para após 5 erros seguidos.

Uso:
    py varredura.py --estado "Espírito Santo" --max-pedidos 3000
    py varredura.py --estado "São Paulo" "Minas Gerais" "Espírito Santo"
"""
import argparse
import hashlib
import json
import re
import sqlite3
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).parent
DB = AQUI / "dados" / "bronze_gupy.db"
PAUSA = 2.0
TETO = 100
POR_PAGINA = 12

TERMOS = """auxiliar assistente analista operador técnico vendedor estágio estagiário aprendiz atendente
consultor coordenador gerente supervisor encarregado motorista ajudante repositor caixa recepcionista promotor
engenheiro desenvolvedor programador suporte enfermeiro enfermagem farmacêutico professor cozinheiro garçom
limpeza porteiro vigilante eletricista mecânico soldador almoxarife conferente estoquista comprador faturista
contador advogado designer marketing vendas logística administrativo financeiro rh dados sistemas
infraestrutura segurança qualidade produção manutenção operações comercial atendimento especialista líder
trainee temporário representante executivo montador pedreiro servente costureira padeiro açougueiro fiscal
inspetor planejador projetista arquiteto nutricionista psicólogo fisioterapeuta químico auditor controller
tesouraria crédito cobrança telemarketing customer produto devops cloud java python sap""".split()

PARADAS = set("""de da do das dos e em para com a o as os na no nas nos por ao à ii iii iv jr pl sr pleno senior
sênior junior júnior pcd vaga vagas home office híbrido hibrido presencial remoto temporária efetivo clt
banco talentos sp es mg br""".split())


def sem_acento(t: str) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def conecta():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript("""
    CREATE TABLE IF NOT EXISTS vagas (id INTEGER PRIMARY KEY, estado TEXT, cidade TEXT, json TEXT,
        hash_descricao TEXT, primeira_vez TEXT, ultima_vez TEXT);
    CREATE TABLE IF NOT EXISTS vistas_dia (id INTEGER, dia TEXT, PRIMARY KEY (id, dia));
    CREATE TABLE IF NOT EXISTS buscas (rodada INTEGER, estado TEXT, cidade TEXT, termo TEXT, pagina INTEGER,
        total INTEGER, recebidas INTEGER, novas INTEGER, quando TEXT, erro TEXT);
    CREATE TABLE IF NOT EXISTS rodadas (rodada INTEGER PRIMARY KEY, inicio TEXT, fim TEXT, estado TEXT,
        pedidos INTEGER, vagas_vistas INTEGER, vagas_novas INTEGER, erros INTEGER, termos INTEGER);
    """)
    return con


def pedir(termo, estado, cidade=None, pagina=1):
    q = f"term={termo}&state={estado}" + (f"&city={cidade}" if cidade else "") + (f"&page={pagina}" if pagina > 1 else "")
    url = "https://portal.gupy.io/job-search/" + urllib.parse.quote(q, safe="=&")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "pt-BR"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("página sem dados (o portal mudou?)")
    lista = json.loads(m.group(1))["props"]["pageProps"]["initialJobList"]
    return lista["data"], lista["pagination"]["total"]


def grava(con, vagas, agora, dia):
    novas = 0
    for v in vagas:
        h = hashlib.sha1((v.get("description") or "").encode()).hexdigest()[:16]
        cur = con.execute(
            "INSERT INTO vagas VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET json=excluded.json, "
            "hash_descricao=excluded.hash_descricao, ultima_vez=excluded.ultima_vez",
            (v["id"], v.get("state"), v.get("city"), json.dumps(v, ensure_ascii=False), h, agora, agora))
        novas += con.execute("SELECT primeira_vez = ? FROM vagas WHERE id = ?", (agora, v["id"])).fetchone()[0]
        con.execute("INSERT OR IGNORE INTO vistas_dia VALUES (?, ?)", (v["id"], dia))
    return novas


def palavras(titulo):
    for p in re.split(r"[^a-zA-ZÀ-ÿ]+", titulo or ""):
        p = p.lower()
        if len(p) >= 4 and sem_acento(p) not in PARADAS:
            yield p


def varre(con, estado, max_pedidos):
    inicio = datetime.now().isoformat(timespec="seconds")
    dia = inicio[:10]
    rodada = (con.execute("SELECT MAX(rodada) FROM rodadas").fetchone()[0] or 0) + 1
    fila = [(t, None) for t in TERMOS]
    feitos = set()
    cidades = set()
    pedidos = erros = seguidos = vistas = novas = 0
    while fila and pedidos < max_pedidos:
        termo, cidade = fila.pop(0)
        chave = (sem_acento(termo), cidade)
        if chave in feitos:
            continue
        feitos.add(chave)
        pagina, total = 1, None
        while pedidos < max_pedidos:
            agora = datetime.now().isoformat(timespec="seconds")
            try:
                vagas, total = pedir(termo, estado, cidade, pagina)
                seguidos = 0
            except Exception as e:  # noqa: BLE001 — registra e segue; para se o portal bloquear
                pedidos += 1
                erros += 1
                seguidos += 1
                con.execute("INSERT INTO buscas VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (rodada, estado, cidade, termo, pagina, None, 0, 0, agora, str(e)[:200]))
                con.commit()
                if seguidos >= 5:
                    print("5 erros seguidos: parando para não forçar o portal.")
                    fila = []
                    break
                time.sleep(PAUSA * 5)
                break
            pedidos += 1
            vagas = [v for v in vagas if v.get("state") == estado]
            n = grava(con, vagas, agora, dia)
            vistas += len(vagas)
            novas += n
            con.execute("INSERT INTO buscas VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (rodada, estado, cidade, termo, pagina, total, len(vagas), n, agora, None))
            con.commit()
            for v in vagas:
                if v.get("city"):
                    cidades.add(v["city"])
                for p in palavras(v.get("name")):
                    if (sem_acento(p), None) not in feitos:
                        fila.append((p, None))
            time.sleep(PAUSA)
            if pagina * POR_PAGINA >= min(total or 0, TETO):
                break
            pagina += 1
        if total is not None and total >= TETO and cidade is None:
            fila = [(termo, c) for c in sorted(cidades)] + fila
        if pedidos % 100 == 0:
            print(f"{pedidos} pedidos · {len(feitos)} buscas · {novas} vagas novas · fila {len(fila)}")
    fim = datetime.now().isoformat(timespec="seconds")
    con.execute("INSERT INTO rodadas VALUES (?,?,?,?,?,?,?,?,?)",
                (rodada, inicio, fim, estado, pedidos, vistas, novas, erros, len(feitos)))
    con.commit()
    total_estado = con.execute("SELECT COUNT(*) FROM vagas WHERE estado = ?", (estado,)).fetchone()[0]
    print(f"{estado}: {pedidos} pedidos, {len(feitos)} buscas, {novas} vagas novas, {erros} erros, "
          f"fila restante {len(fila)} · total guardado no estado: {total_estado}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--estado", nargs="+", default=["Espírito Santo"])
    p.add_argument("--max-pedidos", type=int, default=3000, help="limite por estado")
    a = p.parse_args()
    con = conecta()
    for e in a.estado:
        varre(con, e, a.max_pedidos)


if __name__ == "__main__":
    main()
