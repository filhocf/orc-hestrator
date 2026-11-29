# Workspace, épico, sprint/slice e gates — Orc-001 Specification

**Approved**: pendente — aguarda confirmação de Claudio (as quatro questões abertas do
`.specs/PRD.md` §9 e as premissas não confirmadas abaixo).

Origem: contrato da frente C, `docs/_fork/orquestracao-2026-11-28/03-contrato-orc-evolucao.md`.
Medições de 29/nov/2026 em `docs/_fork/orquestracao-2026-11-28/04-medicao-higiene-2026-11-29.md`.
Decisões em `.specs/STATE.md` (AD-001 a AD-010). Nenhum item do board foi alterado para escrever
esta spec; toda leitura foi em `mode=ro`.

## Problem Statement

O Orc guarda 313 itens, 208 deles abertos, e não consegue dizer quais representam trabalho vivo:
192 abertos (92,3%) estão sem update há mais de 7 dias, 16 dos 17 itens em `work` estão parados, e
nenhum dos 71 itens concluídos há mais de 30 dias foi arquivado. A árvore não tem gramática — 245
itens (78,3%) não declaram tipo, embora existam 27 raízes e 6 itens no nível 4 — e nenhuma
transição exige prova: sem `ORC_CONFIG` carregado, `check_gate` libera todo item, de modo que o
único portão real é dependência satisfeita. O resultado é um board que não serve para coordenar:
não distingue conclusão verificada de conclusão declarada, não tem recorte de sprint e não tem
vocabulário para que o humano veja onde entrar.

## Goals

- [ ] Um item criado declara tipo e posição válida na hierarquia de cinco tipos (hoje 78,3% sem tipo).
- [ ] `queue→work`, `work→review` e `review→done` recusam sem as chaves canônicas de evidência
      (hoje nenhuma transição é recusada por falta de nota).
- [ ] Os gates G0–G6 do DAIA rodam pelo `check_gate` existente, sem um segundo mecanismo.
- [ ] Um sprint fecha com balanço numérico e ausência de descendente pendente.
- [ ] `stale_ratio` dos abertos ≤ 20% e 0 itens em `work` sem update há >4 dias.
- [ ] 71 itens concluídos >30d arquivados, 0 linhas apagadas.

## Out of Scope

| Item | Motivo |
|---|---|
| Sincronização bidirecional com o Plane | AD-008: vínculo por `sistema_origem`/`external_id`; a ponte é trabalho posterior |
| Classificação em massa dos 245 itens sem tipo | AD-007: reportar `unclassified`, não adivinhar |
| Teto de WIP que recusa `start` | Questão aberta 2 do PRD; esta spec mede e reporta, não bloqueia |
| Novo conceito de gate no engine | AD-002: o transporte é note schema; `check_gate` já existe |
| Reescrita do schema para hierarquia de 6 níveis | AD-001: workspace é configuração de tags |
| Orquestração de processo de agente | Não-objetivo do produto; o Orca é o espaço operacional |
| Página de autoria completa da UI | Entram leitura, pendências e aprovação; autoria é incremento seguinte |
| Migração de banco com alteração de dados existentes | Rodada 3; aqui a única mudança aditiva prevista é a autoria da nota (AD-006) |

---

## Assumptions & Open Questions

