"""Testes das funções puras das Lambdas (sem AWS, sem rede)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aws" / "coletor"))
import agendador  # noqa: E402
import coletor  # noqa: E402


def test_agendador_gera_uma_mensagem_por_termo_e_estado():
    msgs = [json.loads(m) for m in agendador.mensagens(["dados", "logistica"], ["Espírito Santo", "São Paulo"])]
    assert len(msgs) == 4
    assert {"termo": "dados", "estado": "São Paulo"} in msgs


def test_extrai_vagas_do_next_data():
    dados = {"props": {"pageProps": {"initialJobList": {"data": [{"id": 1}, {"id": 2}], "pagination": {"total": 2}}}}}
    html = f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(dados)}</script></html>'
    assert coletor.extrai_vagas(html) == ([{"id": 1}, {"id": 2}], 2)


def test_chave_s3_particiona_por_estado_e_dia():
    assert coletor.chave_s3("ES", "Analista de Dados", "2026-12-20") == "bronze/estado=ES/dia=2026-12-20/analista-de-dados.json"


def test_url_codifica_acentos():
    assert "Esp%C3%ADrito%20Santo" in coletor.url("dados", "Espírito Santo", 1)
