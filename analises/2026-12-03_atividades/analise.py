"""Análise por ATIVIDADE (não por ferramenta) das vagas em que o Gabriel se candidatou (03/12/2026).
Fonte: links da Gupy na aba Candidaturas de Carreira/Vagas/candidaturas.xlsx -> página da vaga (__NEXT_DATA__).
Saída: atividades_vagas.xlsx (Vagas, Atividades, Ferramentas, Resumo_Atividade, Resumo_Ferramenta).
Uso: python analise.py   (reprodutível, D14)"""
import html, json, re, sys, time, random, urllib.request, collections
import openpyxl
sys.stdout.reconfigure(encoding="utf-8")
PLAN = r"C:\Users\WIN\Desktop\Gabriel_SA\Carreira\Vagas\candidaturas.xlsx"

# Categoria de atividade -> (palavras-chave, prova dele na ficha | "" = lacuna)
CAT = {
 "Extrair, cruzar e validar dados (SQL)": (r"\bsql\b|consulta|extrair|cruzar|validar (os )?dados|base de dados|query|tratar (os )?dados|data mart|modelag",
   "ENEM GI: SQL em SQLite/SQL Server/Snowflake, conferência de volume e órfãos antes de publicar 4 indicadores"),
 "Relatórios, painéis e indicadores": (r"relat[óo]rio|visualiza|dashboard|painel|pain[ée]is|indicador|\bkpi|power ?bi|report|acompanhar (os )?resultados|m[ée]tric",
   "Power BI (PIB Global, monitor OLX); meta mensal da expedição na planilha do líder (Focus)"),
 "Investigar desvio, divergência e causa raiz": (r"diverg[êe]n|desvio|causa raiz|inconsist[êe]n|auditar|auditoria|anomal|fraude|acuracidade|identificar (gaps|falhas|erros)",
   "Focus: divergência sistema × físico no SAP (última movimentação → endereço → etiqueta), corrigia na origem"),
 "Automatizar rotina e processo": (r"automat|script|\brpa\b|n8n|otimiz|ganho de efici|melhoria de processo",
   "Automação n8n + Gemini (e-mail → planilha); scripts Python/Bash/PowerShell; teste no CI"),
 "IA aplicada (LLM, agentes, prompt)": (r"intelig[êe]ncia artificial|\bia\b|\bllm|agente|prompt|\brag\b|genai|ia generativa|machine learning",
   "n8n + Gemini com saída estruturada; Claude Code + MCP no dia a dia (RAG = lacuna J4)"),
 "Integrar sistemas e APIs": (r"\bapi|integra[çc]|webhook|erp|parametriz|configura[çc][ãa]o do sistema",
   "API FastAPI do ENEM GI; n8n com IMAP e REST (webhook = lacuna)"),
 "Operação logística (receber, conferir, estocar, expedir)": (r"receb|confer[êe]n|conferir|estoque|invent[áa]rio|expedi|armazen|separa[çc]|endere[çc]a|transportad|frete|picking|reposi|montagem de caixa|organiza[çc][ãa]o do setor|ronda|log[íi]stic|seguran[çc]a operacional|preven[çc][ãa]o de acidentes",
   "Focus: recebimento de carretas, conferência, endereçamento, separação, ~40 gaiolas/dia"),
 "Atender, treinar e dar suporte (usuário/cliente)": (r"atend|suporte|treina|cliente|chamado|onboarding|implanta|orientar|d[úu]vida",
   "Treinou colega no SAP; atendimento em inglês (Café Arrumado, casamento 200+); 4 usuários no app"),
 "Negociar, comprar e vender": (r"negoci|compra|fornecedor|cota[çc]|prospec|vend|comercial|saving|lead|marketing|campanha",
   "Revenda de iPhone: comprou por R$ 1.100 e vendeu por R$ 1.400"),
 "Controle administrativo e planilhas": (r"planilha|lan[çc]amento|cadastr|registr|crm|manter (os )?registros|organiza|document|nota fiscal|financeir|controle|excel|arquivo|agenda",
   "Excel avançado, tabela dinâmica alimentada pelo SAP, Power Query (600 mil+ linhas)"),
 "Coordenar equipe e padronizar processo": (r"liderar|coordenar|supervisionar|gerir (a )?equipe|fazer cumprir|padroniz|treinamento da equipe",
   "Coordenou até 6 terceirizados; método de localização repassado à equipe"),
 "Infra, deploy e segurança": (r"deploy|ci/cd|docker|estabilidade|disponibilidade|cloud|nuvem|\baws\b|azure|seguran[çc]a da informa|ciberseg|lgpd|kubernetes|linux",
   "GitHub Actions (CI), Docker no n8n, conceitos AWS (segurança = lacuna J4)"),
 "Suporte técnico de TI (instalar, configurar)": (r"instal|configur|e-mail|ativos de ti|microinform|hardware|software|rede|impressora|acesso|senha|troubleshoot",
   "Manutenção de computador (troca de peça, conserto), instala programas; Bash/PowerShell; investiga erro até a causa (194 testes)"),
 "Mapear e documentar processo / melhoria contínua": (r"mapea|document|manual|fluxo|melhoria|ata|pauta|procedimento|regra de neg",
   "Método de localização documentado e ensinado (Focus); dicionário de dados gerado do banco e decisões registradas (ENEM GI)"),
 "Levantar necessidade e acompanhar projeto com a área de negócio": (r"levantamento|necessidades|escopo|projeto|[áa]reas? de neg[óo]cio|intera[çc][ãa]o com as [áa]reas|pesquisa|entrevista|engajamento|prazos|pend[êe]ncias",
   "Hack Brasil 2026: liderou estratégia, métricas e divisão de tarefas do MVP (entregue no prazo); conversa diária com 6 áreas na Focus"),
}
FERR = ["Excel","Power BI","SQL","Python","SAP","WMS","TMS","ERP","Databricks","Snowflake","Tableau","Looker","Pacote Office",
        "Google Sheets","HubSpot","CRM","Linx","Domínio","Docker","AWS","Azure","Git","n8n","LangChain","Java","JavaScript","TypeScript","Jira","Salesforce"]