| Premissa / decisão | Padrão escolhido | Justificativa | Confirmado? |
|---|---|---|---|
| Nível do workspace na hierarquia | configuração de tags, não nó | AD-001: profundidade 4 já é testada; workspace já tem tabela com 6 entradas | sim (AD-001) |
| Onde o gate é aplicado | note schema por `item_type` em `ORC_CONFIG` | AD-002: `check_gate` já casa tipo→schema e devolve `GATE_BLOCKED` | sim (AD-002) |
| Ordem dos gates | G0+G1 em `queue→work`, G2+G3+G4 em `work→review`, G5+G6 em `review→done` | AD-005: espelha o `dev-workflow` do DAIA e os papéis de nota que `_roles_before` verifica | sim (AD-005) |
| Unidade de sprint | item `sprint` filho de `epic`, com `due_at` e filhos `task` | AD-003: `complete_tree` e descendentes já existem | sim (AD-003) |
| Arquivamento | `done` >30d → `archived`, nunca `DELETE` | AD-004: `manage_archive` já é default 30 dias e 71 itens são elegíveis | sim (AD-004) |
| Stale de item aberto | queue 8d, work 4d, review 7d, blocked 14d | AD-004: queue/work vêm do código (`QUEUE_STALE_DAYS`, `WORK_STALE_DAYS`); review/blocked seguem o mesmo espírito | sim (AD-004) |
| Autor da nota | `agent_id` resolvido na requisição | AD-006: `notes` não tem coluna de autor e "autor ≠ revisor" não é verificável | sim (AD-006) |
| Claim obrigatório | não na v1; lease padrão de 30 min quando houver claim | AD-010: 0 claims e 0 sessões medidos; 30 min = 2× o timeout de heartbeat (300 s) | sim (AD-010) |
| Aprovação humana | nota com identidade do aprovador e as palavras dele | AD-009: gate aprovado pelo próprio executor não é gate | sim (AD-009) |
| Teto de WIP | fora desta spec; apenas relatório | PRD §9 questão 2: sem decisão de Claudio, recusar `start` inventaria produto | **sim — aceito pelo Claudio em 29/nov** |
| Aprovação sem conta | exige usuário autenticado | PRD §9 questão 3: há `users` e RBAC, mas 0 sessões web em uso | **sim — aceito pelo Claudio em 29/nov** |
| Destino do `plane.cfnarede.dev` | fronteira especificada, integração não exercitada | PRD §9 questão 1: o host serve Docmost, não Plane | **sim — aceito pelo Claudio em 29/nov** |
| Cancelamento automático de stale | proibido; só triagem com nota | PRD §9 questão 4: `reopen` existe, mas cancelar é irreversível na prática | **sim — aceito pelo Claudio em 29/nov** |

**Open questions:** nenhuma — as quatro foram decididas pelo Claudio em 29/nov (abaixo).

**Decisões (29/nov):**

1. **Teto de WIP:** a v1 **apenas mede e reporta** o WIP; **não recusa** `start`. O teto é informativo.
2. **Aprovação:** exige **usuário autenticado**, sem caminho alternativo para quem não tem conta.
3. **Plane:** a integração fica **fora desta spec** enquanto o host servir Docmost; o destino futuro é o
   Plane modificado (páginas aninhadas) em `plan.daia.dtp`, com migração dos dados do Docmost.
4. **Stale:** item stale recebe **apenas triagem com nota**, **sem cancelamento automático**.

---

## User Stories

### P1: Hierarquia com gramática ⭐ MVP

**User Story**: Como coordenador, quero que cada item declare tipo e posição válida, para que o
board seja uma árvore legível em vez de 27 raízes sem regra.

**Why P1**: Sem isso, épico, sprint e task são rótulos de título, e nenhum filtro ou gate por tipo
funciona. É pré-requisito de todas as outras histórias.

**Acceptance Criteria**:

1. The Orc SHALL store exactly five item types — `project`, `epic`, `sprint`, `task` and `subtask` — in `work_items.item_type`, and SHALL reject any other value on write. (`ORC-01`)
2. WHEN an item is created or reparented THEN the Orc SHALL reject the write unless the parent type accepts the child type: `project→epic`, `epic→sprint`, `sprint→task`, `task→subtask`, `subtask→none`. (`ORC-02`)
3. WHEN an item has no `parent_id` THEN the Orc SHALL require `item_type=project`. (`ORC-03`)
4. IF the parent chain would exceed depth 4 THEN the Orc SHALL reject the write with `VALIDATION` naming `parent_id`. (`ORC-04`)
5. WHEN a project is created for a workspace THEN the Orc SHALL write that workspace's tag into `tags` and SHALL NOT create an item of type `workspace`. (`ORC-05`)
6. WHEN `query_items` runs operation `overview` THEN the Orc SHALL report items with empty `item_type` as `unclassified`, counted apart from the five types and never rewritten by the read. (`ORC-06`)

**Independent Test**: criar projeto com tag `orc`, épico filho, sprint filho e task filha; tentar
`task` como filha de `project` e receber `VALIDATION`; `overview` mostra `unclassified = 245` no
board atual sem alterar nenhum item.

---

### P1: Transição exige evidência ⭐ MVP

**User Story**: Como revisor, quero que avançar de fase exija a prova daquela fase, para que
"concluído" signifique algo verificável.

**Why P1**: Hoje 172 dos 208 abertos não têm nota nenhuma e nenhum schema está carregado; sem esta
história, o board registra intenção, não trabalho.

**Acceptance Criteria**:

