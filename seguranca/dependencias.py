"""Barra biblioteca com falha conhecida. Consulta a base pública OSV (osv.dev); envia só nome e versão.

Lê as versões exatas de jvm/*/gradle.lockfile e requirements.txt.
Reprova (saída 1) se achar falha ALTA ou CRÍTICA que não esteja em seguranca/aceitas.json com motivo e prazo.

Uso: py seguranca/dependencias.py
"""
import datetime as dt
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
API = "https://api.osv.dev/v1"
BARRA = {"HIGH", "CRITICAL"}


def do_gradle(texto):
    """'grupo:nome:versao=configs' -> {(Maven, grupo:nome, versao)}"""
    achadas = set()
    for linha in texto.splitlines():
        partes = linha.split("=")[0].split(":")
        if not linha.startswith("#") and len(partes) == 3:
            achadas.add(("Maven", f"{partes[0]}:{partes[1]}", partes[2]))
    return achadas


def do_pip(texto):
    linhas = (linha.split("#")[0].strip() for linha in texto.splitlines())
    return {("PyPI", *(p.strip() for p in linha.split("=="))) for linha in linhas if "==" in linha}


def pede(caminho, corpo=None):
    req = urllib.request.Request(API + caminho, data=json.dumps(corpo).encode() if corpo else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def consulta(pacotes):
    """[(pacote, id da falha)]. Se a API falhar, a exceção sobe: não conferir não é o mesmo que estar limpo."""
    pacotes, achados = sorted(pacotes), []
    pendentes = [(p, None) for p in pacotes]
    while pendentes:
        corpo = {"queries": [{"package": {"ecosystem": e, "name": n}, "version": v, **({"page_token": t} if t else {})}
                             for (e, n, v), t in pendentes]}
        resposta = pede("/querybatch", corpo)["results"]
        proximos = []
        for (p, _), r in zip(pendentes, resposta, strict=True):
            achados += [(p, v["id"]) for v in r.get("vulns", [])]
            if r.get("next_page_token"):
                proximos.append((p, r["next_page_token"]))
        pendentes = proximos
    return achados


def gravidade(falha):
    """Sem nota na base = trata como ALTA: na dúvida, uma pessoa olha."""
    return str(falha.get("database_specific", {}).get("severity") or "HIGH").upper()


def corrigida_em(falha, nome):
    return sorted({e["fixed"] for a in falha.get("affected", []) if a.get("package", {}).get("name") == nome
                   for r in a.get("ranges", []) for e in r.get("events", []) if "fixed" in e})


def barradas(achados, falhas, aceitas, hoje):
    """Falhas graves sem aceite válido. Aceite vencido volta a barrar."""
    return [(p, i) for p, i in achados
            if gravidade(falhas[i]) in BARRA and not (i in aceitas and aceitas[i]["ate"] >= hoje)]


def main():
    pacotes = do_pip((RAIZ / "requirements.txt").read_text(encoding="utf-8"))
    travas = list(RAIZ.glob("jvm/*/gradle.lockfile"))
    for trava in travas:
        pacotes |= do_gradle(trava.read_text(encoding="utf-8"))
    if len(travas) != 2 or not pacotes:
        sys.exit("Não achei os 2 gradle.lockfile: nada foi conferido.")
    achados = [(p, i) for p, i in consulta(pacotes)]
    ids = sorted({i for _, i in achados})
    with ThreadPoolExecutor(8) as ex:
        falhas = dict(zip(ids, ex.map(lambda i: pede(f"/vulns/{i}"), ids)))
    achados = [(p, i) for p, i in achados if not falhas[i].get("withdrawn")]
    aceitas = json.loads((RAIZ / "seguranca" / "aceitas.json").read_text(encoding="utf-8"))
    ruins = barradas(achados, falhas, aceitas, dt.date.today().isoformat())
    for p, i in sorted(achados):
        marca = "BARRA" if (p, i) in ruins else "aviso"
        print(f"{marca} {gravidade(falhas[i]):8} {p[1]} {p[2]} {i} corrigida em {', '.join(corrigida_em(falhas[i], p[1])) or '?'}")
    print(f"{len(pacotes)} bibliotecas, {len(achados)} falhas conhecidas, {len(ruins)} barram")
    sys.exit(1 if ruins else 0)


if __name__ == "__main__":
    main()
