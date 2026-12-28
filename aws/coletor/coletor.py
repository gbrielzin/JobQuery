"""Lambda consumidora da fila SQS: busca as páginas de um (termo, estado) na Gupy e grava o JSON cru no S3 (bronze).

Mesmas regras do coletor local: pausa de 2 s entre pedidos e parada depois de erros seguidos.
Se der erro, a mensagem volta para a fila; depois de 3 tentativas vai para a DLQ.
"""
import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

PORTAL = "https://portal.gupy.io/job-search/term={termo}&state={estado}&page={pagina}"
PAUSA_S = 2
DIAS_GUARDADA = 180  # depois disso o DynamoDB apaga a marca sozinho (TTL)
NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S)


def url(termo, estado, pagina):
    q = urllib.parse.quote
    return PORTAL.format(termo=q(termo), estado=q(estado), pagina=pagina)


def extrai_vagas(html):
    """Lê o JSON que a página entrega pronto (__NEXT_DATA__). Devolve (vagas, total)."""
    m = NEXT_DATA.search(html)
    if not m:
        raise ValueError("página sem __NEXT_DATA__ (o portal mudou?)")
    lista = json.loads(m.group(1))["props"]["pageProps"]["initialJobList"]
    return lista.get("data") or [], (lista.get("pagination") or {}).get("total", 0)


def chave_s3(estado, termo, dia):
    """bronze/estado=X/dia=AAAA-MM-DD/termo.json: particionado por estado e dia (pronto para o Athena)."""
    limpo = re.sub(r"[^a-z0-9]+", "-", termo.lower()).strip("-") or "termo"
    return f"bronze/estado={estado}/dia={dia}/{limpo}.json"


def busca(termo, estado, max_paginas):
    vagas = []
    for pagina in range(1, max_paginas + 1):
        req = urllib.request.Request(url(termo, estado, pagina), headers={"User-Agent": "jobquery-coletor/1.0"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8")
        dados, total = extrai_vagas(html)
        vagas.extend(dados)
        if not dados or len(vagas) >= total:
            break
        time.sleep(PAUSA_S)
    return vagas


def marca_vistas(tabela, vagas, agora):
    """Diz quantas vagas são novas, mudadas ou iguais. A condição é conferida pelo próprio DynamoDB, então
    dois coletores com a mesma vaga ao mesmo tempo contam uma vez só."""
    conta = {"novas": 0, "mudadas": 0, "iguais": 0}
    for v in vagas:
        hash_ = hashlib.sha256((v.get("description") or "").encode("utf-8")).hexdigest()
        try:
            antes = tabela.update_item(
                Key={"id": str(v["id"])},
                UpdateExpression="SET #h = :h, vista_em = :a, expira = :e, primeira_vez = if_not_exists(primeira_vez, :a)",
                ConditionExpression="attribute_not_exists(id) OR #h <> :h",
                ExpressionAttributeNames={"#h": "hash"},
                ExpressionAttributeValues={":h": hash_, ":a": agora.isoformat(),
                                           ":e": int(agora.timestamp()) + DIAS_GUARDADA * 86400},
                ReturnValues="ALL_OLD").get("Attributes")
            conta["mudadas" if antes else "novas"] += 1
        except tabela.meta.client.exceptions.ConditionalCheckFailedException:
            conta["iguais"] += 1
    return conta


def handler(event, context):
    import boto3

    s3 = boto3.client("s3")
    tabela = boto3.resource("dynamodb").Table(os.environ["TABELA_VISTAS"])
    dia = datetime.now(timezone.utc).date().isoformat()
    for registro in event["Records"]:  # BatchSize 1 no template: uma busca por invocação
        msg = json.loads(registro["body"])
        vagas = busca(msg["termo"], msg["estado"], int(os.environ.get("MAX_PAGINAS", "9")))
        s3.put_object(Bucket=os.environ["BUCKET"], Key=chave_s3(msg["estado"], msg["termo"], dia),
                      Body=json.dumps(vagas, ensure_ascii=False).encode("utf-8"),
                      ContentType="application/json")
        # só marca depois de gravar no S3: se a gravação falhar, a nova tentativa ainda vê a vaga como nova
        conta = marca_vistas(tabela, vagas, datetime.now(timezone.utc))
        print(json.dumps({"termo": msg["termo"], "estado": msg["estado"], "vagas": len(vagas), **conta}, ensure_ascii=False))
    return {"ok": True}
