#!/usr/bin/env python3
"""DadoPublico BR — MCP PRÓPRIO que embrulha APIs públicas brasileiras.

Segundo servidor MCP do JobQuery. Enquanto o mcp_mercado.py expõe o dataset de
vagas coletado, aqui o Gabriel enriquece esse dado de vaga com *dado macro*
(câmbio, inflação, juros, renda por UF) vindo direto de fontes oficiais.

Tudo é DADO PÚBLICO, sem login e sem dado pessoal (compliance/LGPD): BCB (SGS) e
IBGE (Agregados v3). Toda resposta carrega o campo `fonte` para atribuição.

Só stdlib (urllib + json) — SEM dependência nova. Read-only. Roda em stdio.

Rodar como servidor:  py mcp_dado_publico.py
Registrar no Claude:   claude mcp add dado-publico -- py <caminho>/mcp_dado_publico.py
Auto-teste (1 chamada real ao BCB):  py mcp_dado_publico.py --selftest
"""
import datetime
import json
import sys
import urllib.error
import urllib.request

from mcp.server.mcpserver import MCPServer

TIMEOUT = 15  # segundos: APIs públicas às vezes demoram, mas não deixamos pendurar
UA = "JobQuery-DadoPublico/1.0 (MCP; dado publico BCB/IBGE)"

# BCB SGS — Sistema Gerenciador de Séries Temporais
BCB_BASE = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
FONTE_BCB = "Banco Central do Brasil (SGS, série {codigo})"

# IBGE Agregados v3 — tabela 7395, variável 4196 (rendimento médio real per capita)
IBGE_RENDA = ("https://servicodados.ibge.gov.br/api/v3/agregados/7395/periodos/"
              "{ano}/variaveis/4196?localidades=N3[all]")
FONTE_IBGE = "IBGE – PNAD Contínua"


