import json,re,sys,time,urllib.parse,urllib.request,openpyxl
sys.stdout.reconfigure(encoding='utf-8')
ws=openpyxl.load_workbook(r'C:/Users/WIN/Desktop/Gabriel_SA/Carreira/Vagas/candidaturas.xlsx',read_only=True)['Candidaturas']
ja=set(); emp=set()
for r in ws.iter_rows(min_row=2,values_only=True):
    m=re.search(r'eyJ[\w=]+',str(r[5] or ''))
    if m: ja.add(m.group(0)[:40])
    emp.add((str(r[1]).lower(),str(r[2]).lower()[:30]))
T=["assistente administrativo","auxiliar administrativo","assistente de logística","auxiliar de logística","assistente de estoque","analista de logística júnior","auxiliar de escritório"]
C={"São Paulo":"São Paulo","Minas Gerais":"Belo Horizonte"}
BAN=re.compile(r'pleno|s[eê]nior|\bsr\b|coordenador|gerente|especialista|aprendiz|pcd|defici|afirmativa|banco de talentos|talentos|tempor|líder|lider',re.I)
for uf,cid in C.items():
    print('##',cid); vis=set()
    for t in T:
        for p in (1,2):
            s=f"term={t}&state={uf}"+(f"&page={p}" if p>1 else "")
            h=urllib.request.urlopen(urllib.request.Request("https://portal.gupy.io/job-search/"+urllib.parse.quote(s,safe='=&'),headers={"User-Agent":"Mozilla/5.0","Accept-Language":"pt-BR"}),timeout=30).read().decode('utf-8','ignore')
            d=json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S).group(1))["props"]["pageProps"]["initialJobList"]
            for j in d['data']:
                if j['id'] in vis or (j.get('city') or '')!=cid or BAN.search(j['name']): continue
                pub=(j.get('publishedDate') or '')[:10]
                if pub<'2026-11-26': continue
                desc=(j.get('description') or '').lower()
                if '6x1' in desc or re.search(r'superior completo|graduação completa|segunda a s[áa]bado',desc): continue
                url=j.get('jobUrl','').split('?')[0]; tok=(re.search(r'eyJ[\w=]+',url) or [''])[0][:40] if re.search(r'eyJ',url) else ''
                tok=re.search(r'eyJ[\w=]+',url).group(0)[:40] if re.search(r'eyJ',url) else ''
                if tok and tok in ja: continue
                vis.add(j['id']); print(pub,'|',j['name'][:55],'|',(j.get('careerPageName') or '')[:22],'|',j.get('workplaceType'),'|',url)
            if len(d['data'])<10: break
            time.sleep(1.2)
