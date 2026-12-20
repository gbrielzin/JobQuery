import urllib.request, json, sys
cands = ["nubank","ifood","itau","mercadolibre","stone","stonepagamentos","quintoandar","c6bank","picpay","revolut","trustly","wildlifestudios","loft","creditas","ebanx","cloudwalk","hotmart","vtex","olist","pismo","nuvemshop","tiendanube","inter","bancointer","xpinc","xp","btgpactual","dlocal","rappi","contaazul","gympass","wellhub","stark","starkbank","neon","will","pagbank","pagseguro","zup","ciandt","cora","asaas","unico","conta-simples","jusbrasil","cubo","buser","loggi","kovi","bitso","nomad","clara","caju","flash","swile","mercadopago","willbank","pipefy","rdstation","totvs","sami","alice","cobli","tractian","celcoin","dock","fidelizarmais","omie","agibank"]
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=15)
        return json.loads(r.read())
    except Exception as e: return None
for c in cands:
    g=get(f"https://boards-api.greenhouse.io/v1/boards/{c}/jobs")
    if g and g.get("jobs"): print("GH",c,len(g["jobs"]))
    l=get(f"https://api.lever.co/v0/postings/{c}?mode=json")
    if isinstance(l,list) and l: print("LV",c,len(l))
    a=get(f"https://api.ashbyhq.com/posting-api/job-board/{c}")
    if a and a.get("jobs"): print("AS",c,len(a["jobs"]))
    sys.stdout.flush()
