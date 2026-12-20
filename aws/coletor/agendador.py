"""Lambda agendada (EventBridge, 1x por dia): põe uma mensagem na fila SQS para cada (termo, estado)."""
import json
import os

TERMOS_PADRAO = ["analista", "assistente", "auxiliar", "vendedor", "atendente", "estagio",
                 "desenvolvedor", "dados", "logistica", "administrativo"]


def mensagens(termos, estados):
    """Monta o corpo de cada mensagem. Função pura: é ela que o teste cobre."""
    return [json.dumps({"termo": t, "estado": e}, ensure_ascii=False) for e in estados for t in termos]


def handler(event, context):
    import boto3  # importado aqui para os testes rodarem sem boto3

    termos = [t for t in os.environ.get("TERMOS", "").split(",") if t] or TERMOS_PADRAO
    estados = [e for e in os.environ["ESTADOS"].split(",") if e]
    sqs = boto3.client("sqs")
    corpos = mensagens(termos, estados)
    for i in range(0, len(corpos), 10):  # SQS aceita até 10 mensagens por envio
        lote = [{"Id": str(j), "MessageBody": c} for j, c in enumerate(corpos[i:i + 10])]
        sqs.send_message_batch(QueueUrl=os.environ["QUEUE_URL"], Entries=lote)
    return {"enfileiradas": len(corpos)}
