"""Nota final com os pesos do LEIA.md (fixados antes). Entradas: res.json (Gupy 09/12), formandos_cidades.csv (INEP 2024),
cortes Sisu 2025 LB_PPI noturno (Blog do Enem 22/12/2025), RUF 2025, FipeZap mar/2026. Uso: py -3 nota.py"""
import json,csv
g=json.load(open('res.json',encoding='utf-8')); f={}
for r in csv.DictReader(open('formandos_cidades.csv',encoding='utf-8')):
    if r['area']=='ADM': f[r['uf']]=int(r['concluintes_presenciais_2024'])
vag=lambda c: sum(v['total'] or 0 for k,v in g.items() if k.startswith(c+'|'))
# praça = onde o aluno procura estágio (Osasco usa SP; Niterói usa Rio+Niterói)
PRACA={"UNIFESP Osasco":["São Paulo","Osasco"],"UFSCar Sorocaba":["Sorocaba"],"UFMG BH":["Belo Horizonte"],"UFPR Curitiba":["Curitiba"],
"UFF Niterói":["Rio de Janeiro","Niterói"],"UFRGS Porto Alegre":["Porto Alegre"],"UFSC Florianópolis":["Florianópolis"]}
# minha nota (com peso quando conhecido) e corte LB_PPI 2025 noturno
FOLGA={"UNIFESP Osasco":675.8-686.40,"UFSCar Sorocaba":669.9-659.40,"UFMG BH":644.6-634.74,"UFPR Curitiba":644.6-633.92,
"UFF Niterói":668.5-616.63,"UFRGS Porto Alegre":644.6-576.73,"UFSC Florianópolis":644.6-591.71}
# nome = média(nível nacional, posição na cidade). Fato: UFMG Adm 2º RUF 2025; UFRGS 3ª geral. Resto = suposição por nível.
NOME={"UFMG BH":(1.0,1.0),"UFRGS Porto Alegre":(0.9,1.0),"UFPR Curitiba":(0.7,1.0),"UFSC Florianópolis":(0.7,1.0),
"UFSCar Sorocaba":(0.7,1.0),"UFF Niterói":(0.5,0.3),"UNIFESP Osasco":(0.5,0.2)}
ALUG={"UNIFESP Osasco":65.78,"UFMG BH":48.45,"UFPR Curitiba":47.22,"UFF Niterói":57.61,"UFRGS Porto Alegre":44.84,"UFSC Florianópolis":60.86,"UFSCar Sorocaba":None}
P={"chance":.30,"disputa":.25,"volume":.15,"nome":.20,"custo":.10}
lin={}
for k,cs in PRACA.items():
    v=sum(vag(c) for c in cs); fo=sum(f[c] for c in cs)
    lin[k]={"folga":round(FOLGA[k],1),"vagas":v,"formandos":fo,"vagas_por_mil":round(v/fo*1000,1),"nome":sum(NOME[k])/2,"aluguel_m2":ALUG[k]}
def norm(campo,inv=False):
    xs=[x[campo] for x in lin.values() if x[campo] is not None]; lo,hi=min(xs),max(xs)
    for x in lin.values():
        x["n_"+campo]=0.5 if x[campo] is None else ((hi-x[campo])/(hi-lo) if inv else (x[campo]-lo)/(hi-lo))
for c,inv in [("folga",0),("vagas_por_mil",0),("vagas",0),("nome",0),("aluguel_m2",1)]: norm(c,inv)
for x in lin.values():
    x["nota"]=round(100*(P["chance"]*x["n_folga"]+P["disputa"]*x["n_vagas_por_mil"]+P["volume"]*x["n_vagas"]+P["nome"]*x["n_nome"]+P["custo"]*x["n_aluguel_m2"]),1)
for k,x in sorted(lin.items(),key=lambda i:-i[1]["nota"]):
    print(f'{k:20s} nota {x["nota"]:5.1f} | folga {x["folga"]:+6.1f} | vagas {x["vagas"]:4d} | formandos {x["formandos"]:5d} | por mil {x["vagas_por_mil"]:5.1f} | nome {x["nome"]:.2f} | aluguel {x["aluguel_m2"]}')
# sensibilidade: sem chance de entrar (só carreira)
print("-- só carreira (disputa .35, volume .30, nome .25, custo .10):")
for k,x in sorted(lin.items(),key=lambda i:-(.35*i[1]["n_vagas_por_mil"]+.30*i[1]["n_vagas"]+.25*i[1]["n_nome"]+.10*i[1]["n_aluguel_m2"])):
    print(f'{k:20s} {100*(.35*x["n_vagas_por_mil"]+.30*x["n_vagas"]+.25*x["n_nome"]+.10*x["n_aluguel_m2"]):5.1f}')
json.dump(lin,open('nota.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
