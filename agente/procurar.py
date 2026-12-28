"""Roda o agente e guarda as propostas; depois a pessoa decide.

  py -3 agente/procurar.py "vaga de entrada em dados ou backend"           # regra simples, sem IA
  py -3 agente/procurar.py "..." --ia                                      # Gemini (envia vagas públicas e habilidades)
  py -3 agente/procurar.py --decidir ID aprovada|recusada
"""
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

import agente
import modelos

AQUI = Path(__file__).parent
DADOS = AQUI / "dados"
PROPOSTAS = DADOS / "propostas.json"
SERVIDOR = AQUI.parent / "radar" / "mcp_mercado.py"


def ler():
    return json.loads(PROPOSTAS.read_text(encoding="utf-8")) if PROPOSTAS.exists() else {}


def salvar(propostas):
    DADOS.mkdir(exist_ok=True)
    PROPOSTAS.write_text(json.dumps(propostas, ensure_ascii=False, indent=1), encoding="utf-8")


def decidir(propostas, id_, status):
    if status not in ("aprovada", "recusada"):
        raise SystemExit("use aprovada ou recusada")
    achadas = [p for p in propostas.values() if p["id"] == id_]
    if len(achadas) != 1:
        raise SystemExit(f"{len(achadas)} propostas com esse id")
    achadas[0]["status"] = status


async def procurar(objetivo, modelo):
    from mcp import Client, StdioServerParameters
    perfil = json.loads((AQUI / "perfil.json").read_text(encoding="utf-8"))
    async with Client(StdioServerParameters(command=sys.executable, args=[str(SERVIDOR)])) as mcp:
        laco = asyncio.get_running_loop()

        async def chama(nome, args):
            r = await mcp.call_tool(nome, args)
            if r.is_error:
                raise ValueError("a ferramenta recusou o pedido")
            return r.structured_content["result"]

        usar = lambda nome, args: asyncio.run_coroutine_threadsafe(chama(nome, args), laco).result(60)  # noqa: E731
        return await asyncio.to_thread(agente.rodar, objetivo, perfil, modelo, usar)


if __name__ == "__main__":
    args = sys.argv[1:]
    propostas = ler()
    if args[:1] == ["--decidir"]:
        decidir(propostas, args[1], args[2])
        salvar(propostas)
        sys.exit()
    ia = "--ia" in args
    objetivo = next((a for a in args if a != "--ia"), "vaga de entrada em dados ou backend")
    usado = "ia" if ia else "regra"
    try:
        novas, registro = asyncio.run(procurar(objetivo, modelos.gemini if ia else modelos.regra))
    except* OSError as erro:
        if not ia:
            raise
        print(f"IA indisponível ({erro.exceptions[0]!r:.80}); usando a regra simples")
        usado = "regra (IA indisponível)"
        novas, registro = asyncio.run(procurar(objetivo, modelos.regra))
    for p in novas:  # não apaga decisão já tomada
        propostas.setdefault(f"{p['source']}:{p['id']}", p)
        print(f"- {p['titulo']} | {p['empresa']} | {p['local'] or p['modalidade']} | {p['publicado_em']}\n"
              f"  bate: {', '.join(p['bate'])} | falta: {', '.join(p['falta']) or '-'} | id {p['id']}")
    salvar(propostas)
    with open(DADOS / "registro.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": datetime.now().isoformat(timespec="seconds"), "modelo": usado,
                            "objetivo": objetivo, "passos": registro}, ensure_ascii=False) + "\n")
    print(f"{len(registro)} passos, {len(novas)} propostas")
