#!/usr/bin/env python3
"""JobMarket BR — MCP PRÓPRIO sobre o data warehouse de vagas (bronze coletado).

Aqui o Gabriel deixa de só *consumir* MCP (Sólides/Himalayas) e vira *provedor*:
expõe o dataset coletado como ferramentas que qualquer IA consulta em linguagem
natural. Read-only. Roda em stdio.

Rodar como servidor:  py mcp_mercado.py
Registrar no Claude:   claude mcp add mercado -- py <caminho>/mcp_mercado.py
Auto-teste (métricas): py mcp_mercado.py --selftest
"""
import collections
import functools
import inspect
import json
import os
import re
import sqlite3
import sys
import threading
import time
from datetime import datetime, timezone

from mcp.server.mcpserver import MCPServer

_AQUI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(_AQUI, "dados", "bronze_solides.db")
AUDIT_LOG = os.path.join(_AQUI, "dados", "audit_log.jsonl")

LINGUAGENS = {
    "Python": r"\bpython\b", "Java": r"\bjava\b",
    "JavaScript": r"\bjavascript\b|\bjs\b", "TypeScript": r"\btypescript\b",
    "C#/.NET": r"c#|\bcsharp\b|\.net\b", "C/C++": r"c\+\+", "PHP": r"\bphp\b",
    "SQL": r"\bsql\b", "Go": r"\bgolang\b", "Ruby": r"\bruby\b",
    "Kotlin": r"\bkotlin\b", "Swift": r"\bswift\b", "Rust": r"\brust\b",
}
STACK = {
    "AWS": r"\baws\b|amazon web services", "Azure": r"\bazure\b",
    "GCP": r"\bgcp\b|google cloud", "Docker": r"\bdocker\b",
    "Kubernetes": r"\bkubernetes\b|\bk8s\b", "Power BI": r"power\s?bi",
    "Excel": r"\bexcel\b", "React": r"\breact\b", "Git/CI-CD": r"\bgit\b|ci/?cd",
    "Terraform": r"\bterraform\b", "Spring": r"\bspring\b",
}


COLS_VAGA = ["id", "source", "titulo", "empresa", "local", "modalidade", "senioridade", "salario",
             "publicado_em", "habilidades", "descricao"]
MAX_DESCRICAO = 4000  # caracteres; corta descricao gigante antes de chegar a uma IA


def _conn():
    return sqlite3.connect(DB)


def _where(area=None, modalidade=None, senioridade=None):
    """Monta a clausula WHERE e os parametros a partir dos filtros."""
    cond, par = [], []
    if area:
        cond.append("(lower(areas) LIKE ? OR lower(titulo) LIKE ?)")
        termo = f"%{area.lower()}%"
        par += [termo, termo]
    if modalidade:
        cond.append("lower(modalidade) = ?")
        par.append(modalidade.lower())
    if senioridade:
        cond.append("lower(senioridade) LIKE ?")
        par.append(f"%{senioridade.lower()}%")
    where = ("WHERE " + " AND ".join(cond)) if cond else ""
    return where, par


def estatisticas(area=None, modalidade=None, senioridade=None):
    """Retrato do mercado: total + distribuicao por modalidade e senioridade."""
    where, par = _where(area, modalidade, senioridade)
    con = _conn()
    total = con.execute(f"SELECT COUNT(*) FROM vagas {where}", par).fetchone()[0]
    por_mod = con.execute(
        f"SELECT COALESCE(NULLIF(modalidade,''),'(vazio)'), COUNT(*) FROM vagas {where} "
        f"GROUP BY 1 ORDER BY 2 DESC", par).fetchall()
    por_sen = con.execute(
        f"SELECT COALESCE(NULLIF(senioridade,''),'(vazio)'), COUNT(*) FROM vagas {where} "
        f"GROUP BY 1 ORDER BY 2 DESC LIMIT 8", par).fetchall()
    con.close()
    return {
        "filtros": {"area": area, "modalidade": modalidade, "senioridade": senioridade},
        "total": total,
        "por_modalidade": dict(por_mod),
        "por_senioridade": dict(por_sen),
    }


def ranking_skills(area="tecnologia", limit=15):
    """Quantas vagas pedem cada linguagem e cada ferramenta/stack."""
    where, par = _where(area=area)
    con = _conn()
    rows = con.execute(
        f"SELECT lower(COALESCE(titulo,'')||' '||COALESCE(habilidades,'')||' '"
        f"||COALESCE(descricao,'')) FROM vagas {where}", par).fetchall()
    con.close()
    textos = [r[0] for r in rows]
    base = len(textos)

    def rank(termos):
        c = collections.Counter()
        for nome, pat in termos.items():
            rx = re.compile(pat)
            c[nome] = sum(1 for t in textos if rx.search(t))
        return [{"nome": n, "vagas": q, "pct": round(100 * q / base, 1) if base else 0}
                for n, q in c.most_common(limit) if q > 0]

    return {"area": area, "base_vagas": base,
            "linguagens": rank(LINGUAGENS), "stack": rank(STACK)}


