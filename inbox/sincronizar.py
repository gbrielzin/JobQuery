"""Leva o que o n8n leu dos e-mails (dados/inbox_vagas.jsonl) pra planilha de candidaturas.

- confirmação de inscrição -> linha nova (se a empresa+cargo ainda não estiver lá)
- atualização (avançou, não avançou, teste...) -> troca o Status da linha mais recente daquela empresa
- alerta de vagas / outro -> ignora

Uso:
    py sincronizar.py            mostra o que mudaria, sem mexer na planilha
    py sincronizar.py --aplicar  grava (faz backup candidaturas.bak.xlsx antes)
"""
import argparse
import json
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

PASTA = Path(__file__).parent
INBOX = PASTA / "dados" / "inbox_vagas.jsonl"
PROCESSADOS = PASTA / "dados" / "processados.txt"
PLANILHA = Path.home() / "Desktop" / "Gabriel_SA" / "Carreira" / "Vagas" / "candidaturas.xlsx"
COL = {"data": 1, "empresa": 2, "cargo": 3, "site": 5, "link": 6, "status": 9, "dias": 10}


def normaliza(texto) -> str:
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return " ".join(texto.lower().split())


def linha_da_empresa(ws, empresa: str):
    """Última linha cuja Empresa contém o nome (ou vice-versa). None se não achar."""
    alvo = normaliza(empresa)
    if not alvo:
        return None
    for r in range(ws.max_row, 1, -1):
        celula = normaliza(ws.cell(r, COL["empresa"]).value)
        if celula and (alvo in celula or celula in alvo):
            return r
    return None


def data_do_email(texto) -> datetime:
    for formato in ("%a, %d %b %Y %H:%M:%S %z", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(str(texto).split(" (")[0], formato).replace(tzinfo=None)
        except ValueError:
            continue
    return datetime.now()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--aplicar", action="store_true")
    a = p.parse_args()

    if not INBOX.exists():
        print("Inbox vazio: o n8n ainda não leu nenhum e-mail.")
        return
    feitos = set(PROCESSADOS.read_text(encoding="utf-8").split("\n")) if PROCESSADOS.exists() else set()
    novos = [json.loads(l) for l in INBOX.read_text(encoding="utf-8").splitlines() if l.strip()]
    novos = [e for e in novos if e["messageId"] not in feitos]
    if not novos:
        print("Nada novo.")
        return

    wb = load_workbook(PLANILHA)
    ws = wb["Candidaturas"]
    ignorados = 0
    for e in novos:
        tipo, empresa, status = e.get("tipo"), e.get("empresa"), e.get("status") or ""
        if tipo not in ("confirmacao", "atualizacao") or not empresa:
            ignorados += 1
            continue
        r = linha_da_empresa(ws, empresa)
        if tipo == "atualizacao" and r:
            print(f"ATUALIZA linha {r} ({ws.cell(r, COL['empresa']).value}): {status}")
            ws.cell(r, COL["status"]).value = status
            continue
        if tipo == "confirmacao" and r and normaliza(e.get("cargo")) in normaliza(ws.cell(r, COL["cargo"]).value):
            print(f"JÁ EXISTE linha {r} ({empresa} · {e.get('cargo')})")
            continue
        r = ws.max_row + 1
        print(f"NOVA linha {r}: {empresa} · {e.get('cargo')} · {status}")
        ws.cell(r, COL["data"]).value = data_do_email(e.get("data"))
        ws.cell(r, COL["data"]).number_format = "dd/mm/yyyy"
        ws.cell(r, COL["empresa"]).value = empresa
        ws.cell(r, COL["cargo"]).value = e.get("cargo")
        ws.cell(r, COL["site"]).value = f"e-mail: {e.get('remetente')}"
        ws.cell(r, COL["link"]).value = e.get("link")
        ws.cell(r, COL["status"]).value = status
        ws.cell(r, COL["dias"]).value = f"=TODAY()-A{r}"

    print(f"\n{len(novos)} e-mails novos · {ignorados} ignorados (alerta/outro)")
    if not a.aplicar:
        print("Nada gravado. Rode com --aplicar pra gravar.")
        return
    shutil.copy(PLANILHA, PLANILHA.with_suffix(".bak.xlsx"))
    wb.save(PLANILHA)
    with PROCESSADOS.open("a", encoding="utf-8") as f:
        f.writelines(e["messageId"] + "\n" for e in novos)
    print(f"Gravado em {PLANILHA} (backup ao lado). Se o Excel estiver aberto, feche SEM salvar.")


if __name__ == "__main__":
    main()
