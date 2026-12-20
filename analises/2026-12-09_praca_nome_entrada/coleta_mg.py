"""Vagas de entrada (caminho Adm -> analista) por cidade na Gupy. Termos escolhidos para ficar abaixo do teto de 100.
Uso: py -3 coleta.py -> res_mg.json"""
import json,re,time,random,urllib.parse,urllib.request
TERMOS=["estágio administração","programa de estágio","trainee","estágio financeiro","analista júnior",
"assistente financeiro","analista administrativo júnior","analista financeiro júnior","analista de planejamento júnior"]
CIDADES=[("Juiz de Fora","Minas Gerais"),("Viçosa","Minas Gerais"),("Uberlândia","Minas Gerais"),("Montes Claros","Minas Gerais"),("Lavras","Minas Gerais"),("Mariana","Minas Gerais"),("Ouro Preto","Minas Gerais"),("São João del Rei","Minas Gerais"),("Varginha","Minas Gerais"),("Itajubá","Minas Gerais"),("Contagem","Minas Gerais"),("Betim","Minas Gerais"),("Nova Lima","Minas Gerais")]
res={}
for c,uf in CIDADES:
    for t in TERMOS:
        url="https://portal.gupy.io/job-search/"+urllib.parse.quote(f"term={t}&city={c}&state={uf}",safe='=&')
        try:
            h=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
            d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
            tot=d['pagination']['total']; nac=sum(1 for j in d['data'] if j.get('city')==c); n=len(d['data'])
        except Exception as e: tot,nac,n=None,None,str(e)[:40]
        res[f"{c}|{t}"]={"total":tot,"pag1_na_cidade":nac,"pag1":n}
        print(f"{c}|{t}|{tot}|{nac}/{n}",flush=True); time.sleep(random.uniform(2,3.5))
json.dump(res,open('res_mg.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
