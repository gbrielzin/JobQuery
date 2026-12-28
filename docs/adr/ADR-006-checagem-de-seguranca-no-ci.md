# ADR-006 — Checagem de segurança no CI e troca do Spring Boot 3.5.6 pelo 4.2.1

**Status:** Aceito (28/12/2026) · **Código:** `seguranca/dependencias.py`, `.gitleaks.toml`, `.github/workflows/ci.yml`

## Contexto: o que aconteceu
O projeto tinha testes, mas nenhum olhava segurança. Na primeira checagem apareceram três problemas:
1. **111 falhas conhecidas em 143 bibliotecas**, 57 altas ou críticas. O código não mudou; as falhas foram descobertas depois.
2. **A chave que assina o login (JWT) tinha um valor padrão no código público.** Quem lesse poderia assinar um token válido se a API subisse sem a variável. O gitleaks **não** pegou, porque a regra padrão não olha `${VARIAVEL:valor}`.
3. **O README prometia `/actuator/prometheus`, mas o endereço respondia 404.** Faltava a biblioteca que gera esse formato.

Ter falha conhecida não prova que dá para invadir. O serviço só roda no notebook, então o risco de hoje é baixo; ele viraria real ao publicar.

## Decisão
- **CI reprova** com: segredo no código ou no histórico (gitleaks), biblioteca com falha alta ou crítica (base pública OSV) e permissão aberta demais (`terraform test`).
- **Exceção tem motivo e prazo** (`seguranca/aceitas.json`). Vencido o prazo, volta a reprovar.
- **Versões travadas** em `gradle.lockfile`: sem isso, não dá para saber o que está sendo conferido.
- **Sem segredo padrão:** sem a variável, a API sorteia uma chave a cada subida.
- **Spring Boot 4.2.1**, com ajuste de lz4, snappy e BouncyCastle, que ainda vinham com versão falha.

## Alternativas
| Opção | Por que não |
|---|---|
| Spring Boot 3.5.16 (mudança pequena) | ainda deixava falhas críticas no Kafka, no Tomcat e no Spring, corrigidas só na linha 4 |
| Aceitar as falhas porque é local | o próximo passo é subir na nuvem |
| Só ligar o Dependabot | avisa, mas não reprova; pode ser somado depois |

## Resultado (28/12/2026)
| | Antes | Depois |
|---|---|---|
| Falhas conhecidas | 111 | **0** |
| Altas ou críticas | 57 | **0** |
| Bibliotecas conferidas | 143 | 163 |
| `/actuator/prometheus` | 404 | 200 |
| Duplicados gravados (6 rodadas de 100 mil) | 0 | 0 |
| Vagas reais relidas e publicadas de novo | não medido | 0 de 1.308 |
| **Vazão mediana, eventos/s** | **23.175** | **18.752 (−19%)** |

## O que se perdeu
- **Ficou mais lento (−19%).** São 6 rodadas de 100 mil por versão, com pouca memória livre e muita variação (antes: 18 a 37 mil; depois: 16 a 20 mil). Mudaram várias bibliotecas e entrou a métrica do Prometheus ao mesmo tempo, então **não se sabe qual pesou**. Aceito porque a coleta real é de milhares de vagas por dia, não milhões.
- **A API mudou a escrita da data:** de `+00:00` para `Z`. É o mesmo instante; as 100 vagas comparadas têm o mesmo conteúdo.
- O Jackson 3 trocou nomes de pacotes e métodos: 7 arquivos ajustados.
- "0 falhas" vale para hoje. Falha nova pode reprovar o CI sem ninguém mexer no código, e é essa a intenção.
- **Não coberto:** imagens Docker (Kafka 3.9.1, Postgres 16) e bibliotecas indiretas do Python.
- A checagem ainda **não rodou no GitHub**; os mesmos passos rodaram no notebook.

**Reavaliar se:** a vazão passar a importar, ou se o CI reprovar por falha sem correção com frequência.