def _get_json(url):
    """Baixa uma URL e devolve o JSON. Erro de rede vira mensagem clara."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # 304 marcado: o edge-cache do BCB às vezes devolve "Not Modified" sem
        # corpo para /ultimos/N de certas séries (ex.: 432). Sinalizamos para
        # quem chama cair no fallback por intervalo de datas.
        if e.code == 304:
            return {"__erro__": "HTTP 304 (sem corpo) ao consultar " + url,
                    "__http__": 304}
        return {"__erro__": f"HTTP {e.code} ao consultar {url}"}
    except urllib.error.URLError as e:
        return {"__erro__": f"rede indisponível ({e.reason}) ao consultar {url}"}
    except TimeoutError:
        return {"__erro__": f"timeout de {TIMEOUT}s ao consultar {url}"}
    except Exception as e:  # noqa: BLE001 — qualquer outra falha também vira mensagem
        return {"__erro__": f"falha ao consultar {url}: {e}"}


def _url_sgs(codigo, data_inicial, data_final):
    """Monta a URL da série SGS.

    Sem datas -> /ultimos/1 (último valor disponível).
    Com datas -> filtro por intervalo dd/MM/aaaa (obrigatório p/ séries diárias
    desde 26/03/2025; janela máx. de 10 anos pela regra do BCB).
    """
    base = BCB_BASE.format(codigo=codigo)
    if not data_inicial and not data_final:
        return f"{base}/ultimos/1?formato=json"
    url = f"{base}?formato=json"
    if data_inicial:
        url += f"&dataInicial={data_inicial}"
    if data_final:
        url += f"&dataFinal={data_final}"
    return url


def _serie_sgs(codigo, data_inicial, data_final):
    """Consulta genérica a uma série SGS do BCB. Sempre devolve `fonte`."""
    fonte = FONTE_BCB.format(codigo=codigo)
    sem_datas = not data_inicial and not data_final
    url = _url_sgs(codigo, data_inicial, data_final)
    dados = _get_json(url)
    # Fallback: /ultimos/1 devolveu 304 sem corpo -> pega o último ~400 dias via
    # intervalo de datas (forma que o servidor serve com 200) e usa o último valor.
    if sem_datas and isinstance(dados, dict) and dados.get("__http__") == 304:
        hoje = datetime.date.today()
        ini = (hoje - datetime.timedelta(days=400)).strftime("%d/%m/%Y")
        fim = hoje.strftime("%d/%m/%Y")
        dados = _get_json(_url_sgs(codigo, ini, fim))
    if isinstance(dados, dict) and "__erro__" in dados:
        return {"erro": dados["__erro__"], "fonte": fonte}
    if not isinstance(dados, list) or not dados:
        return {"erro": "nenhum dado retornado (verifique o intervalo de datas)",
                "fonte": fonte}
    # Sem datas pedimos só o último; devolvemos um registro limpo.
    if sem_datas:
        ult = dados[-1]
        return {"data": ult.get("data"), "valor": ult.get("valor"), "fonte": fonte}
    # Com intervalo devolvemos a série inteira + o último valor por conveniência.
    return {
        "serie": [{"data": d.get("data"), "valor": d.get("valor")} for d in dados],
        "qtd": len(dados),
        "ultimo": {"data": dados[-1].get("data"), "valor": dados[-1].get("valor")},
        "fonte": fonte,
    }


def cotacao_dolar(data_inicial=None, data_final=None):
    """Dólar PTAX venda (BCB SGS série 1, diário).

    Sem datas -> último valor. Com datas (dd/MM/aaaa) -> série no intervalo.
    """
    return _serie_sgs(1, data_inicial, data_final)


def inflacao_ipca(data_inicial=None, data_final=None):
    """IPCA — variação mensal em % (BCB SGS série 433).

    Sem datas -> último valor. Com datas (dd/MM/aaaa) -> série no intervalo.
    """
    return _serie_sgs(433, data_inicial, data_final)


def selic(data_inicial=None, data_final=None):
    """Meta Selic definida pelo Copom em % a.a. (BCB SGS série 432).

    Sem datas -> último valor. Com datas (dd/MM/aaaa) -> série no intervalo.
    """
    return _serie_sgs(432, data_inicial, data_final)


def renda_media_por_uf(ano=2024):
    """Rendimento médio mensal real domiciliar per capita por UF.

    Fonte: IBGE Agregados v3, tabela 7395 / variável 4196, nível N3 (UF).
    Retorna lista {uf, valor} + fonte.
    """
    url = IBGE_RENDA.format(ano=ano)
    dados = _get_json(url)
    if isinstance(dados, dict) and "__erro__" in dados:
        return {"erro": dados["__erro__"], "fonte": FONTE_IBGE, "ano": ano}
    # Parse do JSON aninhado do IBGE: dados[0].resultados[].series[].{localidade, serie}
    # NOTA: o parse fino assume o formato padrão da v3. Se o IBGE mudar a
    # estrutura, cai no fallback abaixo e devolve o bruto resumido (parse fino
    # fica pra depois).
    try:
        valores = []
        resultados = dados[0]["resultados"]
        for res in resultados:
            for s in res["series"]:
                uf = s["localidade"]["nome"]
                # `serie` é um dict {ano: valor}; pegamos o valor do ano pedido
                serie = s["serie"]
                valor = serie.get(str(ano)) or next(iter(serie.values()), None)
                valores.append({"uf": uf, "valor": valor})
        # _num(None) == 0.0, entao UF sem valor vai pro fim com reverse=True
        valores.sort(key=lambda x: _num(x["valor"]), reverse=True)
        return {"ano": ano, "unidade": "R$ por mês (per capita)",
                "renda_por_uf": valores, "fonte": FONTE_IBGE}
    except (KeyError, IndexError, TypeError):
        # Fallback: devolve um resumo do bruto pra não quebrar quem consome.
        bruto = dados[0] if isinstance(dados, list) and dados else dados
        return {"ano": ano, "aviso": "parse fino falhou; retornando bruto resumido",
                "bruto": bruto, "fonte": FONTE_IBGE}


def _num(v):
    """Converte '1234.5' ou '1.234,5' em float pra ordenar; '...' / '-' -> 0."""
    try:
        return float(str(v).replace(".", "").replace(",", ".")) if ("," in str(v)) \
            else float(v)
    except (TypeError, ValueError):
        return 0.0


server = MCPServer(
    "DadoPublico BR",
    instructions="Dado macroeconômico público brasileiro (dado público, sem login): "
                 "câmbio (dólar PTAX), inflação (IPCA), juros (Selic) do Banco Central "
                 "e renda média por UF do IBGE. Use para enriquecer análise de vagas "
                 "com contexto macro. Toda resposta traz o campo 'fonte' (atribuição).",
)
server.tool()(cotacao_dolar)
server.tool()(inflacao_ipca)
server.tool()(selic)
server.tool()(renda_media_por_uf)


def _selftest():
    print("=== SELFTEST DadoPublico BR MCP ===")
    try:
        dol = cotacao_dolar()
        if "erro" in dol:
            print(f"cotacao_dolar(): {dol['erro']}")
            print("rede indisponível no teste")
        else:
            print(f"cotacao_dolar(): data={dol.get('data')} "
                  f"valor={dol.get('valor')} | fonte: {dol.get('fonte')}")
    except Exception as e:  # noqa: BLE001 — selftest nunca deve quebrar
        print(f"cotacao_dolar() estourou: {e}")
        print("rede indisponível no teste")

    try:
        ipca = inflacao_ipca()
        if "erro" in ipca:
            print(f"inflacao_ipca(): {ipca['erro']}")
        else:
            print(f"inflacao_ipca(): data={ipca.get('data')} "
                  f"valor={ipca.get('valor')} | fonte: {ipca.get('fonte')}")
    except Exception as e:  # noqa: BLE001
        print(f"inflacao_ipca() estourou: {e}")

    print("tools expostas: cotacao_dolar, inflacao_ipca, selic, renda_media_por_uf")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        server.run()
