"""Coleta vagas de backend/software engineer de APIs publicas de ATS e conta tecnologias.
Uso: py -3 coleta.py   -> gera vagas_backend.csv e contagem.csv (rodado em 18/12/2026)."""
import urllib.request, json, re, csv, html, time, concurrent.futures as cf
UA={"User-Agent":"Mozilla/5.0"}
def get(u):
    for _ in range(2):
        try:
            return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode("utf-8","ignore")
        except Exception as e: err=e; time.sleep(1)
    return None
GH=["nubank","ifoodcarreiras","stone","quintoandar","c6bank","ebanx","vtex","inter","xpinc","btgpactual","gympass","clara","agibank","jusbrasil","wildlifestudios","flash","wise"]
LV=["ciandt","starkbank","neon","swile"]
AS=["nubank","trustly"]
GUPY=["vemproitau","pagseguro","creditas","getnet","localiza","dock","grupoboticario","viavarejo","compass","sicredi","stone","ame"]
TIT=re.compile(r"back[\s-]?end|software (engineer|developer|engineering)|engenheir[oa]\(?a?\)? de software|desenvolvedor|developer|programador|\bsde\b|platform engineer|java|golang|kotlin|python dev|est[aá]gi[oa].*(tecnologia|desenvolv|software|ti\b)|intern.*(software|engineer)",re.I)
EXC=re.compile(r"front[\s-]?end|mobile|ios\b|android|\bdata (engineer|scien|analy)|engenheir[oa].{0,6}de dados|cientista|analista de dados|\bqa\b|quality|design|manager|gerente|head|director|diretor|lead\b|staff|principal|salesforce|sap\b|machine learning|\bml\b|security|seguran|sre|devops|site reliab|recruit|tech recruiter|product|produto|abap|power ?bi|data developer|hardware|angular|flutter|sdet|in test",re.I)
BR=re.compile(r"brazil|brasil|vit[oó]ria|esp[ií]rito santo|são paulo|sao paulo|rio de janeiro|belo horizonte|curitiba|porto alegre|florian|campinas|recife|remote.*(latam|americas)|latam|\b(sp|rj|mg|pr|sc|rs)\b|remoto",re.I)
def lvl(t):
    t=t.lower()
    if re.search(r"est[aá]gi|intern|trainee|aprendiz",t): return "estagio"
    if re.search(r"j[uú]nior|\bjr\b|\bjr\.|entry|associate|\bi\b(?!i)|\bl1\b|\bse ?i\b",t): return "junior"
    if re.search(r"pleno|\bpl\b|\bpl\.|mid|\bii\b|\bl2\b",t): return "pleno"
    if re.search(r"s[eê]nior|\bsr\b|\bsr\.|\biii\b|specialist|especialista",t): return "senior"
    return "sem_nivel"
def clean(h): return re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",html.unescape(h or "")))
rows=[]
def add(emp,ats,t,loc,url,txt):
    if TIT.search(t) and not EXC.search(t) and BR.search(loc+" "+t):
        rows.append(dict(empresa=emp,ats=ats,titulo=t.strip(),nivel=lvl(t),local=loc,url=url,texto=txt))
