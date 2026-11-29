# Medição — higiene do board Orc — 29/nov/2026

Frente C, rodada 1. **Nenhum item foi alterado.** Toda leitura foi feita com
`sqlite3 'file:...?mode=ro'` contra o banco de produção da VPS (`cfnarede.dev`), que roda
Orc **2.2.1** (`GET /health` → `{"status":"healthy","version":"2.2.1","uptime_seconds":2463570}`
em 29/nov/2026). Última escrita do board: **2026-11-25T17:11:19Z**.

Banco: `/home/claudio/.local/share/orc/tasks.db` (1.003.520 bytes, 28/nov 10:40).
Serviço: `~/.local/bin/orc-serve`, `MCP_PORT=8005`, sem `ORC_CONFIG` no ambiente e sem
`~/.taskorchestrator/config.yaml`.

## Comando de leitura

```bash
ssh cfnarede.dev "sqlite3 'file:/home/claudio/.local/share/orc/tasks.db?mode=ro' '<SQL>'"
```

## População

| Medida | Valor |
|---|---|
| Itens totais | 313 |
| queue | 185 (59,1%) |
| done | 103 (32,9%) |
| work | 17 (5,4%) |
| blocked | 4 |
| review | 2 |
| cancelled | 2 |
| archived | 0 |
| Criados entre | 2026-09-23 e 2026-11-25 |
| Itens abertos (não `done`/`cancelled`) | 208 |

## Staleness

| Definição | Cálculo | Valor |
|---|---|---|
| Abertos sem update há >7 dias | `status not in (done,cancelled) AND updated_at < now-7d` | **192 / 208 = 92,3%** |
| Abertos sem update há >30 dias | idem, 30 dias | 145 / 208 = 69,7% |
| Regra do código (`QUEUE_STALE_DAYS=8`, `WORK_STALE_DAYS=4`) | queue >8d + work >4d | 171 + 17 = 188 / 208 = 90,4% |
| `work` sem update há >7 dias | | 16 / 17 |
| `work` sem update há >30 dias | | 13 / 17 (mais velho: 51,8 d) |
| Idade dos abertos | min / média / máx | 4,0 / 36,1 / 59,5 dias |

A cifra de **92,3%** do checkpoint de 28/nov se reproduz exatamente como *abertos sem update há
mais de 7 dias sobre abertos* (192/208 = 92,31%). A definição não estava escrita — fica escrita
aqui.

## Evidência

| Medida | Valor |
|---|---|
| Notas totais / itens com nota | 109 / 82 de 313 |
| Abertos sem nenhuma nota | **172 de 208 (82,7%)** |
| Terminais sem nenhuma nota | 59 de 105 |
| Chaves distintas em uso | 15 |
| Top chaves | `execution-state` 5, `g0-aprovado` 4, `estado-real` 4, `done-handoff` 4, `spec` 3, `resultado` 3, `resolucao` 3, `evidencia-conclusao` 3, `done` 3, `gate-red` 2 |
| Notas por papel | work 58, queue 28, review 23 |
| Note schemas carregados | **0** — sem `ORC_CONFIG` e sem `.taskorchestrator/config.yaml`, `check_gate` devolve `can_advance: true` para qualquer item |

## Estrutura

| Medida | Valor |
|---|---|
| Raízes (depth 0) | 27 |
| Itens por profundidade | 0: 27 · 1: 57 · 2: 120 · 3: 103 · 4: 6 |
| `item_type` | vazio **245 (78,3%)** · `task` 62 · `epic` 6 |
| Workspaces configurados | 6 (`orc`, `daia`, `mms`, `mir`, `pessoal`, `estudos`) |
| Itens por tag de workspace (aprox.) | sem tag **169 (54%)** · daia 85 · orc 49 · mms 8 · mir 2 |
| Dependências | 68 |
| Claims | 0 |
| Sessões registradas | 0 |

## Arquivamento

| Medida | Valor |
|---|---|
| `done` com update >30 dias (elegível a `manage_archive` default) | **71** |
| `done` totais | 103 |
| `archived` | 0 |

## Regra derivada (para a spec, execução só na rodada 3)

1. Stale por estado: `queue` 8d, `work` 4d, `review` 7d, `blocked` 14d — `stale_ratio` =
   stale abertos / abertos.
2. `done` >30d → `archived`. Nunca `DELETE`; `include_archived=true` devolve tudo.
3. Aberto parado nunca é arquivado: entra na lista de triagem e exige nota `triage`
   (`keep`/`reopen`/`cancel` + próxima data).
4. Hoje a regra alcançaria 71 arquivamentos e 192 itens de triagem. Nenhum foi executado.

## Snapshot local comparado

`~/.orc/tasks.db` (19/out, 0 itens) e `~/local-data/mcp/tasks.db` (14/out, 802 itens) estão
parados; não são a fonte. A fonte é a VPS. O Orc de produção não tem `archived`, então o
arquivamento nunca rodou em produção.

## Verificação de não-alteração

Antes e depois da sessão: `count(*)` = 313, `max(updated_at)` = `2026-11-25T17:11:19Z`,
`archived` = 0, `claims` = 0. Nenhum `UPDATE`, `INSERT` ou `DELETE` foi executado; o único acesso
foi `sqlite3` com URI `mode=ro`.
