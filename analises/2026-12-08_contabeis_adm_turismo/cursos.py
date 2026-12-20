"""Amplia a amostra neutra (analista júnior, júnior) e conta, por curso, quantas vagas citam o curso
perto de palavras de formação (cursando, graduação, superior...). Cruza com formandos presenciais 2024 (INEP, estado SP).
Uso: py -3 cursos.py  (lê/atualiza vagas.json)"""
import json,re,time,random,urllib.parse,urllib.request
res=json.load(open('vagas.json',encoding='utf-8'))
def busca(t,pmax=9):
    out=[]
    for p in range(1,pmax+1):
        s=f"term={t}&city=São Paulo&state=São Paulo"+(f"&page={p}" if p>1 else "")
        url="https://portal.gupy.io/job-search/"+urllib.parse.quote(s,safe='=&')
        try:
            h=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
            d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
        except Exception as e: print(t,p,'erro',e); break
        out+=[j for j in d['data'] if j.get('city')=='São Paulo']
        if len(d['data'])<12: break
        time.sleep(random.uniform(2,3.5))
    return out
for t in ["analista júnior","júnior"]:
    if t in res['totais']: continue
    L=busca(t); res['totais'][t]=len(L)
    for j in L: res['vagas'].setdefault(j['id'],dict(j,termos=[]))['termos'].append(t)
    print(t,len(L),flush=True)
json.dump(res,open('vagas.json','w',encoding='utf-8'),ensure_ascii=False)
C={"Administração":r"administra[cç][aã]o","Contábeis":r"cont[aá]be|contabilidade","Economia":r"economia","Estatística":r"estat[ií]stica",
"Ciência da Computação":r"ci[eê]ncias? da computa[cç][aã]o","Sistemas de Informação":r"sistemas de informa[cç][aã]o","ADS/TI":r"an[aá]lise e desenvolvimento|tecnologia da informa[cç][aã]o",
"Engenharia (qualquer)":r"engenharia","Eng. de Produção":r"engenharia de produ[cç][aã]o","Direito":r"direito","Marketing/Publicidade/Comunicação":r"marketing|publicidade|propaganda|comunica[cç][aã]o social|jornalismo",
"Psicologia/RH":r"psicologia|recursos humanos|gest[aã]o de pessoas","Turismo":r"turismo|hotelaria","RI/Comércio exterior":r"rela[cç][oõ]es internacionais|com[eé]rcio exterior",
"Matemática":r"matem[aá]tica","Logística":r"log[ií]stica","Finanças":r"finan[cç]as|gest[aã]o financeira","Ciência de Dados":r"ci[eê]ncia de dados|data science",
"Qualquer curso/afins":r"qualquer curso|todos os cursos|diversos cursos|correlat|[aá]reas? afins"}
FORM=r"cursando|graduad|gradua[cç][aã]o|forma[cç][aã]o|formad|superior|bacharel|universit|faculdade"
def janelas(txt):
    return " ".join(txt[m.start():m.start()+220] for m in re.finditer(FORM,txt,re.I))
V=list(res['vagas'].values()); n=len(V); W=[janelas((v.get('description') or '')) for v in V]
est=sum(1 for v in V if re.search(r'est[aá]gi|trainee',v['name'],re.I))
print(f"\nAmostra: {n} vagas únicas (estágio/trainee no título: {est})")
cont={k:sum(1 for w in W if re.search(rx,w,re.I)) for k,rx in C.items()}
json.dump({'n':n,'contagem':cont},open('cursos_res.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
for k,c in sorted(cont.items(),key=lambda x:-x[1]): print(f"{k:34} {c:4} ({c/n:.0%})")
