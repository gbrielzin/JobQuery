# O dia em que o "6× mais rápido" quase me fez publicar número errado (RASCUNHO — Frente Dados)

> **STATUS: RASCUNHO.** Nada publicado sem o "manda" do Gabriel (F5). Medições de 25/12/2026,
> reprodutíveis por `radar/bench_ranking_duckdb.py` (D14). Todo número tem como ser refeito (D10).

## Tese
O ranking de skills do JobQuery lê **todas** as vagas e roda regex em Python (O(n), admitido na
ADR-003). A hipótese do eixo 6.2 do roadmap era: *quando o volume crescer, isso fica lento e um motor
OLAP colunar (DuckDB) resolve*. Em vez de supor, **medi**. E a lição não foi a velocidade — foi
descobrir que **trocar de motor não é só trocar de motor**.

## O texto (1ª pessoa, pesquisador honesto)
Primeiro medi o **antes** (D3), porque comparar sem linha de base é torcer, não medir. Com 69.363
vagas no warehouse, a agregação do ranking leva **~1,2 s** na fatia de tecnologia (2.914 vagas) e
**~24 s** se eu rodo na base inteira. Vinte e quatro segundos é tempo de alguém desistir de uma
consulta interativa.

Aí plugei o **DuckDB** — um motor OLAP colunar que lê o próprio arquivo SQLite sem eu subir servidor
— e fiz a *mesma* contagem, mas com a regex rodando **dentro do motor**, sem trazer o texto todo pro
Python. Resultado: **374 ms** na fatia tech (3,2× mais rápido) e **3,8 s** na base inteira (6,3× mais
rápido). Comemorei cedo.

Antes de escrever o número, fiz o que a disciplina manda (D8: procurar o dado que derruba a ideia):
conferi se os dois motores davam a **mesma resposta**, não só o mesmo tempo. Não davam. O DuckDB
contava **397** vagas pedindo "Excel"; o SQLite contava **186**. Fui ver as linhas que só o DuckDB
marcava e eram todas a palavra **"excelência"** — "atendimento de excelência", "excelência
operacional". O motor estava lendo "excel" dentro de "excelência".

A causa é fina e é exatamente o tipo de coisa que separa quem mede de quem acha: o padrão era
`\bexcel\b` (fronteira de palavra dos dois lados). O `ê` de "excelência" é um caractere multi-byte em
UTF-8; o motor de regex do DuckDB (RE2, byte a byte) viu o primeiro byte do `ê` como "não-letra" e
cravou uma fronteira de palavra ali que **não existe**. O `re` do Python é Unicode-aware, entende que
`ê` é letra, e por isso rejeita "excelência" certíssimo. Ou seja: **o 186 do SQLite é o número
correto; o 397 do DuckDB está inflado.**

Se eu tivesse olhado só o cronômetro, publicaria "DuckDB deixou meu ranking 6× mais rápido" — com uma
contagem de Excel errada por dobro junto. A conclusão honesta é outra e vale mais que o benchmark:
**a migração de motor cobra um custo de correção.** DuckDB *é* 3× a 6× mais rápido e roda local, de
graça — mas, pra confiar nele no português acentuado, eu teria que pagar antes a conta (regex
Unicode-aware, ou normalizar o acento) e **re-medir exigindo resultado idêntico ao SQLite**. Enquanto
não faço isso, o SQLite fica (ADR-003: simplicidade antes de otimizar).

Amarrando ao **AWS Well-Architected** (estudo do CLF-C02): o pilar **Performance Efficiency** não é
"use a ferramenta mais rápida", é "escolha com base em medição e saiba o trade-off". O trade-off aqui
não foi custo nem complexidade — foi **correção**, o mais caro de todos de descobrir tarde.

## Dados técnicos confirmados (fonte + data, 25/12/2026)
- **Base:** 69.363 vagas (`solides` 66.155 + `himalayas` 3.208); fatia tech = 2.914
  (`WHERE lower(areas) LIKE '%tecnolog%'`).
- **Latência (mediana de 5 execuções, mesma máquina):**

  | base | SQLite (regex no Python) | DuckDB (regexp no motor) | ganho |
  |---|---|---|---|
  | tech (2.914) | ~1.194 ms | ~374 ms | 3,2× |
  | base inteira (69.363) | ~23.764 ms | ~3.772 ms | 6,3× |

- **Divergência de correção:** `\bexcel\b` casa "excelência" no RE2/DuckDB (fronteira de palavra
  byte a byte em acento multi-byte UTF-8), não no `re` do Python (Unicode-aware). SQLite = 186 (certo),
  DuckDB = 397 (inflado). Único termo divergente na bateria.
- **Reprodutível:** `py -m pip install duckdb && py radar/bench_ranking_duckdb.py`.

## Pendências antes de publicar
- [ ] Confirmar a causa-raiz com a doc do RE2 (flag Unicode/`\b` byte a byte) e citar a fonte (D10).
- [ ] Decidir (dono): migrar o ranking pro DuckDB vale a conta de reconciliar o acento? É "em aberto"
      no §6.2 do roadmap — este case é só a medição, não a decisão.
- [ ] Repetir o bench em 200k e 500k linhas (volume sintético) pra ver se o ganho cresce com a escala.
