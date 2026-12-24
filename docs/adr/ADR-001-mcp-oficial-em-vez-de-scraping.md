# ADR-001 — Usar MCP/API oficial em vez de fazer scraping do LinkedIn

**Status:** Aceito (24/12/2026)

## Contexto
O LinkedIn fechou a busca aberta de vagas (passou a exigir "Descreva a vaga",
removeu o filtro fino de tempo e a ordenação por data). A saída óbvia seria um
robô "stealth" (navegador disfarçado) para raspar o site. O caso **hiQ Labs ×
LinkedIn** mostra o risco: dado público não é "invasão" (não fere a lei de acesso
não autorizado nos EUA), **mas** raspar fere os termos de uso — é quebra de
contrato; a hiQ ganhou o acesso e **mesmo assim fechou**. Em paralelo, a Sólides
abriu um **MCP público oficial** (`mcp.solides.com.br/ats/candidate`): sem login,
só leitura — uma porta aberta de propósito para IA consumir vagas.
(Fonte: `docs/artigos/2026-12-24_radar-etico-mcp.md`, medição própria 24/12/2026.)

## Decisão
Coletar só por **porta aberta oficial** (MCP/API pública). Não adicionar evasão
anti-robô a nenhum coletor. O coletor principal (`coletar_solides.py`) consome o
SDK MCP oficial e deixa explícito no topo: *"Nao burla protecao de terceiro: so
consome a API que a Solides abriu."* Regra fixa: **porta aberta pode; arrombar a
tranca de terceiro, não.**

## Consequências / Trade-offs
- **Ganhou:** dado estruturado, estável, medível e automatizável sem risco legal
  nem de banimento de conta; dataset melhor do que a gambiarra daria (66.155
  vagas via MCP). Vira também história de posicionamento (ética como bússola).
- **Abriu mão de:** vagas que só existem no LinkedIn. Mitigação registrada no
  rascunho: para empresa-alvo, seguir no LinkedIn **e** cadastrar no ATS dela
  ("1 empresa = 2 linhas"), sempre "como gente", sem robô de evasão.
- **Dependência:** fica-se à mercê de o portal manter o MCP aberto e do que ele
  escolhe expor.
