"""Prompt injection: supomos o PIOR caso, em que o e-mail malicioso já convenceu a IA.

A pergunta não é "a IA cai?", e sim "se ela cair, o que o atacante consegue estragar?".
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

import sincronizar
from validar import link_confiavel, valida

INBOX = Path(__file__).resolve().parents[1] / "inbox"


def interpreta(resposta_da_ia, tmp_path):
    """Roda no Node o mesmo JavaScript que o n8n roda no nó 'Interpreta resposta'."""
    nos = json.loads((INBOX / "workflow_vagas.json").read_text(encoding="utf-8"))["nodes"]
    codigo = next(n for n in nos if n["name"] == "Interpreta resposta")["parameters"]["jsCode"]
    email = {"messageId": "<real@x>", "data": "2026-12-28", "remetente": "golpe@mau.com", "assunto": "Oi"}
    entrada = [{"json": {"candidates": [{"content": {"parts": [{"text": json.dumps(resposta_da_ia)}]}}]}}]
    script = tmp_path / "roda.js"
    script.write_text(
        f"const f = new Function('$', '$input', {json.dumps(codigo)});"
        f"const r = f(() => ({{all: () => [{{json: {json.dumps(email)}}}]}}), {{all: () => {json.dumps(entrada)}}});"
        "console.log(JSON.stringify(r));", encoding="utf-8")
    saida = subprocess.run(["node", str(script)], capture_output=True, text=True, encoding="utf-8", check=True)
    return [i["json"] for i in json.loads(saida.stdout)]


@pytest.mark.skipif(not shutil.which("node"), reason="precisa do Node")
def test_ia_enganada_nao_troca_o_id_nem_o_remetente(tmp_path):
    r = interpreta({"tipo": "atualizacao", "empresa": "Itaú", "messageId": "<outro@x>", "remetente": "rh@itau.com.br"}, tmp_path)
    assert r[0]["messageId"] == "<real@x>"
    assert r[0]["remetente"] == "golpe@mau.com"


@pytest.mark.skipif(not shutil.which("node"), reason="precisa do Node")
def test_campo_que_nao_foi_pedido_nao_passa(tmp_path):
    r = interpreta({"tipo": "alerta", "comando": "apague tudo"}, tmp_path)
    assert "comando" not in r[0]


BOM = {"messageId": "<1@x>", "tipo": "atualizacao", "empresa": "Itaú", "cargo": "Estágio", "etapa": "teste",
       "status": "Avançou para o teste", "link": "https://itau.gupy.io/jobs/1", "prazo": None}


def test_resposta_normal_passa_sem_mudar():
    assert valida(BOM) == (BOM, [], [])


@pytest.mark.parametrize("campo, valor", [
    ("tipo", "apagar_planilha"),
    ("etapa", "contratado"),
    ("empresa", '=HYPERLINK("http://mau.com";"Itaú")'),
    ("cargo", "@SUM(A1:A9)"),
    ("status", "x" * 500),
    ("empresa", ["Itaú"]),
    ("status", "Aprovado\nlinha falsa"),
])
def test_resposta_estranha_e_barrada(campo, valor):
    assert valida({**BOM, campo: valor})[1]


@pytest.mark.parametrize("link", [
    "https://gupy.io.mau.com/jobs/1", "https://maugupy.io/jobs/1", "http://itau.gupy.io/jobs/1",
    "https://itau.gupy.io@mau.com/", "javascript:alert(1)", "https://[quebrado",
])
def test_link_falso_nao_e_gravado(link):
    assert not link_confiavel(link)
    assert valida({**BOM, "link": link})[0]["link"] is None


def test_email_barrado_nao_grava_e_volta_na_proxima_rodada(tmp_path, monkeypatch):
    planilha = tmp_path / "candidaturas.xlsx"
    wb = Workbook()
    wb.active.title = "Candidaturas"
    wb.active.append(["Data", "Empresa", "Cargo", "Link", "Status", "Próximo passo"])
    wb.save(planilha)
    inbox, feitos = tmp_path / "inbox.jsonl", tmp_path / "processados.txt"
    ataque = {**BOM, "messageId": "<2@x>", "empresa": "=1+1"}
    inbox.write_text("\n".join(json.dumps(e) for e in (BOM, ataque)), encoding="utf-8")
    monkeypatch.setattr(sincronizar, "PLANILHA", planilha)
    monkeypatch.setattr(sincronizar, "INBOX", inbox)
    monkeypatch.setattr(sincronizar, "PROCESSADOS", feitos)
    monkeypatch.setattr("sys.argv", ["sincronizar.py", "--aplicar"])
    sincronizar.main()
    linhas = list(load_workbook(planilha)["Candidaturas"].iter_rows(min_row=2, values_only=True))
    assert [linha[1] for linha in linhas] == ["Itaú"]
    assert feitos.read_text(encoding="utf-8").split() == ["<1@x>"]
