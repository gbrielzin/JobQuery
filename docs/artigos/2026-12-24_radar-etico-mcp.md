# Radar de vagas ético: por que escolhi MCP em vez de burlar o LinkedIn

> **Status:** RASCUNHO — para revisão do Gabriel. Não publicado. (F5: só vai pro ar com o "manda".)
> **Data:** 24/12/2026 · **Série:** JobQuery v2, artigo 01 · **Fontes:** medições próprias (ver no texto) + caso hiQ×LinkedIn.

## 1. O gancho
Eu estava "deixando dinheiro na mesa": caçando vaga uma a uma, no braço, enquanto o
LinkedIn fechava a porta da busca. Resolvi tratar isso como **problema de engenharia de
dados**, não de força de vontade. Esse é o diário da primeira decisão — e ela foi tão
sobre **ética** quanto sobre código.

## 2. O problema técnico
O LinkedIn migrou a busca para IA: o truque antigo de "campo vazio = todas as vagas"
morreu (logado, hoje ele exige *"Descreva a vaga"*). A granularidade fina de tempo
(`f_TPR` por minuto) foi removida, e a ordenação por data também. Resultado: a busca
virou uma caixa-preta que eu não controlo.

A tentação óbvia: automatizar com um robô "stealth" (navegador disfarçado, mouse falso)
pra raspar o LinkedIn.

## 3. A linha que eu não cruzo (e por quê)
Aqui entra o caso **hiQ Labs × LinkedIn**: dado público não é "invasão" (não fere a lei
de acesso não autorizado nos EUA), **mas** raspar fere os **termos de uso** — é quebra de
contrato. A hiQ ganhou a batalha do acesso e **mesmo assim fechou**. Lição que virou minha
regra fixa:

> **Porta aberta pode; arrombar a tranca de terceiro, não.** Usar uma API pública ou um
> site logado "como gente" é porta aberta. Burlar proteção anti-robô é arrombar — e ainda
> põe minha conta em risco de banimento.

Então eu **não** adiciono evasão a nenhum coletor que aponta pro LinkedIn. Decisão registrada.

## 4. A virada: a porta que o dono abriu de propósito
Pesquisando, descobri que plataformas de recrutamento **abriram MCP oficial** (Model
Context Protocol) — um endpoint público, sem login, só leitura, feito pra uma IA consumir
as vagas:

- **Sólides:** `mcp.solides.com.br/ats/candidate` — sem login, só busca.
- **Himalayas:** MCP de vagas remotas, grátis.

Isso é o oposto de raspar: é um convite. A "busca por IA" que o LinkedIn me negou, a
Sólides me deu de graça — e dentro da regra.

## 5. A investigação (os números — fonte: medição própria, 24/12/2026)
Bati direto no endpoint da Sólides e medi:

- **69.653** vagas abertas no total; **3.117** em tecnologia; **1.433** remotas;
  **339** remoto+tech.
- **Sem teto de paginação:** testei offsets 10.000 → 10.001 → 20.000 → **50.000**, todos
  responderam. (A maioria das APIs corta em 10.000 — o limite clássico do Elasticsearch.)
- Ordenado por data: página 1 = vaga de hoje; página 50.000 = vaga de um ano atrás.
- **51** vagas de tecnologia + remoto + júnior/estágio (contra **2–8** presenciais no meu
  estado, o Espírito Santo). Esse contraste definiu minha estratégia: **meu mercado é remoto.**

## 6. Descoberta colateral: os canais divergem
Testando a transportadora Unilog Express: o portal próprio dela (ATS Abler) mostrava
**2 vagas**; o LinkedIn mostrava **~8 da mesma empresa** — incluindo uma de *Analista de
Sistema* que o portal "escondia". Conclusão que virou regra do radar:

> **1 empresa-alvo = 2 linhas:** seguir no LinkedIn **e** cadastrar no ATS dela. Um canal
> sozinho esconde metade das vagas.

## 7. A arquitetura (JobQuery v2)
```
Sólides (MCP) ─┐
Gupy (robots ok)├─► bronze (SQLite, cru) ─► DuckDB (warehouse) ─► MCP próprio ─► Power BI + alerta
Himalayas (MCP)─┘
```
A camada `monitorar_vagas` do MCP devolve só o que é novo comparando IDs — ou seja, o
alerta roda sozinho, sem raspar nada.

## 8. Próximo capítulo
Construir **meu próprio MCP** por cima do warehouse: "pergunte qualquer coisa sobre o
mercado tech brasileiro" em linguagem natural. Deixo de ser só *consumidor* de MCP e viro
*fornecedor* — a camada de integração que a era dos agentes de IA precisa.

## 9. O aprendizado
A ética não foi obstáculo — foi **bússola**. A regra "não arrombar" me empurrou pra longe
do LinkedIn e me fez achar um canal **melhor**: oficial, estruturado, medível e
automatizável. Fazer a coisa certa me deu um dataset melhor do que a gambiarra daria.