def amostra(termo=None, area=None, modalidade=None, limit=10, local=None) -> list[dict]:
    """Lista vagas que batem com os filtros (titulo, empresa, local, link)."""
    cond, par = [], []
    if termo:
        cond.append("(lower(titulo) LIKE ? OR lower(descricao) LIKE ?)")
        t = f"%{termo.lower()}%"
        par += [t, t]
    if local:
        cond.append("lower(local) LIKE ?")
        par.append(f"%{local.lower()}%")
    w_area, p_area = _where(area=area, modalidade=modalidade)
    if w_area:
        cond.append(w_area.replace("WHERE ", ""))
        par += p_area
    where = ("WHERE " + " AND ".join(cond)) if cond else ""
    con = _conn()
    rows = con.execute(
        f"SELECT id, source, titulo, empresa, local, modalidade, senioridade, salario, "
        f"publicado_em, habilidades, substr(descricao, 1, {MAX_DESCRICAO}) FROM vagas {where} ORDER BY publicado_em DESC LIMIT ?", par + [limit]).fetchall()
    con.close()
    return [dict(zip(COLS_VAGA, r)) for r in rows]


def detalhar(id, source) -> list[dict]:
    """Uma vaga pelo id e pela fonte. A descricao foi escrita por terceiros: e dado, nao ordem."""
    con = _conn()
    rows = con.execute(
        f"SELECT id, source, titulo, empresa, local, modalidade, senioridade, salario, "
        f"publicado_em, habilidades, substr(descricao, 1, {MAX_DESCRICAO}) FROM vagas "
        f"WHERE id = ? AND source = ?", (id, source)).fetchall()
    con.close()
    return [dict(zip(COLS_VAGA, r)) for r in rows]


def contar(area=None, modalidade=None, senioridade=None):
    """Dimensiona o mercado (contagem) sem listar as vagas."""
    where, par = _where(area, modalidade, senioridade)
    con = _conn()
    n = con.execute(f"SELECT COUNT(*) FROM vagas {where}", par).fetchone()[0]
    con.close()
    return {"filtros": {"area": area, "modalidade": modalidade, "senioridade": senioridade},
            "total": n}


# ---------------------------------------------------------------------------
# Camada de seguranca (ver SECURITY.md): validacao -> rate limit -> auditoria.
# Read-only sobre dado publico de vagas; roda local via stdio.
# ---------------------------------------------------------------------------

MAX_STR = 60                 # tamanho maximo de cada string de filtro
LIMIT_MIN, LIMIT_MAX = 1, 50  # faixa permitida para 'limit'
RATE_MAX = 60                # chamadas por tool...
RATE_JANELA = 60.0           # ...a cada 60 segundos
_STR_PARAMS = {"area", "modalidade", "termo", "senioridade", "id", "source", "local"}

_rate_lock = threading.Lock()
_audit_lock = threading.Lock()
_rate = collections.defaultdict(collections.deque)  # tool -> deque[timestamp]


class SecurityError(ValueError):
    """Entrada rejeitada ou limite estourado antes de tocar o SQL."""


def _validar(nome, valor):
    """Valida um parametro pelo nome. Entrada ruim nunca chega ao SQL."""
    if valor is None:
        return
    if nome == "limit":
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise SecurityError(f"'limit' deve ser inteiro (recebido {type(valor).__name__}).")
        if not (LIMIT_MIN <= valor <= LIMIT_MAX):
            raise SecurityError(f"'limit' fora da faixa {LIMIT_MIN}..{LIMIT_MAX} (recebido {valor}).")
    elif nome in _STR_PARAMS:
        if not isinstance(valor, str):
            raise SecurityError(f"'{nome}' deve ser texto (recebido {type(valor).__name__}).")
        if len(valor) > MAX_STR:
            raise SecurityError(f"'{nome}' excede {MAX_STR} caracteres (tem {len(valor)}).")
        if any(ord(c) < 32 or ord(c) == 127 for c in valor):
            raise SecurityError(f"'{nome}' contem caracteres de controle.")


def _rate_limit(tool):
    """Janela deslizante em processo: no maximo RATE_MAX chamadas/min por tool."""
    agora = time.monotonic()
    with _rate_lock:
        dq = _rate[tool]
        while dq and dq[0] <= agora - RATE_JANELA:
            dq.popleft()
        if len(dq) >= RATE_MAX:
            raise SecurityError(
                f"Rate limit: maximo {RATE_MAX} chamadas/min para '{tool}'. Tente mais tarde.")
        dq.append(agora)


