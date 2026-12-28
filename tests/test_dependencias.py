"""Testes da checagem de bibliotecas (sem rede)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "seguranca"))
import dependencias as d  # noqa: E402

P = ("Maven", "a:b", "1.0")
ALTA = {"database_specific": {"severity": "HIGH"}}


def test_le_gradle_e_pip():
    assert d.do_gradle("# nota\na:b:1.0=runtimeClasspath\nempty=x\n") == {P}
    assert d.do_pip("# nota\nmcp==2.4.1  # fixa\n\n") == {("PyPI", "mcp", "2.4.1")}


def test_grave_barra_e_moderada_so_avisa():
    media = {"database_specific": {"severity": "MODERATE"}}
    assert d.barradas([(P, "A"), (P, "M")], {"A": ALTA, "M": media}, {}, "2026-12-28") == [(P, "A")]


def test_sem_gravidade_conhecida_barra():
    assert d.barradas([(P, "A")], {"A": {}}, {}, "2026-12-28") == [(P, "A")]


@pytest.mark.parametrize("ate, barra", [("2027-01-31", False), ("2026-12-28", False), ("2026-12-27", True)])
def test_aceite_tem_prazo(ate, barra):
    aceitas = {"A": {"motivo": "x", "ate": ate}}
    assert bool(d.barradas([(P, "A")], {"A": ALTA}, aceitas, "2026-12-28")) is barra


def test_consulta_segue_as_paginas(monkeypatch):
    respostas = [{"results": [{"vulns": [{"id": "A"}], "next_page_token": "t"}]}, {"results": [{"vulns": [{"id": "B"}]}]}]
    monkeypatch.setattr(d, "pede", lambda *a: respostas.pop(0))
    assert d.consulta({P}) == [(P, "A"), (P, "B")]


def test_api_fora_do_ar_nao_vira_aprovado(monkeypatch):
    def cai(*a):
        raise OSError("sem rede")
    monkeypatch.setattr(d, "pede", cai)
    with pytest.raises(OSError):
        d.consulta({P})
