# STATE

Memória do projeto Orc como frente de 1ª linha. Formato do método DAIA: decisão com data,
alternativa descartada quando existir, escopo e status. Decisão aceita não é reescrita; decisão
substituída ganha AD nova que cita a anterior.

## Decisions

### AD-001
- **Decision**: A hierarquia usa cinco tipos de item — `project` (raiz) → `epic` → `sprint` → `task` → `subtask` — gravados em `work_items.item_type`, dentro da profundidade máxima 4 que o engine já impõe. Workspace continua sendo configuração de tags, não nó da árvore.
- **Reason**: Profundidade 4 já existe e é testada; 6 níveis pediriam migração de schema e quebrariam os 6 itens que hoje ocupam o nível 4. Workspace já tem tabela própria (`workspaces`) com 6 entradas e filtro por tag — transformá-lo em nó criaria duas fontes para a mesma partição.
- **Trade-off**: O nome do workspace não aparece na árvore; quem lê o board precisa do filtro de tag para recortar. Tipos novos exigem validação pai→filho que hoje não existe.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-01..ORC-06); `engine/items.py`, `engine/base.py`.
- **Date**: 2026-11-29
- **Status**: active

### AD-002
- **Decision**: Gates G0–G6 do DAIA são transportados como **note schema por tipo de item** em `ORC_CONFIG`, com uma chave canônica por gate, e não como conceito novo no engine. O portão continua sendo `check_gate` na transição.
- **Reason**: `schemas.py` já casa `item_type` → schema, exige notas por fase e devolve `GATE_BLOCKED` com as chaves faltantes. Criar um segundo mecanismo de gate seria um segundo método — exatamente o que o contrato proíbe. Medido: com `ORC_CONFIG` ausente, `check_gate` libera tudo; a capacidade existe e está desligada.
- **Trade-off**: O gate depende de configuração de deploy (`ORC_CONFIG`); servidor sem o arquivo volta a ter portão só de dependência. Mitigação: `get_context` reporta `gates: unconfigured`.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-07..ORC-15); `schemas.py` (sem alteração de contrato), `deploy/` (arquivo de config).
- **Date**: 2026-11-29
- **Status**: active

### AD-003
- **Decision**: Sprint/slice é um item de tipo `sprint`, filho de `epic`, com `due_at` como data de fim, e encerra quando todos os descendentes estão terminais e existe nota `sprint-review` com os números planejado/entregue/carregado.
- **Reason**: `complete_tree` e a noção de descendente já existem; um sprint é uma árvore que fecha, não uma tabela nova. O note gate garante que o fechamento tenha balanço, não só ausência de pendência.
- **Trade-off**: Não há entidade de período independente: reabrir um sprint reabre pela cascata de `reopen`, com a nota de balanço antiga intacta até ser reescrita.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-16..ORC-20); `engine/trees.py`, `schemas.py`.
- **Date**: 2026-11-29
- **Status**: active

### AD-004
- **Decision**: Higiene é arquivamento, nunca exclusão. Item `done` com `updated_at` mais antigo que 30 dias vira `archived` por `manage_archive`; item aberto parado nunca é arquivado — entra na lista de triagem e exige nota `triage` (veredito `keep`/`reopen`/`cancel` + próxima data) para sair. Stale é definido por estado: queue >8d, work >4d, review >7d, blocked >14d.
- **Reason**: 71 itens `done` têm mais de 30 dias e 0 foram arquivados; 192 dos 208 abertos estão parados há mais de 7 dias. Arquivar o concluído reduz o board sem tocar histórico (`include_archived=true` devolve tudo). Arquivar aberto apagaria a decisão pendente, que é justamente o que o humano precisa ver. Os limiares de queue/work vêm do código (`QUEUE_STALE_DAYS=8`, `WORK_STALE_DAYS=4`); review e blocked não tinham limiar e recebem o mesmo espírito.
- **Trade-off**: A triagem obrigatória custa atenção do coordenador em 192 itens hoje; sem ela, o número não cai porque nada morre sozinho. O relatório de stale passa a ser medido por estado, não por um único número.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-21..ORC-25); `engine/archive.py`, `engine/queries.py`.
- **Date**: 2026-11-29
- **Status**: active

### AD-005
- **Decision**: O transporte dos gates fica assim: `queue→work` exige G0 (`g0-impact`) e G1 (`g1-plan`); `work→review` exige G2 (`g2-spec`), G3 (`g3-red`) e G4 (`g4-green`); `review→done` exige G5 (`g5-review`) e G6 (`g6-doc-sync`). O merge continua ato humano no repositório, fora do Orc.
- **Reason**: Mantém a ordem do `dev-workflow` do DAIA (spec → G0 → G1 → G2 → G3 → G4 → G5 → G6) e usa os papéis de nota que `_roles_before` já verifica (queue, work, review). Nenhum gate novo é inventado; G6 é documentado como doc-sync + MR aberto, porque o merge é aprovação humana que o Orc não observa.
- **Trade-off**: Um item que não passa por todos os gates (correção trivial) precisa de schema mais leve — resolvido por tipo (`subtask` usa lifecycle `auto`), não por bypass em runtime.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-08..ORC-11); `deploy/orc.config.yaml` (novo).
- **Date**: 2026-11-29
- **Status**: active

