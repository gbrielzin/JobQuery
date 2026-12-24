# ADR-002 — Coletor idempotente e resumível

**Status:** Aceito (24/12/2026)

## Contexto
Coletar o portal inteiro são milhares de páginas (a coleta chegou à página 1394,
66.155 vagas). Um processo longo assim morre no meio: o SO mata por memória, a
rede oscila, o backend da Sólides treme. Se cada morte obrigasse a recomeçar da
página 1, a coleta nunca terminaria e ainda martelaria a API alheia à toa.

## Decisão
Em `coletar_solides.py`:
- **Checkpoint resumível:** a cada página, grava `meta.last_page`. Ao reiniciar,
  retoma de `last_page + 1` (`[resume] continuando da pagina N`). `--restart`
  zera o checkpoint quando se quer começar do zero.
- **Idempotência:** chave primária `(id, source)` + `INSERT OR REPLACE`. Rodar
  de novo sobre páginas já vistas não duplica linha — atualiza. Rodar o coletor
  duas vezes dá o mesmo resultado.
- **Resiliência:** reconecta sozinho com backoff (`espera = min(5*falhas, 60)`),
  aborta só após 25 falhas seguidas; pausa entre páginas (`--sleep`, padrão 0.6s)
  para ser educado com a API.

## Consequências / Trade-offs
- **Ganhou:** a coleta sobrevive a kill/queda e continua de onde parou; segura e
  repetível; gentil com a fonte. Padrão de engenharia de dados real (checkpoint +
  upsert) que aparece em pipeline de produção.
- **Abriu mão de:** `INSERT OR REPLACE` por `(id, source)` significa que uma vaga
  revista numa coleta nova **sobrescreve** a versão anterior — não há histórico
  de como a vaga mudou ao longo do tempo (sem SCD/versionamento). O checkpoint é
  por página, não por vaga: uma página interrompida no meio é refeita inteira na
  retomada (barato, porque o upsert é idempotente).
- **A confirmar com o Gabriel:** se interessa guardar histórico de mudança da
  vaga (hoje a decisão é "foto atual", não "filme").