TEM = {"Excel","Power BI","SQL","Python","SAP","WMS","ERP","Snowflake","Pacote Office","Docker","AWS","Git","n8n","Java"}

def texto(h): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>","\n",h or ""))).strip()
def itens(h):
    h = re.sub(r"</(li|p|div)>|<br\s*/?>","\n",h or "", flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>","",h))
    L = [re.sub(r"^[\s•\-\*·–✅📌🟧]+","",x).strip(" ;.") for x in re.split(r"\n|;\s", t) if len(x.strip())>15]
    # tira títulos de seção ("Responsabilidades:", "O que você vai fazer?")
    return [x for x in L if not x.rstrip().endswith(":") and "?" not in x
            and not re.search(r"descri[çc][ãa]o sum|desafios ser|o que voc|no que voc|principais atividades|dia a dia", x, re.I)]

wb = openpyxl.load_workbook(PLAN, read_only=True); ws = wb["Candidaturas"]
alvo = {}
for r in ws.iter_rows(min_row=2, values_only=True):
    link = str(r[5] or "")
    m = re.search(r"https://[\w.-]+\.gupy\.io/jobs?/[\w=]+", link)
    if m: alvo[m.group(0)] = dict(empresa=r[1], cargo=r[2], trilha=r[3], status=str(r[8] or "")[:80], data=str(r[0])[:10])
print("links gupy:", len(alvo))

V, A, F = [], [], []
for url, info in alvo.items():
    try:
        h = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}), timeout=30).read().decode("utf-8","ignore")
        job = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S).group(1))["props"]["pageProps"].get("job") or {}
    except Exception as e:
        V.append([info["data"],info["empresa"],info["cargo"],info["trilha"],"página indisponível",url,0]); continue
    resp, pre, dif = job.get("responsibilities"), job.get("prerequisites"), job.get("relevantExperiences")
    ats = itens(resp) or itens(job.get("description"))[:15]
    full = " ".join([texto(job.get("description")), texto(resp), texto(pre), texto(dif)]).lower()
    V.append([info["data"],info["empresa"],info["cargo"],info["trilha"],info["status"],url,len(ats)])
    for a in ats:
        cats = [c for c,(kw,_) in CAT.items() if re.search(kw, a.lower())] or ["(sem categoria)"]
        for c in cats:
            prova = CAT.get(c,("",""))[1]
            A.append([info["empresa"],info["cargo"],info["trilha"],a[:300],c,prova,"lacuna" if not prova or "lacuna" in prova and c=="Infra, deploy e segurança" else "tem prova"])
    for f in FERR:
        if re.search(r"(?<![\w])"+re.escape(f.lower())+r"(?![\w])", full):
            onde = "requisito" if f.lower() in texto(pre).lower() else ("diferencial" if f.lower() in texto(dif).lower() else "descrição")
            F.append([info["empresa"],info["cargo"],info["trilha"],f,onde,"sim" if f in TEM else "não"])
    time.sleep(random.uniform(1.2,2.0))

