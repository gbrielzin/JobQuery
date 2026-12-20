import json,re,time,random,urllib.parse,urllib.request
T={"estágio TI":"Estágio TI","estágio tecnologia":"Estágio TI","estágio desenvolvimento":"Estágio TI","estágio dados":"Estágio dados",
"desenvolvedor júnior":"Júnior TI","analista de dados júnior":"Júnior dados","suporte técnico":"Suporte TI",
"auxiliar administrativo":"Aux/assist adm","assistente administrativo":"Aux/assist adm","estágio administrativo":"Estágio adm",
"analista administrativo":"Analista adm","analista financeiro":"Analista negócios+dados","analista de planejamento":"Analista negócios+dados",
"business intelligence":"Analista negócios+dados","growth":"Analista negócios+dados","fp&a":"Analista negócios+dados","analista comercial":"Analista negócios+dados"}
out={}
for t,g in T.items():
    tot=None
    for p in range(1,10):
        s=f"term={t}&state=São Paulo"+(f"&page={p}" if p>1 else "")
        url="https://portal.gupy.io/job-search/"+urllib.parse.quote(s,safe='=&')
        try:
            h=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
            d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
        except Exception as e:
            print(t,p,'erro',e,flush=True); break
        tot=d['pagination']['total']
        for j in d['data']:
            if j.get('state')!='São Paulo': continue
            k=j['id']; 
            if k not in out: out[k]=dict(j,grupos=[],termos=[])
            if g not in out[k]['grupos']: out[k]['grupos'].append(g)
            out[k]['termos'].append(t)
        if len(d['data'])<12: break
        time.sleep(random.uniform(2.5,4))
    print(f"{t:26} total={tot} acumulado={len(out)}",flush=True)
json.dump(list(out.values()),open('vagas_sp.json','w',encoding='utf-8'),ensure_ascii=False)
print('fim',len(out))
