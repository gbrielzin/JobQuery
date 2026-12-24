# ADR-005 — Enriquecer vagas só com dado público agregado (LGPD by design)

**Status:** Aceito (24/12/2026) · **Referência:** `docs/artigos/2026-12-24_mcp-dado-publico-bcb.md`

## Contexto
Um salário cru na vaga não diz muito: R$ 4.000 em 2023 ≠ R$ 4.000 em 2026, e
vaga remota paga em dólar não compara com CLT sem passar pelo câmbio. A pergunta
foi: como enriquecer cada vaga com **contexto macro** (câmbio, inflação, juros,
renda) sem inventar número e sem tocar em dado pessoal? Fontes candidatas: BCB
(SGS) e IBGE (Agregados v3) — ambas **públicas, sem login, sem PII**.

## Decisão
Um 2º MCP server (`mcp_dado_publico.py`, "DadoPublico BR") que embrulha **só dado
público agregado** de fontes oficiais:
- **BCB SGS:** dólar PTAX (série 1), IPCA (433), Selic (432).
- **IBGE Agregados v3:** renda média real per capita por UF (tabela 7395,
  variável 4196).
- **Atribuição obrigatória:** toda resposta carrega o campo `fonte` (ex.: "Banco
  Central do Brasil (SGS, série 432)", "IBGE – PNAD Contínua") — dado aberto pode
  redistribuir **citando a fonte**; guardar a citação no payload = compliance.
- **Só stdlib** (`urllib`), sem dependência nova; read-only; liga quando é
  chamado (zero custo fixo).

Princípio **LGPD by design**: a segurança aqui não é criptografia, é **o que se
escolheu não coletar** — nenhum dado de candidato, CPF, e-mail ou telefone; nada
enriquecido ou cruzado com pessoa física. Dado agregado/anonimizado em regra fica
fora do escopo da LGPD (Lei 13.709/2018) enquanto não reidentificável.

## Consequências / Trade-offs
- **Ganhou:** contexto macro real para comparar salários, sem risco de LGPD
  (nada de PII para vazar nem consentimento para gerir); compliance "de nascença"
  e não remendo; conecta com os pilares do AWS Well-Architected (Custo,
  Performance, Segurança) que o Gabriel estuda para o CLF-C02.
- **Abriu mão de:** granularidade. Dado agregado (por UF, por mês) não permite,
  por exemplo, renda por município ou corte fino — e o cruzamento com a vaga é
  por contexto, não por pessoa. A API do BCB impõe filtro de data obrigatório
  (desde 26/03/2025) e janela de 10 anos, o que **forçou** consulta por janela em
  vez de puxar série inteira.
- **Em aberto (do rascunho):** o parse fino do IBGE assume o formato padrão da v3
  e cai em "bruto resumido" se a estrutura mudar; atualizar o número do IPCA com
  fonte oficial atual continua pendente antes de publicar o artigo.
