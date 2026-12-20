# Automação de vagas (n8n + IA)

Todo e-mail de processo seletivo cai no Gmail na pasta **Vagas/Processos** (filtro que eu já tinha). Antes eu abria um por um e atualizava a planilha na mão. Agora:

```
Gmail (Vagas/Processos) → n8n lê → Gemini resume em JSON → dados/inbox_vagas.jsonl → sincronizar.py → candidaturas.xlsx
```

- **Confirmação de inscrição** → linha nova na planilha
- **Atualização** (avançou, não avançou, teste, entrevista) → troca o Status da linha daquela empresa
- **Alerta de vagas** → ignorado

## Arquivos

| Arquivo | O que faz |
|---|---|
| `docker-compose.yml` | Sobe o n8n em http://localhost:5678 |
| `gerar_workflow.py` | Gera o `workflow_vagas.json` (prompt e código ficam aqui, versionados) |
| `workflow_vagas.json` | O fluxo pra importar no n8n |
| `sincronizar.py` | Leva o inbox pra planilha. Sem `--aplicar` só mostra o que mudaria |

## Primeira vez (uns 15 min)

1. **Senha de app do Gmail**: myaccount.google.com/apppasswords (precisa de verificação em 2 etapas). Guarde a senha de 16 letras.
2. **Chave do Gemini (grátis)**: aistudio.google.com/apikey.
3. `docker compose up -d` e abrir http://localhost:5678 (cria o usuário local).
4. Em **Credentials**, criar:
   - **IMAP**: host `imap.gmail.com`, porta `993`, SSL ligado, usuário = meu Gmail, senha = senha de app.
   - **Header Auth**: name `x-goog-api-key`, value = chave do Gemini.
5. Abrir o workflow **"Vagas: e-mail -> IA -> planilha"**, escolher a credencial nos nós *Gmail* e *IA lê o e-mail* e ligar o **Active**.
6. Quando chegar e-mail: `py sincronizar.py` (confere) → `py sincronizar.py --aplicar` (grava, com backup).

O workflow **"TESTE vagas (mock)"** roda o fluxo com um e-mail falso e uma resposta de IA falsa, sem precisar de credencial. Serve pra ver funcionando.

## Decisões

- **IMAP em vez do nó Gmail**: o nó Gmail pede um app OAuth no Google Cloud. IMAP com senha de app resolve em 2 minutos.
- **Gemini via HTTP**: tem plano grátis e o nó HTTP é estável entre versões do n8n. Trocar de modelo = mudar `MODELO` no `gerar_workflow.py`.
- **Inbox em JSONL + script local**: a planilha é um .xlsx no meu PC, e o n8n roda no Docker. O script mostra o que vai mudar antes de gravar, porque IA erra.
- **Sem duplicar**: o n8n ignora e-mail já lido (`messageId`) e o script guarda o que já sincronizou em `dados/processados.txt`.

## Antes × depois (medição, desde 22/11/2026)
O que eu quero provar: quanto tempo **meu** e quanto erro a automação tira de cada candidatura. A conta é o tempo humano, não o tempo da máquina.

**O pipeline inteiro** (não só este repositório):
| Etapa | Manual (antes) | Automático (depois) |
|---|---|---|
| Achar vaga | eu busco e leio | skill /triagem + padrão de busca (Carreira/Vagas/padrao_busca.md) |
| Preencher | eu digito o formulário | skill /preencher com a ficha de candidatura |
| Registrar | eu digito na planilha | skill /registrar + scripts Python |
| Acompanhar | eu leio e-mail e mudo o status | n8n + Gemini → inbox → sincronizar.py (ainda em modo de teste) |

**Números reais até 22/11/2026** (planilha candidaturas.xlsx):
- 136 candidaturas: 34 em outubro e 71 em novembro até o dia 22.
- 27 marcadas como enviadas pelo Claude (desde 11/11; 15 num dia só, 18/11) e 19 como manuais; 90 antigas sem marca.
- 70 buscas registradas, 716 resultados vistos, 96 vagas mapeadas.
- 55 e-mails classificados pelo n8n + Gemini desde 26/10: 28 atualizações, 20 confirmações, 7 alertas.

**O que falta medir:** tempo. A planilha não tinha coluna de minutos; agora tem `Feito por` (U) e `Minutos meus` (V).
1. Cronometrar 5 candidaturas manuais (uma por plataforma) do começo ao registro.
2. Nas automáticas, anotar só os minutos meus (login, CAPTCHA, aprovar, revisar).
3. Erro: dos 55 e-mails, quantos o Gemini acertou (revisar 20); candidaturas com campo errado.

**Conta:** tempo poupado por mês = (minutos manual − minutos meus no automático) × candidaturas por mês.
**História (problema → ação → resultado → aprendizado):** preencher só com os números medidos.

## Agendamento (desde 22/11/2026)
O n8n não fica mais ligado o dia todo. O `rodar_n8n.ps1` roda pelo Agendador do Windows às **7h45 e 19h45** (tarefas "n8n vagas manha" e "n8n vagas noite"). Ele liga o Docker se estiver desligado, deixa o n8n rodando 10 min para ler a pasta Vagas/Processos e desliga tudo de novo. O log fica em `dados/rodadas.log`. Motivo: o Docker ligado o tempo todo comia memória e derrubava outras tarefas.
