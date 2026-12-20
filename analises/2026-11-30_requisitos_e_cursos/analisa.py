"""Requisitos e cursos aceitos por grupo, sobre a coleta Gupy SP de 27/11 (777 vagas). Uso: python analisa.py"""
import json,re,collections
V=json.load(open('../2026-11-27_sp_adm_x_ti/vagas_sp.json',encoding='utf-8'))
R=dict(pbi=r'power ?bi',sql=r'\bsql\b',py=r'\bpython\b',est=r'estat[ií]stic',xl=r'excel',ia=r'(intelig[eê]ncia artificial|\bIA\b|\bAI\b|llm|chatgpt|gpt)',
 ing=r'ingl[eê]s',
 c_ti=r'(ci[eê]ncias? da computa|sistemas de informa|engenharia d[ea] (computa|software)|an[aá]lise e desenvolvimento|\bADS\b|tecnologia da informa)',
 c_adm=r'administra[cç][aã]o',c_eco=r'economia|cont[aá]beis',c_eng=r'engenharia',c_qq=r'(qualquer curso|todos os cursos|diversos cursos|cursos? correlatos?|[aá]reas? afins)')
R={k:re.compile(v,re.I) for k,v in R.items()}
G=collections.defaultdict(list)
for v in V:
    for g in v['grupos']: G[g].append(v)
cols=list(R)
print(f"{'grupo':24}{'n':>4}"+''.join(f"{c:>7}" for c in cols))
for g in ["Estágio TI","Estágio dados","Júnior dados","Estágio adm","Aux/assist adm","Analista adm","Analista negócios+dados"]:
    L=G.get(g,[]);n=len(L)
    if not n: continue
    print(f"{g:24}{n:4}"+''.join(f"{round(100*sum(1 for v in L if R[c].search(v.get('description') or ''))/n):>6}%" for c in cols))
# estágios TI/dados que citam Adm como curso aceito
for g in ["Estágio TI","Estágio dados"]:
    L=G.get(g,[])
    print(g,'cita Administração:',sum(1 for v in L if R['c_adm'].search(v.get('description') or '')),'de',len(L))
