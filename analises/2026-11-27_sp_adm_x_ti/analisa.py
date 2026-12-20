import json,re,statistics as st,collections
V=json.load(open('vagas_sp.json',encoding='utf-8'))
R=dict(
 exp=re.compile(r'(\d+\s*(a\s*\d+\s*)?anos?\s+de\s+experi[eê]ncia|experi[eê]ncia\s+(pr[eé]via|comprovada|anterior|m[ií]nima|s[oó]lida|consolidada))',re.I),
 medio=re.compile(r'ensino m[eé]dio',re.I),
 sup=re.compile(r'(ensino superior|gradua[cç][aã]o|cursando|bacharel|superior (completo|incompleto|em andamento))',re.I),
 cti=re.compile(r'(ci[eê]ncias? da computa|sistemas de informa|engenharia d[ea] (computa|software)|an[aá]lise e desenvolvimento|\bADS\b|tecnologia da informa|cursos? (de|em|na [aá]rea de) (ti|tecnologia)|[aá]reas? de (ti|tecnologia|exatas))',re.I),
 cneg=re.compile(r'(administra[cç][aã]o|economia|ci[eê]ncias cont[aá]beis|estat[ií]stica|engenharia de produ|qualquer curso|todos os cursos|diversos cursos|cursos? correlatos?)',re.I),
 ing=re.compile(r'ingl[eê]s\s+(intermedi|avan[cç]|fluente|t[eé]cnico)',re.I),
 sql=re.compile(r'\bsql\b',re.I), py=re.compile(r'\bpython\b',re.I), pbi=re.compile(r'power ?bi',re.I), xl=re.compile(r'excel (avan[cç]ado|intermedi)',re.I),
)
sal=re.compile(r'R\$\s*([0-9]{1,2}\.?[0-9]{3})(?:,\d{2})?')
G=collections.defaultdict(list)
for v in V:
    for g in v['grupos']: G[g].append(v)
ordem=["Estágio TI","Estágio dados","Júnior TI","Júnior dados","Suporte TI","Estágio adm","Aux/assist adm","Analista adm","Analista negócios+dados"]
print(f"{'grupo':24}{'n':>4}{'exp':>6}{'só méd':>7}{'sup':>6}{'cursoTI':>8}{'negóc/qq':>9}{'inglês':>7}{'SQL':>5}{'Py':>5}{'PBI':>5}{'ExcelAv':>8}{'remoto/híb':>11}{'c/ sal':>7}{'med R$':>8}")
res={}
for g in ordem:
    L=G.get(g,[]); n=len(L)
    if not n: print(g,0); continue
    c={k:sum(1 for v in L if R[k].search(v.get('description') or '')) for k in R}
    so_medio=sum(1 for v in L if R['medio'].search(v.get('description') or '') and not R['sup'].search(v.get('description') or ''))
    rh=sum(1 for v in L if (v.get('workplaceType') or '') in ('remote','hybrid'))
    vals=[]
    for v in L:
        x=[float(a.replace('.','')) for a in sal.findall(v.get('description') or '')]; x=[a for a in x if 800<=a<=25000]
        if x: vals.append(x[0])
    pc=lambda a:f"{round(100*a/n)}%"
    print(f"{g:24}{n:4}{pc(c['exp']):>6}{pc(so_medio):>7}{pc(c['sup']):>6}{pc(c['cti']):>8}{pc(c['cneg']):>9}{pc(c['ing']):>7}{pc(c['sql']):>5}{pc(c['py']):>5}{pc(c['pbi']):>5}{pc(c['xl']):>8}{pc(rh):>11}{len(vals):>7}{(st.median(vals) if vals else '-'):>8}")
    res[g]=dict(n=n,exp=c['exp'],so_medio=so_medio,sup=c['sup'],cti=c['cti'],cneg=c['cneg'],ing=c['ing'],sql=c['sql'],py=c['py'],pbi=c['pbi'],xl=c['xl'],rh=rh,nsal=len(vals),med=st.median(vals) if vals else None, cidades=collections.Counter(v.get('city') for v in L).most_common(4), empresas=collections.Counter(v.get('careerPageName') for v in L).most_common(6))
json.dump(res,open('res.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
for g in ordem:
    if g in res: print(g,'| cidades',res[g]['cidades'],'| empresas',res[g]['empresas'][:5])
