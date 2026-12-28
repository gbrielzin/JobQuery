# ADR-009 — O agente propõe, o código garante e a pessoa decide

**Status:** Aceito (28/12/2026) · **Código:** `agente/`, `radar/importar_gupy.py`, `tests/test_agente.py` · **Especificação:** `docs/spec_agente_vagas.md`

## Contexto: o que aconteceu
O servidor MCP respondia perguntas, mas ninguém juntava "o que existe" com "o que serve". Um agente faz isso, só que lê texto escrito por terceiros e pode inventar.

## Decisão
1. **Especificação antes do código**, com um teste por regra.
2. As regras ficam em código: ferramentas em lista fixa, no máximo 8 passos, só vaga que uma ferramenta devolveu, aderência recalculada.
3. O agente **não se candidata**. A proposta nasce como `aguardando`.
4. Começar pela **regra simples, sem IA**. Ela é a linha de base que a IA precisa vencer.
5. A Gupy entra na tabela única com chave `(id, source)`.

## Alternativas
| Opção | Por que não |
|---|---|
| Framework de agentes | o laço cabe em um arquivo, e assim cada regra fica visível |
| Deixar a IA dizer o que bate | ela pode afirmar o que não está na vaga |
| Comparação aproximada entre portais | só 1 de 1.308 vagas da Gupy tinha título e empresa iguais a outra fonte |

## O que deu errado no caminho
- Os testes passavam, mas a primeira execução real quebrou: o servidor não declarava o formato da resposta. Virou teste.
- A primeira lista real trouxe 5 vagas e **nenhuma servia** (exclusiva PCD, Ucrânia, Bagé e uma repetida em Fortaleza). Virou a regra R9.

## Resultado
- Base: 69.363 → 71.922 vagas (+2.559 da Gupy). Importar de novo não duplica.
- Depois da R9, as 5 propostas estavam no lugar e no nível do perfil, todas da Gupy. É uma execução só, não uma taxa de acerto.
- Contexto para a IA: 297.398 → 71.668 caracteres (−76%) em 150 resultados de busca, mandando só os trechos em volta das habilidades.

## O que se perdeu
- **Ainda não rodou com IA real**, só com a regra simples e com modelos falsos nos testes.
- Citar a palavra na vaga basta para "bater", mesmo que ela não seja requisito.
- A base é uma foto: a vaga pode já ter fechado.

## Se escalar / se der erro (plano)
- Mais usuários: limite por pessoa e cache das buscas.
- Se a IA cair ou responder fora do formato, o passo é recusado e registrado; a regra simples continua disponível.
