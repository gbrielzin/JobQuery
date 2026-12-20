"""Conta vagas Gupy por termo: Ribeirão Preto x São Paulo (capital), filtro city+state.
Total da paginação (teto 100). Uso: py -3 conta.py  -> res.json"""
import json,re,time,random,urllib.parse,urllib.request
TERMOS=["estágio administração","estágio administrativo","programa de estágio","trainee",
"auxiliar administrativo","assistente administrativo","analista administrativo","assistente financeiro",
"analista financeiro","analista de planejamento","estágio dados","analista de logística"]
CIDADES=["Ribeirão Preto","São Paulo"]
res={}
for c in CIDADES:
    for t in TERMOS:
        url="https://portal.gupy.io/job-search/"+urllib.parse.quote(f"term={t}&city={c}&state=São Paulo",safe='=&')
        try:
            h=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
            d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
            tot=d['pagination']['total']; nacid=sum(1 for j in d['data'] if j.get('city')==c); n=len(d['data'])
        except Exception as e:
            tot,nacid,n=None,None,str(e)[:40]
        res[f"{c}|{t}"]={"total":tot,"pag1_na_cidade":nacid,"pag1":n}
        print(f"{c}|{t}|{tot}|{nacid}/{n}",flush=True)
        time.sleep(random.uniform(2,3.5))
json.dump(res,open('res.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