1. The Orc SHALL use exactly seven canonical evidence keys — `g0-impact`, `g1-plan`, `g2-spec`, `g3-red`, `g4-green`, `g5-review`, `g6-doc-sync` — one per gate step, with no synonym accepted by the schema. (`ORC-07`)
2. WHEN a `task` or `subtask` starts from `queue` THEN the Orc SHALL refuse the transition unless `g0-impact` and `g1-plan` have non-empty bodies. (`ORC-08`)
3. WHEN a `task` moves from `work` to `review` THEN the Orc SHALL refuse the transition unless `g2-spec`, `g3-red` and `g4-green` have non-empty bodies. (`ORC-09`)
4. WHEN a `task` moves from `review` to `done` THEN the Orc SHALL refuse the transition unless `g5-review` and `g6-doc-sync` have non-empty bodies. (`ORC-10`)
5. IF a required evidence note is missing or has an empty body THEN the Orc SHALL return `GATE_BLOCKED` naming every missing key and SHALL leave the status unchanged. (`ORC-11`)
6. WHEN a note is written THEN the Orc SHALL record the resolved `agent_id` as its author and SHALL reject a note whose author cannot be resolved. (`ORC-12`)

**Independent Test**: item `task` em `queue` sem notas → `advance_item(start)` devolve
`GATE_BLOCKED` com `g0-impact, g1-plan`; após gravar as duas notas com corpo, a mesma chamada muda
para `work`.

---

### P1: Gates G0–G6 transportados, sem segundo método ⭐ MVP

**User Story**: Como executor de qualquer frente, quero que o Orc aplique os mesmos gates do DAIA,
para que não exista um segundo processo a manter.

**Why P1**: Origem explícita do contrato; sem transporte, o Orc teria gate próprio e o DAIA
seguiria por fora, que é a duplicação que o método proíbe.

**Acceptance Criteria**:

1. The Orc SHALL ship one note schema per item type in `ORC_CONFIG` and `manage_schemas` operation `list` SHALL show all five schemas. (`ORC-13`)
2. WHEN the server starts without a gate schema for an item type THEN `get_context` SHALL report that subtree with `gates: unconfigured`. (`ORC-14`)
3. IF the author of `g5-review` equals the author of `g4-green` THEN the Orc SHALL refuse `review→done` with `GATE_BLOCKED` and `field=g5-review`. (`ORC-15`)
4. WHILE a `task` is in `work` the Orc SHALL expose in `get_context(item_id)` which gate notes are filled and which are still missing for the next transition. (`ORC-16`)
5. WHEN a `subtask` is created THEN the Orc SHALL apply lifecycle `auto` with required notes `g3-red` and `g4-green`, skipping the review phase. (`ORC-17`)

**Independent Test**: com `ORC_CONFIG` apontando para o arquivo de gates, `manage_schemas(list)`
mostra `project, epic, sprint, task, subtask`; item cujo `g5-review` foi escrito pelo mesmo agente
do `g4-green` é recusado; sem o arquivo, `get_context` mostra `gates: unconfigured`.

---

### P1: Sprint/slice verificável ⭐ MVP

**User Story**: Como coordenador, quero que uma fatia tenha começo, fim e balanço, para que
encerrar seja um fato, não uma impressão.

**Why P1**: Não existe hoje nenhuma noção de período ou de balanço; sem isso, os 6 itens em nível 4
e as 27 raízes não formam unidades entregáveis.

**Acceptance Criteria**:

1. The Orc SHALL represent a sprint/slice as one item of type `sprint` whose `due_at` is its end date and whose children are its `task` items. (`ORC-18`)
2. WHEN a sprint closes THEN the Orc SHALL require every descendant to be `done` or `cancelled` and a `sprint-review` note holding planned, delivered and carried counts. (`ORC-19`)
3. IF a sprint is completed with a non-terminal descendant THEN the Orc SHALL return `GATE_BLOCKED` listing each descendant id and its status. (`ORC-20`)
4. WHEN a sprint closes THEN the Orc SHALL move each carried task to the next sprint of the same epic and count it in the `sprint-review` carried total. (`ORC-21`)
5. WHEN a sprint is cancelled THEN the Orc SHALL require a `cancel-reason` note on the sprint and SHALL NOT cancel its descendants automatically. (`ORC-22`)

**Independent Test**: sprint com 3 tasks (2 done, 1 em `work`) → `complete` devolve `GATE_BLOCKED`
com o id da task aberta; após fechá-la e gravar `sprint-review` com `planned: 3, delivered: 3,
carried: 0`, o sprint vai a `done`.

---

### P2: Higiene medida e executável

**User Story**: Como humano, quero que o concluído saia do caminho e que o parado apareça para
decisão, para que o board mostre trabalho vivo.

