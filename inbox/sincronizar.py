"""Leva o que o n8n leu dos e-mails (dados/inbox_vagas.jsonl) pra planilha de candidaturas.

- confirmação de inscrição -> linha nova (se a vaga ainda não estiver lá)
- atualização (avançou, não avançou, teste...) -> troca o Status da linha daquela vaga
Idempotente (20/12/2026): a vaga é achada primeiro pelo Link (o ID); sem link, por empresa+cargo;
só em último caso pela linha mais recente da empresa. Rodar duas vezes não duplica nada.
Status vem da lista fixa de status.py; o texto do e-mail vai para "Próximo passo".
- alerta de vagas / outro -> ignora
- resposta estranha da IA (validar.py) -> REVISAR: não grava e volta a aparecer na próxima rodada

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

from status import ABERTOS, categoria
from validar import valida

PASTA = Path(__file__).parent
INBOX = PASTA / "dados" / "inbox_vagas.jsonl"
PROCESSADOS = PASTA / "dados" / "processados.txt"
PLANILHA = Path.home() / "Desktop" / "Gabriel_SA" / "Carreira" / "Vagas" / "candidaturas.xlsx"
COL = {"data": 1, "empresa": 2, "cargo": 3, "link": 4, "status": 5, "passo": 6}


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


def acha_vaga(ws, e):
    """Linha da vaga: 1) mesmo link; 2) mesma empresa + cargo; 3) None."""
    link = str(e.get("link") or "").strip()
    alvo_e, alvo_c = normaliza(e.get("empresa")), normaliza(e.get("cargo"))
    for r in range(ws.max_row, 1, -1):
        if link.startswith("http") and str(ws.cell(r, COL["link"]).value or "").strip() == link:
            return r
    if alvo_e and alvo_c:
        for r in range(ws.max_row, 1, -1):
            emp, car = normaliza(ws.cell(r, COL["empresa"]).value), normaliza(ws.cell(r, COL["cargo"]).value)
            if emp and (alvo_e in emp or emp in alvo_e) and (alvo_c in car or car in alvo_c):
                return r
    return None


def grava_status(ws, r, texto):
    cat = categoria(texto)
    ws.cell(r, COL["status"]).value = cat
    ws.cell(r, COL["passo"]).value = texto if cat in ABERTOS else None
    return cat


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
    revisar = set()
    for e in novos:
        e, problemas, avisos = valida(e)
        if problemas:
            revisar.add(e["messageId"])
            print(f"REVISAR {ascii(e.get('assunto'))} de {ascii(e.get('remetente'))}: {', '.join(problemas)}")
            continue
        tipo, empresa, status = e.get("tipo"), e.get("empresa"), e.get("status") or ""
        if tipo not in ("confirmacao", "atualizacao") or not empresa:
            ignorados += 1
            continue
        for aviso in avisos:
            print(f"AVISO {empresa}: {aviso}")
        r = acha_vaga(ws, e)
        if tipo == "atualizacao":
            r = r or linha_da_empresa(ws, empresa)
            if r:
                print(f"ATUALIZA linha {r} ({ws.cell(r, COL['empresa']).value}): {grava_status(ws, r, status)} ({status})")
                continue
        if tipo == "confirmacao" and r:
            print(f"JÁ EXISTE linha {r} ({empresa} · {e.get('cargo')})")
            continue
        r = ws.max_row + 1
        print(f"NOVA linha {r}: {empresa} · {e.get('cargo')} · {status}")
        ws.cell(r, COL["data"]).value = data_do_email(e.get("data"))
        ws.cell(r, COL["data"]).number_format = "dd/mm/yyyy"
        ws.cell(r, COL["empresa"]).value = empresa
        ws.cell(r, COL["cargo"]).value = e.get("cargo")
        link = str(e.get("link") or "").strip()
        ws.cell(r, COL["link"]).value = link if link.startswith("http") else None
        grava_status(ws, r, status)

    print(f"\n{len(novos)} e-mails novos · {ignorados} ignorados (alerta/outro) · {len(revisar)} para revisar")
    if not a.aplicar:
        print("Nada gravado. Rode com --aplicar pra gravar.")
        return
    shutil.copy(PLANILHA, PLANILHA.with_suffix(".bak.xlsx"))
    wb.save(PLANILHA)
    with PROCESSADOS.open("a", encoding="utf-8") as f:
        f.writelines(e["messageId"] + "\n" for e in novos if e["messageId"] not in revisar)
    print(f"Gravado em {PLANILHA} (backup ao lado). Se o Excel estiver aberto, feche SEM salvar.")


if __name__ == "__main__":
    main()
