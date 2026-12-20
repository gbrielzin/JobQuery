"""Hipótese do Gabriel (09/12/2026): "cyber segurança é onde mais tem vaga de entrada em TI".
Parte 1: total Gupy por termo (Brasil e cidade de São Paulo) + % de títulos da pág. 1 que batem com o assunto.
Parte 2: nível (estágio/júnior × pleno/sênior) dos títulos de 3 áreas, 5 páginas cada, Brasil.
Uso: py -3 conta.py -> res.json"""
import json,re,time,random,urllib.parse,urllib.request
def busca(q,page=1):
    url="https://portal.gupy.io/job-search/"+urllib.parse.quote(q,safe='=&')+(f"&page={page}" if page>1 else "")
    h=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
    d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
    return d['data'],d['pagination']['total']
SEG=r"seguran.a da informa|ciber|cyber|soc\b|pentest|seguran.a cibern|\bsecurity|grc"
T={ # termo: regex que confirma o assunto no título
 "estágio segurança da informação":SEG,"analista de segurança da informação júnior":SEG,"cibersegurança":SEG,
 "estágio TI":r"\bti\b|tecnologia|sistemas|suporte|infra|desenvolv",
 "suporte técnico":r"suporte|service desk|help ?desk|t.cnico de",
 "desenvolvedor júnior":r"desenvolv|developer|programador|software",
 "estágio dados":r"dados|data|\bbi\b|analytics",
 "analista de dados júnior":r"dados|data|\bbi\b|analytics",
 "estágio administração":r"administra|adm\b|gest.o|neg.cios",
 "assistente administrativo":r"administrativ",
 "estágio engenharia de produção":r"produ..o|pcp|processos|engenharia",
 "analista de PCP":r"pcp|planejamento|produ..o",
 "estágio financeiro":r"financ|contab|fiscal|controladoria",
 "estágio logística":r"log.stic|supply|suprimentos|compras",
}
res={"parte1":{},"parte2":{}}
for t,rx in T.items():
    for onde,q in [("Brasil",f"term={t}"),("SP",f"term={t}&city=São Paulo&state=São Paulo")]:
        try:
            d,tot=busca(q); ok=sum(1 for j in d if re.search(rx,(j.get('name') or '').lower())); n=len(d)
        except Exception as e: tot,ok,n=None,None,str(e)[:40]
        res["parte1"][f"{onde}|{t}"]={"total":tot,"pag1_ok":ok,"pag1":n}
        print(f"{onde}|{t}|{tot}|{ok}/{n}",flush=True); time.sleep(random.uniform(2,3.5))
NIV=[("estagio",r"est.gi|trainee|aprendiz"),("junior",r"j.nior|\bjr\b|\bi\b$|assistente|auxiliar"),("senior",r"s.nior|\bsr\b|especialista|coordenador|gerente|lead|l.der|\biii\b"),("pleno",r"pleno|\bpl\b|\bii\b")]
for area,t,rx in [("seguranca","segurança da informação",SEG),("dados","analista de dados",r"dados|data|\bbi\b"),("desenvolvimento","desenvolvedor",r"desenvolv|developer|programador"),("administrativo","administrativo",r"administrativ")]:
    vistos={};cont={k:0 for k,_ in NIV};cont["sem_nivel"]=0;tot=None
    for p in range(1,6):
        try: d,tot=busca(f"term={t}",p)
        except Exception as e: print(area,p,e); break
        for j in d:
            nm=(j.get('name') or '').lower()
            if j['id'] in vistos or not re.search(rx,nm): continue
            vistos[j['id']]=nm
            for k,r in NIV:
                if re.search(r,nm): cont[k]+=1; break
            else: cont["sem_nivel"]+=1
        time.sleep(random.uniform(2,3.5))
    res["parte2"][area]={"total_busca":tot,"titulos_no_assunto":len(vistos),**cont,"exemplos":list(vistos.values())[:15]}
    print(area,res["parte2"][area]|{"exemplos":"..."},flush=True)
json.dump(res,open('res.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