**Why P2**: Dói hoje (92,3%), mas depende de a hierarquia e a evidência existirem para que a
triagem tenha onde registrar veredito.

**Acceptance Criteria**:

1. The Orc SHALL treat an open item as stale when `updated_at` is older than the threshold of its state: `queue` 8 days, `work` 4 days, `review` 7 days, `blocked` 14 days. (`ORC-23`)
2. WHEN `get_context` or `get_metrics` runs THEN the Orc SHALL report `stale_ratio` as stale open items divided by open items. (`ORC-24`)
3. WHEN `manage_archive` runs with `archive_after_days=30` THEN the Orc SHALL move only `done` items older than 30 days to `archived` and SHALL NOT delete any row. (`ORC-25`)
4. IF an item is not `done` THEN `manage_archive` SHALL leave it untouched and SHALL list it in the triage list with its `stale_days`. (`ORC-26`)
5. WHEN the coordinator resolves a triage item THEN the Orc SHALL require a `triage` note with verdict `keep`, `reopen` or `cancel` and a next date before the item leaves the triage list. (`ORC-27`)
6. WHERE archived items are queried THEN the Orc SHALL exclude them by default and include them only with `include_archived=true`. (`ORC-28`)

**Independent Test**: `manage_archive(stats)` com 30 dias reporta 71 elegíveis e 0 arquivados no
board atual; `run` move só `done`; `query_items(status="work")` não muda; triagem sem nota `triage`
mantém o item na lista.

---

### P2: Papéis, identidade e claim

**User Story**: Como coordenador, quero saber quem agiu e quem está com o item, para não duplicar
trabalho entre frentes.

**Why P2**: Claims e sessões existem no código e estão em zero no board; tornam-se úteis quando a
hierarquia diz o que é coordenar e o gate diz o que é executar.

**Acceptance Criteria**:

1. The Orc SHALL resolve `agent_id` per request in the order explicit argument, `X-Agent-ID`, `MCP_AGENT_ID`, OAuth client id, and SHALL reject a write that resolves to none. (`ORC-29`)
2. The Orc SHALL recognise three roles — coordinator, executor and client — and only a coordinator SHALL close a sprint or run `manage_archive`. (`ORC-30`)
3. WHEN a second agent claims an item that has an active claim THEN the Orc SHALL refuse with `CONFLICT` naming the holder's hostname and `agent_id`. (`ORC-31`)
4. WHEN a claim is created without `expires_at` THEN the Orc SHALL set a 30-minute lease and the next claim after expiry SHALL succeed without manual release. (`ORC-32`)

**Independent Test**: duas chamadas `claim` do mesmo item com `agent_id` diferentes → a segunda
recebe `CONFLICT` com o hostname do dono; sem `expires_at`, `query` mostra `expires_at` 30 minutos à
frente; escrita com `agent_id` vazio é recusada.

---

### P2: Onde o humano entra

**User Story**: Como humano, quero ver o que está pendente de mim e aprovar com as minhas palavras,
para acompanhar sem operar o terminal.

**Why P2**: O board é do humano, mas hoje ele não tem ponto de entrada: 0 sessões web em uso e
nenhuma tela distingue gate pendente de item parado.

**Acceptance Criteria**:

1. WHEN the human opens the board for a workspace THEN the Orc SHALL show gate-pending items, stale open items and the sprint in progress. (`ORC-33`)
2. WHEN the human approves a gate THEN the Orc SHALL write the gate note with the approver identity and the human's words quoted, and SHALL NOT accept that approval rewritten by the item's executor. (`ORC-34`)
3. IF an approval request arrives without an authenticated user THEN the Orc SHALL refuse it with `UNAUTHORIZED` and SHALL leave the gate closed. (`ORC-35`)

**Independent Test**: sessão web de Claudio aberta no workspace `orc` lista os itens com gate
pendente; aprovar G1 grava nota com o texto entre aspas; requisição sem sessão recebe `UNAUTHORIZED`
e o item continua em `queue`.

---

## Edge Cases

