"""Gera o workflow, liga as credenciais que já estão no n8n (pelo tipo) e reinstala ativo.

Uso: py instalar_no_n8n.py   (com o container n8n-vagas rodando)
"""
import json
import os
import subprocess
import uuid
from pathlib import Path

PASTA = Path(__file__).parent
CONTAINER = "n8n-vagas"
ID_WORKFLOW = "tFtp2691Cd2owFwp"
CREDENCIAL_POR_NO = {"emailReadImap": "imap", "httpRequest": "httpHeaderAuth"}
ENV = {**os.environ, "MSYS_NO_PATHCONV": "1"}  # Git Bash não pode trocar /files por C:/...


def n8n(*args: str) -> str:
    return subprocess.run(["docker", "exec", CONTAINER, "n8n", *args], capture_output=True, text=True,
                          encoding="utf-8", env=ENV).stdout


def credenciais() -> dict:
    """{tipo: {id, name}} sem exportar senha (o export sem --decrypted vem criptografado)."""
    n8n("export:credentials", "--all", "--output=/tmp/c.json")
    bruto = subprocess.run(["docker", "exec", CONTAINER, "sh", "-c", "cat /tmp/c.json; rm /tmp/c.json"],
                           capture_output=True, text=True, encoding="utf-8", env=ENV).stdout
    return {c["type"]: {"id": c["id"], "name": c["name"]} for c in json.loads(bruto)}


def main() -> None:
    subprocess.run(["py", str(PASTA / "gerar_workflow.py")], check=True)
    w = json.loads((PASTA / "workflow_vagas.json").read_text(encoding="utf-8"))
    creds = credenciais()
    w.update(id=ID_WORKFLOW, versionId=str(uuid.uuid4()))
    for no in w["nodes"]:
        no["id"] = no["name"]
        tipo = CREDENCIAL_POR_NO.get(no["type"].split(".")[-1])
        if tipo in creds:
            no["credentials"] = {tipo: creds[tipo]}
    temp = PASTA / "dados" / "_instalar.json"
    temp.write_text(json.dumps(w, ensure_ascii=False), encoding="utf-8")
    print(n8n("import:workflow", f"--input=/files/{temp.name}").strip().splitlines()[-1])
    temp.unlink()
    n8n("update:workflow", f"--id={ID_WORKFLOW}", "--active=true")
    subprocess.run(["docker", "restart", CONTAINER], capture_output=True, check=True)
    print("Workflow ativo. Acompanhe em http://localhost:5678")


if __name__ == "__main__":
    main()
