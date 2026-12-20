"""Ranking só SP + MG, Adm noturno (pesos do LEIA.md). Nome = posição geral RUF (UFMG 4º/2025; UFV 15, UFU 18, UFJF 26, UFLA 28, UNIFEI 58 = RUF 2026 via napratica);
sem posição = suposição marcada. Aluguel do interior sem dado = suposição 35/m². Uso: py -3 nota_sp_mg.py"""
O={ # nome: (corte LB_PPI 2025, minha nota, vagas praça, formandos praça, nome 0-1, aluguel m2, suposições)
"UFMG BH":(634.74,644.6,54,955,1-(4-1)/60,48.45,""),
"CEFET-MG BH":(626.59,644.6,54,955,.40,48.45,"nome"),
"UNIFESP Osasco":(686.40,675.8,237,4595,.70,65.78,"nome"),
"IFSP Suzano":(635.34,644.6,237,4595,.20,65.78,"nome; trajeto longo"),
"UFSCar Sorocaba":(659.40,669.9,3,162,.70,35,"nome, aluguel"),
"UFJF Juiz de Fora":(617.08,644.6,3,99,1-(26-1)/60,35,"aluguel"),
"UFV Viçosa":(605.02,644.6,0,47,1-(15-1)/60,35,"aluguel"),
"UFU Uberlândia":(589.92,644.6,2,190,1-(18-1)/60,35,"aluguel"),
"UFLA Lavras":(545.82,644.6,0,128,1-(28-1)/60,35,"aluguel"),
"UNIFEI Itajubá":(588.63,644.6,0,66,1-(58-1)/60,35,"aluguel"),
"UFSJ São João del-Rei":(551.85,644.6,0,73,.40,35,"nome, aluguel"),
"UFOP Mariana":(517.92,644.6,1,82,.40,35,"nome, aluguel"),
"UFMG Montes Claros":(636.46,644.6,1,98,.60,35,"nome (campus), aluguel"),
}
L={k:{"folga":v[1]-v[0],"vagas":v[2],"pormil":1000*v[2]/v[3],"nome":v[4],"alug":v[5],"sup":v[6]} for k,v in O.items()}
def n(c,inv=False):
    xs=[x[c] for x in L.values()];lo,hi=min(xs),max(xs)
    for x in L.values(): x["n"+c]=(hi-x[c])/(hi-lo) if inv else (x[c]-lo)/(hi-lo)
for c,i in [("folga",0),("pormil",0),("vagas",0),("nome",0),("alug",1)]: n(c,i)
for x in L.values():
    x["nota"]=100*(.30*x["nfolga"]+.25*x["npormil"]+.15*x["nvagas"]+.20*x["nnome"]+.10*x["nalug"])
    x["carreira"]=100*(.35*x["npormil"]+.30*x["nvagas"]+.25*x["nnome"]+.10*x["nalug"])
for k,x in sorted(L.items(),key=lambda i:-i[1]["nota"]):
    print(f'{k:22s} nota {x["nota"]:5.1f} carreira {x["carreira"]:5.1f} | folga {x["folga"]:+6.1f} | vagas {x["vagas"]:3d} | por mil {x["pormil"]:5.1f} | nome {x["nome"]:.2f} | sup: {x["sup"]}')
