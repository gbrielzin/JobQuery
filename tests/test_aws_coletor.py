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


def test_vistas_no_dynamodb_de_verdade():
    """Roda com: docker run -p 8000:8000 amazon/dynamodb-local  e  JOBQUERY_DYNAMO=http://localhost:8000"""
    import os
    import uuid
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime, timezone

    import pytest
    if not os.environ.get("JOBQUERY_DYNAMO"):
        pytest.skip("sem DynamoDB local")
    import boto3
    # credencial de mentira: o DynamoDB local exige o campo, mas não confere
    db = boto3.resource("dynamodb", endpoint_url=os.environ["JOBQUERY_DYNAMO"], region_name="sa-east-1",
                        aws_access_key_id="local", aws_secret_access_key="local")
    t = db.create_table(TableName=f"t-{uuid.uuid4().hex}", BillingMode="PAY_PER_REQUEST",
                        KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
                        AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}])
    t.wait_until_exists()
    agora = datetime.now(timezone.utc)
    vagas = [{"id": i, "description": f"texto {i}"} for i in range(50)]
    # dois coletores com as mesmas vagas ao mesmo tempo: cada vaga é nova uma vez só
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.map(lambda _: coletor.marca_vistas(t, vagas, agora), range(2))
    assert a["novas"] + b["novas"] == 50 and a["iguais"] + b["iguais"] == 50
    vagas[0] = {"id": 0, "description": "texto novo"}
    assert coletor.marca_vistas(t, vagas, agora) == {"novas": 0, "mudadas": 1, "iguais": 49}
    item = t.get_item(Key={"id": "0"})["Item"]
    assert item["expira"] > agora.timestamp() and item["primeira_vez"] == agora.isoformat()
    t.delete()