# Vagas fora da Gupy (lidas no navegador em 02/12): atividades e categoria escritas à mão em extras.json
for ex in json.load(open("extras.json", encoding="utf-8")):
    V.append(["02/12",ex["empresa"],ex["cargo"],ex["trilha"],ex["status"],ex["link"],len(ex["atividades"])])
    for a,c in ex["atividades"]:
        prova = CAT[c][1]
        A.append([ex["empresa"],ex["cargo"],ex["trilha"],a,c,prova,"tem prova"])
    full=(ex["requisitos"]+" "+ex["diferenciais"]).lower()
    for f in FERR:
        if re.search(r"(?<![\w])"+re.escape(f.lower())+r"(?![\w])", full):
            F.append([ex["empresa"],ex["cargo"],ex["trilha"],f,"requisito" if f.lower() in ex["requisitos"].lower() else "diferencial","sim" if f in TEM else "não"])

out = openpyxl.Workbook()
def aba(nome, cab, linhas):
    w = out.create_sheet(nome); w.append(cab); [w.append(l) for l in linhas]
out.remove(out.active)
aba("Vagas", ["Data","Empresa","Cargo","Trilha","Status","Link","Nº atividades"], V)
aba("Atividades", ["Empresa","Cargo","Trilha","Atividade (texto da vaga)","Categoria","Prova dele (ficha)","Situação"], A)
aba("Ferramentas", ["Empresa","Cargo","Trilha","Ferramenta","Onde aparece","Ele tem?"], F)
cnt = collections.defaultdict(set)
for e,c,t,a,cat,p,s in A: cnt[cat].add((e,c))
nv = max(1, sum(1 for v in V if v[6]))
aba("Resumo_Atividade", ["Categoria","Vagas que pedem","% das vagas","Prova dele"], sorted([[k,len(v),round(100*len(v)/nv),CAT.get(k,("",""))[1]] for k,v in cnt.items()], key=lambda x:-x[1]))
fc = collections.Counter((f[3],f[5]) for f in F)
aba("Resumo_Ferramenta", ["Ferramenta","Vagas que citam","Ele tem?"], sorted([[k[0],v,k[1]] for k,v in fc.items()], key=lambda x:-x[1]))
tr = collections.defaultdict(lambda: collections.defaultdict(set))
for e,c,t,a,cat,p,st in A:
    if cat!="(sem categoria)": tr[str(t)][cat].add((e,c))
linhas=[]
for t,d in sorted(tr.items()):
    for cat,v in sorted(d.items(), key=lambda x:-len(x[1]))[:5]:
        linhas.append([t,cat,len(v),CAT[cat][1]])
aba("Resumo_Trilha", ["Trilha","Atividade mais pedida (top 5)","Vagas","Prova dele"], linhas)
out.save("atividades_vagas.xlsx")
print("vagas lidas:", nv, "| atividades:", len(A), "| ferramentas citadas:", len(F))
for k,v in sorted(cnt.items(), key=lambda x:-len(x[1]))[:13]: print(f"  {len(v):3} vagas ({round(100*len(v)/nv)}%)  {k}")
print("ferramentas:", ", ".join(f"{k[0]}({v}{'' if k[1]=='sim' else ' ✗'})" for k,v in fc.most_common(14)))