for s in GH:
    d=get(f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs?content=true")
    if not d: continue
    for j in json.loads(d)["jobs"]:
        add(s,"greenhouse",j["title"],(j.get("location") or {}).get("name",""),j["absolute_url"],clean(html.unescape(j.get("content",""))))
for s in LV:
    d=get(f"https://api.lever.co/v0/postings/{s}?mode=json")
    for j in json.loads(d or "[]"):
        txt=clean(j.get("description",""))+" "+" ".join(clean(l.get("content","")) for l in j.get("lists",[]))+" "+clean(j.get("additional",""))
        add(s,"lever",j["text"],(j.get("categories") or {}).get("location","") or "",j["hostedUrl"],txt)
for s in AS:
    d=get(f"https://api.ashbyhq.com/posting-api/job-board/{s}")
    for j in json.loads(d or '{"jobs":[]}')["jobs"]:
        loc=(j.get("location") or "")+" "+" ".join(x.get("location","") for x in j.get("secondaryLocations",[]) or [])+(" remote" if j.get("isRemote") else "")
        add(s,"ashby",j["title"],loc,j["jobUrl"],clean(j.get("descriptionHtml","")))
ND=lambda h: json.loads(re.search(r'__NEXT_DATA__[^>]*>(.*?)</script>',h,re.S).group(1))
def gupy_job(s,j):
    h=get(f"https://{s}.gupy.io/jobs/{j['id']}")
    if not h: return None
    jb=ND(h)["props"]["pageProps"]["job"]
    txt=" ".join(clean(jb.get(k,"")) for k in ["description","responsibilities","prerequisites","relevantExperiences"])
    return (s,"gupy",jb["name"],f"{jb.get('addressCity','')} {jb.get('addressStateShortName','')} Brasil {jb.get('workplaceType','')}",f"https://{s}.gupy.io/jobs/{j['id']}",txt)
for s in GUPY:
    h=get(f"https://{s}.gupy.io/")
    if not h: continue
    js=[j for j in ND(h)["props"]["pageProps"]["jobs"] if TIT.search(j["title"]) and not EXC.search(j["title"])]
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(lambda j: gupy_job(s,j), js):
            if r: add(*r)
# dedup por empresa+titulo+local
seen=set(); out=[]
for r in rows:
    k=(r["empresa"],r["titulo"].lower(),r["local"].lower())
    if k in seen: continue
    seen.add(k); out.append(r)
TECH={
 "Java":r"\bjava\b(?!script)","Kotlin":r"\bkotlin\b","Go":r"\bgolang\b|\bgo\b(?= |,|/|\))(?=.{0,40}(lang|java|python|kotlin|node|rust|c#|linguag|language))|(java|python|kotlin|node|c#|ruby|rust|scala),? (and |e |or |ou )?go\b","Python":r"\bpython\b",
 "Node/TypeScript":r"node\.?js|\bnode\b|typescript|nestjs","C#/.NET":r"c#|\.net\b|dotnet","Clojure":r"clojure","Elixir":r"elixir","Scala":r"\bscala\b","Ruby":r"\bruby\b|rails","PHP":r"\bphp\b","Rust":r"\brust\b",
 "Spring":r"spring","FastAPI/Django/Flask":r"fastapi|django|flask",
 "PostgreSQL":r"postgres","MySQL":r"mysql","DynamoDB":r"dynamo","MongoDB":r"mongo","Redis":r"redis","SQL (qualquer)":r"\bsql\b|postgres|mysql|oracle|sql server","NoSQL":r"nosql|no-sql",
 "Kafka":r"kafka","RabbitMQ":r"rabbit","SQS/SNS":r"\bsqs\b|\bsns\b","Mensageria/eventos":r"kafka|rabbit|\bsqs\b|pub/?sub|mensageria|message (broker|queue)|\bqueues?\b|\bfilas?\b|event[- ]driven|orientad[ao]s? a eventos|event sourcing|streaming",
 "AWS":r"\baws\b|amazon web","GCP":r"\bgcp\b|google cloud","Azure":r"azure","Docker":r"docker|container","Kubernetes":r"kubernetes|\bk8s\b|\beks\b|\bgke\b","Terraform/IaC":r"terraform|infra(structure)? as code|infraestrutura como c",
 "CI/CD":r"ci/cd|ci ?/ ?cd|continuous (integration|delivery|deploy)|integra[cç][aã]o cont[ií]nua|github actions|jenkins|gitlab ci",
 "Microsservicos":r"micro-?s?servi|microservice","REST/APIs":r"\brest\b|restful|\bapis?\b","gRPC":r"grpc","GraphQL":r"graphql",
 "Testes":r"\btest|\bteste|tdd","Observabilidade":r"observab|datadog|new relic|prometheus|grafana|opentelemetry|monitoring|monitoramento|\blogs?\b",
 "Sist. distribuidos/escala":r"distributed|distribu[ií]d|scalab|escalab|high availability|alta disponib",
 "Clean Arch/SOLID/DDD":r"clean arch|arquitetura limpa|solid\b|\bddd\b|domain[- ]driven|hexagonal|design patterns|padr[õo]es de projeto",
 "Git":r"\bgit\b|github|gitlab","Linux":r"linux","IA/LLM":r"\bllm|generative ai|\bgenai\b|ia generativa|\bai\b|intelig[eê]ncia artificial",
 "Ingles":r"english|ingl[eê]s",
}
def has(p,t): return bool(re.search(p,t,re.I))
for r in out:
    t=r["titulo"]+" "+r["texto"]
    r["ingles_desc"]=int(bool(re.search(r"\b(the|and|with|you)\b",r["texto"][:2000])))
    for k,p in TECH.items(): r[k]=int(has(p,t))
    # Ingles: conta como exigido se a descricao esta em ingles OU cita ingles
    r["Ingles"]=int(r["Ingles"] or r["ingles_desc"])
cols=["empresa","ats","titulo","nivel","local","url"]+list(TECH)+["texto"]
with open("vagas_backend.csv","w",newline="",encoding="utf-8-sig") as f:
    w=csv.DictWriter(f,fieldnames=cols,extrasaction="ignore"); w.writeheader(); w.writerows(out)
groups={"todas":out,"estagio+junior":[r for r in out if r["nivel"] in("estagio","junior")],"pleno":[r for r in out if r["nivel"]=="pleno"],"senior":[r for r in out if r["nivel"]=="senior"],"sem_nivel":[r for r in out if r["nivel"]=="sem_nivel"]}
with open("contagem.csv","w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f); w.writerow(["tecnologia"]+[f"{g} (n={len(v)})" for g,v in groups.items()])
    for k in sorted(TECH,key=lambda k:-sum(r[k] for r in out)):
        w.writerow([k]+[f"{100*sum(r[k] for r in v)/len(v):.0f}%" if v else "-" for v in groups.values()])
from collections import Counter
emp=sorted(set(r["empresa"] for r in out))
with open("contagem_por_empresa.csv","w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f); w.writerow(["tecnologia",f"media entre empresas (n_empresas={len(emp)})","n_empresas_que_citam"])
    for k in sorted(TECH,key=lambda k:-sum(sum(r[k] for r in out if r["empresa"]==e)/sum(1 for r in out if r["empresa"]==e) for e in emp)):
        fr=[sum(r[k] for r in out if r["empresa"]==e)/sum(1 for r in out if r["empresa"]==e) for e in emp]
        w.writerow([k,f"{100*sum(fr)/len(fr):.0f}%",sum(1 for x in fr if x>0)])
print("total",len(out)); print(Counter(r["empresa"] for r in out)); print(Counter(r["nivel"] for r in out))
print(open("contagem.csv",encoding="utf-8-sig").read()); print(open("contagem_por_empresa.csv",encoding="utf-8-sig").read())
