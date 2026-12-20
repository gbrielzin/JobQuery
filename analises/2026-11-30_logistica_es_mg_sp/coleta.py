"""Logística em ES x MG x SP na Gupy: total por termo (teto 100) + salários das 3 primeiras páginas. Uso: python coleta.py"""
import json,re,time,random,statistics as st,urllib.parse,urllib.request
TERMOS=["auxiliar de logística","assistente de logística","conferente","líder de logística","analista de logística","almoxarife","estoquista","assistente de PCP"]
UFS=["Espírito Santo","Minas Gerais","São Paulo"]
sal=re.compile(r'R\$\s*([0-9]{1,2}\.?[0-9]{3})(?:,\d{2})?')
res={}
for uf in UFS:
    for t in TERMOS:
        tot=None; vals=[]; vistos=0
        for p in range(1,4):
            s=f"term={t}&state={uf}"+(f"&page={p}" if p>1 else "")
            url="https://portal.gupy.io/job-search/"+urllib.parse.quote(s,safe='=&')
            try:
                h=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
                d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
            except Exception as e:
                break
            tot=d['pagination']['total']
            for j in d['data']:
                if j.get('state')!=uf: continue
                vistos+=1
                x=[float(a.replace('.','')) for a in sal.findall(j.get('description') or '')]; x=[a for a in x if 1200<=a<=12000]
                if x: vals.append(x[0])
            if len(d['data'])<12: break
            time.sleep(random.uniform(2,3.5))
        med=st.median(vals) if vals else None
        res[f"{uf}|{t}"]=dict(total=tot,vistos=vistos,n_sal=len(vals),mediana=med)
        print(f"{uf:15}|{t:24}| total={tot} | lidas {vistos} | salário mediano {med} (n={len(vals)})",flush=True)
json.dump(res,open('res.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