- IF an item is reparented to a type that cannot hold it THEN the Orc SHALL reject the move and keep the previous `parent_id`.
- WHEN a sprint closes with carried tasks and there is no next sprint in the epic THEN the Orc SHALL create the next sprint as `queue` with the same `due_at` shift of one cycle and record it in `sprint-review`.
- IF a reopened terminal item is under an `archived` sprint THEN the Orc SHALL reopen the sprint to `work` as well.
- WHEN the archive run and a note write happen at the same time THEN the note SHALL survive on the archived item.
- IF `ORC_CONFIG` points to a file with a schema for a type that does not exist THEN the Orc SHALL refuse to start with `VALIDATION` naming the schema.
- WHEN an item has no workspace tag THEN the Orc SHALL report it under `unclassified workspace` and SHALL NOT infer one from its parent.

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
|---|---|---|---|
| ORC-01 | P1: Hierarquia com gramática | Design | Pending |
| ORC-02 | P1: Hierarquia com gramática | Design | Pending |
| ORC-03 | P1: Hierarquia com gramática | Design | Pending |
| ORC-04 | P1: Hierarquia com gramática | Design | Pending |
| ORC-05 | P1: Hierarquia com gramática | Design | Pending |
| ORC-06 | P1: Hierarquia com gramática | Design | Pending |
| ORC-07 | P1: Transição exige evidência | Design | Pending |
| ORC-08 | P1: Transição exige evidência | Design | Pending |
| ORC-09 | P1: Transição exige evidência | Design | Pending |
| ORC-10 | P1: Transição exige evidência | Design | Pending |
| ORC-11 | P1: Transição exige evidência | Design | Pending |
| ORC-12 | P1: Transição exige evidência | Design | Pending |
| ORC-13 | P1: Gates G0–G6 transportados | Design | Pending |
| ORC-14 | P1: Gates G0–G6 transportados | Design | Pending |
| ORC-15 | P1: Gates G0–G6 transportados | Design | Pending |
| ORC-16 | P1: Gates G0–G6 transportados | Design | Pending |
| ORC-17 | P1: Gates G0–G6 transportados | Design | Pending |
| ORC-18 | P1: Sprint/slice verificável | Design | Pending |
| ORC-19 | P1: Sprint/slice verificável | Design | Pending |
| ORC-20 | P1: Sprint/slice verificável | Design | Pending |
| ORC-21 | P1: Sprint/slice verificável | Design | Pending |
| ORC-22 | P1: Sprint/slice verificável | Design | Pending |
| ORC-23 | P2: Higiene medida e executável | - | Pending |
| ORC-24 | P2: Higiene medida e executável | - | Pending |
| ORC-25 | P2: Higiene medida e executável | - | Pending |
| ORC-26 | P2: Higiene medida e executável | - | Pending |
| ORC-27 | P2: Higiene medida e executável | - | Pending |
| ORC-28 | P2: Higiene medida e executável | - | Pending |
| ORC-29 | P2: Papéis, identidade e claim | - | Pending |
| ORC-30 | P2: Papéis, identidade e claim | - | Pending |
| ORC-31 | P2: Papéis, identidade e claim | - | Pending |
| ORC-32 | P2: Papéis, identidade e claim | - | Pending |
| ORC-33 | P2: Onde o humano entra | - | Pending |
| ORC-34 | P2: Onde o humano entra | - | Pending |
| ORC-35 | P2: Onde o humano entra | - | Pending |

**Coverage:** 35 total, 0 mapped to tasks, 35 unmapped (Tasks é rodada 3, depois da aprovação).

---

## Sources

- `docs/_fork/orquestracao-2026-11-28/03-contrato-orc-evolucao.md` — escopo, critérios de aceite e proibição de alterar o board.
- `docs/_fork/orquestracao-2026-11-28/04-medicao-higiene-2026-11-29.md` — medições de higiene usadas nas metas e nas premissas.
- `docs/PRD.md` (produto, em inglês) — estado do que já existe; esta spec não o substitui.
- `docs/adr/` — decisões de arquitetura do produto; `STATE.md` desta pasta registra as decisões desta frente.
- `schemas.py`, `engine/transitions.py`, `engine/archive.py`, `engine/claims.py`, `engine/presence.py` — comportamento atual citado em cada requisito.
- `daia/dev-workflow/SKILL.md` §2 — definição de G0–G6 transportada.

---

## Success Criteria

- [ ] Nenhum item novo entra sem um dos cinco tipos; `overview` mostra `unclassified` decrescente.
- [ ] 100% das transições de `task`/`subtask` recusadas sem as chaves canônicas.
- [ ] `stale_ratio` dos abertos ≤ 20% em 30 dias; 0 itens em `work` sem update há >4 dias.
- [ ] 71 itens `done` >30d arquivados, 0 linhas apagadas, consultáveis com `include_archived=true`.
- [ ] Todo sprint encerrado tem `sprint-review` com planejado/entregue/carregado.
- [ ] Nenhum `g5-review` escrito pelo autor do `g4-green`.
- [ ] Aprovação de gate sempre com usuário autenticado e palavras registradas.
