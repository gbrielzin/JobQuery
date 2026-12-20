"""Gupy, cidade de São Paulo, 08/12/2026: quais cursos as vagas aceitam (Adm × Contábeis × Turismo).
Neutros = termos que não puxam curso nenhum (amostra justa). Específicos = tamanho de cada mercado.
Uso: py -3 coleta.py -> vagas.json + resumo impresso"""
import json,re,time,random,urllib.parse,urllib.request
NEUTROS=["estágio","programa de estágio","trainee","estagiário"]
ESPEC={"Contábeis":["assistente contábil","analista contábil","estágio contábil","auditoria","assistente fiscal"],
"Adm":["assistente administrativo","analista administrativo","estágio administrativo"],
"Turismo":["turismo","agente de viagens","eventos"]}
def busca(t,pmax):
    out=[];tot=None
    for p in range(1,pmax+1):
        s=f"term={t}&city=São Paulo&state=São Paulo"+(f"&page={p}" if p>1 else "")
        url="https://portal.gupy.io/job-search/"+urllib.parse.quote(s,safe='=&')
        try:
            h=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
            d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
        except Exception as e:
            print(t,p,'erro',e,flush=True); break
        tot=d['pagination']['total']; out+= [j for j in d['data'] if j.get('city')=='São Paulo']
        if len(d['data'])<12: break
        time.sleep(random.uniform(2,3.5))
    return tot,out
R={'adm':r'administra[cç][aã]o','cont':r'cont[aá]beis|contabilidade','eco':r'economia','tur':r'turismo|hotelaria','qq':r'qualquer curso|todos os cursos|diversos cursos|cursos? correlatos?|[aá]reas? afins'}
res={'totais':{},'vagas':{}}
for t in NEUTROS:
    tot,L=busca(t,9); res['totais'][t]=tot
    for j in L: res['vagas'].setdefault(j['id'],dict(j,termos=[]))['termos'].append(t)
    print(f"neutro {t}: total={tot} coletadas={len(L)}",flush=True)
for g,ts in ESPEC.items():
    for t in ts:
        tot,_=busca(t,1); res['totais'][t]=tot; print(f"{g} {t}: total={tot}",flush=True); time.sleep(2)
json.dump(res,open('vagas.json','w',encoding='utf-8'),ensure_ascii=False)
V=list(res['vagas'].values()); n=len(V)
print(f"\nAmostra neutra: {n} vagas únicas")
for k,rx in R.items():
    c=sum(1 for v in V if re.search(rx,(v.get('description') or '')+' '+v['name'],re.I))
    print(f"cita {k}: {c} ({c/n:.0%})")
a=sum(1 for v in V if re.search(R['adm'],v.get('description') or '',re.I)); 
ac=sum(1 for v in V if re.search(R['adm'],v.get('description') or '',re.I) and re.search(R['cont'],v.get('description') or '',re.I))
ct=sum(1 for v in V if re.search(R['cont'],v.get('description') or '',re.I))
print(f"das que citam Contábeis, também citam Adm: {ac}/{ct}; das que citam Adm, também Contábeis: {ac}/{a}")
