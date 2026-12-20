"""Conta vagas Gupy por termo em MG x SP (1ª página: total da paginação, teto ~100). Uso: python conta.py"""
import json,re,time,random,urllib.parse,urllib.request
TERMOS=["estágio administração","estágio administrativo","trainee","assistente administrativo","auxiliar administrativo",
"analista administrativo júnior","analista financeiro júnior","analista de planejamento","assistente financeiro","assistente de compras"]
res={}
for uf in ["Minas Gerais","São Paulo"]:
    for t in TERMOS:
        url="https://portal.gupy.io/job-search/"+urllib.parse.quote(f"term={t}&state={uf}",safe='=&')
        try:
            h=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
            d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
            tot=d['pagination']['total']; noestado=sum(1 for j in d['data'] if j.get('state')==uf); n=len(d['data'])
        except Exception as e:
            tot,noestado,n=None,None,str(e)[:40]
        res[f"{uf}|{t}"]=(tot,noestado,n); print(f"{uf:13}|{t:32}| total={tot} | 1ª pág no estado {noestado}/{n}",flush=True)
        time.sleep(random.uniform(2,3.5))
json.dump(res,open('res.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
