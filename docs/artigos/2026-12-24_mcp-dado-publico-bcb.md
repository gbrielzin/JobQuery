# Por que embrulhei a API do Banco Central num MCP (RASCUNHO — Frente 3)

> **STATUS: RASCUNHO.** Nada publicado sem o "manda" do Gabriel (F5). Antes de publicar, fechar as
> pendências no fim. Pesquisa feita por agente em 24/12/2026; toda afirmação tem fonte + data (D10).

## Tese
Enriquecer as ~24 mil vagas do warehouse com **contexto macro público** (câmbio, IPCA, Selic) sem
inventar número e **sem tocar em dado pessoal** — via um segundo MCP server que embrulha a API SGS
do Banco Central.

## O texto (1ª pessoa, pesquisador honesto)
Eu já tinha um warehouse de ~24 mil vagas, mas um salário cru não diz muita coisa: R$ 4.000 em 2023
não é R$ 4.000 em 2026, e uma vaga remota paga em dólar não dá pra comparar com uma CLT sem passar
pelo câmbio. A pergunta da Frente 3 foi: *como enriquecer cada vaga com contexto macro sem inventar
número e sem tocar em dado pessoal?* A resposta foi um segundo MCP server embrulhando a API SGS do
Banco Central (câmbio PTAX, IPCA, Selic). Escolhi o BCB antes do IBGE por um motivo honesto: era o
**menor custo de implementação** — sem chave, JSON plano, uma rota só. Testei o IBGE Agregados
(rendimento por UF), mas a resposta é bem mais aninhada e a doc me devolveu 403 no acesso automático,
então deixei o rendimento por UF pro capítulo dois.

Essa decisão eu defendo pelos pilares do **AWS Well-Architected Framework**, que estou estudando pro
**CLF-C02**. **Custo:** API pública sem chave + MCP que só liga quando é chamado = zero custo fixo,
nada rodando 24h. **Performance:** a própria API me obrigou a pensar certo — desde 26/03/2025 ela
exige filtro de data e limita a janela a 10 anos, então implementei consulta por janela + cache em vez
de puxar série inteira a cada chamada. **Segurança:** o ponto forte não é criptografia, é **o que eu
escolhi não coletar** — só dado público agregado, nunca PII, então não há dado pessoal pra vazar nem
consentimento pra gerir. Compliance by design, não remendo.

Foi aqui que o estudo pra AWS encostou no projeto de um jeito que eu não esperava: os pilares
deixaram de ser flashcard e viraram **critério de decisão de arquitetura**. "Por que não deixar tudo
ligado?" virou Custo. "Por que cachear?" virou Performance. "Por que não puxar dado de pessoa?" virou
Segurança e LGPD ao mesmo tempo.

## Dados técnicos confirmados (fonte + data, 24/12/2026)
- **BCB SGS** base: `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json` — sem
  chave, JSON. Filtro `dataInicial`/`dataFinal` (dd/MM/aaaa) ou `/dados/ultimos/{N}` (N≤20); janela
  máx. 10 anos; **desde 26/03/2025 filtro obrigatório** em séries diárias.
- **Série 432** = Meta Selic (Copom) — CONFIRMADO (dadosabertos.bcb.gov.br).
- **Série 433** = IPCA var. mensal — confirmado (catálogo BCB + fonte terceira).
- **Dólar PTAX:** série **1** = venda, série **10813** = compra (dadosabertos.bcb.gov.br). Ex.: `.../bcdata.sgs.1/dados/ultimos/1?formato=json`.
- **Renda por UF (IBGE SIDRA/PNAD Contínua):** agregado **7395**, variável **4196** (rendimento médio mensal real domiciliar per capita, R$), com `?localidades=N3[all]`. Ex.: `https://servicodados.ibge.gov.br/api/v3/agregados/7395/periodos/2024/variaveis/4196?localidades=N3[all]`. (Cuidado: 7435 = Gini; 6387 não tem UF.)
- **Licença:** IBGE e BCB são dados abertos — pode redistribuir **citando a fonte** ("Fonte: IBGE – PNAD Contínua" / "Fonte: BCB (SGS)"). Guardar a citação no payload do MCP = compliance.
- **LGPD (Lei 13.709/2018):** regula dado **pessoal**; dado agregado/anonimizado em regra fica fora do
  escopo enquanto não reidentificável. Dados abertos: Decreto 8.777/2016 + LAI (12.527/2011).

## Pendências ANTES de publicar
Pendências 1–3 (código PTAX, agregado IBGE, licença) **fechadas em 24/12/2026** pelo levantamento acima.
Resta:
1. Atualizar o número do IPCA com uma fonte oficial atual (a fonte terceira era de 18/09/2026).
