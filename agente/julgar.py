"""Gabarito: a pessoa julga 50 vagas (serve / não serve) e isso vira a régua para comparar regra e IA.

  py -3 agente/julgar.py                      # sorteia as vagas e gera dados/julgar.html
  py -3 agente/julgar.py --registrar "VAGAS 1s 2n ..."   # guarda o que a página copiou

A página não mostra a nota da regra, para não influenciar o julgamento.
"""
import csv
import json
import random
import re
import sys
from pathlib import Path

import agente

AQUI = Path(__file__).parent
DADOS = AQUI / "dados"
GRUPOS = {"forte": 20, "entrada": 15, "duvida": 15}


def sortear(vagas, perfil, semente=28):
    """Três grupos, para o gabarito não ter só vaga que a regra já aprova."""
    vistas, pontuadas = set(), []
    for v in vagas:
        chave = (agente.simples(v["titulo"]), agente.simples(v["empresa"]))
        if chave in vistas or agente.serve(v, perfil):
            continue
        vistas.add(chave)
        texto = f"{v['titulo']} {v.get('habilidades') or ''} {v.get('descricao') or ''}"
        bate = sum(agente.cita(texto, h) for h in perfil["habilidades"])
        entrada = any(agente.cita(f"{v['titulo']} {v.get('senioridade') or ''}", n) for n in perfil["nivel"])
        if bate:
            pontuadas.append((entrada, bate, v))
    pontuadas.sort(key=lambda x: x[:2], reverse=True)
    sorte = random.Random(semente)
    fortes, resto = pontuadas[:GRUPOS["forte"]], pontuadas[GRUPOS["forte"]:]
    entrada = [x for x in resto if x[0]]
    duvida = [x for x in resto if not x[0] and x[1] >= 2]
    escolhidas = [(g, x[2]) for g, xs in (("forte", fortes),
                                          ("entrada", sorte.sample(entrada, min(GRUPOS["entrada"], len(entrada)))),
                                          ("duvida", sorte.sample(duvida, min(GRUPOS["duvida"], len(duvida))))) for x in xs]
    sorte.shuffle(escolhidas)
    return [{**v, "n": i, "grupo": g} for i, (g, v) in enumerate(escolhidas, 1)]


def pagina(lista):
    campos = ("n", "titulo", "empresa", "local", "modalidade", "salario", "publicado_em")
    dados = [{**{c: v.get(c) or "" for c in campos}, "texto": re.sub(r"\s+", " ", v.get("descricao") or "")[:1500]} for v in lista]
    molde = (AQUI / "julgar.html").read_text(encoding="utf-8")
    return molde.replace("/*DADOS*/[]", json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c"))


def interpretar(texto, total):
    votos = {int(n): v for n, v in re.findall(r"\b(\d+)([sn])\b", texto.lower())}
    if not votos or not set(votos) <= set(range(1, total + 1)):
        raise ValueError("resultado não combina com a lista")
    return votos


if __name__ == "__main__":
    lista_json = DADOS / "julgar.json"
    if sys.argv[1:2] == ["--registrar"]:
        lista = json.loads(lista_json.read_text(encoding="utf-8"))
        votos = interpretar(sys.argv[2], len(lista))
        with open(DADOS / "gabarito.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "source", "titulo", "grupo", "serve"])
            w.writerows([v["id"], v["source"], v["titulo"], v["grupo"], votos[v["n"]]] for v in lista if v["n"] in votos)
        for g in GRUPOS:
            do_grupo = [votos[v["n"]] for v in lista if v["grupo"] == g and v["n"] in votos]
            print(f"{g}: {do_grupo.count('s')} de {len(do_grupo)} servem")
        sys.exit()
    if lista_json.exists():
        sys.exit("já existe uma lista; apague dados/julgar.json para sortear outra")
    sys.path.insert(0, str(AQUI.parent / "radar"))
    import mcp_mercado
    con = mcp_mercado._conn()
    vagas = [dict(zip(mcp_mercado.COLS_VAGA, r)) for r in con.execute(
        "SELECT id,source,titulo,empresa,local,modalidade,senioridade,salario,publicado_em,habilidades,substr(descricao,1,4000) "
        "FROM vagas WHERE publicado_em >= date('now','-120 day') ORDER BY id, source")]
    lista = sortear(vagas, json.loads((AQUI / "perfil.json").read_text(encoding="utf-8")))
    DADOS.mkdir(exist_ok=True)
    lista_json.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    (DADOS / "julgar.html").write_text(pagina(lista), encoding="utf-8")
    print(len(lista), "vagas em", DADOS / "julgar.html")
