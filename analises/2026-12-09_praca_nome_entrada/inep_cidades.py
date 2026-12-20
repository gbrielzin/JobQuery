"""Formandos presenciais 2024 por MUNICÍPIO (Adm, Adm amplo, TI), anexo II do INEP. Adaptado de onde-estudar/scripts/inep_ead_stream.py. Uso: py -3 -I inep_cidades.py <anexo_II.xlsx> <saida.csv>
Uso: python -I inep_ead_stream.py <anexo_III.xlsx> <saida.csv>"""
import sys, zipfile, re, collections, html
sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(sys.argv[1])
ss = []
with z.open("xl/sharedStrings.xml") as f:
    buf = b""
    while True:
        b = f.read(1 << 22)
        if not b: break
        buf += b
        parts = buf.split(b"</si>"); buf = parts.pop()
        for p in parts:
            ss.append(html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", p.decode("utf-8", "ignore")))))
sheet = [n for n in z.namelist() if n.startswith("xl/worksheets/sheet")][0]
cell = re.compile(r'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(?:<f>[^<]*</f>)?(?:<v>([^<]*)</v>|<is><t[^>]*>([^<]*)</t></is>)?</c>)')
def colnum(s):
    n = 0
    for ch in s: n = n * 26 + ord(ch) - 64
    return n - 1
ADM = re.compile(r"^administração", re.I)
ADM2 = re.compile(r"^administração|^gestão (de negócios|pública|de pessoas|financeira|comercial|estratégica|da produção|da qualidade|de serviços|da informação)|^logística|^processos gerenciais|^secretariado", re.I)
TI = re.compile(r"computa|sistemas de informa|sistemas para internet|redes de computadores|tecnologia da informação|engenharia de software|ciência de dados|segurança da informação|jogos digitais|banco de dados", re.I)
ALVO = {("São Paulo","São Paulo"),("Belo Horizonte","Minas Gerais"),("Rio de Janeiro","Rio de Janeiro"),("Niterói","Rio de Janeiro"),("Curitiba","Paraná"),("Porto Alegre","Rio Grande do Sul"),("Florianópolis","Santa Catarina"),("Sorocaba","São Paulo"),("Osasco","São Paulo")}
cols = None; tot = collections.Counter(); nrows = 0
with z.open(sheet) as f:
    buf = b""
    while True:
        b = f.read(1 << 24)
        if not b and not buf: break
        buf += b
        parts = buf.split(b"</row>")
        buf = parts.pop() if b else b""
        for p in parts:
            vals = {}
            for m in cell.finditer(p.decode("utf-8", "ignore")):
                ci, attrs, v, inl = colnum(m.group(1)), m.group(2), m.group(3), m.group(4)
                if inl is not None: vals[ci] = html.unescape(inl)
                elif v is not None: vals[ci] = ss[int(v)] if 't="s"' in attrs else v
            if cols is None:
                if "CONCLT" in vals.values():
                    cols = {v: k for k, v in vals.items()}
                continue
            nrows += 1
            mun = str(vals.get(cols["NO_MUNICIPIO"], "")).strip(); cine = str(vals.get(cols["NO_CINE_ROTULO"], ""))
            uf = str(vals.get(cols["NO_UF"], "")).strip()
            if not mun or not cine or (mun, uf) not in ALVO: continue
            try: c = int(float(str(vals.get(cols["CONCLT"], "0")).replace(".", "") or 0))
            except: c = 0
            if ADM.search(cine): tot[(mun, "ADM")] += c
            if ADM2.search(cine): tot[(mun, "ADM_amplo")] += c
            if TI.search(cine): tot[(mun, "TI")] += c
        if not b: break
print("linhas lidas:", nrows)
with open(sys.argv[2], "w", encoding="utf-8") as o:
    o.write("uf,area,concluintes_presenciais_2024\n")
    for (uf, a), v in sorted(tot.items()): o.write(f"{uf},{a},{v}\n"); print(uf, a, v)
