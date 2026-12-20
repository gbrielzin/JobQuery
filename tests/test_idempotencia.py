"""Testes de idempotência: rodar de novo não pode duplicar nada (o conceito do Pix)."""
import pytest
from openpyxl import Workbook

import sincronizar
import varredura
from status import categoria


@pytest.fixture
def con(tmp_path, monkeypatch):
    monkeypatch.setattr(varredura, "DB", tmp_path / "bronze_teste.db")
    return varredura.conecta()


VAGA = {"id": 1, "name": "Analista de Dados Jr", "state": "Espírito Santo", "city": "Vitória",
        "description": "Requisitos: SQL e Python."}


def conta(con, tabela):
    return con.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]


def test_mesma_vaga_duas_vezes_no_mesmo_dia_guarda_uma(con):
    assert varredura.grava(con, [VAGA], "2026-12-20T01:00:00", "2026-12-20") == 1
    assert varredura.grava(con, [VAGA], "2026-12-20T01:00:02", "2026-12-20") == 0
    assert conta(con, "vagas") == 1
    assert conta(con, "vistas_dia") == 1


def test_mesma_vaga_em_dias_diferentes_gera_um_registro_por_dia(con):
    varredura.grava(con, [VAGA], "2026-12-20T01:00:00", "2026-12-20")
    varredura.grava(con, [VAGA], "2026-12-21T01:00:00", "2026-12-21")
    assert conta(con, "vagas") == 1
    assert conta(con, "vistas_dia") == 2
    primeira, ultima = con.execute("SELECT primeira_vez, ultima_vez FROM vagas").fetchone()
    assert (primeira, ultima) == ("2026-12-20T01:00:00", "2026-12-21T01:00:00")


def test_descricao_editada_muda_a_impressao_digital(con):
    varredura.grava(con, [VAGA], "2026-12-20T01:00:00", "2026-12-20")
    antes = con.execute("SELECT hash_descricao FROM vagas").fetchone()[0]
    varredura.grava(con, [{**VAGA, "description": "Requisitos: SQL, Python e AWS."}], "2026-12-21T01:00:00", "2026-12-21")
    assert con.execute("SELECT hash_descricao FROM vagas").fetchone()[0] != antes
    assert conta(con, "vagas") == 1


def test_palavras_da_bola_de_neve_ignoram_curtas_e_paradas():
    assert list(varredura.palavras("Analista de Dados Jr - PCD")) == ["analista", "dados"]


@pytest.mark.parametrize("texto, esperado", [
    ("Não avançou no processo seletivo", "Não avançou"),
    ("Avançou para entrevista com o gestor", "Entrevista"),
    ("Vaga cancelada pela empresa", "Vaga encerrada"),
    ("Inscrição recebida, falta finalizar candidatura", "Não enviada"),
    ("Processo de admissão iniciado", "Aprovado"),
    ("Inscrição realizada com sucesso", "Enviada"),
])
def test_status_vira_lista_fixa(texto, esperado):
    assert categoria(texto) == esperado


def planilha():
    wb = Workbook()
    ws = wb.active
    ws.append(["Data", "Empresa", "Cargo", "Link", "Status", "Próximo passo"])
    ws.append([None, "Itaú", "Estágio Dados", "https://itau.gupy.io/jobs/1", "Enviada", None])
    ws.append([None, "Itaú", "Estágio Engenharia", "https://itau.gupy.io/jobs/2", "Enviada", None])
    return ws


def test_inbox_acha_a_vaga_pelo_link_mesmo_com_duas_vagas_na_empresa():
    ws = planilha()
    e = {"empresa": "Itaú", "cargo": "qualquer", "link": "https://itau.gupy.io/jobs/1"}
    assert sincronizar.acha_vaga(ws, e) == 2


def test_inbox_sem_link_usa_empresa_e_cargo():
    ws = planilha()
    assert sincronizar.acha_vaga(ws, {"empresa": "Itaú", "cargo": "Estágio Engenharia", "link": None}) == 3
