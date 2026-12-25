# Por que um LLM acha o que meu regex nunca vai achar (RASCUNHO — Frente Dados/IA)

> **STATUS: RASCUNHO.** Nada publicado sem o "manda" do Gabriel (F5). Prova-de-conceito medida em
> 26/12/2026 sobre amostra real do warehouse. Amostra reprodutível por `radar/` + o critério abaixo (D14).
> Separo com cuidado **fato medido**, **suposição** e **decisão em aberto** (D9).

## Tese
O ranking de skills do JobQuery usa um dicionário de **28 termos em regex** (`analise_mercado.py`:
`LINGUAGENS` + `STACK`). Isso é rápido e barato — mas, por construção, **só enxerga o que já está na
lista**. A hipótese: *um LLM extrai skills que o regex não tem como ver, ainda mais o que está em alta
(IA, automação, ferramentas novas)*. Em vez de supor, **medi** numa amostra.

## Como medi (método, D3/D4/D10)
- **Amostra:** 20 vagas da área "tecnologia" com descrição > 400 chars, escolhidas de forma
  **determinística** (`ORDER BY (id * 2654435761) % 100000 LIMIT 20`) — reproduzível, sem eu escolher a dedo.
- **Baseline (antigo):** o mesmo regex de produção roda em cada vaga.
- **Depois:** um LLM (o próprio Claude) extrai as skills técnicas da mesma vaga, em contexto.
- **Comparo:** o que o LLM achou **a mais** que o regex — e classifico *por que* o regex não viu.

> **Honestidade (D9):** isto é **prova-de-conceito**, não o pipeline automatizado rodando em produção.
> O LLM aqui raciocinou sobre 20 vagas em contexto; "rodar em tudo via API" é a etapa seguinte (custo
> estimado adiante). Os números abaixo são **fatos desta amostra**; a extrapolação pras 69.363 é **suposição**.

## O que a amostra disse (fatos, 26/12/2026)
1. **O filtro de área é ruidoso:** **8 das 20** (40%) nem eram papéis de software/dados/infra
   (Atendente Comercial, Auxiliar de Cobrança, Marceneiro, Vendedor, Líder de Campo Fibra…). O filtro
   `areas LIKE '%tecnolog%'` deixa muito não-tech entrar — achado de qualidade de dado de brinde.
2. **Nas 12 vagas tech reais, em 8 o LLM achou skill em alta que o regex não tem como ver.** Exemplos:

   | Vaga | Regex achou | LLM achou a mais |
   |---|---|---|
   | Dev Jr Automação/IA | JS, TS, Node, Python, SQL | **n8n, IA aplicada/LLM, APIs, webhooks** |
   | Analista de Sistemas (BI) | Power BI, SQL | **MySQL, "Pyton"** (typo de Python) |
   | Dev Mobile | — | **Flutter** |
   | Dev Android | — | **Android** |
   | Analista Sankhya | — | **Sankhya (ERP)** |
   | Analista de Segurança Sr | — | **Segurança da Informação, LGPD, governança** |

## Os 3 motivos (é a análise que importa, não só a contagem)
- **Vocabulário fixo:** 28 termos → o regex é **cego a tudo que é novo**. Justo o que está em alta hoje
  (IA aplicada, n8n, LangChain/RAG, novas ferramentas) nunca vai cair na lista no dia em que surge. O LLM
  não depende de lista.
- **Frágil a variação:** `\bpython\b` **não casa "Pyton"** (typo real na vaga da Rommanel) e `\bsql\b`
  não casa "mysql" (sem fronteira de palavra). O LLM entende a *intenção*, não o literal.
- **Taxonomia só-dev:** a lista é de linguagem/stack de desenvolvimento. **Segurança/LGPD, engenharia de
  dados (pipelines), produto** — áreas inteiras e bem pagas — ficam invisíveis.

## Trade-off honesto (D8: o que derruba a ideia)
O LLM **não é de graça** e **não é determinístico** como o regex. Para o ranking agregado, o regex já
dá um número estável e reproduzível de quase-custo-zero — e para skills mainstream (Python, SQL, AWS) ele
acerta. O ganho do LLM aparece na **cauda** (skills emergentes, variantes, áreas fora do dev) e na
**qualidade** (não depender de manutenção manual da lista). A decisão certa provavelmente é **híbrida**:
regex para o core barato, LLM para enriquecer a cauda — não "trocar tudo".

## A medir / decisão dele (em aberto)
- [ ] **Produtizar:** rodar o LLM na base pra medir cobertura real (não só amostra). Custo estimado
      (Haiku 5.5, ~1,5k tokens/vaga): **fatia tech (2.914) ≈ US$ 0,60**; **base inteira (69.363) ≈ US$ 14**
      (ou ~metade via Batch API). One-time. Precisa de credencial de API + ok de custo do Gabriel.
- [ ] Definir o **gold set** (amostra rotulada à mão) pra medir precisão/recall com número, não no olho.
- [ ] Decidir o desenho: **híbrido** (regex core + LLM cauda) × LLM puro.
- [ ] Amarrar ao AWS Well-Architected (Cost Optimization): quando o ganho de cobertura paga o custo de token?

## Gancho de conteúdo
"Meu detector de skills tinha 28 palavras na lista. Um LLM me mostrou tudo que eu não sabia que estava
perdendo — inclusive um 'Pyton' escrito errado que meu regex ignorava."