### AD-006
- **Decision**: Nota passa a registrar autor (`agent_id` resolvido na requisição) e a aprovação humana é uma nota com o texto entre aspas do aprovador. G5 é recusado quando o autor de `g5-review` é o mesmo autor de `g4-green`.
- **Reason**: A tabela `notes` hoje não tem coluna de autor, então "autor ≠ revisor" não é verificável — e essa é a única regra do processo que vale para todos os gates. Sem atribuição, o gate de review é encenação.
- **Trade-off**: Migração aditiva em `notes` e preenchimento nulo no histórico; notas antigas não permitem reconstruir autoria.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-12, ORC-15, ORC-31); `db.py`, `engine/notes.py`.
- **Date**: 2026-11-29
- **Status**: active

### AD-007
- **Decision**: Item legado sem `item_type` é reportado como `unclassified` e não é reescrito em massa. A classificação acontece quando o coordenador toca o item ou quando ele entra em um sprint.
- **Reason**: 245 dos 313 itens não têm tipo; um backfill automático adivinharia a intenção e mudaria o board real, que o contrato proíbe nesta rodada. Reportar é honesto e reversível; adivinhar não é.
- **Trade-off**: O board convive com duas gramáticas até a triagem andar; filtros por tipo ignoram 78% do acervo enquanto isso.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-06); `engine/queries.py`.
- **Date**: 2026-11-29
- **Status**: active

### AD-008
- **Decision**: Fronteira Plane × Orc: o Plane é dono do backlog corporativo; o Orc só recebe item assumido para execução, ligado por `sistema_origem` + `external_id` nas `properties`. Sem sincronização bidirecional automática na v1; fechar no Orc não fecha no Plane.
- **Reason**: A análise existia só em checkpoint e memória. Duas fontes de backlog sem direção de sincronização produzem divergência — o defeito que o próprio produto diz não tolerar. O vínculo por id preserva a rastreabilidade sem copiar conteúdo.
- **Trade-off**: O humano faz dois encerramentos (Orc e Plane). Enquanto `plane.cfnarede.dev` serve Docmost, o vínculo é requisito sem exercício real.
- **Scope**: `.specs/PRD.md` §3–§4; `.specs/features/001-workspace-epico-sprint` (origem do item).
- **Date**: 2026-11-29
- **Status**: active

### AD-009
- **Decision**: Aprovação de gate é registro humano: nota com chave do gate, identidade do aprovador e as palavras dele. Agente não aprova o gate que ele mesmo produz, e aprovação sem usuário autenticado não é aceita.
- **Reason**: `validate_tasks.py --execute` do método já exige aprovação nas palavras do usuário; um gate aprovado pelo próprio executor não é gate. Hoje há 0 sessões web em uso, então a regra também força o caminho de autenticação a ser exercitado.
- **Trade-off**: Exige conta e login para aprovar; se a UI não estiver disponível, a aprovação para o trabalho.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-31, ORC-32); `web/`, `frontend/`.
- **Date**: 2026-11-29
- **Status**: active

### AD-010
- **Decision**: Claim passa a ter lease padrão de 30 minutos e claim é opcional na v1: um item pode avançar sem claim, mas dois executores no mesmo item são recusados quando há claim ativo.
- **Reason**: Medido: 0 claims e 0 sessões no board de produção. Tornar claim obrigatório hoje travaria um fluxo que nunca o usou. A lease de 30 min é o dobro do timeout de heartbeat (300 s) — folga para uma tarefa lenta sem deixar item preso por agente morto (13 dos 17 `work` estão parados há mais de 30 dias).
- **Trade-off**: Sem claim, a detecção de trabalho duplicado depende de disciplina; a obrigatoriedade fica para quando houver uso medido.
- **Scope**: `.specs/features/001-workspace-epico-sprint` (ORC-28, ORC-29); `engine/claims.py`.
- **Date**: 2026-11-29
- **Status**: active

## Handoff

**Onde estamos (29/nov/2026):** rodada 1 da frente C — spec e higiene. `.specs/PRD.md`,
`.specs/STATE.md` e `Orc-001` escritos; board medido em somente-leitura; nenhum item alterado,
nenhum código escrito.

**Próximo passo:** Claudio confirma ou corrige as quatro questões abertas (§9 do PRD) e aprova a
Orc-001. Só então: rodada 2 (consumibilidade por agente sem persona) e rodada 3 (implementação,
incluindo rodar `manage_archive` com 30 dias, que hoje alcançaria 71 itens).

**Bloqueios:** `plane.cfnarede.dev` não é instância Plane (serve Docmost) — o vínculo `external_id`
fica especificado e não exercitado. Aprovação de gate depende de usuário autenticado e não há
sessão web em uso.

**Medição de referência:** 313 itens, 208 abertos, 192 stale >7d (92,3%), 71 arquiváveis,
172/208 abertos sem nota. Comando e detalhe em
`docs/_fork/orquestracao-2026-11-28/04-medicao-higiene-2026-11-29.md`.

**Não fazer:** não rodar `manage_archive`, não classificar em massa, não reescrever `item_type`,
não tocar o banco de produção fora de `mode=ro` antes da rodada 3 aprovada.
