import urllib.request, json
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=20)
        return r.status, r.read()[:300]
    except Exception as e: return str(e)[:80], b""
for u in ["https://portal.api.gupy.io/api/v1/jobs?jobName=backend&limit=10",
          "https://portal.api.gupy.io/api/job?name=backend&offset=0&limit=10",
          "https://ifood.gupy.io/","https://picpay.gupy.io/","https://vemproitau.gupy.io/","https://itau.gupy.io/",
          "https://boards-api.greenhouse.io/v1/boards/picpay/jobs","https://api.lever.co/v0/postings/revolut?mode=json",
          "https://api.ashbyhq.com/posting-api/job-board/revolut","https://api.ashbyhq.com/posting-api/job-board/cloudwalk",
          "https://boards-api.greenhouse.io/v1/boards/cloudwalk/jobs","https://api.lever.co/v0/postings/cloudwalk?mode=json",
          "https://api.ashbyhq.com/posting-api/job-board/ifood","https://boards-api.greenhouse.io/v1/boards/picpaybr/jobs",
          "https://api.ashbyhq.com/posting-api/job-board/picpay","https://api.ashbyhq.com/posting-api/job-board/pismo",
          "https://api.ashbyhq.com/posting-api/job-board/creditas","https://api.ashbyhq.com/posting-api/job-board/loft",
          "https://api.lever.co/v0/postings/dlocal?mode=json","https://boards-api.greenhouse.io/v1/boards/dlocal/jobs",
          "https://api.ashbyhq.com/posting-api/job-board/deel","https://boards-api.greenhouse.io/v1/boards/wise/jobs"]:
    print(u, *get(u))
