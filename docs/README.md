# Documentação do JobQuery

Documentar como uma empresa de engenharia documenta (estilo Uber, Nubank, Mercado Livre): não "fiz um
projeto", e sim **o sistema, a decisão, o número e o trade-off**. Docs moram com o código (docs as code),
versionadas junto. O "blog" é a camada que publica as melhores.

## Camadas da documentação
| Arquivo | O que é | Cadência |
|---|---|---|
| [`arquitetura.md`](arquitetura.md) | Como o sistema funciona: C4, decisões, roadmap de escala §6 | por mudança estrutural |
| [`adr/`](adr/) | Architecture Decision Records (uma decisão por arquivo) | por decisão |
| [`diario.md`](diario.md) | Captura **crua** do dia a dia (3 linhas/entrada) | **todo dia** |
| [`benchmarks.md`](benchmarks.md) | Métricas de melhoria (antes × depois) de skills, workflows e decisões técnicas | por experimento |
| [`artigos/`](artigos/) | Writeups lapidados — o engineering blog | semanal / por marco |

## O loop (rotina de engenheiro)
A documentação acontece toda hora — então o truque é separar **capturar** (fácil, diário) de **lapidar**
(com calma, semanal):

1. 🟢 **Todo dia, no commit (regra F2):** 3 linhas cruas no `diario.md` — *o que mudou, o número, a decisão/bug*.
2. 🔵 **Por decisão estrutural:** um ADR em `adr/`; mudou a arquitetura, atualiza `arquitetura.md`.
3. 🟡 **Toda sexta, na revisão (regra D13):** escolhe a melhor entrada da semana.
4. ✍️ **Fim de semana:** o rascunho do artigo é escrito no estilo de blog de empresa a partir do diário.
5. 🧑 **Voz humana + publicação:** o Gabriel põe o jeito dele por cima e publica **só com o "manda"** (F5).

## Regras (do CLAUDE.md, pra manter honesto)
- Número **sempre medido**, com antes/depois, comando e data (D10). Nada inventado.
- Registrar o **erro/beco também** (D6) — o post fica honesto e humano.
- Separar **fato, suposição e opinião** (D9).
- **Rascunho ≠ publicado** (F5).

> Este `docs/` é o **modelo**: o mesmo esqueleto (`README` + `arquitetura` + `adr` + `diario` + `artigos`)
> vale pros outros projetos (ENEM GI, OLX, PIB...).
