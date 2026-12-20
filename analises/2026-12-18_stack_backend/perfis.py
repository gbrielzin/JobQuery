"""Busca perfis publicos do GitHub (bio cita a empresa + backend) e baixa o README de perfil. API sem login."""
import urllib.request, json, urllib.parse, time, sys
UA={"User-Agent":"stack-research"}
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20).read().decode("utf-8","ignore")
    except Exception as e: return None
out=[]
for emp in ["nubank","ifood","itau","mercadolivre","picpay","stone","quintoandar","c6bank","trustly"]:
    q=urllib.parse.quote(f'{emp} backend type:user')
    d=get(f"https://api.github.com/search/users?q={q}&per_page=15")
    if not d: print("falhou",emp); continue
    for u in json.loads(d)["items"]:
        l=u["login"]
        for br in ("main","master"):
            r=get(f"https://raw.githubusercontent.com/{l}/{l}/{br}/README.md")
            if r: out.append(dict(empresa=emp,login=l,url=f"https://github.com/{l}",readme=r[:4000])); break
    time.sleep(3)
json.dump(out,open("perfis_raw.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(len(out)); [print(o["empresa"],o["url"]) for o in out]