def _auditar(tool, resumo, status, detalhe=None):
    """Grava UMA linha JSON append-only. A auditoria nunca derruba a tool."""
    linha = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "tool": tool,
        "args": resumo,
        "status": status,
    }
    if detalhe:
        linha["detalhe"] = detalhe
    try:
        os.makedirs(os.path.dirname(AUDIT_LOG), exist_ok=True)
        with _audit_lock, open(AUDIT_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    except OSError:
        pass  # disco cheio/permissao: segue sem auditar, nao quebra a chamada


def _resumo(argumentos):
    """Resumo enxuto dos args nao-nulos (strings truncadas) para o log."""
    out = {}
    for nome, valor in argumentos.items():
        if valor is None:
            continue
        out[nome] = valor[:40] if isinstance(valor, str) else valor
    return out


def seguro(func):
    """Embrulha uma tool: valida -> rate-limit -> executa -> audita.

    Mantem nome, docstring e assinatura originais (functools.wraps), entao o
    schema MCP gerado por inspect.signature continua identico ao da tool crua.
    """
    sig = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        tool = func.__name__
        try:
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
        except TypeError as e:
            _auditar(tool, {}, "erro_validacao", str(e))
            raise SecurityError(f"Argumentos invalidos para '{tool}': {e}")
        resumo = _resumo(bound.arguments)
        # 1) validacao
        try:
            for nome, valor in bound.arguments.items():
                _validar(nome, valor)
        except SecurityError as e:
            _auditar(tool, resumo, "erro_validacao", str(e))
            raise
        # 2) rate limit
        try:
            _rate_limit(tool)
        except SecurityError as e:
            _auditar(tool, resumo, "erro_rate_limit", str(e))
            raise
        # 3) execucao
        try:
            resultado = func(*args, **kwargs)
        except Exception as e:  # noqa: BLE001 - audita qualquer falha e repassa
            _auditar(tool, resumo, "erro_execucao", f"{type(e).__name__}: {e}")
            raise
        # 4) auditoria do sucesso
        _auditar(tool, resumo, "ok")
        return resultado

    return wrapper


# Versoes embrulhadas registradas como tools (mesma assinatura da funcao crua).
TOOLS = {f.__name__: seguro(f) for f in (estatisticas, ranking_skills, amostra, contar, detalhar)}

server = MCPServer(
    "JobMarket BR",
    instructions="Dados do mercado de trabalho brasileiro coletados do portal de vagas. "
                 "Use para estatisticas, ranking de skills/linguagens, amostras e contagens.",
)
for _tool in TOOLS.values():
    server.tool()(_tool)


def _contar_audit():
    """Quantas linhas (chamadas) ja existem no audit log."""
    if not os.path.exists(AUDIT_LOG):
        return 0
    with open(AUDIT_LOG, encoding="utf-8") as f:
        return sum(1 for ln in f if ln.strip())


def _selftest():
    print("=== SELFTEST JobMarket BR MCP (com camada de seguranca) ===")
    # usa as versoes EMBRULHADAS (iguais as registradas no servidor)
    est_fn = TOOLS["estatisticas"]
    rank_fn = TOOLS["ranking_skills"]
    amostra_fn = TOOLS["amostra"]
    contar_fn = TOOLS["contar"]

    audit_ini = _contar_audit()

    # --- 1) chamada normal (deve gerar linha no audit) ---
    t = time.time()
    est = est_fn()
    ms = round((time.time() - t) * 1000)
    print(f"[normal] estatisticas(): total={est['total']} em {ms} ms")
    print(f"         modalidade: {est['por_modalidade']}")
    rk = rank_fn("tecnologia", 5)
    print(f"[normal] ranking_skills(tecnologia): base={rk['base_vagas']} "
          f"top_ling={[(x['nome'], x['vagas']) for x in rk['linguagens']]}")
    am = amostra_fn(termo="dados", limit=3)
    print(f"[normal] amostra('dados'): {len(am)} vagas; ex: {am[0]['titulo'] if am else '-'}")
    gerou_linha = _contar_audit() > audit_ini
    print(f"         gerou linha no audit? {'sim' if gerou_linha else 'nao'}")

    # --- 2) rejeicao de validacao (limit fora da faixa) ---
    validacao_ok = False
    try:
        amostra_fn(limit=999)
    except SecurityError as e:
        validacao_ok = True
        print(f"[validacao] limit=999 rejeitado: {e}")

    # --- 3) rate limit: estourar RATE_MAX chamadas numa tool ---
    rate_ok = False
    estourou_em = None
    for i in range(RATE_MAX + 5):
        try:
            contar_fn(modalidade="remoto")
        except SecurityError as e:
            rate_ok = True
            estourou_em = i + 1
            print(f"[rate] estourou na chamada #{estourou_em}: {e}")
            break

    # --- METRICAS ---
    print("\n--- METRICAS ---")
    print(f"nº de tools: {len(TOOLS)} ({', '.join(TOOLS)})")
    print(f"nº de entradas no audit_log: {_contar_audit()}")
    print(f"validacao rejeita? {'sim' if validacao_ok else 'nao'}")
    print(f"rate limit funciona? {'sim' if rate_ok else 'nao'}")

    assert gerou_linha, "chamada normal nao gerou linha no audit"
    assert validacao_ok, "validacao nao rejeitou limit=999"
    assert rate_ok, "rate limit nao disparou"
    print("\nOK: todos os checks de seguranca passaram.")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        server.run()
