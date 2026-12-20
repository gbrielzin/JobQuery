"""Estágios de nível superior por área (SP x MG) na Gupy: total + bolsa citada + exigência de curso. Uso: python coleta.py"""
import json,re,time,random,statistics as st,urllib.parse,urllib.request
TERMOS=["programa de estágio","estágio administração","estágio financeiro","estágio planejamento","estágio supply chain","estágio logística","estágio comercial","estágio marketing","estágio recursos humanos","estágio dados","estágio business intelligence","estágio compras"]
UFS=["São Paulo","Minas Gerais"]
sal=re.compile(r'R\$\s*([0-9]{1}\.?[0-9]{3})(?:,\d{2})?')
adm=re.compile(r'administra[cç][aã]o',re.I); sup=re.compile(r'(superior|gradua[cç][aã]o|bacharel|cursando)',re.I); med=re.compile(r'ensino m[eé]dio|t[eé]cnico',re.I)
vr=re.compile(r'(vale.refei|vale.alimenta|\bVR\b|\bVA\b|refei[cç][aã]o)',re.I)
res={}
for uf in UFS:
    for t in TERMOS:
        tot=None; vals=[]; n=0; c=dict(adm=0,sup=0,so_med=0,vr=0)
        for p in range(1,4):
            s=f"term={t}&state={uf}"+(f"&page={p}" if p>1 else "")
            try:
                h=urllib.request.urlopen(urllib.request.Request("https://portal.gupy.io/job-search/"+urllib.parse.quote(s,safe='=&'),headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
                d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
            except Exception: break
            tot=d['pagination']['total']
            for j in d['data']:
                if j.get('state')!=uf: continue
                ds=j.get('description') or ''; n+=1
                c['adm']+=bool(adm.search(ds)); c['sup']+=bool(sup.search(ds)); c['vr']+=bool(vr.search(ds))
                c['so_med']+=bool(med.search(ds) and not sup.search(ds))
                x=[float(a.replace('.','')) for a in sal.findall(ds)]; x=[a for a in x if 800<=a<=6000]
                if x: vals.append(x[0])
            if len(d['data'])<12: break
            time.sleep(random.uniform(2,3.5))
        m=st.median(vals) if vals else None
        res[f"{uf}|{t}"]=dict(total=tot,lidas=n,**c,n_bolsa=len(vals),bolsa_mediana=m)
        pc=lambda k: f"{round(100*c[k]/n)}%" if n else '-'
        print(f"{uf:13}|{t:30}| total={tot} | lidas {n} | superior {pc('sup')} | só médio/téc {pc('so_med')} | cita Adm {pc('adm')} | VR/VA {pc('vr')} | bolsa mediana {m} (n={len(vals)})",flush=True)
json.dump(res,open('res.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
