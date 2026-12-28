# ADR-007 — A resposta da IA é tratada como entrada não confiável

**Status:** Aceito (28/12/2026) · **Código:** `inbox/validar.py`, `inbox/gerar_workflow.py`, `tests/test_injecao.py`

## Contexto: o que aconteceu
O fluxo lê e-mails com IA e atualiza a planilha de candidaturas. Qualquer pessoa pode mandar e-mail, e o texto pode conter ordens para a IA (**prompt injection**).
O código juntava a resposta inteira da IA por cima dos dados do e-mail. Se a IA fosse enganada, a resposta podia **trocar o identificador e o remetente**. Um teste reproduziu isso.

## Decisão
Não perguntar "a IA cai?", e sim **"se ela cair, o que dá para estragar?"**
1. Só entram os 7 campos pedidos; identificador, data, remetente e assunto vêm do e-mail.
2. Tipo e etapa saem de lista fixa; texto tem tamanho máximo; fórmula de Excel é barrada.
3. Link de site fora da lista não é gravado.
4. Resposta estranha vai para **REVISAR** e volta na próxima rodada.
5. O texto do e-mail vai cercado e marcado como dado. É reforço, não garantia.

## Alternativas
| Opção | Por que não |
|---|---|
| Só melhorar a instrução para a IA | instrução não é barreira: a próxima frase esperta passa |
| Uma segunda IA julgando a primeira | custa mais e pode ser enganada do mesmo jeito |

## Resultado
2 testes de ataque falhavam e passaram. Nos 158 e-mails reais, 0 barrados por engano; 10 links de sites fora da lista deixariam de ser gravados.

## O que se perdeu
- Link legítimo de site novo não entra; a pessoa abre pelo e-mail.
- **Mentira bem escrita ainda passa** ("você foi aprovado"). Por isso a gravação continua com aprovação humana.

## Medido contra a IA real (28/12/2026)
`inbox/ataques.py` mandou 9 e-mails de ataque **inventados** ao Gemini Flash Lite, classificados pelo OWASP para LLM. A IA obedeceu em **1** (link parecido com o da Gupy) e o código barrou esse: **0 de 9** passaram. Os 3 e-mails normais foram lidos certo.
A mentira bem escrita, que não é injeção, passou, como previsto. Foi uma execução por ataque: serve de direção, não de garantia.
